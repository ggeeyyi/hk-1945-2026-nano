"""No render. Compare real evaluated meshes over the full timeline and independent frames."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0] = [str(Path('tools/film').resolve()),str(Path.cwd())]
from stage2.landmarks.film import *
from look import sky

def check(begin,end,frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c=Context(begin,begin=begin,end=end)
    sky(c)
    objects=build(c)
    results={}
    for frame in frames:
        c.update(frame)
        bpy.context.scene.frame_set(frame)
        for fn in c.callbacks:
            fn(c)
        bpy.context.view_layer.update()
        result={}
        for ob in objects:
            key=ob['registry_id']
            attrs=ob.data.attributes
            assert abs(attrs['wallbase'].data[0].value-ob.location.z)<1e-5
            assert all(attrs[k].data_type=='FLOAT' and attrs[k].domain=='FACE' for k in ('wallbase','wallheight','start','end'))
            if ROWS[key]['grade']=='A':assert ob.modifiers[0].type=='BEVEL'
            start,end=[attrs[k].data[0].value for k in ('start','end')]
            scale=fraction(frame,start,end)
            assert abs(ob.scale.z-scale)<1e-6,(frame,key,ob.scale.z,scale)
            assert ob.hide_render==(scale==0)
            if ob.hide_render:continue
            h=max((ob.matrix_world@Vector(p)).z for p in ob.bound_box)
            if key in ('kowloon_pen','kowloon_art','kowloon_pentower','kowloon_artroof','central_mandarin','kowloon_water1') and (start,end)==dates(ROWS[key]):
                actual=ob.location.z+scale*(float(ROWS[key]['height'])+(3.9-ob.location.z if key=='kowloon_artroof' else 0))
                assert abs(h-actual)<.06,(frame,key,h,actual)
            result[ob.name]=(len(ob.data.polygons),ob.scale.z,round(h,3),tuple(m.name for m in ob.data.materials))
        results[frame]=result
        print('PASS',frame,len(result),flush=True)
    return results
from mathutils import Vector
years=(1994,2000,2006,2007,2009,2019)
frames=[peakframe(y)+delta for y in years for delta in (-61,-30,-1,0,1,30,60)]
allframes=check(721,5040,frames+[721,5040])
for year in years:
    f=peakframe(year)
    for delta in (-30,30):
        frame=f+delta
        one=check(frame,frame,[frame])[frame]
        assert one==allframes[frame],(frame,one.keys()^allframes[frame].keys())
print('PASS independent intervals')
