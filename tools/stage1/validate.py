"""Cross-check timeline, real mesh inspector results, calendar and Batched City attributes.
Run verify_mesh.py and stage1/check-harbour/check.py with Blender before this check.
"""
from pathlib import Path
import csv,hashlib,json,itertools,collections
import numpy as np
from timing import *
out=Path('stage1/checks')
def read(p):return json.loads(Path(p).read_text())
def num(s,default=None):return float(s.replace('估计','')) if s else default
def rowset(path):
    with open(path,encoding='utf-8-sig') as fp:yield from csv.DictReader(fp)
T={}
for r in rowset('timeline.csv'):
    assert r['id'] and r['id'] not in T
    assert 'http' in r['source'] and r['grade'] in 'ABC' and r['name']
    assert num(r['start'],-1)<num(r['end'],9999),r
    assert r['start'] or r['grade']=='B',r
    if r['grade']=='A': assert num(r['height'])>0 and r['lon'] and r['lat'],r
    T[r['id']]=r
print(len(T),'unique records')
a=np.load('assets/city/data.npz')
rows=list(rowset('assets/city/rows.csv'))
assert len(rows)==len(a['ix'])
for r in rows:assert r==T[r['id']]
S=np.array([num(r['start']) for r in rows])
E=np.array([num(r['end'],9999) for r in rows])
H=np.array([num(r['height']) for r in rows])
assert np.all(np.abs(H-a['h'])<.0051)
np.testing.assert_array_equal(['估计' in r['start'] for r in rows],a['estimated'])
start,end,land,idx=[a[k] for k in ('start','end','land','ix')]
np.testing.assert_array_equal(S,start)
np.testing.assert_array_equal(E,end)
i,j=[((a[k]+5500)/4).round().astype(int) for k in ('x','y')]
first=np.load('assets/city/first.npy',mmap_mode='r')[j,i].astype(int)+1900
assert np.max(abs(first-land))==0
assert np.all((land==1945)|(land<start))
years=[]
for y in range(1945,2027):
    for t in (y,math.nextafter(float(y+1),-math.inf)) if y<2026 else (y,):
        active=active_parcels(start,end,t)
        assert np.all(S[active]<=t) and np.all(t<E[active]) and np.all(land[active]<=t)
        assert active.sum()==len(np.unique(idx[active])),('concurrent parcel',y)
    if y in YEARS:
        shore=np.load('assets/city/shore-%d.npy'%y,mmap_mode='r')
        assert np.all(shore[j[active],i[active]]==1),y
    years.append((y,int(active.sum()),float(H[active].max())))
assert years[0][2] < float(T['central_hsbc0']['height'])
print('C parcel tests',years[0],years[-1])
G=read(out/'geometry.json')
assert len(G['years'])>=82 and [r[0] for r in G['years'][:82]]==list(range(1945,2027))
assert min(G['camera_matches'].values())>=1001
harbour=read('stage1/check-harbour/results.json')
assert not harbour['errors'] and harbour['yearly']==82
for k,h in harbour['sources'].items(): assert hashlib.sha256(Path(k).read_bytes()).hexdigest()==h,k
for r in harbour['timeline']: assert T[r['id']]==r,r['id']
for k,v in G['observed_m'].items():assert abs(v-num(T[k]['height']))<.05
source=list(rowset('stage1/history-check/reviewed.csv'))
heights={}
for r in source:
    k=r['id']; ref=float(r['height'])
    assert T[k]['grade']=='A' and num(T[k]['start'])==float(r['year'])
    assert abs(num(T[k]['height'])-ref)<.001
    # Clock measurements exclude its 7-m lightning rod.
    assert k in G['observed_m'] or k=='tst_clock'
    heights[k]=G['observed_m'].get(k,num(T[k]['height']))
    assert abs(heights[k]-ref)<.05
def cmp(a,b):return 0 if abs(a-b)<.03 else (1 if a>b else -1)
pairs=0
for x,y in itertools.combinations(source,2):
    assert cmp(heights[x['id']],heights[y['id']])==cmp(float(x['height']),float(y['height'])),(x,y)
    pairs+=1
print('source checks',len(heights),pairs)
gates=read('assets/coast/verification.json')
assert gates['geometry']['valid_annual_masks']==82
assert not gates['registered_landmarks']['outside_more_than_one_metre']
# Only 1945 and 2026 occur outside the Peak shot. Screen the entire schedule.
cal=collections.defaultdict(set)
sun=[]
for f in range(1,8161):
    k,u,label=shot(f);y=frame_year(f)
    cal[k].add(int(y));sun.append(solar(f))
    if k!='peak':assert y in (1945,2026)
deltas=np.diff(sun,axis=0)
assert np.all(deltas[:,0]>=0) and np.abs(deltas).max()<.1
assert len(cal['peak'])==82
for k in ('taio','ngong','tsing'):
    assert cal[k]=={2026}
    for r in rowset('shots/'+k+'/rows.csv'):
        assert T[r['id']]==r and num(r['start'],-1)<=2026<num(r['end'],9999)
for k in ('lion','saikung'):assert cal[k]=={1945,2026}
assert {k for k in T if k.startswith('saikung_') and num(T[k]['start'],-1)<=1945}=={'saikung_popinchau','saikung_kwunmun'}
report=dict(timeline_sha256=hashlib.sha256(Path('timeline.csv').read_bytes()).hexdigest(),calendar_frames=len(sun),solar_max_step_degrees=float(np.abs(deltas).max()),years=years,parcel_count=len(S),coverage_dates=163,city_ids=G['ids'],height_checked=len(G['observed_m']),harbour_ids=harbour['timeline_rows'],harbour_times=harbour['checked'],harbour_notes=harbour['warnings'],camera_matches=G['camera_matches'],independent_source_heights=heights,ranking_pairs=pairs,shore_checks=gates['registered_landmarks'],errors=[])
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS',report['timeline_sha256'])
