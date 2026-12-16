"""Blender 4.5 build and absolute-time stability check. Does not render."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path[:0]=[str(Path('tools/film').resolve()),str(Path('.').resolve())]
from geometry import Context
from stage2.saikung import film
import bpy, numpy as np
import hashlib,time
def digest(ob):
    v=np.empty(3*len(ob.data.vertices),dtype='f4')
    ob.data.vertices.foreach_get('co',v)
    assert np.isfinite(v).all()
    return hashlib.sha256(v).hexdigest()[:16]
checks=[]
for frame in (181,5701):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a=time.monotonic()
    ctx=Context(frame,6)
    ctx.eye,ctx.target,ctx.lens=film.camera(ctx)
    ctx.preview=False;ctx.revision=1
    ctx.visibility=14100.;ctx.haze=(.51,.59,.73)
    callbacks=[]
    ctx.on_frame=callbacks.append
    from look import sky
    sky(ctx)
    film.build(ctx)
    ctx.flush('East Dam')
    obs=list(bpy.context.scene.objects)
    print(frame,'build',time.monotonic()-a,ctx.stats,flush=True)
    assert ctx.visible(1978)==('saikung_dolosse' in ctx.stats)
    for ob in obs:
        if ob.type=="MESH":assert not ob.data.validate(),ob.name
    rocks=[o for o in obs if 'rhyolite' in o.name or 'shelves' in o.name]
    checks.append([digest(o) for o in rocks if 'Wavelets' not in o.name])
    dynamic=[o for o in obs if 'Wavelets' in o.name or 'swash' in o.name]
    assert len(dynamic)==2
    snapshots=[]
    for f in (frame,frame+66,frame):
        ctx.frame=f;a=time.monotonic()
        for cb in callbacks:cb(ctx)
        snapshots.append([digest(o) for o in dynamic])
        print(f,'update seconds',round(time.monotonic()-a,4),'XYZ hashes',snapshots[-1])
    assert snapshots[0]==snapshots[2] and snapshots[0]!=snapshots[1]
print('Common geology',checks)
assert checks[0]==checks[1]
