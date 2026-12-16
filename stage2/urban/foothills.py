# HKSAR terrain and parcels. Road mask © OpenStreetMap contributors, ODbL.
# Retaining walls and planting are estimates.
import bpy
import numpy as np
from numpy import arange,clip,hypot,where
from geometry import ROOT,direct,BOX
from look import material,G
from .film import parcels
from stage2.lion.film import _material,_colored,_node
from stage3.urban.film import expand,successors,normal

def ground():
    verts=bpy.data.objects['HK terrain'].data.vertices
    p=np.empty((len(verts),3),'f')
    verts.foreach_get('co',p.ravel())
    p=p.reshape(-1,np.argmax(p[:,1]>p[0,1]),3)
    z=p[:,:,2]
    def cell(axis,x):
        i=axis.searchsorted(x)-1
        return i,(x-axis[i])/(axis[i+1]-axis[i])
    def height(x,y):
        i,u=cell(p[0,:,0],x)
        j,v=cell(p[:,0,1],y)
        def row(k):return (1-u)*z[k,i]+u*z[k,i+1]
        return (1-v)*row(j)+v*row(j+1)
    return height

def blocks(ctx,height,modern):
    d,keep=parcels(ctx)
    x,y=d['x'],d['y']
    ix=keep&(x>-600)&(x<6250)&(y>2740)&(y<6900)
    k,o,xy,z0=d['ix'][ix],d['offset'],d['xy'],d['z'][ix]
    def cell(p):
        return clip(((p-[-1000,2400])/3).astype(int),0,[2598,1598])
    def bounds(fn,pad):
        return cell(fn.reduceat(xy,o[:-1])[k]+pad)
    grid=np.zeros((1600,2600),bool)
    for (a,b),(r,t) in zip(bounds(np.minimum,-1.2),bounds(np.maximum,1.2)):
        grid[b:t+1,a:r+1]=True
    def occupied(x,y):
        i,j=cell(np.c_[x,y]).T
        return grid[j,i]
    if not modern:return occupied,0

    n=o[k+1]-o[k]
    start,owner,pos=expand(n)
    p=xy[o[k[owner]]+pos]
    q=p[successors(n,start)]
    span=np.linalg.norm(q-p,axis=1)
    u=(q-p)/np.maximum(.01,span[:,None])
    out=-normal(u)
    mid=(p+q)*.5+out*1.55
    z=height(*mid.T)
    dz=z0[owner]-z
    i=np.flatnonzero((span>6)&(dz>1.3)&(dz<16)&(z>18)&(mid[:,1]>4050))
    m=len(i)
    if m:
        ring=mid[i,None]+u[i,None]*(span[i,None]*[-.5,.5,.5,-.5])[:,:,None]
        v=np.empty((m,8,3),'f')
        for j,w in ((0,1.35),(4,.52)):
            v[:,j:j+4,:2]=ring+out[i,None]*np.array([w,w,-1.45,-1.45])[:,None]
        v[:,:4,2]=np.minimum(height(*ring.transpose(2,0,1)),z[i,None])-1.4
        v[:,4:,2]=(z[i]+dz[i]+.22)[:,None]
        direct('Lion Rock · estimated slope retaining walls',v,arange(m)[:,None,None]*8+BOX,4,[material(ctx,'#777268')])
    return occupied,m

def build(ctx):
    if ctx.shot!='lion':return
    modern=ctx.year>=2026
    rng=np.random.default_rng(73071)
    U=rng.uniform
    height=ground()
    occupied,walls=blocks(ctx,height,modern)
    step=6.7 if modern else 8.7
    x,y=(a.ravel()+U(-.5,.5,a.size)*step for a in np.meshgrid(arange(-300,6050,step),arange(3080,6460,step)))
    dx,dy=x-2050,6750-y
    ok=abs(.97*dx-.242*dy)<.79*(.242*dx+.97*dy)+100
    x,y,dist=x[ok],y[ok],hypot(dx[ok],dy[ok])
    z=height(x,y)
    steep=hypot(height(x+5,y)-height(x-5,y),height(x,y+5)-height(x,y-5))/10
    ok=(z>24)&(z<395)&(steep<1.12)&~occupied(x,y)
    side=np.zeros_like(ok)
    if modern:
        roads=np.load(ROOT/'assets/osm/roads.npy','r')
        i,j=np.rint((np.array([x,y])+5500)/2).astype(int)
        ok&=roads[j,i]==0
        for d in (-4,4):side|=(roads[j+d,i]>0)|(roads[j,i+d]>0)
    shade=.47*np.sin(.036*x+.019*y)+.4*np.sin(.044*y-.017*x)+.22*np.cos(.086*y+.12*x)
    density=clip((z-36)/68,.15,1)*clip((400-z)/105,.17,1)*clip(1-(dist-1700)/3000,.21,1)
    chance=where(side,.45,density*clip(.86+shade*.63,.08,1))
    ok&=rng.random(len(x))<chance*(1 if modern else .12)
    x,y,z,side=(a[ok] for a in (x,y,z,side))
    n=len(x)
    rad=U(3.1,7,n)*where(side,.57,1)*(1 if modern else .45)
    h=rad*U(1.24,2.1,n)*(1 if modern else .58)
    theta=rng.random((n,1))*6.28+arange(5)*np.pi*.4
    r=rad[:,None]*U(.76,1.23,(n,5))
    v=np.empty((n,7,3),'f')
    v[:,:5]=np.dstack((x[:,None]+np.cos(theta)*r,y[:,None]+np.sin(theta)*r,
                       z[:,None]+h[:,None]*U(.46,.85,(n,5))))
    v[:,5]=np.c_[x,y,z-2.2]
    v[:,6,:2]=np.c_[x,y]+rad[:,None]*U(-.39,.39,(2,n)).T
    v[:,6,2]=z+h
    f=[(i,(i+1)%5,6) for i in range(5)]
    f+=[(j,i,5) for i,j,_ in f]
    colors=np.array([[115,198,104],[137,213,125],[215,274,127],[170,240,135],[260,301,140]]
                    if modern else [[390,360,176],[340,330,171],[440,390,220],[280,310,136],[340,290,150]])/1000
    c=colors[rng.integers(5,size=n),None]*U(.77,1.19,(n,7,1))
    c[:,5]*=.43
    c[:,6]*=1.24
    mat=_material(ctx,'Lion Rock · foothills broadleaf and scrub',True)
    g=G(mat)
    grain=g.noise(g.node('NewGeometry').outputs['Position'],.89,3,.72)
    bump=_node(g,'Bump',Strength=.52,Distance=.32,Height=grain)
    g.feed(bump.outputs[0],g.t.nodes['Principled BSDF'].inputs['Normal'])
    faces=_colored('Lion Rock · estimated foothill planting',v,f,mat,c,True)+walls*6
    roadside=int(side.sum())
    ctx.stats.update(foothill_walls=walls,foothill_crowns=n,foothill_roadside=roadside,foothill_faces=faces)
    print('FOOTHILLS',int(ctx.year),n,'crowns',roadside,'roadside',walls,'walls',faces,'faces',flush=True)
