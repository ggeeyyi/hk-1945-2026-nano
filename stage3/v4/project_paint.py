"""Find projected rectangles of the repainted mesh faces. No rendering."""
from pathlib import Path
import json,sys,math
import bpy
from bpy_extras.object_utils import world_to_camera_view
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path[:0]=[str(root/'tools/film'),str(root/'tools'),str(root)]
from engine import Context,camera,sky
from stage3.landmarks.film import build
data=[]
for name,beg in [('central_mandarin',3793),('kowloon_art',4370)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.frame_end=8160
    w,h=960,540
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.resolution_percentage=100
    start=721+(beg-721)//180*180
    ctx=Context(start,begin=start,end=start+179,revision=4,preview=True)
    s.frame_set(beg+30)
    camera(ctx,None)
    sky(ctx)
    obj=next(o for o in build(ctx) if o.name==name)
    ctx.update(beg+30)
    for fn in ctx.callbacks:fn(ctx)
    s.frame_set(beg+30)
    bpy.context.view_layer.update()
    slots=[i for i,m in enumerate(obj.data.materials) if m.name.startswith('Repaint ')]
    faces=[f for f in obj.data.polygons if f.material_index in slots]
    points=[world_to_camera_view(s,s.camera,obj.matrix_world@obj.data.vertices[i].co)
            for i in {j for f in faces for j in f.vertices}]
    assert all(p.z>0 for p in points)
    xs=[p.x*w for p in points];ys=[(1-p.y)*h for p in points]
    rect=[math.floor(min(xs)),math.floor(min(ys)),math.ceil(max(xs)),math.ceil(max(ys))]
    data.append(dict(name=name,begin=beg,last=beg+60,slots=slots,faces=len(faces),rect=rect))
assert sum(s['faces'] for s in data)==324
print(data)
(here/'paint.json').write_text(json.dumps(data,indent=2)+'\n')
