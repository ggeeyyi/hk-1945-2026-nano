"""Rasterize transparent subtitle layers only. Cycles renders the film frames."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'type'
FONT=ROOT/'data/fonts/NotoSansCJKsc-Regular.otf'
LABELS={'saikung':('西贡东海岸','西贡万宜水库东坝'),'lion':('狮子山','狮子山'),
        'ngong':('','大屿山昂坪'),'tsing':('','青马大桥'),'taio':('','大澳'),'tst':('','尖沙咀')}

def cards():
    for k,pair in LABELS.items():
        for yr,place in zip((1945,2026),pair):
            if place:yield k,yr,place
    for yr in range(1945,2027):yield 'peak',yr,''

def write(width):
    scale=width/1280
    height=width*9//16
    out=OUT/str(width)
    out.mkdir(parents=True,exist_ok=True)
    # Oversampling the small coverage mask preserves half-pixel baselines at 960.
    factor=4
    unit=scale*factor
    font=ImageFont.truetype(str(FONT),int(round(18*unit)))
    rw,rh=round(216*scale),round(100*scale)
    count=0
    for shot,yr,place in cards():
        title=Image.new('L',(rw*factor,rh*factor))
        draw=ImageDraw.Draw(title)
        for line,base in ((str(yr),66 if place else 41),(place,41)):
            if line:
                draw.text((round(50*unit),title.height-round(base*unit)),line,font=font,fill=255,anchor='ls')
        shadow=Image.new('L',title.size)
        shadow.paste(title,(0,round(1.4*unit)))
        shadow=shadow.filter(ImageFilter.GaussianBlur(1.35*unit)).point(lambda t:round(t*.7))
        back=Image.new('RGBA',title.size,(0,0,0,0))
        back.putalpha(shadow)
        front=Image.new('RGBA',title.size,(255,255,255,0))
        front.putalpha(title)
        layer=Image.alpha_composite(back,front).resize((rw,rh),Image.Resampling.LANCZOS)
        full=Image.new('RGBA',(width,height),(0,0,0,0))
        full.paste(layer,(0,height-rh))
        dest=out/f'{shot}-{yr}.png'
        tmp=dest.with_suffix('.tmp')
        full.save(tmp,format='PNG',compress_level=2)
        tmp.replace(dest)
        count+=1
    print('title masks',out,count,(width,height),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('width',type=int,nargs='*',default=[1280,960,3840])
    for w in p.parse_args().width:write(w)
