"""Read common HK archives, generate internal comparison sheets only."""
from PIL import Image,ImageDraw
from pathlib import Path
import zipfile,io
root=Path("data/tst")
maps=Image.new("RGB",(960,600),(0,0,0))
with zipfile.ZipFile("data/coast/Kowloon-Peninsula-(Batch-1).zip") as arc:
    for i,key in enumerate(["HIST-HD28-1947","HIST-HD25-1963"]):
        w,_,_,h,x0,y0=map(float,arc.read(key+".tfw").split())
        im=Image.open(io.BytesIO(arc.read(key+".tif")))
        print(im.size)
        im=im.crop(((835300-x0)/w,(817460-y0)/h,(835780-x0)/w,(816860-y0)/h)).convert('RGB').resize((480,600))
        d=ImageDraw.Draw(im)
        for x in range(300,780,50):
            d.text((x-300,4),str(x),'#aa2222')
            for y in range(-100,460,50):
                d.point((x-300,460-y),'#ee0000')
                if x==300:d.text((0,460-y),str(y),'#aa2222')
        d.ellipse((208,270,216,278),outline="red")
        maps.paste(im,(i*480,0))
maps.save(root/'maps.jpg',quality=91)
qa=Image.new('RGB',(1024,874))
for name,w,x,y in [('clock',510,0,0),('elev',510,512,0),('pier',408,0,390),('ferry',610,410,390),('skyline',1024,0,738)]:
    im=Image.open(root/(name+'.jpg'))
    im.thumbnail((w,352))
    if name=='skyline':qa=qa.crop((0,0,1024,738+im.height))
    qa.paste(im,(x,y))
qa.save(root/'study.jpg',quality=89)
