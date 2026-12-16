"""Recover closed islands plus the mainland coastline from the shared extract."""
import os
os.environ['OSMIUM_POOL_THREADS']='1'
import osmium
import shapely as s
from pathlib import Path
from pyproj import Transformer
import numpy as np
import sys

p=Path('assets/coast')
joined=p/'merged.wkb'
def extract():
    ways=[]
    borders=[]
    members={m.ref for r in osmium.FileProcessor('data/osm/hk.osm.pbf',osmium.osm.RELATION)
             if r.id==913110 for m in r.members if m.type=='w' and m.role in ['outer','']}
    reader=(osmium.FileProcessor('data/osm/hk.osm.pbf',osm_entity_bits)
            .with_locations('flex_mem')
            .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)))
    for w in reader:
        coast=w.tags.get('natural')=='coastline'
        if not coast and w.id not in members: continue
        xy=[(n.lon,n.lat) for n in w.nodes if n.location.valid()]
        if len(xy)>1:
            if coast: ways.append(s.LineString(xy))
            if w.id in members: borders.append(s.LineString(xy))
    proj=Transformer.from_crs(4326,2326,always_xy=True)
    transform=lambda obj:s.transform(obj,lambda ar:np.column_stack(proj.transform(*ar.T))-[835000,817000])
    result=s.line_merge(transform(s.MultiLineString(ways)))
    print('ways',len(ways),'lines',len(result.geoms),'coords',s.get_num_coordinates(result))
    joined.write_bytes(s.to_wkb(result))
    b=s.line_merge(transform(s.MultiLineString(borders)))
    print('boundary',len(borders),len(members),b.geom_type,b.is_ring)
    ring=max(s.get_parts(b),key=lambda l:l.length)
    assert ring.is_ring
    (p/'boundary.wkb').write_bytes(s.to_wkb(s.Polygon(ring)))

osm_entity_bits=osmium.osm.NODE | osmium.osm.WAY
if __name__=='__main__':
    if not joined.exists() or '--refresh' in sys.argv: extract()
    lines=s.from_wkb(joined.read_bytes())
    opened=[line for line in lines.geoms if not line.is_closed]
    closed=[line for line in lines.geoms if line.is_closed]
    print('closed / open',len(closed),len(opened))
    for line in sorted(opened,key=lambda l:-l.length)[:30]:
        print(round(line.length),np.round(line.coords[0]),np.round(line.coords[-1]),np.round(line.bounds))
    print('largest closed')
    for poly in sorted(map(s.Polygon,closed),key=lambda a:-a.area)[:10]:
        print(round(poly.area/1e6,3),np.round(poly.bounds),poly.is_valid)
    border=s.from_wkb((p/'boundary.wkb').read_bytes())
    mainland=max(opened,key=lambda l:l.length)
    print('junctions',s.distance(s.Point(mainland.coords[0]),border.boundary),s.distance(s.Point(mainland.coords[-1]),border.boundary))
    regions=s.polygonize(s.get_parts(s.union(border.boundary, mainland)))
    print('regions',[(round(r.area/1e6,3),r.contains(s.Point(0,5000))) for r in regions.geoms if r.area>5000])
    land=next(r for r in regions.geoms if r.contains(s.Point(0,5000)))
    assert land.area<1000e6 and land.area>600e6
    geoms=[land]+[s.Polygon(l) for l in closed if s.Polygon(l).area>=10 and border.intersects(l)]
    g=s.union_all(geoms)
    print('islands',len(g.geoms),g.area/1e6,g.bounds)
    assert g.is_valid
    (p/'current.wkb').write_bytes(s.to_wkb(g))
