"""Independent MP4 metadata check. Does not import the assembler or decode the film."""
from pathlib import Path
from fractions import Fraction
import hashlib, json, re, struct, subprocess
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'stage3/streams'
MANIFEST=ROOT/'stage2/delivery.json'
ff=imageio_ffmpeg.get_ffmpeg_exe()

def boxes(buf):
    i=0
    while i+8<=len(buf):
        n,name=struct.unpack_from('>I4s',buf,i)
        h=8
        if n==1:
            n=struct.unpack_from('>Q',buf,i+8)[0]
            h=16
        elif n==0:n=len(buf)-i
        if n<h or i+n>len(buf):raise ValueError((name,n,len(buf)))
        yield name,buf[i+h:i+n]
        i+=n

def table(file):
    with file.open('rb') as f:
        while True:
            n,box=struct.unpack('>I4s',f.read(8))
            header=8
            if n==1:
                n=struct.unpack('>Q',f.read(8))[0]
                header=16
            if box==b'moov':
                meta=f.read(n-header)
                break
            if n<header:raise ValueError('Missing moov')
            f.seek(n-header,1)
    tracks=[dict(boxes(dict(boxes(payload))[b'mdia'])) for k,payload in boxes(meta) if k==b'trak']
    video=next(m for m in tracks if m[b'hdlr'][8:12]==b'vide')
    mdhd=video[b'mdhd']
    scale,ticks=struct.unpack_from('>IQ' if mdhd[0] else '>II',mdhd,20 if mdhd[0] else 12)
    samples=dict(boxes(dict(boxes(video[b'minf']))[b'stbl']))
    stts=samples[b'stts']
    entries=list(struct.iter_unpack('>II',stts[8:]))
    count=sum(c for c,d in entries)
    sample_delta=sorted(set(d for c,d in entries))
    size_count=struct.unpack_from('>I',samples[b'stsz'],8)[0]
    samplecodec,description=next(boxes(samples[b'stsd'][8:]))
    colr=dict(boxes(description[78:])).get(b'colr',b'')
    color=None
    if colr[:4]==b'nclx':
        pr,tr,ma,rg=struct.unpack_from('>HHHB',colr,4)
        color=dict(primaries=pr,transfer=tr,matrix=ma,full_range=bool(rg&128))
    return dict(track_types=[m[b'hdlr'][8:12].decode() for m in tracks],
                sample_entry=samplecodec.decode(),time_base=str(Fraction(1,scale)),duration_s=ticks/scale,
                fps=str(Fraction(count*scale,ticks)),sample_count=count,sample_delta_ticks=sample_delta,
                size_table_count=size_count,stts_ticks=sum(c*d for c,d in entries),duration_ticks=ticks,nclx=color)

def inspect(entry):
    name=entry['path']
    file=ROOT/name
    argv=['-hide_banner','-nostdin','-threads','1','-i',name,'-map','0','-c','copy','-frames:v','0','-f','null','-']
    run=subprocess.run([ff,*argv],cwd=ROOT,capture_output=True,text=True,check=True)
    info=run.stderr.split('Stream mapping:')[0].strip()
    v=next(line.strip() for line in info.splitlines() if 'Video:' in line)
    stamp=re.search(r'Duration: (\d+):(\d+):([\d.]+)',info)
    duration=float(stamp[1])*3600+float(stamp[2])*60+float(stamp[3])
    width,height=map(int,re.search(r', (\d+)x(\d+)',v).groups())
    audio=info.count('Audio:')
    video=info.count('Video:')
    brand=re.search(r'major_brand\s*:\s*(\S+)',info)[1]
    fps=re.search(r'([\d.]+) fps',v)[1]
    with file.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    tbl=table(file)
    checks={
        'sha256':digest==entry['sha256'],
        'bytes':file.stat().st_size==entry['bytes'],
        'mp4_h264':brand=='isom' and 'mp4' in info.splitlines()[0] and tbl['sample_entry']=='avc1' and 'Video: h264 (High)' in v,
        'audio':audio==0 and not entry['audio'] and video==1 and tbl['track_types']==['vide'],
        'size':[width,height]==entry['size'],
        'duration':duration==entry['seconds']==tbl['duration_s'] and tbl['duration_ticks']==tbl['stts_ticks'],
        'fps':Fraction(fps)==Fraction(entry['fps'])==Fraction(tbl['fps'])==60,
        'time_base':tbl['time_base']==entry['time_base'],
        'constant_sample_duration':tbl['sample_delta_ticks']==[1000],
        'frame_count':tbl['sample_count']==entry['decoded']==tbl['size_table_count'],
        'bt709_signaling':tbl['nclx']==dict(primaries=1,transfer=1,matrix=1,full_range=False) and
                          'yuv420p(tv, bt709, progressive)' in v and entry['bt709_frames']==entry['decoded']}
    return dict(path=name,bytes=file.stat().st_size,sha256=digest,size=[width,height],major_brand=brand,
                video=video,audio=audio,mp4=tbl,ffmpeg_input=info.splitlines(),checks=checks,passed=all(checks.values()))

manifest=json.loads(MANIFEST.read_text())
assert len(manifest)==4 and len({r['path'] for r in manifest})==4
reports=[inspect(e) for e in manifest]
res=dict(manifest='stage2/delivery.json',ffmpeg=imageio_ffmpeg.get_ffmpeg_version(),
         run="./gpu run 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B stage3/streams/check.py'",
         scope='Header and sample-table audit with file hashes. No full video decoding or frame-level color inspection.',
         passed=all(r['passed'] for r in reports),files=reports)
(OUT/'results.json').write_text(json.dumps(res,indent=2,ensure_ascii=False)+'\n')
for r in reports:
    print(r['path'],r['passed'],r['size'],r['mp4'],[k for k,v in r['checks'].items() if not v])
raise SystemExit(int(not res['passed']))
