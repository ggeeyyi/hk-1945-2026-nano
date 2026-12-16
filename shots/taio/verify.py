"""No images. Test the 420 projected boat silhouettes and 4 m DEM cut."""
import math
from types import SimpleNamespace
from pathlib import Path
import numpy as np
import model as m

class Probe(SimpleNamespace):
    def __init__(self):
        super().__init__(sea=1.25,shot='taio',visible=lambda a: True)
        self.v=[]
    def box(self,_,p,size,mat,rot=0):
        for i in (-1,1):
            for j in (-1,1):
                for k in (-1,1):
                    a,b=i*size[0]/2,j*size[1]/2
                    self.v.append([p[0]+a*math.cos(rot)-b*math.sin(rot),p[1]+a*math.sin(rot)+b*math.cos(rot),p[2]+k*size[2]*.5])
    def sphere(self,_,p,*args):
        self.v.append(p)
    def cyl(self,_,a,b,*args):
        self.v.extend((a,b))
    def mesh(self,_,v,*args):
        self.v.extend(v)

def verify():
    ctx=Probe()
    ships=[]
    # Capture parameters once so test and model cannot accidentally use different paths.
    real=m.boat
    m.boat=lambda _,*args:ships.append(args)
    try:
        for i in range(420):
            ctx.u=i/419
            m.craft(ctx)
            if i==0:moored=ships[:-1]
            ships[:]=[ships[-1]]
            if i==0:p0=ships[0]
        p1=ships[0]
    finally:m.boat=real
    real(ctx,*p0)
    offsets = np.unique(np.round(np.array(ctx.v)-m.pt(*p0[:2],ctx.sea),5),axis=0)
    dir=np.array([math.sin(p0[2]),-math.cos(p0[2])])
    boat=offsets[:,0:2]@np.array(((m.C,-m.S),(m.S,m.C)))
    keep=boat@dir<3.9
    offsets,boat=offsets[keep],boat[keep]
    extents=[]
    dist=99.
    for i in range(420):
        ctx.u=i/419
        pos=np.array(p0[:2])+ctx.u*(np.array(p1[:2])-p0[:2])
        eye,target,lens=m.camera(ctx)
        e=np.array(eye)
        d=np.array(target)-e
        d=d/np.linalg.norm(d)
        h=np.cross(d,[0,0,1.])
        h/=np.linalg.norm(h)
        up=np.cross(h,d)
        rel=offsets+m.pt(*pos,ctx.sea)-e
        px=rel@h/((rel@d)*36/lens)+.5
        py=rel@up/((rel@d)*20.25/lens)+.5
        box=(px.min(),py.min(),px.max(),py.max())
        if i in (0,210,419):
            print(f'f={6841+i}',np.round(e,3),'ship XY bounds (normalized bottom left)',np.round(box,3))
        extents.append(box)
        dx,dy=(boat+pos).T
        for x,y,angle,length,*rest in moored:
            # Conservative rectangular envelopes of parked boats, expanded to include motor.
            p=(dx-x)*math.cos(angle)+(dy-y)*math.sin(angle)
            q=-(dx-x)*math.sin(angle)+(dy-y)*math.cos(angle)
            dist=min(dist,float(np.hypot(np.maximum(0,abs(p)-length*.175),np.maximum(0,abs(q)-length*.57)).min()))
        dist=min(dist,float(min(dx-np.interp(dy,m.STATIONS,m.LEFT)))-3.05,float(min(np.interp(dy,m.STATIONS,m.RIGHT)-dx))-3.05)
        if i in (0,210,419):
            grid=np.arange(-100,104,4)
            x,y=np.meshgrid(grid+e[0],grid+e[1])
            bed=m.terrain(ctx,x,y,np.full_like(x,11.))
            pp=offsets+m.pt(*pos,ctx.sea)
            a,b=np.round((pp[:,:2]-e[:2])/4+25).astype(int).T
            corners=np.stack([bed[b+j,a+k] for k in (-1,0,1) for j in (-1,0,1)])
            assert corners.max()<ctx.sea-.4
    print('ship envelope min/max',np.round(np.min(extents,0),3),np.round(np.max(extents,0),3))
    print('approx minimum sampled hull clearance in metres to moorings / bank envelope',round(dist,2))
    assert np.min(extents)>.05 and np.max(extents)<.95 and dist>.2

if __name__=='__main__':verify()
