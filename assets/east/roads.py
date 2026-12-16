"""Extract only relevant OSM paths for the Central–Wan Chai Bypass. © OpenStreetMap contributors, ODbL 1.0."""
from pathlib import Path
import os,json
os.environ['OSMIUM_POOL_THREADS']='1'
import osmium as osm
import pyproj
from shapely import LineString
tr=pyproj.Transformer.from_crs(4326,2326,always_xy=True).transform
class Scan(osm.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.features={}
    def way(self,w):
        name=w.tags.get("name:en",w.tags.get("name",""))
        if not (('Bypass' in name and 'Central' in name) or w.id==27087018):return
        points=[tr(n.lon,n.lat) for n in w.nodes]
        pts=[(round(x-835000,2),round(y-817000,2)) for x,y in points]
        if not (pts and -1900<pts[0][0]<3400 and -1600<pts[0][1]<100):return
        row={k:v for k,v in w.tags if k in ('highway','lanes','bridge','tunnel','name:en','building','building:part','height','layer')}
        row['pts']=list(LineString(pts).simplify(1.4).coords)
        self.features[w.id]=row
scanner=Scan()
scanner.apply_file('data/osm/hk.osm.pbf',locations=True)
Path('assets/east/roads.json').write_text(json.dumps(scanner.features,indent=1))
print('OSM features:',len(scanner.features))
