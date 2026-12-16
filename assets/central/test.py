"""Run inside headless Blender. This validates meshes, without rendering."""
from pathlib import Path
import sys,csv,json,time,os
import numpy as np
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path('tools/stage1').resolve()))
from geometry import Context,module
here=Path(__file__).resolve().parent
m=module(here/'model.py')
items=m.ITEMS
rows={r['id']:r for r in csv.DictReader((here/'rows.csv').open(encoding='utf-8'))}
assert len(items)==len(rows)==len(m.BY_KIND)
assert set(r['kind'] for r in items)==set(m.BY_KIND)
def as_year(s):return int(str(s).replace('估计','')) if s else 10000
class Test(Context):
    def mesh(self,name,verts,faces,mat):
        self.active.add(name)
        assert self.visible(as_year(rows[name]['start']),as_year(rows[name]['end']))
        self.peak[name]=max(self.peak.get(name,-1e9),max(v[2] for v in verts))
        super().mesh(name,verts,faces,mat)
def load(y,night):
    ctx=Test(8155 if night else 2420,1,year=y)
    ctx.active=set();ctx.peak={}
    start=time.monotonic()
    m.build(ctx)
    duration=time.monotonic()-start
    expected={k for k,row in rows.items() if as_year(row['start'])<=y<as_year(row['end'])}
    assert ctx.active==expected,ctx.active^expected
    dist={}
    for item in items:
        if item['id'] in ctx.active:
            total_height=ctx.peak[item['id']]-item['parts'][0]['base']
            if abs(total_height-item['height'])>.03:
                dist[item['id']]=round(total_height-item['height'],3)
    count=0
    for k,(v,f) in ctx.parts.items():
        assert np.isfinite(np.asarray(v)).all()
        assert all(3<=len(face) and max(face)<len(v) and min(face)>=0 for face in f)
        count+=len(f)
        if night or y in (1945,1975):
            mesh=bpy.data.meshes.new('central test')
            mesh.from_pydata(v,[],f)
            mesh.update()
            assert not mesh.validate(verbose=False,clean_customdata=False),k
            bpy.data.meshes.remove(mesh)
    print(y,'night' if night else 'day',len(ctx.active),'items',len(ctx.parts),'materials',count,'faces',round(duration,2),'sec',dist)
    assert not dist and count<=250000
    return dict(year=y,night=night,items=len(ctx.active),materials=len(ctx.parts),faces=count,height_errors_m=dist)
if __name__=='__main__':
    result=[load(y,False) for y in (1945,1955,1965,1975,1985,1995,2005,2015,2026)]
    result.append(load(2026,True))
    (here/'test.json').write_text(json.dumps(result,indent=2))
