"""HE08 x-y transects and checks for local timing edits, no rendering."""
from pathlib import Path
import sys
root=Path.cwd()
sys.path[:0]=[str(root/'stage2/verification'),str(root)]
import numpy as np
from shore import grid
from scipy.ndimage import map_coordinates
dem=np.load(root/'assets/terrain/dem.npz')
x=np.arange(3000.,5400,4)
y=np.arange(1152.,3700,4)
X,Y,A,z,stats=grid(x,y,dict(dem))
field=z(1970)
for x0,y0,u,v in [(3400,3400,0,1),(4936,2008,1,0),(4856,1928,1,0),(4776,1848,1,0)]:
    d=np.arange(-180,181)
    dry=map_coordinates(field,[(y0+d*v-y[0])/4,(x0+d*u-x[0])/4],order=1)>1.25
    print(x0,y0,d[:-1][dry[:-1]&~dry[1:]]+.5)
print('channel (3400,3530)',*[float(map_coordinates(z(k),[[(3530-y[0])/4],[(3400-x[0])/4]],order=1)[0]) for k in (1945,1958,1970,1976,2026)])
for year,l in [(1958,2529),(1974,3390)]:
    c,s=np.cos(np.radians(43.85)),np.sin(np.radians(43.85))
    p=np.arange(150,l)
    for q in (0,99):
        xx=2856+c*p+s*q
        yy=3724-s*p+c*q
        m=(xx>=3000)&(yy<3700)
        h=map_coordinates(z(year),[(yy[m]-y[0])/4,(xx[m]-x[0])/4],order=1)
        print(year,q,h.min(),np.sum(h<1.25))
        assert h.min()>1.25
from types import SimpleNamespace
sys.path.insert(0,str(root/'tools/film'))
sys.modules['geometry']=SimpleNamespace(Context=object,direct=None)
sys.modules['look']=SimpleNamespace(material=None)
from stage2.fleet.film import routes
from timing import frame_year
f=np.arange(721,5041)
t=np.array([frame_year(q) for q in f])
d=1e9
for k,(kind,x0,y0,a,l,st,end,tint,v) in enumerate(routes()):
    elapsed=(f[(t>=max(st,1957))&(t<min(end,1974))]-1)/60
    if not len(elapsed):continue
    dx=x0+v*np.cos(np.radians(a))*elapsed-2856
    dy=y0+v*np.sin(np.radians(a))*elapsed-3724
    u=dx*c-dy*s
    w=dx*s+dy*c
    margin=np.hypot(np.maximum(np.maximum(2624-u,u-3580),0),np.maximum(np.maximum(-130-w,w-144),0)).min()-.52*l
    d=min(d,margin)
print('minimum fleet clearance from revised end bund incl. whole extension, 1957-1974',d)
