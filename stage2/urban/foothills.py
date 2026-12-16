"""Lion Rock middle distance. Run after landscape.make, once per fixed-year shot.

Terrain and parcel footprints: assets/terrain and assets/city, HKSAR open data.
2026 ground road mask: assets/osm/roads.npy © OpenStreetMap contributors, ODbL.
See assets/{city,osm}/SOURCES.md. All individual trees, scrub, retaining walls,
and local planting density are estimated, not surveyed. No new road geometry.
"""
import bpy
import numpy as np
from geometry import ROOT, direct, BOX
from look import material, G
from stage2.lion.film import _material, _colored


def ground():
    # Sample the shared adaptive mesh itself, including its long-distance resampling.
    me=bpy.data.objects['HK terrain'].data
    p=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',p.ravel())
    count=int(np.flatnonzero(p[:,1]>p[0,1])[0])
    p=p.reshape(-1,count,3)
    X,Y,Z=p[0,:,0],p[:,0,1],p[:,:,2]
    def height(x,y):
        i=np.searchsorted(X,x)-1
        j=np.searchsorted(Y,y)-1
        u=(x-X[i])/(X[i+1]-X[i])
        v=(y-Y[j])/(Y[j+1]-Y[j])
        return (1-v)*((1-u)*Z[j,i]+u*Z[j,i+1])+v*((1-u)*Z[j+1,i]+u*Z[j+1,i+1])
    return height


def blocks(ctx,height,modern):
    # Conservative footprint bounds on a 3 m grid keep planting out of tower cores.
    with np.load(ROOT/'assets/city/data.npz') as archive:
        a=dict(archive)
    ix=np.where((a['start']<=ctx.year)&(ctx.year<a['end'])&
                (a['x']>-600)&(a['x']<6250)&(a['y']>2740)&(a['y']<6900))[0]
    k=a['ix'][ix];o=a['offset']
    xy=a['xy']
    def cell(p):
        return np.clip(np.floor((p-[-1000,2400])/3).astype('i'),0,[2598,1598])
    lo,hi=[cell(fn.reduceat(xy,o[:-1],axis=0)[k]+pad)
           for fn,pad in [(np.minimum,-1.2),(np.maximum,1.2)]]
    grid=np.zeros((1600,2600),'i')
    for i,j,inc in [(lo[:,0],lo[:,1],1),(lo[:,0],hi[:,1]+1,-1),
                    (hi[:,0]+1,lo[:,1],-1),(hi[:,0]+1,hi[:,1]+1,1)]:
        np.add.at(grid,(j,i),inc)
    for axis in (0,1):np.cumsum(grid,axis=axis,out=grid)
    def occupied(x,y):
        i,j=cell(np.column_stack((x,y))).T
        return grid[j,i]>0
    if not modern:return occupied,0

    # On steep cuts add a battered granite footwall parallel to the actual parcel.
    n=o[k+1]-o[k]
    own=np.repeat(np.arange(len(k)),n)
    base=n.cumsum()-n
    vi=o[k[own]]+np.arange(len(own))-base[own]
    vj=vi+1;vj[base+n-1]=vi[base]
    p,q=xy[vi],xy[vj]
    span=np.linalg.norm(q-p,axis=1)
    tangent=(q-p)/np.maximum(.01,span[:,None])
    outward=np.c_[tangent[:,1],-tangent[:,0]]
    mid=(p+q)*.5+outward*1.55
    z=height(*mid.T)
    dz=a['z'][ix[own]]-z
    ids=np.flatnonzero((span>6)&(dz>1.3)&(dz<16)&(z>18)&(mid[:,1]>4050))
    if len(ids):
        u=tangent[ids];r=outward[ids]
        s=span[ids,None]*np.array([-.5,.5,.5,-.5])
        ring=mid[ids,None]+s[:,:,None]*u[:,None,:]
        v=np.empty((len(ids),8,3),'f')
        v[:,:4,:2]=ring+r[:,None,:]*np.array([1.35,1.35,-1.45,-1.45])[None,:,None]
        v[:,4:,:2]=ring+r[:,None,:]*np.array([.52,.52,-1.45,-1.45])[None,:,None]
        v[:,:4,2]=np.minimum(height(*ring.transpose(2,0,1)),z[ids,None])-1.4
        v[:,4:,2]=z[ids,None]+dz[ids,None]+.22
        faces=np.array(BOX)[None]+np.arange(len(ids))[:,None,None]*8
        direct('Lion Rock · estimated slope retaining walls',v,faces,4,[material(ctx,'#777268')])
    return occupied,len(ids)


def build(ctx):
    if ctx.shot!='lion':return
    modern=ctx.year>=2026
    rng=np.random.default_rng(73071)
    height=ground()
    occupied,walls=blocks(ctx,height,modern)
    # Jittered centres and varying crown widths soften the edge of connected stands.
    step=6.7 if modern else 8.7
    x,y=np.meshgrid(np.arange(-300,6050,step),np.arange(3080,6460,step))
    x=x.ravel()+rng.uniform(-.5,.5,x.size)*step
    y=y.ravel()+rng.uniform(-.5,.5,y.size)*step
    dx=x-2050;dy=6750-y
    dist=np.hypot(dx,dy)
    ok=(np.abs(.97*dx-.242*dy)<.79*(.242*dx+.97*dy)+100)
    x,y,dist=x[ok],y[ok],dist[ok]
    z=height(x,y)
    steep=np.hypot(height(x+5,y)-height(x-5,y),height(x,y+5)-height(x,y-5))/10.
    ok=(z>24)&(z<395)&(steep<1.12)&(~occupied(x,y))
    roadside=np.zeros_like(ok)
    if modern:
        roads=np.load(ROOT/'assets/osm/roads.npy',mmap_mode='r')
        i=np.rint((x+5500)/2).astype('i');j=np.rint((y+5500)/2).astype('i')
        ok&=roads[j,i]==0
        for a,b in ((4,0),(-4,0),(0,4),(0,-4)):
            roadside|=roads[j+b,i+a]>0
    shade=.47*np.sin(.036*x+.019*y)+.40*np.sin(.044*y-.017*x)+.22*np.cos(.086*y+.12*x)
    density=np.clip((z-36)/68,.15,1)*np.clip((400-z)/105,.17,1)
    density*=np.clip(1-(dist-1700)/3000,.21,1)
    chance=np.where(roadside,.45,density*np.clip(.86+shade*.63,.08,1))
    ok&=rng.random(len(x))<chance*(1 if modern else .12)
    x,y,z,side=x[ok],y[ok],z[ok],roadside[ok]
    n=len(x)
    # Rounded clusters use a submerged centre root, uneven skirt and offset crown.
    rad=rng.uniform(3.1,7.0,n)*np.where(side,.57,1.)*(1 if modern else .45)
    h=rad*rng.uniform(1.24,2.1,n)*(1 if modern else .58)
    v=np.empty((n,7,3),'f')
    theta=rng.random((n,1))*6.28+np.arange(5)[None]*np.pi*.4
    r=rad[:,None]*rng.uniform(.76,1.23,(n,5))
    v[:,:5,0]=x[:,None]+np.cos(theta)*r
    v[:,:5,1]=y[:,None]+np.sin(theta)*r
    v[:,:5,2]=z[:,None]+h[:,None]*rng.uniform(.46,.85,(n,5))
    v[:,5]=np.c_[x,y,z-2.2]
    v[:,6]=np.c_[x+rad*rng.uniform(-.39,.39,n),y+rad*rng.uniform(-.39,.39,n),z+h]
    f=np.array([(i,(i+1)%5,6) for i in range(5)]+[((i+1)%5,i,5) for i in range(5)])
    col=np.array([[.115,.198,.104],[.137,.213,.125],[.215,.274,.127],[.17,.24,.135],[.26,.301,.14]]
                 if modern else [[.39,.36,.176],[.34,.33,.171],[.44,.39,.22],[.28,.31,.136],[.34,.29,.15]])
    c=col[rng.integers(0,len(col),n)][:,None,:]*rng.uniform(.77,1.19,(n,7,1))
    c[:,5]*=.43;c[:,6]*=1.24
    mat=_material(ctx,'Lion Rock · foothills broadleaf and scrub',True)
    g=G(mat)
    p=g.t.nodes.get('Principled BSDF')
    grain=g.noise(g.node('NewGeometry').outputs['Position'],.89,3,.72)
    bump=g.node('Bump')
    bump.inputs['Strength'].default_value=.52
    bump.inputs['Distance'].default_value=.32
    g.feed(grain,bump.inputs['Height'])
    g.feed(bump.outputs['Normal'],p.inputs['Normal'])
    faces=_colored('Lion Rock · estimated foothill planting',v,f,mat,c,smooth=True)
    ctx.stats.update(foothill_walls=walls,foothill_crowns=n,foothill_roadside=int(side.sum()),
                     foothill_faces=faces+walls*6)
    print('FOOTHILLS',int(ctx.year),n,'crowns',int(side.sum()),'roadside',walls,'walls',faces+walls*6,'faces',flush=True)
