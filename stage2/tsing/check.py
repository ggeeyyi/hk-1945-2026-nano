"""Build and inspect a complete shot and a random-access midpoint, no rendering."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'tools/film')]
import bpy,numpy as np
from geometry import Context
from look import sky
from stage2.tsing import film

def test(a,b):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.frame_end=8160
    ctx=Context(a,begin=a,end=b)
    ctx.eye,ctx.target,ctx.lens=film.camera(ctx)
    sky(ctx)
    film.build(ctx)
    ctx.flush('tsing')
    print('stats',ctx.stats)
    count=0
    for m in bpy.data.meshes:
        assert not m.validate(verbose=False),m.name
        assert m.materials and all(v is not None for v in m.materials)
        count+=len(m.polygons)
    print('meshes',len(bpy.data.meshes),'faces',count)
    actions=sorted(o.name for o in scene.objects if o.animation_data and o.animation_data.action)
    print('animated',len(actions))
    assert len(actions)>=70
    assert all(scene.objects[k].animation_data.action_slot is not None for k in actions)
    sample={}
    for frame in sorted({a,b,6631}):
        ctx.update(frame)
        scene.frame_set(frame)
        for fn in ctx.callbacks:fn(ctx)
        data=np.array([scene.objects[k].matrix_world for k in actions])
        assert np.all(np.isfinite(data))
        print(frame,'ships',[(k,tuple(round(x,2) for x in scene.objects[k].location)) for k in actions if k.startswith('Shipping')])
        sample[frame]=data
    if a<b:
        travel=np.linalg.norm(sample[a][:,:3,3]-sample[b][:,:3,3],axis=1)
        print('range of displacement in metres',travel.min(),travel.max())
        assert np.all(travel>27.)
    return sample[6631]

all_frames=test(6421,6840)
isolated=test(6631,6631)
print('max isolated-frame matrix error',abs(all_frames-isolated).max())
assert np.max(abs(all_frames-isolated))<1.e-4
