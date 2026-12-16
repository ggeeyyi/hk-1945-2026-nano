"""Audit shoreline contacts, projected footprint area and parcel encroachments."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,'assets/coast')
import coast
import json,math
from collections import defaultdict
import shapely as s
from pyproj import Transformer
project=Transformer.from_crs(4326,2326,always_xy=True).transform
items=json.loads(Path('assets/central/geometry.json').read_text())
def xy(p):
    lon,lat=project(p['lon'],p['lat'])
    return lon-835000,lat-817000
def poly(p,kind):
    x,y=xy(p)
    a=math.radians(p['ang'])
    c,d=math.cos(a),math.sin(a)
    w,h=p['w']/2,p['d']/2
    ring=p.get('poly') or [(-w,-h),(w,-h),(w,h),(-w,h)]
    def shape(r):
        return s.Polygon([(x+u*c-v*d,y+u*d+v*c) for u,v in r])
    g=shape(ring)
    if kind=='queen0':g=g.union(shape([(-4.5,-47.5),(4.5,-47.5),(4.5,-26.5),(-4.5,-26.5)]))
    if kind=='queen':g=g.union(shape([(-19.5,-18.5),(19.5,-18.5),(19.5,-9.5),(-19.5,-9.5)]))
    return g
geoms={i['kind']:s.union_all([poly(p,i['kind']) for p in i['parts']]) for i in items}
for i in items:
    for j in items:
        if i['kind']>=j['kind'] or i['start']>=(j['end'] or 2050) or j['start']>=(i['end'] or 2050):continue
        if 'base' in i['kind']+j['kind']:continue
        g,k=geoms[i['kind']],geoms[j['kind']]
        overlap=g.intersection(k).area/min(g.area,k.area)
        if overlap>.01:print('overlap',i['kind'],j['kind'],round(overlap,3))
starts=sorted({max(1945,i['start']) for i in items})
results=[]
for y in starts:
    land=coast.land(y)
    area=s.intersection(land,s.box(-1800,-2100,0,-200))
    for i in items:
        if max(1945,i['start'])!=y:continue
        g=geoms[i['kind']]
        a=round(g.intersection(area).area/g.area,4)
        distance=round(g.distance(area),2)
        if a<.99:print(y,i['kind'],'land_fraction',a,'gap',distance,'centre',tuple(round(t,1) for t in xy(i['parts'][0])))
        results.append(dict(year=y,id=i['id'],land_fraction=a,gap=distance))
Path('assets/central/shore.json').write_text(json.dumps(results,indent=1))
