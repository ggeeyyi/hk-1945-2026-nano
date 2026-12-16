"""Recover continuous arrival dates at the centres of the common four metre grid."""
import json, sys
from pathlib import Path
import numpy as np
import shapely as s
import math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from assets.coast.coast import zones

first=np.load(ROOT/'assets/city/first.npy',mmap_mode='r')
j,i=np.nonzero((first>45)&(first<255))
x=(i*4-5500).astype(float)
y=(j*4-5500).astype(float)
annual=1900.+first[j,i].astype(float)
date=np.full(x.shape,np.nan)
counts={}
for p in zones():
    x0,y0,x1,y1=p['mask'].bounds
    m=np.flatnonzero((x>=x0)&(x<=x1)&(y>=y0)&(y<=y1))
    m=m[s.intersects_xy(p['mask'],x[m],y[m])]
    if 'runway' in p:
        a=math.radians(43.85)
        d=(x[m]-2856)*math.cos(a)-(y[m]-3724)*math.sin(a)
        if p['runway']:
            r=(d-2624)/(3580-2624)
        else:
            r=np.maximum((d+550)/(2624+550),s.distance(s.points(x[m],y[m]),p['front'])/3500)
    else:
        r=s.distance(s.points(x[m],y[m]),p['front'])/p['depth']
    # The stage-one survey snapped buffer curves to 12 segments per quadrant.
    # Keep each date within its already validated integer-year bracket.
    t=p['start']+(p['finish']-p['start'])*np.clip(r,0,1)
    date[m]=t
    counts[p['key']]=int(len(m))
miss=~np.isfinite(date)
date[miss]=annual[miss]-.5
delta=np.abs(np.ceil(date)-annual)
date=np.clip(date,annual-.9999,annual)
# The end of a smooth 0.34-year build-up is the dry date. Store only the changed cells.
np.savez_compressed(HERE/'arrival.npz',flat=(j*first.shape[1]+i).astype('i'),year=date.astype('f'))
stats={'source':'assets/coast/coast.py and assets/city/first.npy','cells':len(date),
       'unclassified_used_midyear':int(miss.sum()),'adjusted_to_year_bracket':int((delta!=0).sum()),
       'first':float(date.min()),'last':float(date.max()),'zones':counts}
(HERE/'bake.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats)
