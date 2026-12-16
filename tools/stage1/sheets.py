"""Internal review only. Never include photo comparisons in the release."""
from pathlib import Path
import sys,csv,json
from PIL import Image,ImageOps,ImageDraw,ImageFont
from timing import *
root=Path('data/internal-comparisons');root.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype('data/fonts/NotoSansCJKsc-Regular.otf',14)
def photos(key,year,frame):
    path=Path('assets/peakref/refs.csv') if key=='peak' else Path('shots')/key/'refs.csv'
    if path.exists():
        arr=list(csv.DictReader(path.open(encoding='utf-8-sig')))
        if arr:
            a=[r for r in arr if r['year']==str(year)]
            r=(a or arr)[0]
            if key=='tst': r=arr[{7261:0,7711:1,8160:2}[frame]]
            return Path(r['path']),r['title']
    temp={'saikung':'saikung/d22.jpg','tsing':'tsing/c12.jpg','taio':'taio/2022a.jpg','peak':'peakref/bf236c32b599.jpg'}
    return Path('data')/temp[key],'provisional'
def sheet(key,frames,r,seq):
    pairs=[]
    for f in frames:
        p=Path(f'stage1/r{r:02}/{key}_r{r:02}_f{f:04}.jpg')
        if not p.exists():continue
        year=int(frame_year(f))
        ref,label=photos(key,year,f)
        pairs.append((p,ref,label,year))
    if not pairs:return
    w=640;h=360;gap=24
    page=Image.new('RGB',(2*w,(h+gap)*len(pairs)),'#182127')
    d=ImageDraw.Draw(page)
    for i,(p,ref,label,year) in enumerate(pairs):
        y=i*(h+gap)
        for n,path in enumerate((p,ref)):
            im=Image.open(path);im=ImageOps.exif_transpose(im)
            im.thumbnail((w,h))
            page.paste(im,(n*w+(w-im.width)//2,y+(h-im.height)//2))
        d.text((10,y+h),f'{p.stem}    {year}',font=font,fill='white')
        d.text((w+10,y+h),label[:64],font=font,fill='white')
    page.save(root/f'{key}-{seq}-r{r:02}.jpg',quality=85,optimize=True)
if __name__=='__main__':
    for key in sys.argv[2:]:
        frames=[peakframe(y) for y in YEARS] if key=='peak' else [f for k,f in samples() if k==key]
        for a in range(0,len(frames),3):sheet(key,frames[a:a+3],int(sys.argv[1]),a//3+1)
