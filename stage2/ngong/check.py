"""Run Blender without rendering. Evaluates rigid keys in non-sequential order."""
import bpy
import numpy as np
import sys,time,inspect
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path('tools/film').resolve()),str(Path('.').resolve())]
from geometry import Context
from stage2.ngong import film
from look import sky
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.frame_end=8160
start=time.perf_counter()
print(inspect.signature(Context))
ctx=Context(6181,6,begin=5941,end=6420)
ctx.round=6
ctx.preview=False
ctx.revision=1
ctx.eye,ctx.target,ctx.lens=film.camera(ctx)
assert ctx.lens==135.
sky(ctx)
film.build(ctx)
ctx.flush('ngong')
bpy.context.view_layer.update()
print('build-time',time.perf_counter()-start,'stats',ctx.stats)
faces=sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH')
print('mesh faces',faces,'objs',len(scene.objects))
for o in scene.objects:
    if o.type=='MESH':
        assert not o.data.validate(),o.name
        assert all(np.isfinite(v).all() for v in o.bound_box)
clouds=[o for o in scene.objects if o.name.startswith('山间流云')]
assert len(clouds)==8
body=bpy.data.objects['昂坪 · 垂悬车体']
head=bpy.data.objects['昂坪 · 滚轮吊头']
assert len(body.children)>12 and len(head.children)>2
ids={o.data.as_pointer() for o in scene.objects if o.type=='MESH'}
for obj in [head,body,*clouds]:
    ad=obj.animation_data
    print(obj.name,ad.action_slot,len(ad.action.slots),ad.action.fcurves[0].evaluate(6420))
    assert ad.action_slot is not None
error=0
for f in (6420,5941,6300,5997,6181,6420,6181):
    scene.frame_set(f)
    print(f,tuple(body.location),tuple(head.rotation_euler),tuple(clouds[0].location))
    assert {o.data.as_pointer() for o in scene.objects if o.type=='MESH'}==ids
    for ob,grip in ((body,False),(head,True)):
        xyz,euler,_=film.travel(f,grip)
        assert np.linalg.norm(np.array(ob.location)-xyz)<.0022
        assert np.linalg.norm(np.array(ob.rotation_euler)-euler)<.00001
        error=max(error,np.linalg.norm(np.array(ob.location)-xyz))
print('Checked independent poses, maximum position discrepancy (m)',error)
print('Passed.')
# Check camera composition over all 480 positions and independently compare both F-curves.
from types import SimpleNamespace
def proj(v,e,t,l):
    w=t-e;w/=np.linalg.norm(w)
    h=np.cross(w,[0,0,1]);h/=np.linalg.norm(h)
    up=np.cross(h,w)
    dots=(v-e)@np.array([h,-up,w]).T
    return (640,360)+dots[...,:2]/dots[...,2:]*1280*l/36.
corners=np.array([[x,y,z] for x in [-1.11,1.11] for y in [-1.,1.] for z in [-4.98,.18]])@film.base.CAR
def positions(o,f):
    return np.array([q.evaluate(f) for q in o.animation_data.action.fcurves if q.data_path=='location'])
errors=[];rects=[];gaps=[]
for f in range(5941,6421):
    e,t,l=film.camera(SimpleNamespace(u=(f-5941)/479.,round=6))
    e=np.array(e); t=np.array(t)
    for ob in (head,body):
        errors.append(np.linalg.norm(positions(ob,f)-film.travel(f,ob==head)[0]))
    p=proj(corners+positions(body,f),e,t,l)
    b=proj(film.B+np.array([[0.,0.,34.],[0.,0.,0.]]),e,t,l)
    rects.append(np.r_[p.min(axis=0),p.max(axis=0)])
    gaps.append(p[:,0].min()-b[0,0])
    if f in (5941,6181,6420):
        print('Projected',f,'car bounds',rects[-1],'statue',b)
rects=np.array(rects)
print('All frame bounds',rects.min(axis=0),rects.max(axis=0),'min horizontal gap',min(gaps),'max key error',max(errors))
assert max(errors)<.0015 and min(gaps)>115
assert np.all(rects[:,:2]>0) and np.all(rects[:,2:]<[1280,720])
print('Motion and projection checks passed')
