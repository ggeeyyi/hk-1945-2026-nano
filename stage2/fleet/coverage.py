"""Check stage 2 moving hulls for occupancy every represented frame. No image output."""
from pathlib import Path
import numpy as np,sys
from types import SimpleNamespace
sys.path[:0]=['.','tools/film']
sys.modules['geometry']=SimpleNamespace(Context=object,direct=None)
sys.modules['look']=SimpleNamespace(material=None)
from stage2.fleet import film
from timing import frame_year

first=np.load('assets/city/first.npy').astype(float)+1900
with np.load('stage2/coast/arrival.npz') as z:
    first.flat[z['flat']]=z['year']
items=list(film.routes())
kind,x,y,a,l,st,end,tint,v=zip(*items)
x,y,a,l,st,end,v=map(np.array,(x,y,np.radians(a),l,st,end,v))
u=np.cos(a); w=np.sin(a)
h=l*.5
b=l*np.where(np.isin(kind,('junk','skiff','launch')),.122,.082)
n=0;issues={};clashes={}
ox=np.concatenate((np.linspace(-1,1,11),np.linspace(1,-1,11),[0.]))
oy=np.concatenate((np.ones(11),-np.ones(11),[0]))
lo=h[:,None]*ox;la=b[:,None]*oy
xx=x[:,None]+lo*u[:,None]-la*w[:,None]
yy=y[:,None]+lo*w[:,None]+la*u[:,None]
i,j=np.triu_indices(len(x),1)
min_d=np.minimum(np.hypot(x[i]-x[j],y[i]-y[j]),np.hypot(x[i]-x[j]+(v[i]*u[i]-v[j]*u[j])*136,y[i]-y[j]+(v[i]*w[i]-v[j]*w[j])*136))
q=min_d<700
i,j=i[q],j[q]
dp=abs(u[i]*u[j]+w[i]*w[j]);cr=abs(u[i]*w[j]-w[i]*u[j])
for f in list(range(361,5461))+list(range(7261,8161)):
    y0=frame_year(f)
    act=(st<=y0)&(y0<end)
    d=v*(f-1)/60
    tx=d*u;ty=d*w
    shore=first[np.rint((yy+ty[:,None]+5500)/4).astype(int),np.rint((xx+tx[:,None]+5500)/4).astype(int)]
    for k in np.where(act&(shore.min(axis=1)<=y0))[0]:
        issues.setdefault(int(k),[f,0])[1]+=1
    dx=(x+tx)[i]-(x+tx)[j];dy=(y+ty)[i]-(y+ty)[j]
    sel=act[i]&act[j]
    for ii,jj in ((i,j),(j,i)):
        sel&=(abs(dx*u[ii]+dy*w[ii])<h[ii]+h[jj]*dp+b[jj]*cr)
        sel&=(abs(-dx*w[ii]+dy*u[ii])<b[ii]+b[jj]*dp+h[jj]*cr)
    for ia,ja in zip(i[sel],j[sel]):
        clashes.setdefault((int(ia),int(ja)),[f,0])[1]+=1
    n+=int(act.sum())
print('total routes',len(items),'active samples',n)
print('last sail',max((q[6],q) for q in items if q[0]=='junk'))
print('land',issues)
print('hull contacts',clashes)
for k in sorted(set(issues)|{j for ij in clashes for j in ij}):
    print(k,items[k])
