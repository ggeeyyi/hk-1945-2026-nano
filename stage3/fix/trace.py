"""Probe image coordinates against the actual Blender mesh, without rendering."""
from pathlib import Path
import sys,json,csv
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path.cwd()
sys.path[:0]=[str(R/'tools/film'),str(R/'tools'),str(R)]
from engine import Context, camera, sky, make
from assets.kaitak import model as kt
from shots.tst import model as ts
from stage3.urban import film
from stage3.landmarks import film as landmarks
out=R/'stage3/fix'/sys.argv[-1]
out.mkdir(exist_ok=True)
f=901
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.frame_end=8160
scene.frame_set(f)
ctx=Context(901,begin=901,end=1080,revision=4)
camera(ctx,None);sky(ctx);make(ctx,[kt,ts]);film.build(ctx);landmarks.build(ctx)
ctx.update(f)
for fun in ctx.callbacks:fun(ctx)
scene.frame_set(f)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
cam=scene.camera
eye=cam.location
terrain=scene.objects['HK terrain']
bm=terrain.evaluated_get(dg).data
xyz=np.empty(len(bm.vertices)*3,np.float32)
bm.vertices.foreach_get('co',xyz)
xyz=xyz.reshape(-1,3)
np.savez_compressed(out/'terrain.npz',xyz=xyz)
dtm=BVHTree.FromObject(terrain,dg)
def dirn(x,y):
    return cam.matrix_world.to_quaternion()@Vector(((x+.5-1920)*36/3840,(1080-y-.5)*36/3840,-cam.data.lens)).normalized()
pts=[(2836,1790),(2992,1733),(3000,1830),(3120,1845),(849,1908),(926,2082),(1169,2135),(1845,2070),(2389,2006),(2990,1620),(2815,1695),(2415,1664),(2272,1648),(1581,1854),(2859,1800),(1028,1775),(1300,1773),(495,1790)]
rows=list(csv.DictReader((R/'assets/city/rows.csv').open()))
results=[]
for x,y in pts:
    hit,loc,n,i,obj,M=scene.ray_cast(dg,eye,dirn(x,y))
    if not hit:continue
    info=dict(pixel=[x,y],point=list(loc),object=obj.name)
    mesh=obj.evaluated_get(dg).data
    if 'parcel' in mesh.attributes:
        k=mesh.attributes['parcel'].data[i].value
        info.update(row=k,id=rows[k]['id'],wallbase=mesh.attributes['wallbase'].data[i].value,h=mesh.attributes['wallheight'].data[i].value)
    z=dtm.ray_cast(Vector((loc.x,loc.y,1000)),Vector((0,0,-1)))[0]
    if z:info['ground']=round(z.z,2)
    print('TRACE',x,y,info.get('id',obj.name),info.get('row'),info.get('wallbase'),info.get('h'),info.get('ground'),flush=True)
    results.append(info)
(out/'hits.json').write_text(json.dumps(results,indent=2))
