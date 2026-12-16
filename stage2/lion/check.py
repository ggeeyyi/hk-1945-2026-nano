"""Run in headless Blender. No images, render engine changes, or shared files."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json, hashlib,time
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'tools/film'),str(ROOT)]
from stage2.lion import film
from shots.lion import model
from assets.kaitak.model import STRIPS,BASE
from mathutils import Vector
import numpy as np, bpy, geometry
for u in np.linspace(0.,1.,1001):
    a=film.camera(SimpleNamespace(u=u,year=1945))
    b=film.camera(SimpleNamespace(u=u,year=2026))
    assert a==b==model.camera(SimpleNamespace(u=u,round=4))

def inspect(frame):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    start=time.monotonic()
    ctx=geometry.Context(frame,6)
    ctx.preview=False; ctx.round=6;ctx.revision=1
    ctx.eye,ctx.target,ctx.lens=film.camera(ctx)
    ctx.visibility=10200;ctx.haze=(.4,.45,.5)
    ctx.on_frame=lambda fn: None
    film.build(ctx)
    sec=time.monotonic()-start
    log=dict(frame=frame,year=ctx.year,build_s=sec,stats=ctx.stats,objects={},total_faces=0)
    digest=hashlib.sha256()
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH':continue
        me=ob.data
        assert not me.validate(verbose=True),ob.name
        v=np.empty(len(me.vertices)*3,dtype=np.float32)
        me.vertices.foreach_get('co',v)
        assert np.isfinite(v).all()
        digest.update(v.tobytes())
        if me.color_attributes:
            c=np.empty(len(me.vertices)*4,dtype=np.float32)
            me.color_attributes[0].data.foreach_get('color',c)
            assert np.isfinite(c).all() and c.max()>0.
            digest.update(c.tobytes())
        assert len(me.materials)>0
        log['objects'][ob.name]=[len(me.vertices),len(me.polygons)]
        log['total_faces']+=len(me.polygons)
    log['position_color_sha256']=digest.hexdigest()
    graph=bpy.context.evaluated_depsgraph_get()
    opened=[]
    for u in np.linspace(0,1,61):
        origin=Vector(film.camera(SimpleNamespace(u=u))[0])
        count=0
        for a,b,*_ in STRIPS:
            for x,y in (a,b):
                ray=Vector((x,y,BASE))-origin
                count+=int(not bpy.context.scene.ray_cast(graph,origin,ray.normalized(),distance=ray.length)[0])
        opened.append(count)
    log['visible_ends_start_quarter_mid_three_quarter_end']=opened[::15]
    log['clear_from_u']=next((i/60 for i in range(61) if min(opened[i:])==4),None)
    print(log,flush=True)
    return log
rows=[inspect(f) for f in (541,5251,361,5460)]
for a,b in zip(rows,rows[2:]):
    assert a['position_color_sha256']==b['position_color_sha256']
(HERE/'checks.json').write_text(json.dumps(dict(blender=bpy.app.version_string,paired_camera_checks=1001,inspections=rows),indent=2)+'\n')
