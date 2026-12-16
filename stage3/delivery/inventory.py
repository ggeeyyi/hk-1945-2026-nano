"""Check the locked metadata and replaced PNG digests without modifying the delivered frames."""
import csv,hashlib,json,sys,math,re
from pathlib import Path
from collections import Counter
from statistics import mean,median
from functools import lru_cache
out=Path(__file__).resolve().parent
root=out.parents[1]
sys.path.insert(0,str(root))
from stage3.validate.check import Snapshot,pairs,evolution
from tools.film import timing
release=(root/'stage3/release.txt').read_text().strip()
assert release=='289f0e8df5055ae7733f348230697ef17c19e1979224ec6ce222368200adbaa3'
q=root/'quarantine/20261214-black'
archive={int(p.stem):p for p in q.glob('????.json') if p.stem.isdigit()}
assert len(archive)==1155
labels=root/'stage2/audit/type/3840'
@lru_cache(None)
def label(shot,year):
    return hashlib.sha256((labels/f'{shot}-{year}.png').read_bytes()).hexdigest()
def parse(raw):
    d=json.loads(raw)
    sig=d.pop('record_sha256')
    assert sig==hashlib.sha256(json.dumps(d,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return d
source=root/'frames'
paths={p.name for p in source.iterdir()}
expected={f'{i:04}.{ext}' for i in range(1,8161) for ext in ('jpg','png','json')}
assert paths==expected,(len(paths),sorted(expected-paths)[:5],sorted(paths-expected)[:5])
snap=Snapshot(source)
snap.name='final'
shots=Counter()
changes=Counter()
replaced=[]
times=[]
timeline_fields=('frame','shot','year','u','eye','target','lens','alt','az','release','label_sha256',
                 'mode','revision','width','height','shutter','fps','exposure','samples','seed')
for i,record in enumerate(snap.entries,1):
    d=parse(record.data)
    name=timing.shot(i)[0]
    assert int(record.stem)==d['frame']==i
    assert d['mode']=='final' and d['revision']==4 and d['release']==release
    assert [d['width'],d['height'],d['fps'],d['samples'],d['shutter'],d['exposure'],d['seed']]==[3840,2160,60,192,.5,0,1945]
    assert d['shot']==name and abs(d['year']-timing.frame_year(i))<1.e-8
    assert d['label_sha256']==label(name,int(d['year'])),i
    assert d['oidn_gpu'] and d['denoiser']=='OPENIMAGEDENOISE' and d['engine']=='CYCLES'
    assert d['transform']=='AgX' and d['composite']=='GPU'
    key=next(f'{a*60+1:04}-{b*60:04} {s}' for s,a,b,_ in timing.SHOTS if a*60<i<=b*60)
    shots[key]+=1
    times.append(d['total_s'])
    if i in archive:
        old=parse(archive[i].read_bytes())
        assert old['sha256']!=d['sha256'],i
        assert all(old[k]==d[k] for k in timeline_fields),i
        replaced.append(dict(frame=f'{i:04}',shot=name,year=int(d['year']),isolated_png_sha256=old['sha256'],final_png_sha256=d['sha256']))
        changes[key]+=1
assert len(replaced)==len(archive)
with (out/'replaced.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=replaced[0]);w.writeheader();w.writerows(replaced)
print('Counts and replaced records',dict(shots),dict(changes),flush=True)
camera=pairs.inspect(snap,False)
peak=evolution.inspect_preview(snap,False)
print('Camera replay',camera['status'],camera['anomaly_counts'],'peak',peak['status'],peak['errors'],flush=True)
ok=camera['status']=='PASS' and peak['status']=='CONSISTENT'
data=dict(passed=ok,all_files=len(paths),each_extension=len(snap.entries),shots=shots,release=release,
          replaced=len(replaced),replacements_by_shot=changes,labels=label.cache_info().currsize,
          total_s_mean=mean(times),total_s_median=median(times),total_s_range=[min(times),max(times)],
          camera=camera,peak=peak)
(out/'inventory.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
assert ok
