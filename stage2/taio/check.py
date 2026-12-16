"""Headless construction, no render. Validate projected boat envelope at every integer frame."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0] = [str(Path.cwd()/'tools/film'),str(Path.cwd())]
import bpy
import numpy as np
from mathutils import Euler
import geometry
import look
from stage2.taio import film

def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx = geometry.Context(7051,begin=6841,end=7260)
    ctx.visibility = 10000
    ctx.haze = (.03,.05,.1)
    ctx.eye,ctx.target,ctx.lens = film.camera(ctx)
    look.sky(ctx)
    film.build(ctx)
    ctx.flush('Tai O banks')
    hull = bpy.data.objects['Tai O · red canopy launch']
    waves = bpy.data.objects['Tai O · pressure ridges']
    for ob in (hull,waves):
        curves = ob.animation_data.action.fcurves
        print(ob.name, 'children',len(ob.children),'FCurves',len(curves))
        assert all(len(c.keyframe_points)==420 for c in curves)
        for c in curves:
            index = ['location','rotation_euler','scale'].index(c.data_path)
            error = max(abs(c.evaluate(f)-film.boat_pose(f,ob==hull)[index][c.array_index]) for f in range(6841,7261))
            assert error<.0011, (ob.name,c.data_path,error)
    lights = [o for o in bpy.context.scene.objects if o.type=='LIGHT']
    assert any(o.parent==hull for o in lights)
    print('lights',len(lights),'materials',len(bpy.data.materials),'triangles',
          sum(len(m.loops)-2*len(m.polygons) for m in bpy.data.meshes))
    points=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH':
            continue
        mesh=ob.data
        a=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',a)
        assert np.isfinite(a).all() and len(mesh.materials)>0
        assert not mesh.validate(verbose=False,clean_customdata=False),ob.name
        if ob.parent==hull:
            points.append(a.reshape(-1,3))
    vertices=np.vstack(points)
    envelope=[]
    for f in range(6841,7261):
        ctx.update(f)
        eye,target,lens=film.camera(ctx)
        pos,angle,_=film.boat_pose(f)
        d=np.subtract(target,eye)
        d/=np.linalg.norm(d)
        h=np.cross(d,[0,0,1])
        h/=np.linalg.norm(h)
        v=np.cross(h,d)
        rel=vertices@np.array(Euler(angle).to_matrix()).T+np.subtract(pos,eye)
        xy=rel@np.array([h,v]).T*lens/[36,20.25]/(rel@d)[:,None]+.5
        envelope.append([*xy.min(axis=0),*xy.max(axis=0)])
    print('Hull normalized bounds',np.min(envelope,axis=0),np.max(envelope,axis=0))
    assert np.min(envelope)>.05 and np.max(envelope)<.95
    print('PASS',ctx.stats)

run()
