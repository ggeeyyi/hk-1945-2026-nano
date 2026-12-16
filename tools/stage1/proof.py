"""Group final review JPEGs, never re-render or alter a scene frame."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from timing import *
from sheets import photos
import sys
def panel(key,r,f0,name):
    img=Image.new('RGB',(1280,len(f0)*201),'#161f23')
    draw=ImageDraw.Draw(img)
    for j,frames in enumerate(f0):
        for i,f in enumerate(frames):
            p=Path(f'stage1/r{r:02}/{key}_r{r:02}_f{f:04}.jpg')
            if not p.exists(): continue
            im=Image.open(p);im.thumbnail((320,180))
            img.paste(im,(320*i,201*j))
            draw.text((320*i+5,201*j+181),f'{key}   #{f}    {int(frame_year(f))}',fill='white')
        ref,label=photos(key,int(frame_year(frames[0])),frames[0])
        im=Image.open(ref);im.thumbnail((320,180));img.paste(im,(960,201*j))
        draw.text((965,201*j+181),ref.name)
    return img
if __name__=='__main__':
    panels=[]
    for arg in sys.argv[1:]:
        key,r=arg.split(':');fs=[f for k,f in samples() if k==key]
        panels.append(panel(key,int(r),[fs[i:i+3] for i in range(0,len(fs),3)],key))
    out=Image.new('RGB',(1280,sum(p.height for p in panels)))
    y=0
    for p in panels:out.paste(p,(0,y));y+=p.height
    out.save('data/internal-comparisons/proof-'+sys.argv[1].replace(':','-')+'.jpg',quality=88)
