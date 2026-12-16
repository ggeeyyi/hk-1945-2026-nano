"""Blender-only massing check. No lights, rendering, changes to shared scripts or external writes."""
import sys
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/stage1'),str(Path(__file__).resolve().parent)]
import geometry,bpy,model
import numpy as np
import csv
with Path(__file__).with_name('rows.csv').open(encoding='utf8') as f:
    rows={r['id']:r for r in csv.DictReader(f)}
levels={e['id']:e['z'] for e in model.ENTRIES}
assert len(rows)==len(levels)==len(model.ENTRIES)
class Check(geometry.Context):
    def __init__(self,year):
        self.year=year
        self.parts={}
        self.shot="peak"
        self.limits={}
        self.expected={key:levels[key]+float(r['height']) for key,r in rows.items()
                       if int(r['start'])<=year<int(r['end'] or 10000)}
    def mesh(self,name,verts,faces,mat):
        assert name in self.expected
        if not verts:return
        mx=max(z for x,y,z in verts)
        self.limits[name]=max(mx,self.limits.get(name,-100))
        super().mesh(name,verts,faces,mat)
    def scan(self,deep=False):
        assert set(self.expected)==set(self.limits),(self.year,set(self.expected)-set(self.limits))
        faces_total=sum(len(f) for v,f in self.parts.values())
        print(self.year,len(self.expected),faces_total,'faces')
        assert 0 < faces_total < 250000
        for n,z in self.expected.items():
            assert abs(z-self.limits[n])<=.025, ('HEIGHT',n,z,round(self.limits[n],3))
        if deep:
            for key,(verts,faces) in self.parts.items():
                if not verts:continue
                assert np.isfinite(np.array(verts)).all()
                m=bpy.data.meshes.new(key)
                m.from_pydata(verts,[],faces)
                m.update(calc_edges=True)
                assert not m.validate(clean_customdata=False),key
                areas=np.empty(len(m.polygons),np.float32)
                m.polygons.foreach_get('area',areas)
                assert np.all(areas>1e-6), ('DEGENERATE',key,np.sum(areas<=1e-6))
                bpy.data.meshes.remove(m)
for y in sorted([*range(1945,2027),2011.99]):
    c=Check(y)
    model.build(c)
    c.scan(y in (1945,1975,1985,1995,2005,2015,2026))
print('PASS • 82 whole years + pre-demolition sample • 7 mesh inspections')
