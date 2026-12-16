"""Exercise an actual Blender dependency graph and full vertex buffer, without rendering."""
import bpy,sys,math,time,json
from pathlib import Path
sys.dont_write_bytecode=True
root=Path.cwd()
sys.path[:0]=[str(root/'tools/film'),str(root)]
import geometry, landscape
import numpy as np
from stage2.coast.film import prepare
from assets.kaitak import model as airport
from shots.tst import model as tst
from timing import frame_year,peakframe
scene=bpy.context.scene
scene.frame_end=8160
scene.render.fps=60
ctx=geometry.Context(3333,begin=721,end=5040)
x=landscape.axis(-1830.42,-35000,28750,6)
y=landscape.axis(-1521.283,-17000,31000,6)
X,Y=np.meshgrid(x,y)
modern=np.load(root/'assets/city/land.npy',mmap_mode='r')
coarse=np.load(root/'assets/terrain/dem.npz')['z']
xx=(X+35000)/10
yy=(Y+17000)/10
i=np.clip(np.rint(xx).astype('i'),0,6375)
j=np.clip(np.rint(yy).astype('i'),0,4800)
u=np.clip(xx.astype('i'),0,6374)
v=np.clip(yy.astype('i'),0,4799)
dx=(xx-u).astype('f')
dy=(yy-v).astype('f')
z=(1-dy)*((1-dx)*coarse[v,u]+dx*coarse[v,u+1])+dy*((1-dx)*coarse[v+1,u]+dx*coarse[v+1,u+1])
t=time.perf_counter()
Z,bind=prepare(ctx,X,Y,z,modern[j,i]==0,[airport,tst])
selected=np.maximum.reduce([Z[:-1,:-1],Z[1:,:-1],Z[:-1,1:],Z[1:,1:]])>.60
r,c=selected.nonzero()
n=len(x)
p=r*n+c
ob=geometry.direct('Coast.Test',np.stack([X,Y,Z],axis=-1),np.stack([p,p+1,p+n+1,p+n],axis=1),4,[],smooth=True)
bind(ob)
print('Build',time.perf_counter()-t,ctx.stats,X.shape,flush=True)
graph=bpy.context.evaluated_depsgraph_get()
def state(frame):
    base=math.floor(frame)
    ctx.frame=round(frame)
    ctx.year=frame_year(ctx.frame)
    for cb in ctx.callbacks:cb(ctx)
    scene.frame_set(base,subframe=frame-base)
    dep=bpy.context.evaluated_depsgraph_get()
    ob1=ob.evaluated_get(dep)
    o=np.empty(3*X.size,dtype='f')
    ob1.data.vertices.foreach_get('co',o)
    return o.reshape(X.shape+(3,))[...,2].copy()
def height(a,xx,yy):
    i=np.clip(np.searchsorted(x,xx)-1,0,len(x)-2)
    j=np.clip(np.searchsorted(y,yy)-1,0,len(y)-2)
    u=(xx-x[i])/(x[i+1]-x[i])
    v=(yy-y[j])/(y[j+1]-y[j])
    return (1-v)*((1-u)*a[j,i]+u*a[j,i+1])+v*((1-u)*a[j+1,i]+u*a[j+1,i+1])
qx,qy=ctx.xy(114.1618,22.283058)
ang=math.radians(-16)
def queen(a,d):
    return float(height(a,qx-d*math.sin(ang),qy+d*math.cos(ang)))
def airport_h(a,d):
    angle=math.radians(-43.85)
    return float(height(a,2856+d*math.cos(angle),3724+d*math.sin(angle)))
summary=[]
for yr in (1945,1954,1955,1957,1958,1965,1974,1985,1995,2005,2007,2010,2026):
    h=state(peakframe(yr))
    row=[yr,int((h>1.25).sum()),round(queen(h,-18),2),round(queen(h,0),2),round(queen(h,8),2),round(airport_h(h,2300),2),round(airport_h(h,3100),2)]
    print(row,flush=True)
    summary.append(row)
a=state(3230)
b=state(3230.25)
q=state(3231)
d=state(3230)
old=state(721)
clock=float(height(old,512,186.3))
hill=float(height(old,6935.36,1282.87))
hold1=bool(np.array_equal(old,state(1081)))
hold2=bool(np.array_equal(state(4681),state(5040)))
check=dict(stats=ctx.stats,blender=bpy.app.version_string,verts=int(X.size),faces=int(len(p)),
           cols=['year','land_vertices','queen_rear','queen_center','queen_seaward','kai_2300','kai_3100'],
           years=summary,moving_subframe=int((a!=b).sum()),moving_next=int((a!=q).sum()),max_delta_m=float(abs(q-a).max()),
           replay_identical=bool(np.array_equal(d,a)),hold1945=hold1,hold2026=hold2,clock_1945=clock,hill_1945=hill)
print(check)
(root/'stage2/coast/test.json').write_text(json.dumps(check,indent=2))
assert np.array_equal(d,a) and (a!=b).any() and (a!=q).any()
assert hold1 and hold2 and clock>ctx.sea and hill>80
assert all(v[2]>1.25 and v[3]<1.25 and v[4]<1.25 for v in summary if 1954<=v[0]<=2007)
assert all((v[-2]>1.25)==(v[0]>=1958) and (v[-1]>1.25)==(v[0]>=1974) for v in summary)
