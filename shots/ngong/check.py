"""Headless module-only validation, with no render or image generation."""
import bpy, sys, os, time, math
from pathlib import Path
sys.path[:0]=[str(Path('tools/stage1').resolve()),str(Path('shots/ngong').resolve())]
from geometry import Context
from look import sky
from model import build,camera,B,U,R,rope
from mathutils import Vector
for frame in (5941,6181,6420):
    ctx=Context(frame,1)
    assert ctx.shot=='ngong'
    e,t,f=camera(ctx)
    a=Vector(e)
    d=(Vector(t)-a).normalized()
    r=d.cross(Vector((0,0,1))).normalized()
    up=r.cross(d)
    def uv(point):
        rel=Vector(point)-a
        scale=1280*f/(36*d.dot(rel))
        return (round(640+scale*rel.dot(r)),round(360-scale*rel.dot(up)))
    top=uv(B+[0,0,34])
    base=uv(B)
    car=uv(rope(350+3.8*8*(ctx.u-.5),3.7)-[0,0,3.5])
    print('Framing',frame,'u',ctx.u,'eye',e,'crown',top,'base',base,'car',car)
    assert 370<top[0]<460 and 95<top[1]<260 and 330<base[1]<530 and 620<car[0]<1130 and 260<car[1]<550
bpy.ops.wm.read_factory_settings(use_empty=True)
ctx=Context(6181,2)
sky(ctx)
t=time.time()
build(ctx)
ctx.flush('ngong')
bpy.context.view_layer.update()
print('Build seconds',time.time()-t)
faces=0
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data
    assert not me.validate(), o.name
    faces+=len(me.polygons)
    print(o.name,len(me.polygons),'Z-extent',min(v[2] for v in o.bound_box)+o.location.z,max(v[2] for v in o.bound_box)+o.location.z)
print('Total faces before modifiers',faces)

# Test both sides of every start year using the production visibility predicate.
for yr in (1969,1970,1992,1993,2005,2006,2013,2014,2026):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=Context(6181,2,yr)
    sky(ctx)
    build(ctx)
    bronze=any(o.name.startswith('天坛大佛') for o in bpy.data.objects)
    cable=any(o.name.startswith('昂坪 360') for o in bpy.data.objects)
    halls=len(ctx.parts.get('#ac4f2f',[[],[]])[1])//6
    assert bronze==(yr>=1993)
    assert cable==(yr>=2006)
    assert halls==int(yr>=1970)+int(yr>=2014)
    print('Year gate passed',yr,'statue',bronze,'cable',cable,'halls',halls)
