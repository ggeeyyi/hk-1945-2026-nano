"""Run with Blender 4.5.17 from root, no rendering."""
import sys,pathlib,bpy,time
sys.dont_write_bytecode=True
sys.path[:0]=['tools/film','.']
from geometry import Context
from look import sky
from stage2.fleet import film
from timing import peakframe

def snap(f,t0,t1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c=Context(t0,begin=t0,end=t1)
    sky(c)
    t=time.monotonic()
    film.build(c)
    bpy.context.scene.frame_set(f)
    obs=[ob for ob in bpy.data.objects if ob.type=='MESH']
    for ob in obs:
        if ob.name.endswith('old crossing') and ob.animation_data:
            print('action',ob.name,ob.location[:],ob.scale[:],ob.animation_data.action_slot,len(ob.animation_data.action.slots),[(q.data_path,q.array_index,q.evaluate(f)) for q in ob.animation_data.action.fcurves])
    print(f,'range',t0,t1,'objects',len(obs),'faces',c.stats.get('fleet_faces'),'build_s',round(time.monotonic()-t,3),flush=True)
    assert all(not ob.data.validate() for ob in obs)
    result={ob.name:tuple(v for row in ob.matrix_world for v in row) for ob in obs if ob.location.z>-2.8 and ob.scale.z>.000101}
    return result

for y in (1958,1974,film.kt.CLOSE,2025):
    f=peakframe(y)
    a=snap(f,f-12,f+18)
    b=snap(f,f,f)
    assert a==b,(y,set(a)^set(b))
    print('Same frame',f,'in serial and isolated builds')
for f in (361,541,731,1145,2858,4861,5231,7731):
    snap(f,f,f)
