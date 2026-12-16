"""Compute oriented inscribed roof rectangles once outside Blender."""
from pathlib import Path
import hashlib
import numpy as np
import shapely as s

HERE=Path(__file__).resolve().parent
INPUT=HERE.parents[1]/'assets/city/data.npz'
d=dict(np.load(INPUT))
o=d['offset']
v=d['xy'].astype(float)
ix=np.repeat(np.arange(len(o)-1), np.diff(o))
rings=s.linearrings(v,indices=ix)
p=s.polygons(rings)
bad=~s.is_valid(p)
print(len(p),"outlines,",int(bad.sum()),"invalid")
p[bad]=s.buffer(p[bad],0)
c=s.get_coordinates(s.point_on_surface(p))
rect=s.get_coordinates(s.oriented_envelope(p)).reshape(-1,5,2)[:,:4]
ab=rect[:,1]-rect[:,0]
ad=rect[:,3]-rect[:,0]
long=np.where((np.linalg.norm(ab,axis=1)>np.linalg.norm(ad,axis=1))[:,None],ab,ad)
width=np.linalg.norm(long,axis=1)
u=long/width[:,None]
lateral=np.stack((-u[:,1],u[:,0]),axis=1)
depth=np.abs(((ab+ad)*lateral).sum(axis=1))
centre=rect.mean(axis=1)
res=np.zeros((len(p),7),'f')
res[:,2:4]=u
res[:,6]=s.area(p)
unfitted=np.arange(len(p))
for scale in (.975,.88,.72,.56,.42,.29,.17,.10):
    ii=unfitted
    mid=centre[ii] if scale>=.56 else c[ii]
    corners=mid[:,None]+(rect[ii]-centre[ii,None])*scale
    inside=s.covers(p[ii],s.polygons(corners))
    k=ii[inside]
    res[k,:2]=mid[inside]
    res[k,4]=width[k]*scale
    res[k,5]=depth[k]*scale
    unfitted=ii[~inside]
    print(scale,len(k),"new,",len(unfitted),"remaining")
assert np.all(np.isfinite(res))
np.save(HERE/'roof.npy',res)
print('source sha256',hashlib.sha256(INPUT.read_bytes()).hexdigest())
