"""Verify which mesh records and time windows F-20 can affect. Read-only inputs."""
import ast,csv,json,math,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from shapely.geometry import Polygon
here=Path(__file__).resolve().parent
root=here.parents[1]
scope=dict(ROOT=root,np=np,math=math)
code=ast.parse((here.parent/'urban/film.py').read_text())
code.body=[node for node in code.body if isinstance(node,ast.FunctionDef) and node.name in ('terraces','schedule')]
exec(compile(code,'stage3/urban/film.py','exec'),scope)
with np.load(root/'assets/city/data.npz') as data:
    d=dict(data)
d['roof']=np.load(root/'stage2/urban/roof.npy')
orig={k:v.copy() for k,v in d.items()}
with np.load(here/'before/assets/city/data.npz') as old:
    prev=scope['schedule'](old)
now=scope['schedule'](d)
updates=np.where(np.any(now!=prev,axis=1))[0]
assert updates.tolist()==[7303]
scope['terraces'](d)
edit=np.where(d['ix']!=orig['ix'])[0]
assert all(d['estimated'][edit]) and all(d['kind'][edit]>0)
private=np.unique(d['ix'][edit])
assert len(private)==275
preserved=d['kind']==0
for k in ('x','y','z','ix','h'):
    assert np.array_equal(orig[k][preserved],d[k][preserved])
for k in ('offset','xy','roof'):
    assert np.array_equal(orig[k],d[k][:len(orig[k])])
assert np.array_equal(orig['h'],d['h'])
rows=list(csv.DictReader((here/'grounding.csv').open()))
selected={int(r['index']):r for r in rows if r['corrected_shape']=='1'}
def poly(data,row):
    k=data['ix'][row]
    s,e=data['offset'][k:k+2]
    return Polygon(data['xy'][s:e])
assert len(selected)==135
outside={k:poly(d,k).difference(poly(orig,k).buffer(.002)).area for k in selected}
assert max(outside.values())<1e-5
checks=[]
for row in sorted((50979,51565,51645,51629)):
    group=np.where((orig['ix']==orig['ix'][row])&preserved)[0]
    assert len(group)==1
    i=int(group[0])
    assert row in selected and d['start'][i]==(2006 if row==50979 else 1989)
    checks.append(dict(estimated=row,successor=i,start=int(d['start'][i]),rise_start=int(now[i,0]),rise_end=int(now[i,1]),old_h=float(d['h'][row]),old_grade=float(d['z'][row]),successor_h=float(d['h'][i])))
def hashes(path):
    return {line.split('  ')[1]:line.split('  ')[0] for line in path.read_text().splitlines()}
v1=hashes(here/'before/stage3/resources.sha256')
v2=hashes(here.parent/'resources.sha256')
changed=[k for k in sorted(set(v1)|set(v2)) if v1.get(k)!=v2.get(k)]
summary=dict(affected_estimates=len(edit),counts_by_type=Counter(int(d['kind'][i]) for i in edit),
             parcels=len(private),reshaped=len(selected),max_area_outside_with_2mm_tolerance=max(outside.values()),
             max_plinth_at_sampled_min=max(float(v['new_gap']) for v in rows),
             min_roof_above_uphill_sample=min(float(v['base'])+float(v['h'])-float(v['grade_max']) for v in rows),
             unshifted_successors=int(preserved.sum()),changed_schedule=updates.tolist(),
             checks=checks,changed_inputs=changed)
print(json.dumps(summary,indent=2))
(here/'parcels.json').write_text(json.dumps(summary,indent=2)+'\n')
