"""Single-threaded, offline cross-check using just the raw nvidia-smi CSV and frame JSON."""
from pathlib import Path
from statistics import mean, median
from datetime import datetime, timezone
import argparse
import csv
import json
import math
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CUTS = [(1,360,'saikung'),(361,720,'lion'),(721,5040,'peak'),
        (5041,5460,'lion'),(5461,5940,'saikung'),(5941,6420,'ngong'),
        (6421,6840,'tsing'),(6841,7260,'taio'),(7261,8160,'tst')]
LOOKS = (181,901,2859,4861,6181,8160)
CARDS = tuple(range(8))

def cut(f):
    return next(i for i,(start,end,_) in enumerate(CUTS,1) if start <= f <= end)

def read_frames(directory,limit=None):
    records=[]
    for path in sorted(directory.glob('*.json')):
        if not re.fullmatch(r'\d{4}',path.stem):
            continue
        data=json.loads(path.read_text())
        f=data['frame']
        if type(f) is not int or f != int(path.stem) or not 1 <= f <= 8160:
            raise ValueError(f'{path.name} frame ID')
        shot=cut(f)
        expected=(1945*400+max(0,min(81*400,9*(f-1081))))/400
        if data['shot']!=CUTS[shot-1][2] or not math.isclose(data['year'],expected,abs_tol=.000001):
            raise ValueError(f'{path.name} shot or year inconsistent with frame')
        if not (data['mode']=='final' and data['width']==3840 and data.get('height',2160)==2160
                and data['engine']=='CYCLES' and data['samples']>0 and data['gpu']
                and data['oidn_gpu'] is True and data['composite']=='GPU'
                and re.fullmatch('[a-fA-F0-9]{64}',data['sha256'])):
            raise ValueError(f'{path.name} not a final GPU record')
        device=int(data['device'])
        nums={k:float(data[k]) for k in ('begin','end','render_s','total_s','build_s')}
        if not (device in CARDS and all(math.isfinite(x) and x>=0 for x in nums.values())
                and nums['render_s']>0
                and abs(nums['end']-nums['begin']-nums['render_s'])<.05
                and nums['total_s']+.05 >= nums['render_s']):
            raise ValueError(f'{path.name} device or timing')
        records.append(dict(frame=f,cut=shot,shot=data['shot'],device=device,
                            year=round(data['year'],5),samples=data['samples'],**nums))
        if limit and len(records)>=limit:break
    if not records:
        raise ValueError(f'No frame records under {directory}')
    if len({r['frame'] for r in records})!=len(records):
        raise ValueError('Duplicate frame ID')
    return records

def read_trace(path):
    stamp,card=map(int,path.stem.split('-'))
    offset=None
    data=[]
    with path.open(newline='') as stream:
        for line,row in enumerate(csv.reader(stream),1):
            if not row:continue
            if len(row)!=5:raise ValueError(f'{path.name}:{line} expected 5 CSV columns')
            raw,index,util,mem,power=row
            dt=datetime.strptime(raw.strip(),'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=timezone.utc).timestamp()
            # GPU timestamps are local wall times. File names are UNIX nanoseconds.
            # Resolve the whole-hour offset from the first sample, preserving jitter.
            if offset is None:
                offset=round((stamp*1e-9-dt)/3600)
                if abs(dt+3600*offset-stamp*1e-9)>10:
                    raise ValueError(f'{path.name} inconsistent time origin')
            t=dt+3600*offset
            u,m=float(util),int(mem)
            if not (int(index)==card and card in CARDS and 0<=u<=100 and m>=0):
                raise ValueError(f'{path.name}:{line} impossible reading')
            if data and t<=data[-1][0]:
                raise ValueError(f'{path.name}:{line} non-monotonic time')
            data.append((t,u,m))
    if len(data)<2:raise ValueError(f'{path.name} too few samples')
    return dict(card=card,data=data,name=path.name,offset_h=offset,
                start=data[0][0],end=data[-1][0],seconds=data[-1][0]-data[0][0])

def integral(points):
    """GPU-percent seconds using trapezoids, without extrapolation at either end."""
    return math.fsum((t1-t0)*(u0+u1)/2 for (t0,u0,_),(t1,u1,_) in zip(points,points[1:]))

def describe(xs):
    xs=sorted(xs)
    if not xs:return None
    return dict(mean=mean(xs),min=xs[0],median=median(xs),
                p95_nearest_rank=xs[math.ceil(.95*len(xs))-1],max=xs[-1],sum=math.fsum(xs))

def load_traces(directory,frames,sample):
    traces=[]
    for path in sorted(directory.glob('*.csv')):
        if not re.fullmatch(r'\d{19}-[0-7]',path.stem):
            continue
        if sample:
            # Stage two contains multiple unrelated runs. Keep only the six matching
            # observation windows, never use its telemetry as stage three evidence.
            stamp,card=map(int,path.stem.split('-'))
            if not any(f['device']==card and 0 <= f['begin']-stamp/1e9 < 60 for f in frames):
                continue
        row=read_trace(path)
        if sample and not any(f['device']==row['card'] and row['start']<=f['begin']<=row['end'] for f in frames):
            continue
        traces.append(row)
    if not traces:raise ValueError('No relevant nvidia-smi traces')
    return traces

def measure(frames,traces,sample,radius):
    issues=[]
    warnings=[]
    def problem(s):issues.append(s)
    if not sample and len(frames)!=64:problem(f'Expected 64 frames, found {len(frames)}')
    if sample and tuple(row['frame'] for row in frames)!=LOOKS:problem('Stage two sample IDs differ')
    lo=min(t['start'] for t in traces)
    hi=max(t['end'] for t in traces)
    wall=hi-lo
    devices=[]
    for card in CARDS:
        runs=sorted((r for r in traces if r['card']==card),key=lambda r:r['start'])
        jobs=sorted((f for f in frames if f['device']==card),key=lambda f:f['begin'])
        if not runs or not jobs:
            if not sample or jobs:problem(f'GPU {card}: missing trace or missing final frames')
            continue
        if any(a['end']>b['start'] for a,b in zip(runs,runs[1:])):
            problem(f'GPU {card}: overlapping traces')
        if any(a['end']>b['begin'] for a,b in zip(jobs,jobs[1:])):
            problem(f'GPU {card}: overlapping frame intervals')
        if any(not any(r['start']<=f['end'] and r['end']>=f['begin'] for f in jobs) for r in runs):
            problem(f'GPU {card}: trace with no benchmark frame')
        raw=[p for r in runs for p in r['data']]
        area=math.fsum(integral(r['data']) for r in runs)
        monitored=math.fsum(r['seconds'] for r in runs)
        gap=max(b[0]-a[0] for r in runs for a,b in zip(r['data'],r['data'][1:]))
        if gap>1.5:warnings.append(f'GPU {card}: longest sample interval {gap:.3f} s')
        devices.append(dict(card=card,frames=len(jobs),csv_count=len(runs),samples=len(raw),
                            first=runs[0]['start'],last=runs[-1]['end'],measured_s=monitored,
                            idle_head_s=runs[0]['start']-lo,idle_tail_s=hi-runs[-1]['end'],
                            idle_between_s=max(0,runs[-1]['end']-runs[0]['start']-monitored),
                            max_sample_gap_s=gap,busy_equivalent_s=area/100,
                            sample_mean_pct=mean(v[1] for v in raw),
                            measured_mean_pct=area/monitored,whole_window_pct=area/wall,
                            peak_mib=max(p[2] for p in raw),max_util_pct=max(p[1] for p in raw)))
        for f in jobs:
            matches=[r for r in runs if r['start'] <= f['end'] and r['end'] >= f['begin']]
            if len(matches)!=1:
                problem(f"Frame {f['frame']}: expected a single matching trace")
                continue
            source=matches[0]
            pts=[p for p in source['data'] if f['begin']<=p[0]<=f['end']]
            if not pts:
                problem(f"Frame {f['frame']}: no in-frame GPU reading")
                continue
            if pts[0][0]-f['begin']>1.5 or f['end']-pts[-1][0]>1.5:
                problem(f"Frame {f['frame']}: incomplete sampling")
            f.update(gpu_csv=source['name'],gpu_readings=len(pts),
                     peak_mib=max(p[2] for p in pts),sample_mean_pct=mean(p[1] for p in pts),
                     max_util_pct=max(p[1] for p in pts))
            if f['peak_mib']==0 or f['max_util_pct']==0:problem(f"Frame {f['frame']}: no GPU activity")
    shots=[]
    for number,(first,last,name) in enumerate(CUTS,1):
        seq=[r for r in frames if r['cut']==number]
        if not seq and not sample:problem(f'No frames in cut {number} ({name})')
        shots.append(dict(cut=number,shot=name,first=first,last=last,count=len(seq),
                          ids=[f['frame'] for f in seq],render_s=describe(f['render_s'] for f in seq),
                          total_s=describe(f['total_s'] for f in seq),
                          peak_mib=max((f.get('peak_mib',0) for f in seq),default=None)))
    near=[]
    for key in LOOKS:
        closest=min(shots[cut(key)-1]['ids'],key=lambda f:abs(f-key),default=None)
        dist=abs(closest-key) if closest is not None else None
        near.append(dict(reference=key,nearest=closest,distance=dist,within=dist is not None and dist<=radius))
        if not near[-1]['within']:warnings.append(f'No frame within {radius} frames of {key} in its cut')
    measures=dict(sample_trace_window_start=lo,sample_trace_window_end=hi,elapsed_s=wall,
                  traces=len(traces),devices=len(devices),records=len(frames),
                  frame_render_s=describe(f['render_s'] for f in frames),frame_total_s=describe(f['total_s'] for f in frames),
                  offsets_to_utc_h=sorted(set(r['offset_h'] for r in traces)),
                  peak_mib=max((r['peak_mib'] for r in devices),default=0),
                  peak_gib=max((r['peak_mib'] for r in devices),default=0)/1024,
                  longest_frame=max(frames,key=lambda f:f['render_s'])['frame'],
                  shortest_frame=min(frames,key=lambda f:f['render_s'])['frame'])
    if not sample and len(devices)==8:
        util=mean(g['whole_window_pct'] for g in devices)
        measures.update(eight_gpu_mean_pct=util,
                        eight_gpu_measured_mean_pct=mean(g['measured_mean_pct'] for g in devices),
                        eight_gpu_sample_mean_pct=mean(g['sample_mean_pct'] for g in devices),
                        unmeasured_card_s=8*wall-sum(g['measured_s'] for g in devices),
                        idle_tail_card_s=sum(g['idle_tail_s'] for g in devices),
                        equivalent_card_s_per_frame=8*wall/len(frames))
        if util<70:warnings.append('Eight-GPU whole-window utilization below 70 percent')
    return dict(kind='stage2_format_sample' if sample else 'stage3_benchmark',valid=not issues,
                errors=issues,warnings=warnings,summary=measures,cards=devices,cuts=shots,
                look_radius_frames=radius,looks=near)

def test_whole_window():
    # This fixture is in memory only. Seven cards finish four seconds before
    # the eighth. Full utilization in each measured interval yields 82.5%
    # after inclusion of 28 unmeasured card-seconds in a 160-card-second span.
    frame_ids=sorted(set(LOOKS)|{s for s,e,k in CUTS})
    frame_ids+=list(range(1100,1100+64-len(frame_ids)))
    frames=[dict(device=i%8,frame=f,cut=cut(f),begin=2*(i//8),end=2*(i//8)+1,
                 render_s=1,total_s=1) for i,f in enumerate(frame_ids)]
    traces=[]
    for g in range(8):
        end=16 if g!=7 else 20
        traces.append(dict(name='fixture',card=g,offset_h=0,start=0,end=end,seconds=end,
                           data=[(i/2,100,1000+g) for i in range(2*end+1)]))
    result=measure(frames,traces,False,60)
    assert result['valid'] and not result['warnings']
    assert result['summary']['eight_gpu_mean_pct']==82.5
    assert result['summary']['idle_tail_card_s']==28
    assert result['summary']['peak_mib']==1007
    assert len(result['cuts'])==9 and all(g['within'] for g in result['looks'])
    # Reject a telemetry mismatch before reporting it as a valid benchmark.
    assert not measure(frames[:-1],traces,False,60)['valid']

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--sample',action='store_true',help='Validate six stage two look records separately')
    ap.add_argument('--radius',type=int,default=60,help='Distance to a reference frame, reported as a warning')
    args=ap.parse_args()
    if args.radius<0:ap.error('radius must be nonnegative')
    base=ROOT/('stage2' if args.sample else 'stage3/fix/final64')
    frames=read_frames(base/('look03' if args.sample else 'bench'))
    traces=load_traces(base/'gpu',frames,args.sample)
    results=measure(frames,traces,args.sample,args.radius)
    if args.sample:
        test_whole_window()
        # Synthetic arithmetic sanity check. A card at 100 percent for 5s then
        # idle for 5s counts as 50 percent across the ten-second window.
        assert integral([(10,100,1),(12,100,1),(15,100,1)])/10==50
        assert integral([(1,0,1),(5,100,1),(8,100,1)])==500
        results['frames']=frames
        # Probe actual persistent-scene JSON too. Build is charged only once.
        clip=read_frames(ROOT/'stage2/clips/peak',limit=2)
        assert clip[0]['build_s']>0 and clip[1]['build_s']==0
        results['persistent_scene_build_s']=[v['build_s'] for v in clip]
    else:
        with (HERE/'frames.csv').open('w',encoding='utf-8',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for f in frames for k in f)))
            writer.writeheader()
            writer.writerows(frames)
    dest=HERE/('sample.json' if args.sample else 'summary.json')
    dest.write_text(json.dumps(results,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    print(dest.relative_to(ROOT),json.dumps({k:results[k] for k in ('kind','valid','errors','warnings','summary','looks')},ensure_ascii=False))
    return 0 if results['valid'] else 1

if __name__=='__main__':
    raise SystemExit(main())
