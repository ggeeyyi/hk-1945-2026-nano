"""Headless Blender construction only. No render, no changes to shared files."""
from pathlib import Path
import sys, json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'tools/stage1'),str(ROOT/'tools'),str(ROOT)]
import bpy, model, geometry, look, numpy as np
from assets.kaitak.model import STRIPS, BASE
from mathutils import Vector
log=[]
for r in (1,2,3,4):
  for frame in [361,5041]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=geometry.Context(frame,r)
    assert ctx.shot=='lion'
    ctx.eye,ctx.target,ctx.lens=model.camera(ctx)
    look.sky(ctx)
    model.build(ctx)
    ctx.flush('lion')
    assert len(bpy.context.scene.objects)>3
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH':continue
        assert not ob.data.validate(verbose=False),ob.name
    n=sum(len(ob.data.polygons) for ob in bpy.context.scene.objects if ob.type=='MESH')
    deps=bpy.context.evaluated_depsgraph_get()
    clear=0
    visibility=[]
    for u in np.linspace(0.,1.,61):
        ctx.u=float(u)
        eye=Vector(model.camera(ctx)[0])
        visible=[]
        for a,b,*_ in STRIPS:
            for x,y in (a,b):
                ray=Vector((x,y,BASE))-eye
                blocked=bpy.context.scene.ray_cast(deps,eye,ray.normalized(),distance=ray.length)[0]
                clear+=int(not blocked)
                visible.append(int(not blocked))
        visibility.append(sum(visible))
    log.append(dict(round=r,frame=frame,year=ctx.year,eye=ctx.eye,stats=ctx.stats,polys=n,
                    above_face_target=n>250000,blender=bpy.app.version_string,
                    old_runway_rays_clear_of_local_mesh=clear,rays=61*4,
                    clear_endpoints_0_25_50_75_100_percent=visibility[::15],
                    full_runway_visibility_from_u=next((i/60 for i in range(61) if min(visibility[i:])==4),None)))
    print(log[-1],flush=True)
assert all(v['old_runway_rays_clear_of_local_mesh']==244 for v in log if v['round']<4)
assert all(log[k]['eye']==log[k+1]['eye'] and log[k]['polys']<log[k+1]['polys'] for k in (0,2,4,6))
assert all(v['polys']<250000 for v in log if v['round']<4)
(HERE/'validation.json').write_text(json.dumps(log,indent=2)+'\n')
