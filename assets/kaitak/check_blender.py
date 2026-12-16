"""Geometry-only integration check. Launch with Blender 4.5 headless in project root."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(base),'tools/stage1']
from geometry import Context
from look import sky
import model, bpy
import numpy as np

def test(f,year):
    c=Context(f,2,year)
    sky(c)
    a=np.arange(1800,6000,8,dtype=np.float32)
    x,y=np.meshgrid(a,a)
    z=np.full_like(x,11.4)
    z[:100,:200]=-.9
    out=model.terrain(c,x,y,z)
    assert (out[:100,:200]==-.9).all()
    assert np.isfinite(out).all() and out.min()>=-.901 and out.max()<=11.41
    model.build(c)
    verts=faces=0
    for mat,(v,q) in c.parts.items():
        m=bpy.data.meshes.new('kaitak_check')
        m.from_pydata(v,[],q)
        m.update()
        assert np.isfinite(v).all() and not m.validate(clean_customdata=False), (mat,len(v))
        verts+=len(v)
        faces+=len(q)
        bpy.data.meshes.remove(m)
    assert 0<faces<250000
    print(f'{c.shot} {year} {verts=} {faces=} mats={len(c.parts)}')
    c.flush('kaitak')
    bpy.ops.wm.read_factory_settings(use_empty=True)

for year in (1945,1955,1958,1965,1972,1974,1975,1985,1995,1998.4,1998.6,2005,2015,2026):
    test(1840,year)
for f,year in ((500,1945),(5200,2026),(7860,2026)):
    test(f,year)
