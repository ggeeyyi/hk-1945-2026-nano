"""Extract alignment data from shared OSM PBF, for review only. ODbL 1.0."""
from pathlib import Path
import osmium, json
from pyproj import Transformer

xy=Transformer.from_crs(4326,2326,always_xy=True).transform
rows=[]
f=osmium.FileProcessor('data/osm/hk.osm.pbf').with_locations()
for w in f:
    if not isinstance(w,osmium.osm.Way): continue
    loc=w.nodes[0].location if len(w.nodes)>1 else None
    if loc is None or not loc.valid(): continue
    a,b=loc.lon,loc.lat
    if not (113.82<a<114.09 and 22.26<b<22.37): continue
    tags=dict(w.tags)
    name=tags.get('name:en','')+' '+tags.get('name','')
    if a>114.04 and b>22.335:
        if not (tags.get('bridge:support') or tags.get('man_made') in ('bridge','pier','tower') or tags.get('natural')=='coastline' or tags.get('highway') in ('motorway','motorway_link') or tags.get('railway')=='subway' or tags.get('tower:type') or 'Tower' in name or 'Tsing Ma Bridge' in name or 'Kap Shui Mun Bridge' in name or 'Viewing' in name): continue
    elif a<113.97 and b<22.35:
        if not (tags.get('aeroway') in ('runway','terminal','aerodrome') or tags.get('natural')=='coastline' or (tags.get('highway')=='motorway' and ('HZMB' in name or 'Zhuhai' in name or '港珠澳' in name))): continue
    else: continue
    coords=[[round(t,2) for t in xy(n.lon,n.lat)] for n in w.nodes if n.location.valid()]
    rows.append([w.id,tags,coords])
Path('data/tsing/evidence.json').write_text(json.dumps(rows,ensure_ascii=False))
print(len(rows))
