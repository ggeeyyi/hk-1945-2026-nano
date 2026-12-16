"""Read-only contact prints of individually rendered frames, for review only."""
from pathlib import Path
from PIL import Image,ImageDraw
import argparse
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('input',type=Path)
p.add_argument('output',type=Path)
p.add_argument('frames',nargs='+',type=int)
p.add_argument('--columns',type=int,default=3)
p.add_argument('--crop',type=int,nargs=4)
a=p.parse_args()
w=1260//a.columns;h=round(w*(9/16 if not a.crop else (a.crop[3]-a.crop[1])/(a.crop[2]-a.crop[0])))
n=len(a.frames)
im=Image.new('RGB',(w*a.columns,(h+18)*((n+a.columns-1)//a.columns)),(23,29,36))
draw=ImageDraw.Draw(im)
for i,frame in enumerate(a.frames):
    path=a.input/f'{frame:04}.png'
    with Image.open(path) as img:
        x=i%a.columns*w
        y=i//a.columns*(h+18)
        if a.crop:img=img.crop(a.crop)
        im.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+6,y+h+1),f'{frame:04}',fill=(215,230,244))
a.output.parent.mkdir(exist_ok=True,parents=True)
im.save(a.output,quality=90,subsampling=0)
