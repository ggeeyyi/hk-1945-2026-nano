"""Estimate pre-redevelopment terraces only in the 1945 Peak view (F-20).
Never change an ID, existence interval, modern/tower geometry or registered height.
The old Z used an elevated podium. Read the actual grid of the evaluated opening
terrain, including the harbour edge. No modern changes to that terrain are baked.
"""
import csv, math
from pathlib import Path
import numpy as np
import shapely as sh
p=Path('stage3/fix')
d=dict(np.load('assets/city/data.npz'))
roof=np.load('stage2/urban/roof.npy')
xyz=np.load(p/'before/terrain.npz')['xyz']
w=np.flatnonzero(xyz[:,1]!=xyz[0,1])[0]
xyz=xyz.reshape(-1,w,3)
X,Y=xyz[0,:,0],xyz[:,0,1]
def height(q):
    x,y=q.T
    i=np.searchsorted(X,x)-1;j=np.searchsorted(Y,y)-1
    u=(x-X[i])/(X[i+1]-X[i]);v=(y-Y[j])/(Y[j+1]-Y[j])
    z=xyz[:,:,2]
    # Use both triangulations. Where a diagonal sits over a sharp ridge, the
    # smaller value prevents a high blank foundation appearing on the near side.
    a,b,c,e=z[j,i],z[j,i+1],z[j+1,i],z[j+1,i+1]
    return a+u*(b-a)+v*(c-a)+np.minimum((e+a-b-c)*np.minimum(u,v),(e+a-b-c)*np.maximum(u+v-1,0))
def sample(xy):
    n=np.maximum(1,np.ceil(np.linalg.norm(np.roll(xy,-1,axis=0)-xy,axis=1)/1.6).astype(int))
    own=np.repeat(np.arange(len(n)),n);t=(np.arange(len(own))-(n.cumsum()-n)[own])/n[own]
    points=xy[own]+(xy[(own+1)%len(xy)]-xy[own])*t[:,None]
    return height(points)
x,y=d['x']+1830.42,d['y']+1521.283
fwd=.84989*x+.52696*y
vis=(fwd>90)&(abs(.52696*x-.84989*y)<.736*fwd+55)&(417-d['z']-d['h']<.66*fwd+55)
old=np.flatnonzero(vis&(d['kind']==1)&(d['start']==1945)&(d['y']<-300)&(fwd<2250))
o=d['offset'];adjusted=[];bounds=[];vertices=[];records=[]
forced=[51629,51645,51565,51593,50979,50791,50785,52116]
original_height=dict(zip(d['ix'][d['kind']==0],d['h'][d['kind']==0]))
def near_rect(ring,building_height):
    # Pick a long, narrow, street-facing terrace *inside* the parcel. A cross
    # usually has a much larger side-to-side arm than its inscribed square.
    poly=sh.Polygon(ring).buffer(0)
    edges=np.roll(ring,-1,axis=0)-ring
    norms=np.linalg.norm(edges,axis=1)
    ax=edges[norms.argmax()]/norms.max()
    rot=np.stack([ax,[-ax[1],ax[0]]])
    center=np.array(poly.centroid.coords[0])
    local=(ring-center)@rot.T
    lo,hi=local.min(axis=0),local.max(axis=0)
    candidates=np.array([center,np.array(poly.representative_point().coords[0]),(hi+lo)*.5@rot+center])
    dirs=rot[[0,1]]
    # Where the ground rises rapidly, orient the substitute parallel to
    # the contours. Reject any alternative which pierces the roof.
    def slope_at(c):
        x1,x2,y1,y2=height(c+np.array([[4,0],[-4,0],[0,4],[0,-4]]))
        grad=np.array([x1-x2,y1-y2])
        return np.array([-grad[1],grad[0]])/max(np.linalg.norm(grad),1.e-5)
    contour=slope_at(center)
    if np.linalg.norm(contour)>.95:dirs=np.vstack([dirs,contour])
    sizes=np.array([(L,D) for L in (32,28,24,21,18,15,12,9,7,5) for D in (13,11.5,10,8,6.5,5,4) if D<=L])
    corners=np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])
    opt=[]
    for r,axis in enumerate(dirs):
        gr=np.array([axis,[-axis[1],axis[0]]])
        rings=(sizes[:,None,:]*corners[None])@gr
        # Also try shifted centres. All corners and edges must be inside.
        c=np.vstack([candidates,center+np.array([[0,-2],[0,2],[-2,0],[2,0]])@gr])
        coords=(rings[None]+c[:,None,None]).reshape(-1,4,2)
        allowed=np.flatnonzero(sh.covers(poly,sh.polygons(coords)))
        if not len(allowed):continue
        dims=sizes[allowed%len(sizes)]
        xy=coords[allowed]
        samples=np.concatenate([xy,.5*(xy+np.roll(xy,-1,axis=1)),xy.mean(axis=1,keepdims=True)],axis=1)
        q=height((xy.mean(axis=1,keepdims=True)*.13+samples*.87).reshape(-1,2)).reshape(len(allowed),-1)
        slope=np.maximum(0.,np.ptp(q,axis=1)-min(3.2,building_height*.33))
        values=dims[:,0]*dims[:,1]*(1.-.06*(dims[:,1]<6.5))/(1.+.31*slope**2)
        if r==2:values*=.66
        j=values.argmax()
        opt.append((values[j],coords[allowed[j]],axis,dims[j]))
    if not opt:return None
    _,pts,ax,dims=max(opt,key=lambda k:k[0])
    return pts, np.r_[pts.mean(axis=0),ax,dims*.96,np.prod(dims)]
for idx in old:
    k=d['ix'][idx]
    C=np.array([d['x'][idx],d['y'][idx]])
    v=d['xy'][o[k]:o[k+1]]
    ring=C+(v-C)*.87
    poly=sh.Polygon(ring).buffer(0)
    elev=sample(ring)
    z=float(d['z'][idx])
    interior=poly.area/max(1.,poly.convex_hull.area)
    mx=(z-elev.min())
    oldlow=np.quantile(elev,.10)
    over=mx>3.0
    e=np.roll(v,-1,axis=0)-v
    nxt=np.roll(e,-1,axis=0)
    inset=np.count_nonzero(e[:,0]*nxt[:,1]-e[:,1]*nxt[:,0]<-.25)
    cross=(len(v)>=10 and inset>=4 and interior<.85 and poly.area>65 and original_height.get(k,0)>37.)
    # Unlike vegetation, a modern podium or cross should never survive in
    # either of the earlier estimates on that parcel.
    if not (cross or over or idx in forced):continue
    replace=cross or (over and np.ptp(elev)>d['h'][idx]-2.1) or idx in forced[:5]+[50785]
    repl=near_rect(v,float(d['h'][idx])) if replace else None
    if repl is not None:
        v,info=repl
        C=v.mean(axis=0)
        ring=C+(v-C)*.87
        elev=sample(ring)
    else:
        info=roof[k]
    # Keep the plinth below a single storey's height even on a steep site.
    newbase=max(2.0,min(np.quantile(elev,.21),elev.min()+1.20))
    if repl is not None:
        for attempt in range(4):
            if elev.max()-newbase<d['h'][idx]-2.0:break
            v=C+(v-C)*.87
            info[4:6]*=.87
            info[6]*=.87**2
            elev=sample(C+(v-C)*.87)
            newbase=max(2.0,min(np.quantile(elev,.21),elev.min()+1.20))
    if elev.min()<2.0:continue
    if not over and abs(z-newbase)<1.2 and z+d['h'][idx]-elev.max()>2.5:newbase=min(z,newbase)
    low=min(newbase,elev.min())-1.65
    records.append((int(k),*C,newbase,low))
    vertices.append(v)
    adjusted.append(info)
    bounds.append(dict(index=int(idx),source_ring=int(k),corrected_shape=int(repl is not None),
                       solidity=round(interior,3),before_z=round(z,2),before_gap=round(mx,2),
                       base=round(newbase,2),grade_min=round(elev.min(),2),grade_max=round(elev.max(),2),
                       new_gap=round(newbase-elev.min(),2),h=round(float(d['h'][idx]),2)))
assert len(records)==len(set(r[0] for r in records))
assert all(k in [b['index'] for b in bounds] for k in forced)
print('of',len(old),'considered',len(records),'changed',sum(b['corrected_shape'] for b in bounds),'outlines')
for b in bounds:
    if b['index'] in forced:print(b)
with (p/'grounding.csv').open('w') as fd:
    w=csv.DictWriter(fd,fieldnames=list(bounds[0]));w.writeheader();w.writerows(bounds)
np.savez('stage3/urban/terraces.npz',keys=np.array(records)[:,0].astype('i'),
         values=np.array(records)[:,1:].astype('f'), xy=np.concatenate(vertices).astype('f'),
         offset=np.r_[0,np.cumsum(list(map(len,vertices)))].astype('i'),roof=np.array(adjusted,dtype='f'))
