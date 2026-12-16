"""Validate RGB Cycles PNGs, mux a silent 60 fps H.264 MP4, then decode every sample."""
import os, sys, re, hashlib, argparse, json, subprocess, time
from pathlib import Path
from fractions import Fraction
from concurrent.futures import ThreadPoolExecutor
import imageio_ffmpeg
from PIL import Image, ImageChops, ImageStat
from tempfile import TemporaryFile
from stage2.audit.check import read

ROOT=Path(__file__).resolve().parent
SMALL=(96,54)
def check_one(info):
    directory,index,size,mode,revision,expected_release,reuse=info
    name=directory/f'{index:04}.png'
    try:
        if reuse and index>=5941:
            original=ROOT/'stage2/preview'/name.name
            if name.resolve()!=original.resolve() or name.with_suffix('.json').resolve()!=original.with_suffix('.json').resolve():
                raise ValueError('different tail image or record')
            revision=3
        f,im,digest,m=read(index,name,size,True)
        if im is None:raise ValueError(digest)
        if m['failed']:raise ValueError(m['failed'])
        if m['mode']!=mode:raise ValueError('mixed quality')
        if m['revision']!=revision:raise ValueError('mixed release')
        if revision>=4:
            meta=json.loads(name.with_suffix('.json').read_text())
            proof=meta.pop('record_sha256')
            if hashlib.sha256(json.dumps(meta,sort_keys=True,allow_nan=False).encode()).hexdigest()!=proof:
                raise ValueError('corrupt frame record')
            if expected_release and meta['release']!=expected_release:raise ValueError('wrong frozen input release')
            if meta['samples']!=(4 if mode=='preview' else 192) or meta['shutter']!=.5 or meta['fps']!=60 or meta['exposure']!=0:
                raise ValueError('unexpected render settings')
        avg=ImageStat.Stat(im.convert('L')).mean[0]
        if avg<2.5 or avg>253:raise ValueError(f'black or white image, mean {avg:.2f}')
        ref=im.resize(SMALL,Image.Resampling.BOX).convert('L',(.2126,.7152,.0722,0))
        return f,digest,round(avg,2),None,ref
    except Exception as e:
        return index,None,None,str(e),None

def check(a):
    seen={};errors={};low=255.;high=0.;a.refs=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for f,sha,mean,err,ref in pool.map(check_one,((a.directory,j,a.size,a.mode,a.revision,a.release,a.reuse_tail) for j in range(a.start,a.end+1))):
            a.refs.append(ref)
            if err:errors[f]=err
            elif sha in seen:errors[f]='exact pixel duplicate of '+str(seen[sha])
            else:
                seen[sha]=f;low=min(low,mean);high=max(high,mean)
            if f%240==0: print('checked through',f,flush=True)
    return dict(first=a.start,last=a.end,size=a.size,min_mean=low,max_mean=high,unique_frames=len(seen),errors=errors)

def encode(exe,a,dest):
    command=[exe,'-nostdin','-y','-hide_banner','-loglevel','error','-xerror','-threads','3',
             '-framerate','60','-start_number',str(a.start),'-start_number_range','1',
             '-i',str(a.directory/'%04d.png'),'-map','0:v:0','-an','-frames:v',str(a.end-a.start+1),
             '-fps_mode','passthrough','-filter_threads','2','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
             'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
             '-c:v','libx264',*(('-qp','0') if a.mode=='hd' else ('-crf','15' if a.mode=='preview' else '13')),'-preset','fast','-threads','6',
             '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
             '-video_track_timescale','60000','-movflags','+faststart',str(dest)]
    subprocess.run(command,check=True,stdin=subprocess.DEVNULL)

def decode(exe,file,size,refs):
    num=len(refs)
    # In-graph timestamps come from the MP4 demuxer, with no synthetic output fps.
    cmd=[exe,'-nostdin','-hide_banner','-loglevel','info','-nostats','-xerror','-threads','4',
         '-err_detect','explode','-i',str(file),'-filter_threads','1','-map','0:v:0','-an',
         '-vf','showinfo,extractplanes=y,scale=96:54:flags=area:in_range=full:out_range=full,format=gray',
         '-fps_mode','passthrough','-threads','1','-f','rawvideo','-']
    reduced=TemporaryFile(dir=file.parent)
    pr=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=reduced,stderr=subprocess.PIPE,text=True,errors='replace')
    count=0;tb=rate=None
    last=[];checks=set();colors=0;worst=0.
    try:
        for line in pr.stderr:
            last=(last+[line])[-5:]
            if 'Audio:' in line:raise ValueError('unexpected audio')
            if 'color_range:tv color_space:bt709 color_primaries:bt709 color_trc:bt709' in line:colors+=1
            conf=re.search(r'config in time_base:\s*([\d/]+), frame_rate:\s*([\d/]+)',line)
            if conf:
                tb,rate=map(Fraction,conf.groups())
                if rate!=60:raise ValueError(('bad fps',rate))
            x=re.search(r'\bn:\s*(\d+)\s+pts:\s*(-?\d+).*?\bs:(\d+)x(\d+)',line)
            if x:
                n,pts,w,h=map(int,x.groups())
                if n!=count or not tb or tb*pts!=Fraction(n,60) or (w,h)!=size:
                    raise ValueError(('bad decoded index, timestamp or dimensions',n,pts,w,h))
                dur=re.search(r'\bduration:\s*(\d+)',line)
                if not dur or tb*int(dur[1])!=Fraction(1,60) or 'fmt:yuv420p ' not in line:
                    raise ValueError(('bad duration or format',line))
                planes=re.search(r'plane_checksum:\[([^\]]+)\]',line)[1]
                if planes in checks:raise ValueError(('duplicate decoded checksum',n,planes))
                checks.add(planes)
                count+=1
        if pr.wait()!=0 or count!=num or rate!=60 or colors!=num:
            raise ValueError((count,num,str(rate),colors,last))
        reduced.seek(0)
        for n,ref in enumerate(refs):
            decoded=Image.frombytes('L',SMALL,reduced.read(SMALL[0]*SMALL[1])).point(lambda y:(y-16)*255/219)
            diff=ImageStat.Stat(ImageChops.difference(decoded,ref)).mean[0]
            if diff>3 or ImageStat.Stat(decoded).mean[0]<2.5:raise ValueError(('decoded content',n,diff))
            worst=max(worst,diff)
        if reduced.read(1):raise ValueError('trailing decoded data')
    finally:
        if pr.poll() is None:pr.kill();pr.wait()
        reduced.close()
    return dict(decoded=count,fps=str(rate),time_base=str(tb),seconds=count/60,timestamps_checked=count,audio=False,
                unique_decoded_checksums=len(checks),bt709_frames=colors,durations_checked=count,
                max_thumbnail_luma_mae=round(worst,5))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=8160)
    p.add_argument('--mode',choices=('preview','final','hd'),default='final')
    p.add_argument('--revision',type=int,default=4)
    p.add_argument('--reuse-tail',action='store_true',help='Review only. Use the original unchanged shots from 5941 onward.')
    p.add_argument('--review',action='store_true',help='Permit a visual review set made before the renderer freeze.')
    p.add_argument('--check-only',action='store_true')
    a=p.parse_args()
    a.size={'preview':(960,540),'hd':(1920,1080)}.get(a.mode,(3840,2160))
    if not (1<=a.start<=a.end<=8160 and a.out.suffix=='.mp4' and a.directory.is_dir()):p.error('invalid arguments')
    if not all(path.resolve().is_relative_to(ROOT) for path in (a.directory,a.out)):p.error('use project paths')
    if a.reuse_tail and not (a.mode=='preview' and a.review and a.revision==4):p.error('tail reuse is only for the fourth preview')
    if a.directory.resolve()==ROOT/'frames' and (a.mode!='final' or a.revision!=4 or a.review):p.error('production requires frozen final frames')
    a.release=(ROOT/'stage3/release.txt').read_text().strip() if a.revision>=4 and not a.review else None
    a.out.parent.mkdir(exist_ok=True,parents=True)
    start=time.time();report=check(a)
    stats=a.out.with_suffix('.inputs.json' if a.check_only else '.check.json')
    def save():
        report['elapsed']=time.time()-start
        tmp=stats.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps(report,indent=2)+'\n')
        os.replace(tmp,stats)
        print(stats,'unique images',report['unique_frames'],'errors',len(report['errors']),flush=True)
    if report['errors'] or a.check_only:save()
    if report['errors']:raise SystemExit(1)
    if a.check_only:return
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    dest=a.out.with_name('.'+a.out.stem+f'.{os.getpid()}.mp4')
    encode(exe,a,dest)
    report['mp4']=decode(exe,dest,a.size,a.refs)
    with dest.open('rb') as f:report['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    os.replace(dest,a.out);save()
    print(report['mp4'],flush=True)
if __name__=='__main__':main()
