"""Blender module test only. No rendering or changes to the shared scene."""
import bpy,csv,json,time,sys,hashlib
from pathlib import Path
ROOT=Path.cwd()
sys.path[:0]=[str(ROOT/'assets/east'),str(ROOT/'tools/stage1')]
import geometry
import model
rows={r['id'][5:]:r for r in csv.DictReader(open('assets/east/rows.csv'))}
class Ctx(geometry.Context):
    def __init__(self,f,year):
        super().__init__(f,1,year)
        self.seen={}
    def mesh(self,k,v,f,m):
        maximum=max(p[2] for p in v)
        self.seen[k]=max(self.seen.get(k,-1e4),maximum)
        super().mesh(k,v,f,m)
def yearval(s): return float((s or '9999').replace('估计',''))
def active(year):return {k for k,r in rows.items() if yearval(r['start'])<=year<yearval(r['end'])}
starts={yearval(r['start']) for r in rows.values()}|{yearval(r['end']) for r in rows.values() if r['end']}
allforms={**model.FORMS,**model.OLD}
for year in sorted(starts|{s-.01 for s in starts}|{1945,1955,1965,1975,1985,1995,2005,2015,2026}):
    ids=active(year)
    actual={k for k,r in allforms.items() if r['start']<=year<(r['end'] or 9999)}
    if year>=2019:actual.add('cwb')
    assert ids==actual, (year,ids^actual)
print('time boundaries:',len(starts),flush=True)
seen_hashes={}
max_error=0
for year in list(range(1945,2027))+[1985,2015,2026]:
    t=time.time()
    c=Ctx(8160 if year==2026 else 1930,year)
    model.build(c)
    ids=active(year)
    assert ids==set(c.seen), (year,ids^set(c.seen))
    for k,h in c.seen.items():
        if k=='cwb':continue
        goal=float(rows[k]['height'])
        r=allforms[k]
        dz=h-(max(3.6,c.z(r['x'],r['y'])) if k in model.OLD else r['z'])-goal
        max_error=max(max_error,abs(dz))
        assert abs(dz)<.05, (k,goal,dz)
        assert max(abs(x-y) for x,y in zip(c.xy(float(rows[k]['lon']),float(rows[k]['lat'])),(r['x'],r['y'])))<.02
    num=sum(len(f) for v,f in c.parts.values())
    assert num<250000
    if year in (1945,1955,1965,1975,1985,1995,2005,2015,2026):
        print(year,c.shot,len(ids),'features',num,'faces',round(time.time()-t,3),'s',flush=True)
    if year in (1985,2015,2026):
        digest=hashlib.sha256(repr(c.parts).encode('ascii')).hexdigest()
        if year in seen_hashes:
            assert digest==seen_hashes[year]
            print('repeat',year,digest)
        seen_hashes[year]=digest
    if year==2026:
        for mat,(v,f) in c.parts.items():
            m=bpy.data.meshes.new('east');m.from_pydata(v,[],f);m.update()
            assert not m.validate(verbose=True),mat
            m.calc_loop_triangles()
            bpy.data.meshes.remove(m)
print('82 years, max discrepancy in metres',round(max_error,5),flush=True)
print('tested using Blender',bpy.app.version_string,flush=True)
