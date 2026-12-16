"""Check digitisation as 2D survey overlays, never used for film frames."""
from pathlib import Path
import sys
from coast import land,zones,present
import shapely as s
from PIL import Image,ImageDraw

for p in zones():
    print(p['key'],round(p['footprint'].area/10000,1),round(p['depth']))
if len(sys.argv)==1:
    sys.exit()
x,y,X,Y=-5000,-2000,8000,6000
w=1170
h=round(w*(Y-y)/(X-x))
def xy(coord):return (round(w*(coord[0]-x)/(X-x)),round(h*(Y-coord[1])/(Y-y)))
def feature(poly,fill):
    for part in s.get_parts(poly):
        if not isinstance(part,s.Polygon):continue
        pl=[xy(c) for c in part.exterior.coords]
        d.polygon(pl,fill=fill)
        for hole in part.interiors:
            d.polygon([xy(c) for c in hole.coords],fill='#f3f7ff')
for val in sys.argv[1:]:
    t=float(val)
    img=Image.new('RGB',(w,h),'#f3f7ff')
    d=ImageDraw.Draw(img,'RGBA')
    g=land(t)
    tile=s.box(x,y,X,Y)
    feature(tile.intersection(present()),'#cfdded')
    feature(tile.intersection(g),'#65766b')
    for i in range(x,X,500):
        z=xy((i,0))[0]
        d.line((z,0,z,h),fill=(254,50,48,75))
        d.text((z,0),str(i),fill='black',stroke_width=1,stroke_fill='white')
    for i in range(y,Y,500):
        v=xy((0,i))[1]
        d.line((0,v,w,v),fill=(255,62,58,75))
        d.text((0,v),str(i),fill='black',stroke_width=1,stroke_fill='white')
    print(t,g.is_valid,g.geom_type,(present().area-g.area)/1e6)
    img.save(Path('data/coast')/f'check{val}_revised.jpg',quality=85)
