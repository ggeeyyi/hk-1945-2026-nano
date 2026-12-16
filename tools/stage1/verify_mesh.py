"""Check what the actual building modules emit before batching. Run with Blender."""
from pathlib import Path
import csv,sys,json
sys.path[:0]=[str(Path('tools/stage1').resolve()),str(Path.cwd())]
from geometry import *
def num(s,default=9999):return float(s.replace('估计','')) if s else default
with open('timeline.csv') as fp:
    tab={r['id']:r for r in csv.DictReader(fp) if r['id'].startswith(('central_','east_','kowloon_'))}
class Audit(Context):
    def mesh(self,name,v,f,m):
        key=('east_' if self.zone=='east' else '')+name
        r=tab[key]
        assert self.visible(num(r['start']),num(r['end'])),(self.year,key)
        self.tops[key]=max(self.tops.get(key,-1.e7),max(p[2] for p in v))
zones={name:module(ROOT/'assets'/name/'model.py') for name in ('central','east','kowloon')}
bases={q['id']:q['parts'][0]['base'] for q in zones['central'].ITEMS}
bases.update({q['id']:q['z'] for q in zones['kowloon'].ENTRIES})
bases.update({'east_'+k:q['z'] for k,q in zones['east'].FORMS.items()})
c=Audit(2415,5)
bases.update({'east_'+k:max(3.6,c.z(q['x'],q['y'])) for k,q in zones['east'].OLD.items()})
observed={}
events=[]
for y in [*range(1945,2027),2026,1945,1985.99]:
    c=Audit(8160 if len(events)==82 else 2415,5,year=y)
    c.tops={}
    for k,m in zones.items():
        c.zone=k
        m.build(c)
    exp={k for k,r in tab.items() if num(r['start'])<=y<num(r['end'])}
    assert set(c.tops)==exp,(y,set(c.tops)^exp)
    for k,h in c.tops.items():
        if k=='east_cwb':continue
        actual=h-bases[k]
        assert abs(actual-float(tab[k]['height']))<.05,(k,h,actual,tab[k]['height'])
        observed[k]=round(actual,4)
    events.append([y,len(c.tops)])
    if y%10==5:print(y,len(c.tops),'PASS',flush=True)
comparison={}
for key,f1,f2,ver in [('saikung',1,5461,2),('lion',361,5041,4)]:
    m=module(ROOT/'shots'/key/'model.py')
    a,b=Context(f1,ver),Context(f2,ver)
    for t in np.linspace(0,1,1001):
        a.u=b.u=t
        assert m.camera(a)==m.camera(b)
    comparison[key]=1001
result=dict(years=events,observed_m=observed,ids=len(tab),camera_matches=comparison)
Path('stage1/checks/geometry.json').write_text(json.dumps(result,indent=2))
print('PASS',len(tab),'IDs',len(observed),'heights',comparison,flush=True)
