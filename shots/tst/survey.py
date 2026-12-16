"""Extract the two CSDI outlines, audit harbour local axes, recover camera framing."""
from pathlib import Path
import os,math
os.environ['OSMIUM_POOL_THREADS']='1'
import osmium
from shapely.geometry import LineString,Point,box
from shapely.affinity import translate
from pyproj import Transformer
import pyogrio,numpy as np,json
root=Path('shots/tst')
local=Transformer.from_crs(4326,2326,always_xy=True).transform
geo=Transformer.from_crs(2326,4326,always_xy=True).transform
B=pyogrio.read_dataframe(next(Path("data/age").glob("Building*.gpkg")),layer="Building",bbox=(835310,817040,835710,817320)).set_index("BuildingID")
def pull(k):
    row=B.loc[k]
    p=translate(row.geometry,xoff=-835000,yoff=-817000)
    if p.geom_type=='MultiPolygon':p=max(p.geoms,key=lambda p:p.area)
    c=p.centroid
    print(k,row.BuildingNameEN,row.BaseHeight,row.TopHeight,tuple(round(i,7) for i in geo(c.x+835000,c.y+817000)))
    return [[round(x,2),round(y,2)] for x,y in list(p.simplify(.18).exterior.coords)[:-1]]
shapes={k:pull(v) for k,v in {'tower':1108244403,'pier':1108244376}.items()}
(root/'outlines.json').write_text(json.dumps(shapes))
area=box(317,12,605,277)
reader=(osmium.FileProcessor("data/osm/hk.osm.pbf",osmium.osm.NODE|osmium.osm.WAY)
        .with_locations('flex_mem')
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.KeyFilter('route','natural','man_made','leisure','water','building','highway')))
for w in reader:
    if len(w.nodes)<2 or not w.nodes[0].location.valid():continue
    if not (114.165<w.nodes[0].lon<114.172 and 22.291<w.nodes[0].lat<22.2955) and not w.tags.get('route')=='ferry':continue
    xy=[(n.lon,n.lat) for n in w.nodes if n.location.valid()]
    if len(xy)<2:continue
    g=LineString(np.array(local(*zip(*xy))).T-[835000,817000])
    if not area.intersects(g): continue
    if w.tags.get('highway') and not w.tags.get('bridge') and w.tags.get('highway') not in ('primary','secondary','tertiary'):continue
    if 'building' in w.tags:continue
    q=np.rint(np.array(g.simplify(1.2).coords)).astype(int)
    print(w.id,dict(w.tags),q[:30].tolist())
