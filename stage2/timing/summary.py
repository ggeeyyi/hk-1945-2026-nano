"""Incremental, CPU-only renderer telemetry. File timestamps are never treated as render times."""
import bisect
from collections import Counter,defaultdict
import csv
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys
import time

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
ROOT = STAGE.parent
sys.path.insert(0,str(ROOT/'tools'/'film'))
from timing import SHOTS

CLOCK = time.time()
GPUS = 8
STEP = 0.5
GROUPS = [p for p in sorted(STAGE.iterdir()) if p.is_dir() and re.fullmatch(r'(?:test|look)\d+|preview|recheck',p.name)]
GROUPS += [STAGE/'clips'/name for name in ('peak','tst','saikung') if (STAGE/'clips'/name).is_dir()]
ARCHIVE = 'fogcheck/before'
if (STAGE/ARCHIVE).is_dir():GROUPS.append(STAGE/ARCHIVE)
errors=[]
def issue(kind,location,why,level='error'):
    errors.append(dict(level=level,kind=kind,location=location,detail=str(why)[:300]))
def utc(x):
    return dt.datetime.fromtimestamp(x,dt.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def finite(x):
    y=float(x)
    if not math.isfinite(y):raise ValueError(f'non-finite value {x}')
    return y
def pct(x,y):return round(x/y,5) if y else None
def q(values,p):
    j=(len(values)-1)*p
    i=int(j)
    return round(values[i]+(j-i)*(values[min(i+1,len(values)-1)]-values[i]),6)
def put(name,rows,fields=None):
    tmp=HERE/(f'.{name}.{os.getpid()}')
    with tmp.open('w',newline='',encoding='utf8') as out:
        if name.endswith('.md'):
            out.write(rows)
        elif name.endswith('.json'):
            json.dump(rows,out,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        else:
            w=csv.DictWriter(out,fields or list(rows[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    tmp.replace(HERE/name)

# nvidia-smi uses local civil time while each log's name holds a UTC epoch in nanoseconds.
# Round only the timezone shift. Keep the measured startup offset of each monitor.
def monitor(p):
    start_ns,device=p.stem.rsplit('-',1)
    device=int(device)
    start=int(start_ns)/1e9
    if not 0<=device<GPUS: raise ValueError('invalid GPU index')
    shift=None
    times=[]; values=[]; memory=[]
    raw=p.read_bytes()
    if not raw.endswith(b'\n'): raw=raw[:max(0,raw.rfind(b'\n')+1)]
    for no,row in enumerate(csv.reader(raw.decode('ascii',errors='replace').splitlines(),skipinitialspace=True),1):
        try:
            if not row: continue
            if len(row)!=5 or int(row[1])!=device:raise ValueError('GPU mismatch or malformed row')
            local=dt.datetime.strptime(row[0],'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=dt.timezone.utc).timestamp()
            if shift is None:
                shift=round((start-local)/3600)
                if shift!=8 or abs(local+shift*3600-start)>2.:
                    issue('clock',p.name,f'offset hours {shift}, first delay {local+shift*3600-start:.3f} s','warning')
            stamp=local+shift*3600
            util=finite(row[2]); mem=finite(row[3])
            if not 0<=util<=100 or mem<0: raise ValueError('out of range GPU data')
            if times and stamp<=times[-1]:raise ValueError('timestamps out of order')
            if times and stamp-times[-1]>1.1:issue('gap',p.name,f'{times[-1]:.3f} gap {stamp-times[-1]:.3f}s','warning')
            times.append(stamp);values.append(util);memory.append(mem)
        except (ValueError,IndexError,OverflowError) as ex:issue('sample',p.name+f'/{no}',ex)
    if not times:
        issue('empty',p.name,'no complete samples','pending' if CLOCK-start<3 else 'warning')
        return
    # Associate sample k with its nearest-neighbour time cell, never bridge a long logging gap.
    left=[max(start,t-STEP,(times[i-1]+t)/2 if i else t-STEP/2) for i,t in enumerate(times)]
    right=[min(t+STEP,(times[i+1]+t)/2 if i+1<len(times) else t+STEP/2) for i,t in enumerate(times)]
    return dict(name=p.name,device=device,start=start,shift=shift,t=times,y=values,m=memory,l=left,r=right)

def interval(s,a,b):
    k=bisect.bisect_right(s['r'],a)
    n=bisect.bisect_left(s['l'],b)
    if n<=k:return 0.,0.,0.,0.,0.,0
    raw0=bisect.bisect_left(s['t'],a)
    raw1=bisect.bisect_left(s['t'],b)
    area=weight=busy=0.
    for j in range(k,n):
        dt0=min(s['r'][j],b)-max(s['l'][j],a)
        area+=s['y'][j]*dt0
        weight+=dt0
        if s['y'][j]>0:busy+=dt0
    return area,weight,busy,max(s['m'][k:n]),sum(s['y'][raw0:raw1]),raw1-raw0

def getlogs():
    streams={}
    by_device=defaultdict(list)
    for p in sorted((STAGE/'gpu').glob('*.csv')):
        try:
            log=monitor(p)
            if log:
                streams[p.name]=log
                by_device[log['device']].append(log)
        except (OSError,ValueError) as ex:issue('monitor',p.name,ex)
    for ss in by_device.values():
        for s,u in zip(ss,ss[1:]):
            if s['r'][-1]>u['start']:
                if s['t'][-1]>u['t'][0]:issue('overlap',s['name'],u['name'])
                s['r'][-1]=min(s['r'][-1],u['start'])
    return streams,by_device

def gather(streams,by_device):
    # A single compact index avoids reopening thousands of unchanged frame JSON files.
    try:
        cache=json.loads((HERE/'index.json').read_text())
        if cache.get('version')!=2:cache={}
    except (OSError,ValueError):cache={}
    fresh={'version':2}
    records=[]
    for folder in GROUPS:
        name=folder.relative_to(STAGE).as_posix()
        filenames={e.name for e in os.scandir(folder)}
        for filename in sorted(x for x in filenames if re.fullmatch(r'\d+\.json',x)):
            p=folder/filename
            key=f'{name}/{filename}'
            try:
                st=p.stat()
                token=f'{st.st_ino}/{st.st_size}/{st.st_mtime_ns}'
                if cache.get(key,[None])[0]==token:
                    j=cache[key][1]
                else:
                    js=json.loads(p.read_text())
                    j={k:js[k] for k in ('frame','shot','mode','revision','width','samples','device','begin','end',
                                         'render_s','build_s','total_s','engine','gpu','oidn_gpu','composite','transform')}
                fresh[key]=[token,j]
                f=int(j['frame']); device=int(j['device'])
                a=finite(j['begin']); b=finite(j['end']); render=finite(j['render_s'])
                if b>CLOCK:continue   # A frame finishing after our sample scan belongs to the next refresh.
                if not 0<=device<GPUS or int(p.stem)!=f: raise ValueError('device or frame mismatch')
                if b<=a or abs(b-a-render)>.002:raise ValueError('render duration does not match epochs')
                shot,first,last,_=next(q for q in SHOTS if q[1]*60<f<=q[2]*60)
                if shot!=j['shot']:raise ValueError('shot label conflicts with frame')
                wanted=('preview',960) if name in ('preview','recheck',ARCHIVE) else ('test',1280) if name.startswith('test') else ('final',3840)
                if (j['mode'],j['width'])!=wanted:issue('format',key,'unexpected quality or dimensions')
                if (j['engine']!='CYCLES' or not j['oidn_gpu'] or j['composite']!='GPU' or j['transform']!='AgX'
                        or 'H100' not in str(j['gpu'])):issue('settings',key,'unexpected engine, GPU, transform or denoise settings')
                if p.stem+'.png' not in filenames:issue('png',key,'no corresponding PNG at scan time','warning')
                candidates=[s for s in by_device[device] if s['start']<b and s['r'][-1]>a]
                if len(candidates)>1:issue('ambiguous',key,'multiple monitors on same device')
                s=max(candidates,key=lambda x:min(x['r'][-1],b)-max(x['l'][0],a),default=None)
                area,weight,busy,mem,raw,points=interval(s,a,b) if s else (0.,)*5+(0,)
                status='ok'
                if weight<render*.98:
                    status='missing' if not weight else 'partial'
                    level='pending' if CLOCK-b<4 else 'warning' if weight>=.8*render else 'error'
                    issue('coverage',key,f'{weight/render:.1%} GPU coverage',level)
                records.append(dict(directory=name,shot=shot,segment=f'{shot}_{first*60+1:04}',
                                frame=f,device=device,begin=a,end=b,begin_utc=utc(a),end_utc=utc(b),
                                mode=j['mode'],width=j['width'],samples=j['samples'],revision=j['revision'],
                                build_s=finite(j['build_s']),render_s=render,total_s=finite(j['total_s']),
                                monitor=s['name'] if s else '',gpu_pct=pct(area,weight),raw_pct=pct(raw,points),samples_inside=points,
                                peak_mib=int(mem) if weight else None,coverage_pct=pct(100*weight,render),status=status,
                                observed_s=weight,gpu_pct_s=area,busy_s=busy,raw_sum=raw))
            except (OSError,KeyError,ValueError,TypeError,StopIteration,OverflowError) as ex:
                issue('frame',key,repr(ex))
    put('index.json',fresh)
    for earlier,now in zip((order:=sorted(records,key=lambda r:(r['device'],r['begin']))),order[1:]):
        if earlier['device']==now['device'] and earlier['end']>now['begin']+.002:
            issue('concurrency',f"{now['directory']}/{now['frame']}",'two rendering intervals use the same GPU')
    return records

def summary(streams,records,name='all',shot='all',segment='all'):
    t0=min(r['begin'] for r in records); t1=max(r['end'] for r in records)
    wall=t1-t0
    durations=sorted(r['render_s'] for r in records)
    totals=sorted(r['total_s'] for r in records)
    render=sum(durations)
    points=sum(r['samples_inside'] for r in records)
    observed=sum(r['observed_s'] for r in records)
    area=sum(r['gpu_pct_s'] for r in records)
    global_area=sum(interval(s,t0,t1)[0] for s in streams.values() if s['l'][0]<t1 and s['r'][-1]>t0)
    result=dict(directory=name,shot=shot,segment=segment,frames=len(records),
                devices=' '.join(map(str,sorted({r['device'] for r in records}))),
                begin_utc=utc(t0),end_utc=utc(t1),wall_s=round(wall,5),
                coverage_pct=pct(100*observed,render),render_gpu_pct=pct(area,observed),
                gpu8_pct=pct(area,8*wall),gpu8_all_activity_pct=pct(global_area,8*wall),
                busy_pct=pct(100*sum(r['busy_s'] for r in records),observed),
                peak_mib=max((r['peak_mib'] for r in records if r['peak_mib'] is not None),default=None),
                samples_inside=points,sample_mean_pct=pct(sum(r['raw_sum'] for r in records),points),
                missing_samples=sum(r['samples_inside']==0 for r in records),
                partial_or_missing=sum(r['status']!='ok' for r in records),
                render_s=round(render,5),build_s=round(sum(r['build_s'] for r in records),5),
                total_s=round(sum(totals),5),builds=sum(r['build_s']>0 for r in records),
                warm_frames=sum(not r['build_s'] for r in records),wall_fps=pct(len(records),wall))
    for kind,x in (('render',durations),('total',totals),('warm',sorted(r['render_s'] for r in records if not r['build_s']))):
        result[f'{kind}_mean_s']=round(statistics.mean(x),6) if x else None
        for p in (10,50,90,95,99,100):result[f'{kind}_p{p}_s']=q(x,p/100) if x else None
    return result

def monitor_table(streams,records):
    by_name=defaultdict(list)
    for r in records: by_name[r['monitor']].append(r)
    output=[]
    for s in streams.values():
        group=by_name[s['name']]
        dirs=sorted({r['directory'] for r in group})
        area,observed,busy,peak,raw,count=interval(s,s['start'],s['r'][-1])
        output.append(dict(monitor=s['name'],device=s['device'],directories=' '.join(dirs),frames=len(group),
                         start_utc=utc(s['start']),end_utc=utc(s['r'][-1]),utc_shift_hours=s['shift'],
                         first_delay_s=round(s['t'][0]-s['start'],4),samples=count,
                         avg_interval_s=pct(s['t'][-1]-s['t'][0],count-1),
                         measured_pct=pct(area,observed),observed_s=observed,
                         gpu_pct_s=area,peak_mib=int(peak),start=s['start'],end=s['r'][-1]))
    return output

def job_summary(monitors):
    joined=defaultdict(list)
    for s in monitors:
        joined['all'].append(s)
        if s['directories']:joined[s['directories']].append(s)
    out=[]
    for name,group in joined.items():
        a=min(r['start'] for r in group)
        b=max(r['end'] for r in group)
        area=sum(r['gpu_pct_s'] for r in group)
        observed=sum(r['observed_s'] for r in group)
        out.append(dict(directory=name,monitors=len(group),begin_utc=utc(a),end_utc=utc(b),wall_s=b-a,
                        gpu8_job_pct=pct(area,GPUS*(b-a)),monitored_gpu_pct=pct(area,observed),
                        peak_mib=max(r['peak_mib'] for r in group),unlinked=sum(not r['frames'] for r in group)))
    return out

def save_summary(streams,records,monitors):
    output=[]; by_gpu=[];segments=[]
    groups=defaultdict(list)
    for r in records:
        groups['all'].append(r)
        groups[r['directory']].append(r)
        if r['directory'].startswith('clips/'):groups['clips'].append(r)
    for name,group in groups.items():
        output.append(summary(streams,group,name))
        for shot in sorted({r['shot'] for r in group}):
            subset=[r for r in group if r['shot']==shot]
            output.append(summary(streams,subset,name,shot))
            for seg in sorted({r['segment'] for r in subset}):
                segments.append(summary(streams,[r for r in subset if r['segment']==seg],name,shot,seg))
        wall=max(r['end'] for r in group)-min(r['begin'] for r in group)
        for dev in range(GPUS):
            subset=[r for r in group if r['device']==dev]
            area=sum(r['gpu_pct_s'] for r in subset)
            observed=sum(r['observed_s'] for r in subset)
            by_gpu.append(dict(directory=name,device=dev,frames=len(subset),render_gpu_pct=pct(area,observed),
                               gpu_wall_pct=pct(area,wall),observed_s=observed,
                               peak_mib=max((r['peak_mib'] or 0 for r in subset),default=0)))
    if output:
        put('summary.csv',output)
        put('segments.csv',segments)
        put('devices.csv',by_gpu)
    if monitors:
        put('monitors.csv',monitors)
        put('jobs.csv',job_summary(monitors))
    put('summary.json',dict(as_of=utc(CLOCK),jobs=job_summary(monitors),data=output,
                            errors=dict(Counter(x['level'] for x in errors))))
    for x in output:
        if x['shot']=='all':
            print(x['directory'],x['frames'],'frames  render GPU% / 8 GPU% / all activity 8 GPU%',
                  x['render_gpu_pct'],x['gpu8_pct'],x['gpu8_all_activity_pct'],
                  'peak MiB',x['peak_mib'],'p50/p95 seconds',x['render_p50_s'],x['render_p95_s'],
                  'coverage%',x['coverage_pct'])
    print('All monitored jobs including prep and idle',job_summary(monitors)[:1])
    print('Diagnostics',dict(Counter(x['level'] for x in errors)))

def log_errors():
    # Read only new content from relevant launcher logs, preserving previous errors.
    cache=HERE/'logs.json'
    try:prev=json.loads(cache.read_text())
    except (ValueError,OSError):prev={}
    new={}
    pat=re.compile(rb'Traceback \(most recent call last\)|^(?:Error:|RuntimeError:|AssertionError|ValueError:|KeyError:|TypeError:|AttributeError:|ModuleNotFoundError:)|CUDA error|out of memory|segmentation fault|Killed\s+blender',re.I)
    for path in sorted((ROOT/'logs').glob('*.log')):
        if not re.match(r'^(?:ft\d+|look\d+|prev\w*|clips?\w*|final\w*|split|temporal|fog\w*)[-_]',path.stem):continue
        old=prev.get(path.name,{})
        try:
            st=path.stat()
            if st.st_ino!=old.get('ino') or st.st_size<old.get('pos',0):old={}
            items=old.get('items',[])
            with path.open('rb') as inp:
                inp.seek(old.get('pos',0))
                while True:
                    pos=inp.tell()
                    line=inp.readline()
                    if not line.endswith(b'\n'):break
                    if pat.search(line):items.append([pos,line.decode('utf8','replace').strip()[:290]])
            new[path.name]=dict(ino=st.st_ino,pos=pos,items=items)
            for offset,line in items:issue('blender',f'logs/{path.name}@{offset}',line)
        except OSError as ex:issue('log',path.name,ex,'warning')
    put('logs.json',new)

def four_k(records):
    labels={'saikung':'西贡日出','peak':'太平山顶','tst':'尖沙咀','ngong':'昂坪'}
    rows=defaultdict(list)
    for r in records:
        if r['mode']=='final' and r['width']==3840:
            label=r['directory']
            rows[label, r['frame'] if label.startswith('look') else 0].append(r)
    if not rows:return
    latest=max((d for d,_ in rows if d.startswith('look')),default='')
    data=[]
    for (name,frame),group in sorted(rows.items()):
        cold=[r for r in group if r['build_s']>0]
        warm=[r for r in group if not r['build_s']]
        def quant(sub,col='render_s',p=.5):
            vals=sorted(r[col] for r in sub if r[col] is not None)
            return q(vals,p) if vals else None
        def near(p):
            if warm:
                sec=quant(warm,p=p)
                return min(warm,key=lambda r:abs(r['render_s']-sec))['frame']
        gpu=[r for r in group if r['peak_mib'] is not None]
        high=max(gpu,key=lambda r:r['peak_mib']) if gpu else {}
        data.append(dict(directory=name,shot=group[0]['shot'],start=min(r['frame'] for r in group),
                end=max(r['frame'] for r in group),frames=len(group),cold=len(cold),warm=len(warm),
                build_p50_s=quant(cold,'build_s'),cold_render_p50_s=quant(cold),cold_total_p50_s=quant(cold,'total_s'),
                warm_render_p50_s=quant(warm),warm_render_p95_s=quant(warm,p=.95),warm_total_p50_s=quant(warm,'total_s'),
                warm_p10_frame=near(.1),warm_p95_frame=near(.95),render_p50_s=quant(group),
                render_mean_s=round(statistics.mean(r['render_s'] for r in group),6),
                total_mean_s=round(statistics.mean(r['total_s'] for r in group),6),
                render_gpu_pct=pct(sum(r['gpu_pct_s'] for r in group),sum(r['observed_s'] for r in group)),
                frame_peak_p50_mib=quant(gpu,'peak_mib'),peak_mib=high.get('peak_mib'),
                peak_frame=high.get('frame'),peak_device=high.get('device'),
                nonzero_device_peak_mib=max((r['peak_mib'] for r in gpu if r['device']!=0),default=None)))
    put('4k.csv',data)
    def number(v,d=2):return '—' if v is None else f'{v:.{d}f}'
    msg=['# 阶段二 4K 渲染样本','',f'统计截至 {utc(CLOCK)}。耗时单位为秒，显存单位为 MiB。逐帧明细见 [frames.csv](frames.csv)，各轮定妆和片段统计见 [4k.csv](4k.csv)。','',
         '## 连续片段','',
         '| 镜头 | 帧数 | 首帧数 | 建景中位 | 首帧渲染中位 | 首帧总耗时中位 | 后续渲染 P50 / P95 | 后续总耗时中位 | 全段每帧平均总耗时 | 渲染中 GPU | 帧峰值中位 / 最高 | 最高所在卡 |',
         '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    clips=[r for r in data if r['directory'].startswith('clips/')]
    for r in clips:
        msg.append(f"| {labels[r['shot']]} {r['start']}–{r['end']} | {r['frames']} | {r['cold']} | {number(r['build_p50_s'])} | {number(r['cold_render_p50_s'])} | {number(r['cold_total_p50_s'])} | {number(r['warm_render_p50_s'])} / {number(r['warm_render_p95_s'])} | {number(r['warm_total_p50_s'])} | {number(r['total_mean_s'])} | {number(r['render_gpu_pct'])}% | {number(r['frame_peak_p50_mib'],1)} / {number(r['peak_mib'],0)} | {number(r['peak_device'],0)} |")
    if len(clips)>1 and all(r['warm'] for r in clips):
        ranked=sorted(clips,key=lambda r:r['warm_render_p50_s'])
        lo,hi=ranked[0],ranked[-1]
        msg.extend(['',f"按建景后连续渲染中位数，{labels[hi['shot']]}最重，{labels[lo['shot']]}最轻。复测可覆盖 {hi['warm_p95_frame']} 帧与 {lo['warm_p10_frame']} 帧，分别接近各自的 P95 和 P10。帧号表示所在画面，重新单独启动会改变耗时。"])
    msg.extend(['',f'## 最新定妆 {latest}','','| 镜头 | 帧号 | 建景 | 渲染 | 总耗时 | 渲染中 GPU | 峰值显存 | 卡号 |','|---|---:|---:|---:|---:|---:|---:|---:|'])
    stills=[r for r in data if r['directory']==latest]
    for r in stills:
        alias={901:'1945',2859:'1985',4861:'2026'}.get(r['start'],'')
        msg.append(f"| {labels.get(r['shot'],r['shot'])} {alias} | {r['start']:04} | {number(r['build_p50_s'])} | {number(r['render_p50_s'])} | {number(r['total_mean_s'])} | {number(r['render_gpu_pct'])}% | {number(r['peak_mib'],0)} | {number(r['peak_device'],0)} |")
    if stills:
        lo=min(stills,key=lambda r:r['render_p50_s'])
        hi=max(stills,key=lambda r:r['render_p50_s'])
        msg.extend(['',f"本轮单张定妆渲染耗时最高为 {hi['start']:04}，最低为 {lo['start']:04}。"])
    msg.extend(['','每次建景后的首帧以 build_s 大于零识别。渲染时间不含独立建景时间，但首帧仍需准备渲染器和加速结构。总耗时包括建景、渲染、预览缩图和校验，未覆盖 Blender 进程启动。片段分批启动会多次计入首帧成本。单帧定妆不能代表长序列稳定速度。','',
         '狮子山两段、西贡 2026、青马、大澳暂缺主流程 4K 样本。以上轻重次序只针对已采样片段。设备显存包含其他上下文，尤其 GPU 0 出现过异常高值。4k.csv 另列排除 GPU 0 后的观测峰值供对照。',''])
    put('4k.md','\n'.join(msg))

def main():
    streams,by_device=getlogs()
    records=gather(streams,by_device)
    monitors=monitor_table(streams,records)
    log_errors()
    if records:put('frames.csv',records)
    four_k(records)
    put('errors.csv',errors,['level','kind','location','detail'])
    save_summary(streams,records,monitors)

if __name__=='__main__':main()
