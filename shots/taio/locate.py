"""Clip the shared OSM PBF to Sun Ki ribbon. Coordinates relative to HK80 804000,813000."""
from pathlib import Path
import json
import os
os.environ['OSMIUM_POOL_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
import osmium
from pyproj import Transformer

project = Transformer.from_crs(4326,2326,always_xy=True)
target = Path(__file__).with_name('canal.json')


def clip():
    records = []
    p = next(Path('data/osm').glob('*.pbf'))
    ways = osmium.FileProcessor(p).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
    for w in ways:
        n = w.nodes[0]
        if not (n.location.valid() and 113.854 < n.lon < 113.870 and 22.251 < n.lat < 22.262):
            continue
        points = [project.transform(n.lon,n.lat) for n in w.nodes if n.location.valid()]
        if not any(803735 < x < 804100 and 812975 < y < 813355 for x,y in points):
            continue
        tags = {k:w.tags[k] for k in ('bridge','name:en','name','building','height','building:levels','start_date','waterway','natural','highway','man_made') if k in w.tags}
        if tags:
            records.append([w.id,tags,[[round(x-804000,2),round(y-813000,2)] for x,y in points]])
    target.write_text(json.dumps(records,ensure_ascii=False))


if __name__=='__main__':
    clip()
    records = json.loads(target.read_text())
    print('Ways, buildings',len(records),sum('building' in tags for i,tags,P in records))
    for i,tags,P in records:
        if ('bridge' in tags or 'waterway' in tags or tags.get('natural')=='coastline' or ('highway' in tags and 'name' in tags)):
            print(i,tags,len(P),[v for v in P if -240<v[0]<60 and -10<v[1]<320][:20])
