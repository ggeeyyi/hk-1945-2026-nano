"""Independent MP4 metadata check. Does not import the assembler or decode the film."""
from pathlib import Path
from fractions import Fraction
import hashlib, json, re, struct, subprocess
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'stage3/delivery'
MANIFEST=ROOT/'stage3/delivery/delivery.json'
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

def read(name):
    return json.loads((ROOT/name).read_text())
stem='film/hk-1945-2026'
inputs=read(stem+'.inputs.json')
check=read(stem+'.check.json')
file=ROOT/(stem+'.mp4')
jobs=(OUT/'jobs.txt').read_text().splitlines()
assert all(name+' finished (exit 0)' in jobs for name in ('film-check-final','film-mux'))
for result in (inputs,check):
    assert result['first']==1 and result['last']==8160 and result['size']==[3840,2160]
    assert result['unique_frames']==8160 and not result['errors']
    assert 2.5<=result['min_mean']<=result['max_mean']<=253.
for k in ('first','last','size','unique_frames','errors','min_mean','max_mean'):
    assert inputs[k]==check[k]
assert inputs==read('stage3/delivery/film-check-final/hk-1945-2026.inputs.json')
detail=check['mp4']
for k in ('decoded','timestamps_checked','durations_checked','unique_decoded_checksums','bt709_frames'):
    assert detail[k]==8160,(k,detail[k])
assert detail['fps']=='60' and detail['seconds']==136 and detail['audio'] is False
audit=inspect(dict(**detail,sha256=check['sha256'],bytes=file.stat().st_size,
                  size=check['size'],path=stem+'.mp4'))
metadata=read('stage3/delivery/inventory.json')
assert metadata['passed'] and metadata['replaced']==1155 and metadata['each_extension']==8160
result=dict(passed=audit['passed'],release=metadata['release'],exit_codes={'film-check-final':0,'film-mux':0},
    inputs=dict(first=inputs['first'],last=inputs['last'],unique=inputs['unique_frames'],
                errors=inputs['errors'],brightness=[inputs['min_mean'],inputs['max_mean']]),
    check_only_seconds=inputs['elapsed'],assembly_including_recheck_seconds=check['elapsed'],
    mp4=detail,sha256=audit['sha256'],bytes=audit['bytes'],stream_audit=audit)
(OUT/'acceptance.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('mp4',detail,'bytes',file.stat().st_size,'sha256',audit['sha256'])
print('Container checks',audit['checks'])
assert audit['passed']
