import pyarrow.parquet as p
import shapely as sh
import numpy as np
from collections import Counter
from pathlib import Path
src=Path('assets/osm')
tags=p.read_table(src/'roads_tags.parquet',use_threads=False)
roads=p.read_table(src/'roads.parquet',use_threads=False)
names=np.array([s.split(' ')[0] for s in tags['name'].to_pylist()])
q=sh.from_wkb(roads['geometry'].to_numpy())
m=sh.intersects(q,sh.box(835000-1600,817000-1640,835000+500,817000-450))
m&=np.isin(roads['highway'].to_numpy(),['primary','secondary','tertiary','residential','unclassified','living_street','pedestrian','service','footway','steps'])
for key,values in [('bridge',['','no']),('tunnel',['','no']),('indoor',['','no']),('layer',['','0']),('location',['','surface'])]:
    m&=np.isin(tags[key].to_numpy(),values)
names=np.unique(names[m])
print(len(names),' '.join(names)[:1460])
