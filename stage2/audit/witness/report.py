"""Independent, single-threaded re-analysis of existing frames.csv measurements."""
import argparse,csv,hashlib,statistics as stats
from pathlib import Path
from collections import defaultdict,Counter

BASE=Path(__file__).resolve().parent
RANGES=[('saikung-1945',1,360),('lion-1945',361,720),('peak',721,5040),('lion-2026',5041,5460),
        ('saikung-2026',5461,5940),('ngong',5941,6420),('tsing',6421,6840),('taio',6841,7260),('tst',7261,8160)]
LABELS=('西贡东海岸','狮子山','','狮子山','西贡万宜水库东坝','大屿山昂坪','青马大桥','大澳','尖沙咀')
# Lower bounds on scale in quantised low-amplitude signals.
FLOOR={'md':.055,'peak_tile':.85,'tree_md':.12,'tree_max':.85,'pulse':.095,'jerk':.07,
       'step_sky':.1,'step_luma':.07,'dgreen':.0006}
def schedule(f):return 1945+min(81,max(0,81*(f-1081)//3600))
def seq(data):
    v=[]
    for f in sorted(data):
        if v and f==v[-1][1]+1:v[-1][1]=f
        else:v.append([f,f])
    return ','.join(str(a) if a==b else f'{a}-{b}' for a,b in v)
def save(path,arr):
    with path.open('w',newline='') as stream:
        if not arr:return
        wr=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in arr for k in row)))
        wr.writeheader();wr.writerows(arr)
def load(paths):
    data={};sources=[];overlap=0
    for path in paths:
        file=path/'frames.csv' if path.is_dir() else path
        raw=file.read_bytes()
        records=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
        sources.append(dict(file=str(file),sha256=hashlib.sha256(raw).hexdigest(),n=len(records)))
        for r in records:
            k=int(r['frame'])
            if not 1<=k<=8160:raise ValueError(f'frame outside cut {k}')
            if k in data:
                if data[k]['hash']!=r['hash']:raise ValueError(f'Conflicting decoded images at frame {k}. Review the inputs separately.')
                overlap+=1
                if sum(bool(r.get(x)) for x in FLOOR)<=sum(bool(data[k].get(x)) for x in FLOOR):continue
            data[k]=r
    return data,sources,overlap
def residual(rows,f,key):
    vals=rows[f]
    if key not in vals:return {}
    value=vals[key]
    ref=[rows[i][key] for i in range(max(f-30,vals['run_start']),min(f+30,vals['run_end'])+1)
         if i!=f and key in rows[i]]
    if len(ref)<10:return dict(val=value,n=len(ref))
    med=stats.median(ref)
    dev=stats.median(abs(a-med) for a in ref)
    return dict(val=value,n=len(ref),median=round(med,6),excess=round((value-med)/max(FLOOR[key],1.4826*dev),3))
def analyze(paths,out,full=False):
    rows,sources,overlap=load(paths)
    out.mkdir(exist_ok=True)
    save(out/'source.csv',sources)
    modes=set(z['mode'] for z in rows.values())
    if len(modes)!=1:raise ValueError('Pass preview measurements and 4K measurements separately')
    if full and modes!={'preview'}:raise ValueError('Complete run expects mode preview')
    peaks=[];markers=[];counts=[];flags=[];windows=[]
    for (shot,a,b),label in zip(RANGES,LABELS):
        if not any(i in rows for i in range(a,b+1)):continue
        d={};events=[];offsets=set();title_pos=set();jitters=[];weak=[]
        batches=[i for i in range(a,b+1) if i in rows]
        for f in batches:
            r=rows[f]
            if r['shot']!=shot:raise ValueError(f'Unexpected shot at {f}')
            y=schedule(f)
            if r['year']!=str(y) or r['read_year']!=str(y) or r['label']!=label:events.append(f)
            if float(r['text_corr'])<.53 or (label and float(r['label_corr'])<.39):weak.append(f)
            offsets.add((r['text_dx'],r['text_dy']))
            if label:title_pos.add((r['label_dx'],r['label_dy']))
            values={}
            if f-1 in d and r['md']:
                prior=rows[f-1]
                cols=(['text_dx','text_dy'] if schedule(f-1)==y else [])+(['label_dx','label_dy'] if label else [])
                if cols:
                    jitters.append((max(abs(float(prior[k])-float(r[k])) for k in cols),f))
                values={k:float(r[k]) for k in FLOOR if r.get(k)}
                values['dgreen']=round(abs(float(r['tree_green'])-float(rows[f-1]['tree_green'])),7)
                values['run_start']=d[f-1]['run_start']
            else:values['run_start']=f
            d[f]=values
        for f in reversed(batches):
            d[f]['run_end']=d[f+1]['run_end'] if f+1 in d and 'md' in d[f+1] else f
        tests=defaultdict(list)
        for f,r in d.items():
            for key in FLOOR:
                rec=residual(d,f,key)
                if not rec:continue
                info={'shot':shot,'at':f,'metric':key,**rec}
                tests[key].append(info)
                if rec.get('excess',0)>6:flags.append(info)
        for key,vals in tests.items():
            biggest=max(vals,key=lambda v:v.get('excess',-1e8))
            absolute=max(vals,key=lambda v:v['val'])
            peaks.append({**biggest,'raw_high':absolute['val'],'raw_at':absolute['at']})
        md=tests['md']
        high=max(md,key=lambda v:v.get('excess',-1e8),default={})
        shift,at=max(jitters,default=(0,None))
        counts.append(dict(shot=shot,frames=len(d),in_shot=b-a+1,measured_pairs=len(md),coverage=seq(d),
                           year_or_name_mismatch=seq(events),year_offset_count=len(offsets),name_offset_count=len(title_pos),
                           max_offset_px=shift,offset_peak_f=at if shift else '',over_one_px=seq(f for q,f in jitters if q>1),weak_corr=seq(weak),
                           year_corr_min=min(float(rows[i]['text_corr']) for i in d),
                           name_corr_min=min((float(rows[i]['label_corr']) for i in d if label),default=''),
                           median_md=stats.median([p['val'] for p in md]) if md else '',md_peak_f=high.get('at',''),
                           md_peak_score=high.get('excess',''),max_eye_step_m=max([float(rows[i]['eye_step']) for i in d if rows[i].get('eye_step')],default='')))
        for f in range(a,b+1):
            mark='peak-block' if shot=='peak' and f>a and (f-a)%180==0 else 'taio-seam' if f==6981 else ''
            if not mark:continue
            rec={'shot':shot,'transition':mark,'to':f,'year':schedule(f),'available':int(f in d and 'md' in d[f])}
            if rec['available']:
                for metric in FLOOR:
                    t=residual(d,f,metric)
                    rec[metric]=t.get('val','')
                    rec[metric+'_median']=t.get('median','')
                    rec[metric+'_score']=t.get('excess','')
                rec['eye_step']=rows[f].get('eye_step','')
                rec['lens_jump']=round(abs(float(rows[f]['lens'])-float(rows[f-1]['lens'])),6) if rows[f].get('lens') and rows[f-1].get('lens') else ''
                rec['year_offset_changed']=int(any(rows[f-1][k]!=rows[f][k] for k in ['text_dx','text_dy','label_dx','label_dy']))
            markers.append(rec)
        if shot.startswith('lion') or shot=='peak':
            for start in range(a,b+1,30):
                ns=[i for i in range(start,min(b+1,start+30)) if i in d]
                if not ns:continue
                vals=[(d[i].get('tree_max',-1),i) for i in ns]
                m,i=max(vals)
                windows.append(dict(shot=shot,start=start,end=min(b,start+29),n=len(ns),
                    mean_green=round(stats.mean(float(rows[j]['tree_green']) for j in ns),6),
                    max_tile=m if m>=0 else '',at=i if m>=0 else '',tile_index=rows[i].get('tree_block','')))
    for name,arr in [('shots',counts),('peaks',peaks),('seams',markers),('outliers',flags),('green_windows',windows)]:
        save(out/(name+'.csv'),arr)
    pairs=sum(r['measured_pairs'] for r in counts)
    duplicates=sum(n-1 for n in Counter(r['hash'] for r in rows.values()).values() if n>1)
    print('n',len(rows),'same-shot pairs',pairs,'same-input overlaps',overlap,'duplicates',duplicates,'6-scale flags',len(flags))
    print('peak seams',sum(r['available'] for r in markers if r['transition']=='peak-block'),'/23')
    for r in counts:print(r['shot'],r['frames'],'max md excess',r['md_peak_f'],r['md_peak_score'],'unexpected title',r['year_or_name_mismatch'] or '-')
    if full and (len(rows)!=8160 or pairs!=8151 or duplicates or any(r['year_or_name_mismatch'] or r['weak_corr'] or r['over_one_px'] for r in counts)):
        raise SystemExit('Incomplete preview, duplicate RGB or title mismatch. See shots.csv')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('paths',type=Path,nargs='*')
    p.add_argument('--full',action='store_true')
    opt=p.parse_args()
    if opt.paths:analyze(opt.paths,BASE/('full' if opt.full else 'selected'),opt.full)
    elif opt.full:p.error('provide preview/frames.csv')
    else:
        analyze([BASE.parent/i for i in ['tsing-taio','partial3','2002']],BASE/'early')
        analyze([BASE.parent/'partial0'],BASE/'historical')
        analyze([BASE.parent/i for i in ['peak','saikung','tst']],BASE/'clips')
