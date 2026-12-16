"""Check material batching, time gates and the projected framing. No rendering."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent.resolve()),str(Path('tools/stage1').resolve())]
import bpy
import geometry,look
from mathutils import Vector
from math import atan2,degrees,asin,hypot
from model import *

class Check(geometry.Context):
    def __init__(self,f,y):
        super().__init__(f,4,y)
        self.present={}
    def mesh(self,name,verts,faces,mat):
        hi=max(v[2] for v in verts)
        self.present[name]=max(self.present.get(name,0.),hi)
        super().mesh(name,verts,faces,mat)

for f,y in [(901,1945),(901,1956),(901,1957),(901,1958),(901,1975),(901,1978),(901,1989),(400,1945),(5240,2026),(7261,2026),(7711,2026),(8160,2026)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=Check(f,y)
    look.sky(ctx)
    X,Y=np.meshgrid(np.arange(320.,660.),np.arange(90.,280.))
    Z=terrain(ctx,X,Y,np.full_like(X,5.))
    assert Z[179-90,350-320]<ctx.sea and Z[124-90,403-320]<ctx.sea
    assert Z[186-90,512-320]>ctx.sea
    assert Z[200-90,322-320]==5.
    if ctx.shot=='tst':build(ctx)
    else:build_harbour(ctx)
    print(f,y,{k:round(v,3) for k,v in ctx.present.items()})
    assert abs(ctx.present['tst_clock']-55.2)<.002
    assert ('tst_station' in ctx.present)==(y<1978)
    assert ('tst_oldpier' in ctx.present)==(y<1957)
    assert ('tst_pier_east' in ctx.present)==(y>=1958)
    assert ('tst_diesel' in ctx.present)==(y>=1958)
    assert ('tst_steam' in ctx.present)==(y<1958)
    assert ('tst_terrace' in ctx.present)==(y>=1989)
    ctx.flush('TST')
    assert ctx.stats['TST']<250000
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH':
            assert not ob.data.validate(clean_customdata=False),ob.name
    if ctx.shot=='tst':
        eye,target,lens=camera(ctx)
        fw=(Vector(target)-Vector(eye)).normalized()
        right=fw.cross(Vector((0,0,1))).normalized()
        up=right.cross(fw)
        def pt(x,y,z):
            d=Vector((x,y,z))-Vector(eye)
            px=d.dot(right)/d.dot(fw)*lens/36.
            py=d.dot(up)/d.dot(fw)*lens/20.25
            return (round(1280*(.5+px)),round(720*(.5-py)))
        fx,fy,heading=ship_position(ctx)
        print("Camera",f,eye,target,lens,"IFC2",pt(-545,-732,416),"BOC",pt(-309,-1399,367),"Ferry",pt(fx,fy,5.7) if f!=8160 else "below")
        if f==7261:print("Tower",pt(512,186.3,4.2),pt(512,186.3,55.2))
        deps=bpy.context.evaluated_depsgraph_get()
        def visible_ray(label,xyz,radius):
            vector=Vector(xyz)-Vector(eye)
            hit,point,normal,index,obj,_=bpy.context.scene.ray_cast(deps,Vector(eye),vector.normalized(),distance=vector.length+radius)
            distance=(Vector(xyz)-point).length if hit else 0.
            print('Sightline',label,'hit',obj.name if obj else 'none',tuple(round(c,2) for c in point),'miss distance',round(distance,2))
            assert distance<radius,label
        for label,xyz in [('IFC top',(-545,-732,416)),('BOC top',(-309,-1399,367))]:
            visible_ray(label,xyz,1.)
        if f==7261:
            visible_ray('clock',(512,186.3,31.15),5.8)
            visible_ray('tower door',(512,186.3,6.3),5.8)
        if f!=8160:
            visible_ray('ship',(fx,fy,5.7),19.)
print('PASS')
