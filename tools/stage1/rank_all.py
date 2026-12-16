"""Stage 1. Compare all 131 registered landmark heights to the emitted geometry."""
import sys,json,csv,itertools,bpy
from pathlib import Path
sys.path[:0]=[str(Path('tools/stage1').resolve()),str(Path.cwd())]
from geometry import *
from collections import defaultdict
D=ROOT/'stage1/checks'
g=json.loads((D/'geometry.json').read_text())
with open('timeline.csv') as f:a={r['id']:float(r['height']) for r in csv.DictReader(f) if r['grade']=='A'}
actual={k:v for k,v in g['observed_m'].items() if k in a}
class Heights(Context):
    def visible(self,start,end=None):
        if self.shot=="ngong":self.hall="ngong_polin_hero" if start==1970 else "ngong_polin_grand"
        return super().visible(start,end)
    def mesh(self,k,v,f,m):
        if k=='tst_clock' and m=='metal':return # omit arrester
        if self.shot=='ngong':
            k=self.hall
        if k in a:self.tops[k]=max(self.tops.get(k,-999),max(z for x,y,z in v))
c=Heights(4861,5);c.tops={}
kt=module(ROOT/'assets/kaitak/model.py')
kt.build(c)
for k,z in c.tops.items():actual[k]=z-kt.BASE
c=Heights(901,5);c.tops={}
tst=module(ROOT/'shots/tst/model.py')
tst.build_harbour(c)
actual['tst_station']=c.tops['tst_station']-4.15
actual['tst_clock']=c.tops['tst_clock']-tst.TOWER[2]
ng=module(ROOT/'shots/ngong/model.py')
c=Heights(6181,3);c.tops={}
ng.monastery(c)
for k,z in c.tops.items():actual[k]=z-(443.6 if k.endswith('hero') else 443.7)
bpy.ops.wm.read_factory_settings(use_empty=True)
ng.statue(3)
actual['ngong_buddha']=max(o.location.z+v.co.z for o in bpy.context.scene.objects for v in o.data.vertices)-ng.B[2]
print('counts',len(a),len(actual),set(a)^set(actual))
assert a.keys()==actual.keys()
diff={k:round(actual[k]-a[k],4) for k in a if abs(actual[k]-a[k])>.025}
print('delta m',diff)
outliers=[];pairs=0
for x,y in itertools.combinations(a,2):
    pairs+=1
    if a[x]==a[y]:
        if abs(actual[x]-actual[y])>.5:outliers.append([x,y,a[x],a[y],actual[x],actual[y]])
    elif (a[x]-a[y])*(actual[x]-actual[y])<=0:outliers.append([x,y,a[x],a[y],actual[x],actual[y]])
print(pairs,'pairs',len(outliers),'inversions',outliers)
(D/'rank-all.json').write_text(json.dumps(dict(registered=a,actual_m=actual,delta_over_25mm=diff,pairs=pairs,inversions=outliers),indent=2))
assert not outliers and max(abs(actual[k]-a[k]) for k in a)<.05
print('PASS')
