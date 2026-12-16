"""Build, inspect and seek without drawing frames or opening a display."""
from pathlib import Path
import sys, time
from types import SimpleNamespace
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root),str(root/'tools/film')]
import bpy, numpy as np
from stage2.water import film
import look

for shot,f in [('saikung',181),('saikung',5850),('taio',7020),('tst',7899),('peak',2401),('lion',5450),('tsing',6600),('ngong',6335)]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    actions=[]
    ctx=SimpleNamespace(shot=shot,year=1945 if f<360 else 2026,frame=f,sea=1.25,visibility=13000,
        haze=(.6,.7,.8),stats={},mats={},on_frame=actions.append)
    t=time.perf_counter()
    m=film.material(ctx)
    assert m==film.material(ctx)
    assert look.material(ctx,'water')==m
    graph=m.node_tree
    assert all(l.is_valid for l in graph.links)
    assert graph.nodes.get('Material Output').inputs['Surface'].is_linked
    assert len(actions)==1
    clock=next(n for n in graph.nodes if n.type=='VALUE' and n.label.startswith('Seconds'))
    print(shot,f,len(graph.nodes),'nodes',len(graph.links),'links')
    if shot=='saikung':
        ob=film.ocean(ctx)
        assert len(actions)==2 and ob.data.materials[0]==m
        assert not ob.data.validate(clean_customdata=False)
        print('quads',ctx.stats['sea_quads'],'build ms',round((time.perf_counter()-t)*1000,3))
        v=np.empty(len(ob.data.vertices)*3,'f')
        ob.data.vertices.foreach_get('co',v)
        ref=v.copy()
        xyz=v.reshape((-1,3))
        dist=np.linalg.norm(xyz[:,:2]-[film.CX,film.CY],axis=1)
        d=abs(xyz[:,2]-film.height(xyz[:,0],xyz[:,1],(f-1)/60))
        assert np.max(d)<.0001
        assert np.all(xyz[dist>=225,2]==1.25)
        assert xyz[:,2].min()>.82 and xyz[:,2].max()<1.68
        print('Z min/mean/max/std',*(round(float(z),5) for z in (xyz[:,2].min(),xyz[:,2].mean(),xyz[:,2].max(),xyz[dist<75,2].std())))
    t=time.perf_counter()
    for j in (f+1,f+40,f-1,f):
        ctx.frame=j
        for cb in actions: cb(ctx)
        assert abs(clock.outputs[0].default_value-(j-1)/60)<1e-5
        if shot=='saikung':
            ob.data.vertices.foreach_get('co',v)
            assert np.isfinite(v).all()
            assert np.array_equal(ref,v)==(j==f)
    print('per-step ms',round((time.perf_counter()-t)*250,3))
print('PASS, deterministic mesh re-seek and absolute seconds')
