"""Headless integration test. No render or scene file is requested."""
from pathlib import Path
import os,sys,time,json
sys.dont_write_bytecode=True
root=Path.cwd()
sys.path[:0]=[str(root/'tools/film'),str(root)]
from types import SimpleNamespace
import bpy
import look
from stage2.cladding.film import decorate

def test(shot):
    calls=[]
    ctx=SimpleNamespace(shot=shot, year=2026.,alt=-12. if shot=='tst' else 31.,mats={},
                        on_frame=calls.append,round=6,visibility=11000,haze=(.04,.06,.08))
    st=time.monotonic()
    for key in ['#436778','#654321','glass','gold','light','window','city:c7aa86','city:829eaa','city:3f5f71','metal','brick','stone']:
        m=bpy.data.materials.new('test '+key)
        m.use_nodes=True
        g=look.G(m);p=g.t.nodes['Principled BSDF'];pos=g.node('NewGeometry').outputs['Position']
        col=look.rgb(key[5:] if key.startswith('city:') else key)
        p.inputs['Base Color'].default_value=col
        p.inputs['Metallic'].default_value=.32
        p.inputs['Roughness'].default_value=.58
        decorate(ctx,m,key,g,p,pos)
        assert p.inputs['Base Color'].is_linked
        assert p.inputs['Normal'].is_linked
        assert sum(n.bl_idname=='ShaderNodeBevel' for n in m.node_tree.nodes)==1
        if shot=='tst' and key not in ('light','window'):assert p.inputs['Emission Color'].is_linked
        if key in ('light','window'):
            assert p.inputs['Emission Strength'].is_linked
            if key=='window' and shot=='tst':
                assert p.inputs['Emission Color'].is_linked
            else:
                assert max(abs(v-w) for v,w in zip(p.inputs['Emission Color'].default_value,col))<.00001
            assert not any(n.type=='GROUP' and 'Elevations' in n.node_tree.name for n in g.t.nodes)
        assert all(li.is_valid for li in g.t.links)
    assert len(calls)==1
    sizes={name:len(group.nodes) for name,group in ctx._hk_finish_groups.items()}
    for name,t in ctx._hk_finish_groups.items():
        assert all(li.is_valid for li in t.links),name
    check=[]
    for ctx.year,ctx.alt in [(1945,6),(2026,-4),(2026,-16),(2026,-4)]:
        calls[0](ctx)
        check.append([v.outputs[0].default_value for v in ctx._hk_finish_groups['clock'].nodes if v.type=='VALUE'])
    assert check[1]==check[-1] and check[0]==[1945.,0.] and check[2]==[2026.,1.]
    print(shot,sizes,'callback',check,'built in %.3f seconds'%(time.monotonic()-st))
    return {'shot':shot,'groups':sizes,'values':check}
out=[test(s) for s in ('peak','tst','taio')]
Path('stage2/cladding/check.json').write_text(json.dumps(out,indent=2))
