"""Measure OSM outlines once. Run by the project's Python, not Blender."""
import csv
import math
import os
from pathlib import Path
import sys

os.environ.setdefault('OSMIUM_POOL_THREADS', '1')
from pyproj import Transformer
import osmium
from shapely.geometry import Polygon

to_xy = Transformer.from_crs(4326, 2326, always_xy=True).transform
to_ll = Transformer.from_crs(2326, 4326, always_xy=True).transform


class Survey(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.rows = []

    def way(self, w):
        t = w.tags
        if not any(k in t for k in ('building', 'building:part', 'attraction', 'man_made')):
            return
        if len(w.nodes)<4 or not w.nodes[0].location.valid():
            return
        x,y=w.nodes[0].lon,w.nodes[0].lat
        if not (114.148<x<114.165 and 22.274<y<22.291):
            return
        if not all(p.location.valid() for p in w.nodes):
            return
        poly = Polygon([to_xy(p.lon,p.lat) for p in w.nodes])
        if poly.area<80:
            return
        r = poly.minimum_rotated_rectangle
        x,y = r.centroid.xy
        ll = to_ll(x[0],y[0])
        v = list(r.exterior.coords)
        angle = (math.degrees(math.atan2(v[1][1]-v[0][1],v[1][0]-v[0][0])) + 180) % 180
        width, depth = math.dist(v[0],v[1]),math.dist(v[1],v[2])
        if 45<=angle<135:
            angle -= 90
            width,depth=depth,width
        elif angle>=135:
            angle-=180
        self.rows.append([w.id,t.get('name:en',t.get('name','')), *(round(p,7) for p in ll), round(width,1),round(depth,1),round(angle,2),t.get('height',''),t.get('start_date',''),t.get('building:levels',''), t.get('building',''), t.get('building:part',''), t.get('attraction',''), t.get('man_made',''),t.get('wikidata',''), t.get('ele',''),t.get('min_height',''),';'.join(f'{a-x[0]:.1f} {b-y[0]:.1f}' for a,b in poly.simplify(.8).exterior.coords)])


if __name__=='__main__':
    h=Survey()
    h.apply_file(sys.argv[1] if len(sys.argv)>1 else 'data/osm/hk.osm.pbf', locations=True)
    with Path('data/central/footprints.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('way,name,lon,lat,w,d,angle,height,start_date,levels,bld,part,attr,manmade,wikidata,ele,min_height,xy'.split(','))
        w.writerows(sorted(h.rows))
    print(len(h.rows),'Central survey outlines. © OpenStreetMap contributors, ODbL 1.0.')
