"""Read the finished MP4 with exact frame selection. Native RGB crops, no spatial resampling."""
from collections import defaultdict
from pathlib import Path
from hashlib import sha256,file_digest
import subprocess,csv,re,json,sys
import imageio_ffmpeg
from PIL import Image,ImageDraw,ImageChops,ImageStat

here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(root))
from tools.film import timing
film=root/'film/hk-1945-2026.mp4'
out=here/'crops'
out.mkdir(exist_ok=True)
# All origins are zero-based pixels from the top left of the 3840 x 2160 image.
# Each item is (frame, x, y). Pairs at cuts straddle the last and first frame.
views={
    'scenes':[(181,392,968),(541,870,888),(5251,870,888),(5701,1210,1000),
              (6181,944,824),(6631,224,592),(7051,430,1020),(7711,2460,1550)],
    'peak':[(901,480,1628),(1526,660,1700),(1970,1116,1470),(2415,1010,1490),
            (2859,1300,1400),(3304,1988,1458),(3748,1260,1360),(4193,1688,1330),
            (4861,1052,1450),(3430,1250,1430)],
    'cuts1':[(360,600,1040),(361,1128,456),(720,390,900),(721,900,850),
             (5040,1530,750),(5041,1128,456),(5460,622,1010),(5461,1084,1024)],
    'cuts2':[(5940,1440,995),(5941,956,790),(6420,1964,1200),(6421,2530,796),
             (6840,2412,1128),(6841,1648,1110),(7260,2340,1510),(7261,300,760)],
    'holds':[(1080,1450,1530),(1081,1450,1530),(4680,1650,1100),(4681,1650,1100),
             (6181,2330,1310),(7261,2930,1510),(7381,2270,796),(8160,2796,708)],
    'repair':[(901,2696,1662),(1984,1420,1410),(4410,2358,1180),(5100,1156,671),
              (6176,1002,831),(6441,256,719),(6933,1541,1242),(7800,2794,421)],
    'motion':[(f,2878,1136) for f in range(3303,3307)],
    'titles':[(f,104,1856) for f in (181,541,901,1526,5251,5701,6181,6631,7051,8160)]
}
CUTS=[360,720,5040,5460,5940,6420,6840,7260]
wanted=defaultdict(list)
W,H,G=584,248,24
sheets={}
for name,items in views.items():
    sheets[name]=Image.new('RGB',(2*W,((len(items)+1)//2)*(H+G)),'#15171c')
    for j,(f,x,y) in enumerate(items):
        assert 0<=x<=3840-W and 0<=y<=2160-H
        wanted[f].append((name,j,x,y))
frames=sorted(wanted)
assert all(f in frames and f+1 in frames for f in CUTS+[1080,4680])
assert {int(timing.frame_year(f)) for f in frames if 721<=f<=5040}>=set(timing.YEARS)
assert all(any(a*60<f<=b*60 for f in frames) for _,a,b,_ in timing.SHOTS)
if '--plan' in sys.argv:
    print('planned',len(frames),'frames',sum(map(len,views.values())),'crops',frames)
    raise SystemExit
with film.open('rb') as stream: checksum=file_digest(stream,'sha256').hexdigest()
assert checksum==json.loads(film.with_suffix('.check.json').read_bytes())['sha256']
expression='+'.join('eq(n,%d)'%(f-1) for f in frames)
# Convert the signalled limited-range BT.709 channels at identical width and height.
graph="select='"+expression+"',showinfo,scale=w=iw:h=ih:in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24"
cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-nostdin','-nostats','-xerror','-loglevel','info',
     '-threads','6','-err_detect','explode','-i',str(film),'-an','-filter_threads','1','-map','0:v:0',
     '-vf',graph,'-fps_mode','passthrough','-threads','1','-f','rawvideo','pipe:1']
manifest=[]
with (out/'decoder.log').open('wb') as log:
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log,stdin=subprocess.DEVNULL)
    try:
        for f in frames:
            rgb=proc.stdout.read(3840*2160*3)
            if len(rgb)!=3840*2160*3:raise RuntimeError(('short decode',f,len(rgb)))
            im=Image.frombytes('RGB',(3840,2160),rgb)
            with Image.open(root/'frames'/f'{f:04}.png') as src:
                for name,j,x,y in wanted[f]:
                    sheet=sheets[name]
                    ix=(j%2)*W;iy=(j//2)*(H+G)
                    box=(x,y,x+W,y+H)
                    patch=im.crop(box)
                    sheet.paste(patch,(ix,iy))
                    ref=src.crop(box).convert('RGB')
                    mae=ImageStat.Stat(ImageChops.difference(patch.convert('L'),ref.convert('L'))).mean[0]
                    year=int(timing.frame_year(f))
                    label=f'{f:04}    {year}    {timing.shot(f)[0]}    x {x}    y {y}'
                    ImageDraw.Draw(sheet).text((ix+8,iy+5+H),label,fill='#e4e9ef')
                    manifest.append(dict(sheet=name+'.png',cell=j+1,frame=f'{f:04}',pts=(f-1)*1000,
                        numerator=f-1,denominator=60,shot=timing.shot(f)[0],year=year,
                        x=x,y=y,width=W,height=H,decoded_rgb_sha256=sha256(patch.tobytes()).hexdigest(),
                        source_vs_encoded_luma_mae=round(mae,5)))
            print('decoded frame',f,flush=True)
        assert not proc.stdout.read(1),'extra frames'
        assert proc.wait()==0
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
log=(out/'decoder.log').read_text(errors='replace')
assert 'time_base: 1/60000' in log
shown=re.findall(r'\bn:\s*(\d+)\s+pts:\s*(\d+).*?\bs:(\d+)x(\d+)',log)
assert [tuple(map(int,item)) for item in shown]==[(j,(f-1)*1000,3840,2160) for j,f in enumerate(frames)]
for name,sheet in sheets.items():
    sheet.save(out/(name+'.png'),compress_level=3)
for entry in manifest:
    k=entry['cell']-1
    x=(k%2)*W;y=(k//2)*(H+G)
    with Image.open(out/entry['sheet']) as sheet:
        assert sha256(sheet.crop((x,y,x+W,y+H)).tobytes()).hexdigest()==entry['decoded_rgb_sha256']
with (out/'index.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=manifest[0]);w.writeheader();w.writerows(manifest)
summary=dict(file=str(film.relative_to(root)),sha256=checksum,frames=frames,distinct_frames=len(frames),
             cuts=CUTS,hold_edges=[1080,4680],peak_years=timing.YEARS,excerpts=len(manifest),width=W,height=H,
             verified_frame_pts=len(shown),max_crop_luma_mae=max(r['source_vs_encoded_luma_mae'] for r in manifest),
             method='FFmpeg RGB24 decode at 3840x2160, no spatial scaling. Lossless crops verified after PNG save. Labels below each crop.')
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary))
