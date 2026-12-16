"""Revision 4 preview timings for frames 1–5940. Reads no image or benchmark data."""
from pathlib import Path
from bisect import bisect_left, bisect_right
from collections import defaultdict, Counter
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import time

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
SRC = STAGE/'v4/preview'
GPU = STAGE/'revision_gpu'
SEGMENTS = [(1,360,'saikung','西贡 1945'),(361,720,'lion','狮子山 1945'),
            (721,5040,'peak','太平山顶'),(5041,5460,'lion','狮子山 2026'),
            (5461,5940,'saikung','西贡 2026')]
FIELDS = ('frame segment shot year device total_s build_s render_s other_s cold begin end '
          'begin_utc end_utc monitor coverage_pct gpu_pct peak_mib samples_inside observed_s gpu_pct_s').split()


def utc(x):
    return dt.datetime.fromtimestamp(x,dt.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z') if x else None


def ratio(x,y):
    return round(x/y,6) if y else None


def write(name, data, fields=None):
    path=HERE/('preview'+name)
    tmp=HERE/f'{path.name}.{os.getpid()}.tmp'
    with tmp.open('w',encoding='utf-8',newline='') as out:
        if name.endswith('.json'):
            json.dump(data,out,ensure_ascii=False,indent=2,allow_nan=False)
            out.write('\n')
        else:
            table=csv.DictWriter(out,fields or list(data[0]),lineterminator='\n')
            table.writeheader()
            table.writerows(data)
    tmp.replace(path)


def read_frames():
    release=(STAGE/'release.txt').read_text().strip()
    names={p.name for p in SRC.iterdir()}
    valid,missing=[],[]
    for start,end,shot,label in SEGMENTS:
        segment=f'{shot}_{start:04}'
        for f in range(start,end+1):
            filename=f'{f:04}.json'
            try:
                if filename not in names:
                    raise ValueError('missing')
                j=json.loads((SRC/filename).read_text())
                required=dict(frame=f,shot=shot,revision=4,mode='preview',width=960,height=540,
                              samples=4,fps=60,engine='CYCLES',release=release)
                different=[k for k,v in required.items() if j.get(k)!=v]
                if different:
                    raise ValueError('mismatch '+','.join(different))
                expected=j.pop('record_sha256')
                if expected!=hashlib.sha256(json.dumps(j,sort_keys=True,allow_nan=False).encode()).hexdigest():
                    raise ValueError('record_sha256')
                d=int(j['device'])
                a,b,build,render,total,year=(float(j[k]) for k in ('begin','end','build_s','render_s','total_s','year'))
                if not (0<=d<8 and all(map(math.isfinite,(a,b,build,render,total,year)))
                        and b>a and render>0 and build>=0 and abs(b-a-render)<.002 and total+.002>=build+render):
                    raise ValueError('inconsistent device or timing')
                valid.append(dict(frame=f,segment=segment,shot=shot,year=year,device=d,
                                  total_s=total,build_s=build,render_s=render,other_s=total-render-build,
                                  cold=int(build>0),begin=a,end=b,begin_utc=utc(a),end_utc=utc(b)))
            except (ValueError,KeyError,TypeError,OverflowError,OSError,AttributeError) as ex:
                missing.append(dict(frame=f,segment=segment,reason=str(ex)))
    return valid,missing


class Trace:
    def __init__(self,path):
        self.name=path.name
        ns,d=path.stem.split('-')
        start=int(ns)/1e9
        self.device=int(d)
        self.t,self.u,self.mem=[],[],[]
        raw=path.read_bytes()
        # The launcher may still be appending the latest line.
        raw=raw[:raw.rfind(b'\n')+1]
        for stamp,gpu,u,mem,_ in csv.reader(raw.decode('ascii').splitlines(),skipinitialspace=True):
            local=dt.datetime.fromisoformat(stamp.replace('/','-')).replace(tzinfo=dt.timezone.utc).timestamp()
            if not self.t:
                self.shift=round((start-local)/3600)
            t=local+self.shift*3600
            if (int(gpu)!=self.device or not 0<=float(u)<=100 or int(mem)<0 or
                    (self.t and t<=self.t[-1]) or (not self.t and not -1<t-start<30)):
                raise ValueError('inconsistent time or device sample')
            self.t.append(t)
            self.u.append(float(u))
            self.mem.append(int(mem))
        self.left,self.right=[],[]
        for i,t in enumerate(self.t):
            self.left.append(max(t-.5,(self.t[i-1]+t)/2) if i else t)
            self.right.append(min(t+.5,(t+self.t[i+1])/2) if i+1<len(self.t) else t)

    def integrate(self,a,b):
        area=seconds=0.
        for i in range(bisect_right(self.right,a),bisect_left(self.left,b)):
            w=min(b,self.right[i])-max(a,self.left[i])
            area+=self.u[i]*w
            seconds+=w
        return area,seconds


def join(rows):
    issues=[]
    source=defaultdict(list)
    links=defaultdict(list)
    paths=sorted(GPU.glob('*.csv'))
    for path in paths:
        try:
            if not re.fullmatch(r'\d+-[0-7]\.csv',path.name):
                raise ValueError('unexpected filename')
            s=Trace(path)
            if len(s.t)>=2:
                source[s.device].append(s)
        except (ValueError,OverflowError,OSError,csv.Error) as ex:
            issues.append(f'{path.name} {ex}')
    last={}
    for row in sorted(rows,key=lambda r:r['begin']):
        d,a,b=row['device'],row['begin'],row['end']
        if last.get(d,0)>a:
            issues.append(f'overlapping renders on GPU {d} at {row["frame"]}')
        last[d]=b
        matches=[s for s in source[d] if s.t[0]<b and s.t[-1]>a]
        area=seconds=0.
        peak=None
        points=0
        name=''
        if len(matches)==1:
            s=matches[0]
            links[s].append(row)
            name=s.name
            area,seconds=s.integrate(a,b)
            i=bisect_left(s.t,a)
            j=bisect_left(s.t,b)
            points=j-i
            peak=max(s.mem[i:j],default=None)
        elif matches:
            issues.append(f'ambiguous monitor assignment for frame {row["frame"]}')
        row.update(monitor=name,coverage_pct=ratio(seconds*100,b-a),gpu_pct=ratio(area,seconds),
                   peak_mib=peak,samples_inside=points,observed_s=seconds,gpu_pct_s=area)
    jobs=[]
    for s,group in links.items():
        area,seen=s.integrate(s.t[0],s.t[-1])
        jobs.append(dict(monitor=s.name,device=s.device,frames=len(group),first_frame=min(r['frame'] for r in group),
                         last_frame=max(r['frame'] for r in group),begin=s.t[0],end=s.t[-1],
                         begin_utc=utc(s.t[0]),end_utc=utc(s.t[-1]),shift_h=s.shift,observations=len(s.t),
                         observed_s=seen,gpu_pct_s=area,gpu_pct=ratio(area,seen),peak_mib=max(s.mem)))
    if jobs:
        start=min(m['begin'] for m in jobs)
        end=max(m['end'] for m in jobs)
        span=end-start
        area=sum(m['gpu_pct_s'] for m in jobs)
        window=dict(begin_utc=utc(start),end_utc=utc(end),window_s=round(span,6),
                    window_gpu8_pct=ratio(area,8*span),observed_card_s=round(sum(m['observed_s'] for m in jobs),5),
                    unobserved_inside_card_s=round(sum(m['end']-m['begin']-m['observed_s'] for m in jobs),5),
                    peak_mib=max(m['peak_mib'] for m in jobs))
    else:
        window=dict(begin_utc=None,end_utc=None,window_s=None,window_gpu8_pct=None,peak_mib=None)
    window.update(available_logs=len(paths),matched_logs=len(jobs),ignored_logs=len(paths)-len(jobs))
    return window,jobs,issues


def aggregate(rows,segment,label,expected):
    n=len(rows)
    cold=[r for r in rows if r['cold']]
    warm=[r for r in rows if not r['cold']]
    def quant(group,key,p=.5):
        v=sorted(r[key] for r in group)
        if v:
            i=(len(v)-1)*p
            k=int(i)
            return round(v[k]+(i-k)*(v[min(k+1,len(v)-1)]-v[k]),6)
    sums={key:math.fsum(r[key] for r in rows) for key in
          ('total_s','build_s','render_s','other_s','gpu_pct_s','observed_s')}
    assert abs(sums['total_s']-sums['build_s']-sums['render_s']-sums['other_s'])<1e-6
    a=min((r['begin'] for r in rows),default=0)
    b=max((r['end'] for r in rows),default=0)
    return dict(segment=segment,label=label,expected=expected,frames=n,missing=expected-n,
                cold_frames=len(cold),warm_frames=len(warm),begin_utc=utc(a),end_utc=utc(b),
                render_span_s=round(b-a,6),**{k:round(v,6) for k,v in sums.items()},
                total_mean_s=ratio(sums['total_s'],n),build_per_cold_s=ratio(sums['build_s'],len(cold)),
                render_mean_s=ratio(sums['render_s'],n),other_mean_s=ratio(sums['other_s'],n),
                total_p50_s=quant(rows,'total_s'),total_p95_s=quant(rows,'total_s',.95),
                render_p50_s=quant(rows,'render_s'),render_p95_s=quant(rows,'render_s',.95),
                cold_total_p50_s=quant(cold,'total_s'),warm_total_p50_s=quant(warm,'total_s'),
                warm_render_p50_s=quant(warm,'render_s'),warm_render_p95_s=quant(warm,'render_s',.95),
                gpu_coverage_pct=ratio(100*sums['observed_s'],sums['render_s']),
                render_gpu_pct=ratio(sums['gpu_pct_s'],sums['observed_s']),
                render_gpu8_pct=ratio(sums['gpu_pct_s'],8*(b-a)) if sums['observed_s'] else None,
                no_monitor=sum(not r['monitor'] for r in rows),no_sample=sum(not r['samples_inside'] for r in rows),
                peak_mib=max((r['peak_mib'] for r in rows if r['peak_mib'] is not None),default=None))


def gap_ranges(missing):
    gaps=[]
    for item in missing:
        f=item['frame']
        if gaps and gaps[-1][1]==f-1:
            gaps[-1][1]=f
        else:
            gaps.append([f,f])
    return gaps


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--partial',action='store_true',help='allow missing frames while renders are in progress')
    args=parser.parse_args()
    scan=utc(time.time())
    frames,missing=read_frames()
    window,jobs,issues=join(frames)
    shots=[aggregate([r for r in frames if a<=r['frame']<=b],f'{key}_{a:04}',label,b-a+1)
           for a,b,key,label in SEGMENTS]
    overall=aggregate(frames,'all','前五镜合计',5940)
    assert sum(s['frames'] for s in shots)==len(frames)==5940-len(missing)
    assert sum(j['frames'] for j in jobs)+overall['no_monitor']==len(frames)
    summary=dict(scan_start_utc=scan,partial=args.partial,complete=not missing,overall=overall,
                 window=window,shots=shots,missing_ranges=gap_ranges(missing),
                 missing_reasons=dict(Counter(m['reason'] for m in missing)),monitor_issues=issues)
    write('_frames.csv',frames,FIELDS)
    write('_shots.csv',shots+[overall])
    write('_missing.csv',missing,['frame','segment','reason'])
    if args.partial:
        write('_missing_partial.csv',missing,['frame','segment','reason'])
    write('_monitors.csv',jobs,('monitor device frames first_frame last_frame begin end begin_utc end_utc '
                                'shift_h observations observed_s gpu_pct_s gpu_pct peak_mib').split())
    write('.json',summary)
    print('PARTIAL' if args.partial else 'INCOMPLETE' if missing else 'COMPLETE',scan)
    print('segment  valid/expected  cold frames  build/render/other seconds  warm p50/p95  render GPU% / coverage%')
    for s in shots+[overall]:
        print(s['segment'],f"{s['frames']}/{s['expected']}",s['cold_frames'],s['build_s'],s['render_s'],s['other_s'],
              s['warm_render_p50_s'],s['warm_render_p95_s'],s['render_gpu_pct'],s['gpu_coverage_pct'])
    print('Window',window)
    print('Missing',summary['missing_reasons'],'monitor alerts',issues[:5])
    if not args.partial and missing:
        raise SystemExit('Missing or invalid metadata. See stage3/meter/preview_missing.csv')


if __name__=='__main__':
    main()
