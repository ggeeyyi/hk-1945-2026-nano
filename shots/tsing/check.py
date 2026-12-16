"""Headless module and all-frame framing checks. Intentionally never renders."""
from pathlib import Path
import sys,math
import bpy
import numpy as np
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'tools/stage1')]
from geometry import Context
from look import sky
import model

bpy.ops.wm.read_factory_settings(use_empty=True)
for year in (1945,1996.99,1997,1998,2001,2002,2017,2018,2021,2022,2026):
    c=Context(6631,3,year)
    x,y=np.meshgrid(np.arange(-8770,-8480,4),np.arange(6530,7190,4))
    terrain=model.terrain(c,x,y,np.zeros_like(x,dtype='f'))
    assert np.all(np.isfinite(terrain))
    model.build(c)
    n=sum(len(f) for v,f in c.parts.values())
    assert (n==0)==(year<1997)
    assert n<250000
    print('year, polygons',year,n)
sky(c)
c.flush('tsing')
for m in bpy.data.meshes:
    assert not m.validate(verbose=True),m.name
    zeros=sum(f.area<1.e-7 for f in m.polygons)
    assert zeros==0,(m.name,zeros)
print('mesh validation clean',len(bpy.data.meshes))
p=model.Alignment(c,'tmb')
bounds=np.array([[10.,10.],[-10.,-10.]])
for f in range(6421,6841):
    c.frame=f
    c.u=(f-6421)/419
    eye,target,mm=model.camera(c)
    forward=np.array(target)-eye
    forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1])
    right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    pts=np.array([p(st,off,h) for st in (-700,-678,678,700) for h in (5,215) for off in (-28,28)])-eye
    d=pts@forward
    assert d.min()>100
    uv=.5+mm*(pts@np.array([right,up]).T)/d[:,None]/[36,20.25]
    bounds[0]=np.minimum(bounds[0],uv.min(axis=0))
    bounds[1]=np.maximum(bounds[1],uv.max(axis=0))
assert bounds[0].min()>.05 and bounds[1].max()<.95,bounds
print('Towers in horizontal, vertical 5% safe area, 420 samples',bounds)
