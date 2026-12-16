"""Read-only QA on delivered frames. No frame synthesis or encoding."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import argparse, csv, hashlib, io, json, math, re, struct, sys, time, zlib
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
# Independently transcribed from the approved cut and the 60 fps time base.
CUTS=[(1,'saikung-1945','西贡东海岸'),(361,'lion-1945','狮子山'),(721,'peak',''),
      (5041,'lion-2026','狮子山'),(5461,'saikung-2026','西贡万宜水库东坝'),
      (5941,'ngong','大屿山昂坪'),(6421,'tsing','青马大桥'),(6841,'taio','大澳'),(7261,'tst','尖沙咀')]
FIELDS='frame shot year label luma sky red blue bright tree_green md md4 md16 step_sky step_luma pulse peak_tile block tree_md tree_max vx vy jerk text_corr text_dx text_dy read_year confidence label_corr label_dx label_dy hash file'.split()
RANK={'error':0,'review':1,'pending':2}
W,H=256,144
# coordinates (on the 1280x720 layout) of subtitle measurement patch
TX,TY,TW,TH=42,626,175,64

def shot(f):
    return next((name,title) for k,name,title in reversed(CUTS) if f>=k)

def year(f):
    return 1945+max(0,min(81,(f-1081)*81//3600))

def runs(numbers):
    ans=[]
    for n in sorted(set(numbers)):
        if ans and n==ans[-1][1]+1:ans[-1][1]=n
        else:ans.append([n,n])
    return ans

def current(path,size,meta=None):
    # Pillow.load alone can accept a PNG with missing trailer or invalid IDAT CRC.
    buf=path.read_bytes()
    if meta is not None:meta['file_hash']=hashlib.sha256(buf).hexdigest()
    if path.suffix.lower()=='.png':
        if buf[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('not a PNG')
        p=8
        while True:
            n,tag=struct.unpack_from('>I4s',buf,p)
            q=p+n+8
            if q+4>len(buf):raise ValueError('truncated '+str(tag))
            if zlib.crc32(memoryview(buf)[p+4:q])!=struct.unpack_from('>I',buf,q)[0]:
                raise ValueError('bad CRC '+str(tag))
            p=q+4
            if tag==b'IEND':
                if n or p!=len(buf):raise ValueError('bad PNG trailer')
                break
    with Image.open(io.BytesIO(buf)) as im:
        if im.size!=size:raise ValueError('size %sx%s'%im.size)
        im.load()
        return im.convert('RGB')

def read(f,path,size,metadata):
    meta={} if metadata else None
    try:
        img=current(path,size,meta)
    except (OSError,ValueError,SyntaxError,struct.error,Image.DecompressionBombError) as e:
        return f,None,str(e),None
    if metadata:
        try:
            m=json.loads(path.with_suffix('.json').read_text())
            target=1945+min(81,max(0,(f-1081)*81/3600))
            tests={'sha256':m['sha256']==meta['file_hash'],'frame':m['frame']==f,
                   'year':abs(m['year']-target)<.0001,'width':m['width']==size[0],
                   'shot':m['shot']==shot(f)[0].split('-')[0],'engine':m['engine']=='CYCLES',
                   'gpu':bool(m['gpu']),'oidn_gpu':m['oidn_gpu'] is True,
                   'view':m['transform']=='AgX','composite':m['composite']=='GPU'}
            nums=[*m['eye'],*m['target'],m['lens'],m['alt'],m['az']]
            if len(nums)!=9 or not all(map(math.isfinite,nums)):raise ValueError('bad pose')
            meta.update({k:m[k] for k in ('eye','target','lens','alt','az','revision','mode')})
            meta['failed']=','.join(k for k,v in tests.items() if not v)
        except (OSError,KeyError,ValueError,TypeError) as e:meta['failed']=str(e)
    return f,img,hashlib.sha256(img.tobytes()).hexdigest(),meta

def buffered(files,start,end,size,workers,metadata):
    """Ordered, bounded prefetch. At most two decoders and one analysis thread."""
    idx=(f for f in sorted(files) if start<=f<=end)
    if workers==0:
        for f in idx:yield read(f,files[f],size,metadata)
        return
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures=deque()
        for f in idx:
            futures.append(pool.submit(read,f,files[f],size,metadata))
            if len(futures)>workers:yield futures.popleft().result()
        while futures:yield futures.popleft().result()

@lru_cache(None)
def template(s,fs):
    # QA only. Read monochrome glyph coverage as numbers, never draw on frames.
    font=ImageFont.truetype(str(ROOT/'data/fonts/NotoSansCJKsc-Regular.otf'),fs)
    mask,(x,y)=font.getmask2(s,mode='L',anchor='ls')
    a=np.asarray(mask,np.float32).reshape(mask.size[::-1])
    a=np.pad(a,1)
    a-=a.mean()
    return a/np.sqrt(np.square(a).sum()),x-1,y-1

@lru_cache(None)
def year_bank(fs):
    mats=[template(str(y),fs)[0] for y in range(1945,2027)]
    if len({m.shape for m in mats})!=1:return None
    return np.stack([m.ravel() for m in mats])

def check_text(patch,s,baseline,fs,ocr=False):
    mask,offx,offy=template(s,fs)
    y,x=720-TY-baseline+offy,50-TX+offx
    h,w=mask.shape
    pad=5
    window=patch[y-pad:y+h+pad,x-pad:x+w+pad]
    blocks=np.lib.stride_tricks.sliding_window_view(window,(h,w))
    blocks=blocks.reshape((-1,h*w))
    ac=blocks-blocks.mean(axis=1,keepdims=True)
    scale=np.sqrt(np.square(ac).sum(axis=1))
    scores=(ac@mask.ravel())/np.maximum(scale,1.)
    k=int(scores.argmax())
    dy,dx=divmod(k,2*pad+1)
    val=round(float(scores[k]),4)
    read,margin='',0
    if ocr and year_bank(fs) is not None:
        matched=(year_bank(fs)@ac[k])/max(scale[k],1.)
        found=int(matched.argmax())
        read=1945+found
        margin=round(float(matched[found]-scores[k]),4)
    contrast=float(blocks[k].std())
    return val,dx-pad,dy-pad,read,margin,contrast

def titles(img,row,fs):
    if not fs:return
    w,h=img.size
    patch=img.crop(tuple(round(x*s) for x,s in zip((TX,TY,TX+TW,TY+TH),(w/1280,h/720)*2)))
    a=np.asarray(patch.convert('L').resize((TW,TH),Image.Resampling.BILINEAR),np.float32)
    for title,key,baseline in [(str(row['year']),'text',66 if row['label'] else 41),(row['label'],'label',41)]:
        if not title:continue
        corr,dx,dy,value,gap,contrast=check_text(a,title,baseline,fs,key=='text')
        row.update({key+'_corr':corr,key+'_dx':dx,key+'_dy':dy,key+'_contrast':round(contrast,2)})
        if key=='text':
            row['read_year']=value
            row['confidence']=gap

def movement(a,b):
    # Global subpixel translation estimate. Use the median over 16 local fits.
    mid=(a+b)*.5
    x=(mid[1:-1,2:]-mid[1:-1,:-2])*.5
    y=(mid[2:,1:-1]-mid[:-2,1:-1])*.5
    diff=(a-b)[1:-1,1:-1]
    def tile(v):
        return v[7:135,7:247].reshape(4,32,4,60).mean(axis=(1,3))
    xx,yy,xy,xt,yt=map(tile,(x*x,y*y,x*y,x*diff,y*diff))
    det=xx*yy-xy*xy
    ok=det>9.
    if ok.sum()<4:return 0.,0.
    return tuple(float(np.median(v[ok]/det[ok])*960/W) for v in (yy*xt-xy*yt,xx*yt-xy*xt))

def compare(img,row,previous):
    rgb=np.asarray(img.resize((W,H),Image.Resampling.BOX),np.float32)
    red,green,blue=rgb.transpose(2,0,1)
    luma=red*.2126+green*.7152+blue*.0722
    # Keep text out of all frame-difference, flash and blank-scene checks.
    luma[123:140,7:45]=luma[123:140,45:46]
    row.update(luma=luma.mean(),sky=luma[:20].mean(),red=red.mean(),blue=blue.mean(),
               bright=(luma>235).mean(),tree_green=((green>red+3)&(green>blue+5))[91:,151:].mean())
    row['black']=bool(luma.max()<=3 or (row['luma']<1.3 and (luma>9).mean()<.0002))
    row['flat']=bool(luma.std()<.8)
    for lag in (1,4,16):
        if len(previous)<lag:break
        old,prior=previous[-lag]
        diff=np.abs(luma-old)
        row['md' if lag==1 else 'md'+str(lag)]=diff.mean()
        if lag!=1:continue
        row.update(step_sky=abs(row['sky']-prior['sky']),step_luma=abs(row['luma']-prior['luma']))
        tiles=diff.reshape(9,16,16,16).mean(axis=(1,3))
        row.update(peak_tile=tiles.max(),block=int(tiles.argmax()),tree_md=diff[91:,151:].mean(),tree_max=tiles[6:,10:].max())
        iy,ix=divmod(int(tiles[6:,10:].argmax()),6)
        row['tree_block']=16*(6+iy)+10+ix
        vx,vy=movement(old,luma)
        row.update(vx=vx,vy=vy)
        if len(previous)>=2:
            row['jerk']=float(np.hypot(vx-prior['vx'],vy-prior['vy']))
            row['pulse']=np.abs(luma+previous[-2][0]-2*old).mean()
    for k,v in row.items():
        if isinstance(v,(float,np.floating)):row[k]=round(float(v),5)
    previous.append((luma,row))

def inspect_rows(series,flag):
    def metric(k):return np.array([row.get(k,np.nan) for row in series])
    sh=series[0]['shot']
    for k,floor,cap,factor in [('md',1.5,14,2.5),('pulse',3,26,2.3),('step_sky',2.,9.,4.),
                             ('step_luma',1.5,7.,4.),('peak_tile',18,100,2.6),('jerk',.62,3.,3.)]+(
                             [('tree_md',2.5,13.,3.),('tree_max',16.,85.,2.8)] if sh=='peak' else []):
        a=metric(k)
        if not np.isfinite(a).any():continue
        v=a[np.isfinite(a)]
        if len(v)<5:
            limit=np.full(len(series),cap)
        else:
            # Short rolling median and robust spread handle changes of pace and light.
            av=np.nan_to_num(a,nan=float(np.median(v)))
            windows=np.lib.stride_tricks.sliding_window_view(np.pad(av,12,mode='reflect'),25)
            med=np.median(windows,axis=1)
            spread=np.median(np.abs(windows-med[:,None]),axis=1)
            limit=np.minimum(cap,np.maximum(floor,np.maximum(factor*med,med+12.*spread)))
        for j in np.flatnonzero(a>limit):
            row=series[j]
            flag('review',k,row['frame'],f'{a[j]:.3f} > {limit[j]:.3f}',float(a[j]/limit[j]))
    for key in ('text','label'):
        a=metric(key+'_corr')
        if not np.isfinite(a).any():continue
        x,y=metric(key+'_dx'),metric(key+'_dy')
        median=np.nanmedian(a)
        skip=0.53 if key=='text' else .39
        for i,row in enumerate(series):
            if not np.isfinite(a[i]):continue
            level=row[key+'_contrast']
            if a[i]<max(skip,median-.23) or level<10:
                flag('review',key+'_weak',row['frame'],f'corr {a[i]:.2f}, contrast {level:.1f}',max(.01,median-a[i]+1))
            if key=='text' and row['confidence']>.035 and a[i]>.38:
                flag('review','year_mismatch',row['frame'],f'{row["read_year"]} instead of {row["year"]} (margin {row["confidence"]:.3f})',1+row['confidence'])
            if i and a[i]>.43 and a[i-1]>.43 and (key!='text' or series[i-1]['year']==row['year']):
                jump=max(abs(x[i]-x[i-1]),abs(y[i]-y[i-1]))
                if jump>1.5:
                    flag('review',key+'_shift',row['frame'],f'{jump:.0f} px at width 1280',float(jump))
    for i,j in runs(r['frame'] for r in series if r.get('md',99)<.035):
        if j-i>=3:
            flag('review','near_freeze',i,f'{i-1}..{j}',j-i+1,end=j)

def save_csv(path,rows,columns):
    with path.open('w',newline='',encoding='utf-8') as stream:
        w=csv.DictWriter(stream,fieldnames=columns,extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

def daily(rows):
    bins=defaultdict(list)
    for r in rows:bins[((r['frame']-1)//60,r['shot'])].append(r)
    for (sec,sh),part in bins.items():
        d=dict(second=sec,shot=sh,start=part[0]['frame'],end=part[-1]['frame'],n=len(part))
        for key in ('luma','sky','red','blue','tree_green','md','md4','md16','jerk'):
            vals=[r[key] for r in part if key in r]
            if vals:d[key]=round(float(np.mean(vals)),4)
        yield d

def stats(rows):
    def data(k):
        v=[r[k] for r in rows if k in r]
        return None if not v else dict(zip(('min','median','p99','max'),np.round(np.percentile(v,[0,50,99,100]),4).tolist()))
    return dict(n=len(rows),first=rows[0]['frame'],last=rows[-1]['frame'],
                **{k:data(k) for k in ('luma','sky','md','md4','md16','pulse','peak_tile','tree_max','jerk','text_corr','label_corr')})

def pairs(rows,flag):
    """Compare poses at matched fractional shot time. Never interpolate film frames."""
    lookup={r['frame']:r for r in rows if 'eye' in r}
    result={}
    for name,a,b,c,d in (('saikung',1,360,5461,5940),('lion',361,720,5041,5460)):
        errors=[]
        for f in range(c,d+1):
            if f not in lookup:continue
            i,remainder=divmod((f-c)*(b-a),d-c)
            lo=a+i
            hi=lo+int(remainder>0)
            if lo not in lookup or hi not in lookup:continue
            w=remainder/(d-c)
            old,new=lookup[lo],lookup[hi]
            def at(k):return np.asarray(old[k])*(1-w)+np.asarray(new[k])*w
            x=lookup[f]
            dist=float(np.linalg.norm(np.asarray(x['eye'])-at('eye')))
            lens=abs(float(x['lens']-at('lens')))
            v=at('target')-at('eye')
            u=np.asarray(x['target'])-np.asarray(x['eye'])
            angle=math.degrees(math.atan2(np.linalg.norm(np.cross(v,u)),np.dot(v,u)))
            errors.append((dist,angle,lens))
            if dist>.01 or lens>.0001 or angle>.002:
                flag('review','paired_pose',f,f'{name} d={dist:.5f} m, angle={angle:.5f} deg, lens={lens:.4g} mm')
        result[name]=dict(samples=len(errors),possible=d-c+1)
        if errors:
            result[name].update(zip(('max_distance_m','max_angle_deg','max_lens_mm'),np.max(errors,axis=0).tolist()))
    return result

def evidence(out,events,table,count):
    chosen=[]
    candidates=sorted(events,key=lambda x:(RANK[x['level']],-x['score'],x['frame']))
    for separate in (True,False):
        for ev in candidates:
            f=ev['frame']
            if len(chosen)>=count:return chosen
            if f not in table or ev['level']=='pending' or any(abs(f-x['frame'])<=12 for x in chosen):continue
            if separate and any(x['code']==ev['code'] for x in chosen):continue
            neighbors=[k for k in (f-1,f,f+1) if k in table and table[k]['shot']==table[f]['shot']]
            if ev['code']=='repeat':
                neighbors=[int(ev['detail']),f]
            canvas=Image.new('RGB',(420*len(neighbors),294),(18,24,31))
            draw=ImageDraw.Draw(canvas)
            for i,k in enumerate(neighbors):
                with Image.open(table[k]['file']) as im:
                    small=im.convert('RGB')
                    small.thumbnail((420,236))
                    canvas.paste(small,(i*420,25))
                c='#ffa262' if k==f else '#d0e0df'
                draw.text((i*420+8,4),f'F{k:04d}   {table[k]["shot"]}   {table[k]["year"]}',fill=c,font_size=14)
                if k==f:
                    draw.rectangle((i*420,25,420*(i+1)-1,260),outline=c)
                    if ev['code'].startswith(('text','year','label')):
                        draw.rectangle((i*420+12,229,i*420+73,252),outline='#ff595c')
                    elif 'block' in table[k] and ev['code'] in ('peak_tile','tree_max','tree_md'):
                        y,x=divmod(table[k]['tree_block' if ev['code'].startswith('tree') else 'block'],16)
                        a,b=i*420+round(x*420/16),25+round(y*236/9)
                        draw.rectangle((a,b,a+26,b+26),outline='#ff595c')
            text=ev['code']+(' original frame ' if ev['code']=='repeat' else ' ')+str(ev['detail'])
            draw.text((8,269),text,fill='#ffe1a3',font_size=14)
            ev=dict(ev,path=f'{ev["code"]}_{f:04d}.jpg')
            canvas.save(out/ev['path'],quality=87)
            chosen.append(ev)
    return chosen

def audit(files,out,start,end,size,partial=False,fs=18,samples=4,extra=(),workers=2,metadata=False):
    t=time.perf_counter()
    out.mkdir(exist_ok=True,parents=True)
    events=[]
    def flag(level,code,frame,detail,score=1.,end=None):
        events.append(dict(level=level,code=code,frame=int(frame),end=int(end or frame),detail=detail,score=round(float(score),3)))
    for i in extra:flag('error','index_conflict',i,'non-unique frame index')
    missing=[k for k in range(start,end+1) if k not in files]
    for a,b in runs(missing):flag('pending' if partial else 'error','missing',a,b-a+1,end=b)
    decoded={}
    history=deque(maxlen=16)
    series=[]
    rows=[]
    cutdiff=[]
    for f,img,by,meta in buffered(files,start,end,size,workers,metadata):
        if img is None:
            flag('error','unreadable',f,by)
            continue
        key,label=shot(f)
        if by in decoded:flag('error','repeat',f,decoded[by])
        else:decoded[by]=f
        if history and (history[-1][1]['frame']+1!=f or history[-1][1]['shot']!=key):
            inspect_rows(series,flag)
            series=[]
            history.clear()
        row=dict(frame=f,year=year(f),label=label,shot=key,hash=by,file=str(files[f]))
        if metadata:
            if meta['failed']:flag('error','metadata',f,meta['failed'])
            else:
                row.update(meta)
                if rows and rows[-1]['frame']==f-1 and 'alt' in rows[-1]:
                    prev=rows[-1]
                    row['sun_step']=max(abs(meta[a]-prev[a]) for a in ('az','alt'))
                    if row['sun_step']>.18:flag('review','sun_jump',f,row['sun_step'])
                    if prev['shot']==key:
                        row['eye_step']=math.dist(prev['eye'],meta['eye'])
                        if key=='peak' and (row['eye_step']>.001 or math.dist(prev['target'],meta['target'])>.001 or abs(prev['lens']-meta['lens'])>.0001):
                            flag('review','peak_pose_change',f,row['eye_step'])
        compare(img,row,history)
        titles(img,row,fs)
        if row['black']:flag('error','black',f,row['luma'])
        elif row['flat']:flag('review','flat',f,row['luma'])
        if rows and rows[-1]['frame']==f-1 and rows[-1]['shot']!=key:
            cutdiff.append(dict(frame=f,luma=round(row['luma']-rows[-1]['luma'],3),sky=round(row['sky']-rows[-1]['sky'],3)))
        series.append(row)
        rows.append(row)
        if len(rows)%500==0:print('checked',len(rows),'through',f,flush=True)
    if series:inspect_rows(series,flag)
    if not rows:flag('error','no_decoded_frames',start,'No decoded frames in selected interval')
    paired=pairs(rows,flag) if metadata else {}
    events.sort(key=lambda ev:(ev['frame'],RANK[ev['level']],ev['code']))
    save_csv(out/'frames.csv',rows,FIELDS+['tree_block','text_contrast','label_contrast','revision','mode','az','alt','sun_step','eye','target','lens','eye_step'])
    save_csv(out/'events.csv',events,'level code frame end detail score'.split())
    seconds=list(daily(rows))
    save_csv(out/'light.csv',seconds,'second shot start end n luma sky red blue tree_green md md4 md16 jerk'.split())
    chosen=evidence(out,events,{r['frame']:r for r in rows},samples)
    counts=Counter(e['level'] for e in events)
    shots=defaultdict(list)
    for row in rows:shots[row['shot']].append(row)
    report=dict(start=start,end=end,size=size,fps=60,partial=partial,expected=end-start+1,decoded=len(rows),missing_count=len(missing),
                missing_ranges=runs(missing),errors=counts['error'],review=counts['review'],pending=counts['pending'],
                covered_ranges=runs(r['frame'] for r in rows),comparisons=sum('md' in r for r in rows),
                by_issue=Counter(e['code'] for e in events),by_shot={k:stats(v) for k,v in shots.items()},
                cuts=cutdiff,examples=chosen,elapsed_s=round(time.perf_counter()-t,3),year_font_px_at_1280=fs,paired=paired,
                year_top_match=sum(r.get('read_year')==r['year'] for r in rows) if fs else None,
                label_count=sum(bool(r['label']) for r in rows) if fs else None,metadata=metadata,
                max_sun_step=max((r.get('sun_step',0) for r in rows),default=0) if metadata else None)
    (out/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('covered_ranges','missing_ranges','by_shot','cuts','examples')}))
    return report

def parse(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--start',type=int,default=1)
    p.add_argument('--end',type=int,default=8160)
    p.add_argument('--size',default='960x540')
    p.add_argument('--out',type=Path,default=HERE/'results')
    p.add_argument('--glob',default='*.png',help='select files by glob; use their trailing numeric index')
    p.add_argument('--partial',action='store_true',help='record absent indices as pending while renders continue')
    p.add_argument('--strict',action='store_true',help='also fail on review indicators')
    p.add_argument('--metadata',action='store_true',help='require and audit matching film engine JSON sidecars')
    p.add_argument('--font',type=int,default=18,choices=range(0,23),help='font pixel height at width 1280; use 0 for unlabeled diagnostics')
    p.add_argument('--samples',type=int,default=4,choices=range(9),help='maximum number of annotated review JPEGs')
    p.add_argument('--workers',type=int,default=2,choices=(0,1,2),help='decoder workers, 0 for serial')
    args=p.parse_args(argv)
    if not args.directory.is_dir():p.error('input directory missing')
    if not 1<=args.start<=args.end<=8160:p.error('range must lie within 1..8160')
    if not re.fullmatch(r'[1-9][0-9]*x[1-9][0-9]*',args.size):p.error('size must be WIDTHxHEIGHT')
    if not args.out.resolve().is_relative_to(ROOT/'stage3'):p.error('report directory must be below stage3')
    if args.out.resolve()==args.directory.resolve():p.error('keep output separate from input')
    args.size=tuple(map(int,args.size.split('x')))
    return args

def main(argv=None):
    a=parse(argv)
    files={}
    conflict=[]
    for p in sorted(a.directory.glob(a.glob)):
        if p.name.startswith('.') or not p.is_file():continue
        match=re.search(r'(\d+)$',p.stem)
        if not match:continue
        f=int(match[1])
        if not a.start<=f<=a.end:continue
        if f in files:conflict.append(f)
        else:files[f]=p
    r=audit(files,a.out,a.start,a.end,a.size,a.partial,a.font,a.samples,conflict,a.workers,a.metadata)
    return int(bool(r['errors'] or (a.strict and r['review'])))

if __name__=='__main__':sys.exit(main())
