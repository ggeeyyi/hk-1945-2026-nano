"""Test scene assembly, motions, same-frame replay and integrity. No render."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path[:0]=[str(Path('tools/film').resolve()),str(Path().resolve())]
from stage2.tst import film as f
import bpy,numpy as np,hashlib
from geometry import Context
import look

def test(start,stop,frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.frame_end=8160;sc.render.fps=60;sc.frame_set(start)
    c=Context(start,6,begin=start,end=stop)
    c.eye,c.target,c.lens=f.camera(c)
    from stage2.sky.film import sky
    sky(c)
    f.build(c)
    print('Stats',c.stats,flush=True)
    objs=list(sc.objects)
    if '--repair' in sys.argv:
        for ob in objs:
            d=ob.animation_data
            if d and d.action and len(d.action.slots) and d.action_slot is None:
                d.action_slot=d.action.slots[0]
    print('Geometry count',len(objs),'Callbacks',len(c.callbacks),'Lamps',sum(ob.type=='LIGHT' for ob in objs))
    for ob in objs:
        if ob.type=='MESH':
            assert not ob.data.validate(clean_customdata=False),ob.name
    checks=[]
    for frame in frames:
        c.update(frame)
        sc.frame_set(frame)
        for fn in c.callbacks:fn(c)
        bpy.context.view_layer.update()
        assert len(sc.objects)==len(objs)
        sig=hashlib.sha256()
        for i in range(3):
            parent=bpy.data.objects['TST • vessel %d'%i]
            assert parent.animation_data
            x,y,a=f.path(i,frame)
            print('motion',frame,i,tuple(parent.location),(x,y),parent.animation_data.action_slot)
            assert abs(parent.location.x-x)<.0001 and abs(parent.location.y-y)<.0001
            assert len(parent.children)>3
            if i!=2:assert any(child.type=='LIGHT' for child in parent.children)
            sig.update(np.array(parent.matrix_world,dtype='f').tobytes())
            if i==1:continue
            m=bpy.data.objects['TST • wake %d'%i].data
            v=np.empty(3*len(m.vertices),'f')
            m.vertices.foreach_get('co',v)
            assert np.isfinite(v).all() and v[2::3].min()>1.25 and v[2::3].max()<1.5
            sig.update(v.tobytes())
        checks.append(sig.hexdigest());print('Frame',frame,checks[-1])
    return checks
a=test(7261,8160,[7261,7711,8160,7711,7261])
b=test(7711,7711,[7711])
assert a[0]==a[4] and a[1]==a[3]==b[0]
print('PASS rewind, forward, and isolated start')
