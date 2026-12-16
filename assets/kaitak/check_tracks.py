"""Check moving hull pairs of the module every 0.5 s using oriented bounding boxes."""
from types import SimpleNamespace
import numpy as np
import math
import model

def verts(c,x,y,a,l,w):
    u,v=math.cos(math.radians(a)),math.sin(math.radians(a))
    key=round(x-c.speed*(c.frame-1)/60*u),round(y-c.speed*(c.frame-1)/60*v)
    ships.append((x,y,u,v,.5*l,.5*w,*key))

def small(c,x,y,a,l,*args):
    c.speed=1.07
    verts(c,x,y,a,l,.244*l)
def large(c,x,y,a,l,container,*args):
    c.speed=2.2 if container else 1.8
    verts(c,x,y,a,l,.164*l)
model.wooden=small
model.freighter=large
collisions=set()
for frame in list(range(361,5461,30))+list(range(7261,8161,30)):
    c=SimpleNamespace(year=1945+81*min(1,max(0,((frame-1)/60-18)/60)),frame=frame,round=2)
    ships=[]
    model.fleet(c)
    x,y,u,v,a,b,k,l=np.array(ships).T
    dx=x[:,None]-x[None,:]
    dy=y[:,None]-y[None,:]
    dot=np.abs(u[:,None]*u[None,:]+v[:,None]*v[None,:])
    perp=np.abs(-v[:,None]*u[None,:]+u[:,None]*v[None,:])
    near=(np.abs(dx*u[:,None]+dy*v[:,None])<=a[:,None]+a[None,:]*dot+b[None,:]*perp+2)
    near&=np.abs(dy*u[:,None]-dx*v[:,None])<=b[:,None]+b[None,:]*dot+a[None,:]*perp+2
    for i,j in zip(*np.triu(near&near.T,1).nonzero()):
        collisions.add((int(k[i]),int(l[i]),int(k[j]),int(l[j])))
print('Vessel trajectory conflicts incl. 2 m buffer', sorted(collisions))
assert not collisions
