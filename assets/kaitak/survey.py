"""Internal digitisation sheets and modern feature measurements. No downloads."""
from pathlib import Path
from math import atan2, degrees
import os, sys

os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OSMIUM_POOL_THREADS']='1'
from pyproj import Transformer
from shapely import LineString, Polygon
from PIL import Image, ImageDraw
import numpy as np
import rasterio
import osmium

out = Path("data/kaitak")
out.mkdir(exist_ok=True)
project = Transformer.from_crs(4326,2326,always_xy=True)


def sheet(name,batch,bounds,w=940,step=200):
    base=Path(f"data/coast/Kowloon-Peninsula-(Batch-{batch}).zip")
    with rasterio.open(f"/vsizip/{base.resolve()}/HIST-{name}.tif") as t:
        print(name,t.shape,t.bounds,t.colorinterp)
        l,b,r,u=bounds
        h=round(w*(u-b)/(r-l))
        win=rasterio.windows.from_bounds(l+835000,b+817000,r+835000,u+817000,t.transform)
        a=t.read(window=win,out_shape=(t.count,h,w),boundless=True)
        if t.count>=3: rgb=a[:3].transpose(1,2,0)
        elif t.colorinterp[0].name=='palette':
            rgb=np.array(list(t.colormap(1).values()),dtype=np.uint8)[a[0],:3]
        else: rgb=np.repeat(a[0,:,:,None],3,axis=2)
        image=Image.fromarray(rgb)
        draw=ImageDraw.Draw(image,'RGBA')
        for i in range(l,r,step):
            x=round((i-l)*w/(r-l))
            draw.line(((x,0),(x,h)),fill=(250,80,30,110))
            draw.text((x+1,0),str(i),fill='red',stroke_width=1,stroke_fill='white')
        for j in range(u,b,-step):
            y=round((u-j)*h/(u-b))
            draw.line(((0,y),(w,y)),fill=(250,80,30,110))
            draw.text((0,y+1),str(j),fill='red',stroke_width=1,stroke_fill='white')
        image.save(out/(name+'.jpg'),quality=81)


class Survey(osmium.SimpleHandler):
    def way(self,w):
        if not (w.tags.get('building') or w.tags.get('building:part') or w.tags.get('tunnel') or w.tags.get('natural')=='coastline'
                or w.tags.get('leisure')=='stadium' or w.tags.get('highway')=='trunk'): return
        try:
            a=w.nodes[0].location
            if not (114.17<a.lon<114.235 and 22.274<a.lat<22.35): return
            x,y=project.transform([q.lon for q in w.nodes],[q.lat for q in w.nodes])
            coords=np.stack((np.array(x)-835000,np.array(y)-817000),axis=1)
        except (osmium.InvalidLocationError,IndexError): return
        name=w.tags.get('name:en',w.tags.get('name',''))
        if w.is_closed():
            p=Polygon(coords)
            c=p.centroid
            if not ((p.area>4200 and 2100<c.x<5500 and 1250<c.y<4500) or 'Cross-Harbour' in name or 'Cross Harbour' in name
                    or (abs(c.x-1650)<75 and 750<c.y<1120) or (abs(c.x-1890)<80 and -1000<c.y<-700)):return
            edges=np.array(p.minimum_rotated_rectangle.exterior.coords)
            lengths=np.linalg.norm(edges[1:]-edges[:-1],axis=1)
            i=lengths.argmax()
            angle=degrees(atan2(*(edges[i+1]-edges[i])[::-1]))
            print("building",w.id,name,w.tags.get('height',''),w.tags.get('building:levels',''),round(c.x),round(c.y),
                  round(lengths.max()),round(lengths.min()),round(angle,1))
            if (c.x>4700 and c.y<1800) or (3100<c.x<3600 and 3150<c.y<3890):
                print("corners",w.id,np.round(list(p.simplify(10).exterior.coords),1).tolist())
        elif (w.tags.get('natural')=='coastline' and 2200<coords[0,0]<5500 and 800<coords[0,1]<3500) or 'Cross-Harbour Tunnel' in name or 'Cross Harbour Tunnel' in name:
            print("line",w.id,name,w.tags.get('tunnel',''),LineString(coords).simplify(8).wkt if len(coords)<3 else np.round(list(LineString(coords).simplify(8).coords),1).tolist())


if __name__=='__main__':
    if 'maps' in sys.argv:
        sheet('HD28-1947',1,(1800,3000,4600,5600))
        sheet('HD25-1963',1,(1800,1600,4600,4800))
        sheet('HE08-1970',2,(1800,1200,5000,4800))
    if 'osm' in sys.argv:
        Survey().apply_file('data/osm/hk.osm.pbf',locations=True,idx='sparse_mem_array')
