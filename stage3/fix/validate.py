"""Unchanged shots must still be the same images. Updated frames have a single new signature."""
from collections import Counter
from pathlib import Path
import json, hashlib, sys
import numpy as np
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(root))
from stage3.validate.check import Snapshot, pairs, evolution
release=(here.parent/'release.txt').read_text().strip()
prev=here.parent/'v4/preview'
updated=here/'preview'
snapshot=Snapshot(updated)
assert [int(rec.stem) for rec in snapshot.entries]==list(range(1,8161))
changed=Counter()
sources=Counter()
idx=json.loads((here/'centre.json').read_text())['index']
with np.load(root/'assets/city/data.npz') as d, np.load(here/'before/assets/city/data.npz') as old:
    assert set(d.files)==set(old.files)
    assert {k for k in d if not np.array_equal(d[k],old[k])}=={'start'}
    assert np.where(d['start']!=old['start'])[0].tolist()==[idx]
    assert d['estimated'][idx] and d['kind'][idx]==0
    def first(data):
        return 1082+((int(data['start'][idx])-1945)*400+8)//9+(31*int(data['ix'][idx])%4)*4
    a,b=first(old),first(d)
assert (a,b)==(1357,3802)
for rec in snapshot.entries:
    i=int(rec.stem)
    meta=json.loads(rec.data)
    assert meta['frame']==i
    if not 721<=i<=5040:
        for name in (rec.name,rec.stem+'.png'):
            assert (updated/name).resolve()==(prev/name).resolve(),name
        assert meta['revision']==(3 if i>=5941 else 4)
        sources['retained_v'+str(meta['revision'])]+=1
        continue
    sources['current']+=1
    assert meta['release']==release and meta['revision']==4
    assert not (updated/rec.name).is_symlink() and not (updated/(rec.stem+'.png')).is_symlink()
    earlier=json.loads((prev/rec.name).read_bytes())
    for field in ('shot','frame','year','az','alt','eye','target','lens','u',
                  'label_sha256','fps','exposure','samples','mode','width','height','shutter','seed'):
        assert meta[field]==earlier[field],(i,field)
    st,ref=meta['stats'],earlier['stats']
    for key in set(ref)|set(st):
        if ref.get(key)!=st.get(key):
            changed[key]+=1
            assert key.startswith('C_'),(i,key)
    for key in ('C_visible','C_estimates'):
        assert st[key]-ref[key]==(-1 if a<=i<b else 0),(i,key,st[key],ref[key])
    sig=meta.pop('record_sha256')
    assert sig==hashlib.sha256(json.dumps(meta,sort_keys=True,allow_nan=False).encode()).hexdigest()
print('source split',sources,'changed stats',changed,flush=True)
assert sources=={'current':4320,'retained_v4':1620,'retained_v3':2220}
p=pairs.inspect(snapshot,False)
q=evolution.inspect_preview(snapshot,False)
# Keep the raw result of the previous single-version checker for transparency.
# Validate the one known review-only exception using exact source paths above.
errors={k:v for k,v in p['anomaly_counts'].items() if k!='mixed_sources'}
print('replay',p['anomaly_counts'],q['status'],q['errors'],flush=True)
ok=not errors and q['status']=='CONSISTENT' and q['metadata']['matched']==4320 and not p['missing']
result=dict(status='PASS' if ok else 'FAIL',errors=errors,release=release,sources=sources,
    verified_reused_pairs=3840,updated_camera_sun_year_titles_preserved=4320,
    changed_statistics=changed,estimated_count_minus_one=[a,b-1],
    explanation='mixed_sources on the original single-version check is expected for the unchanged v3 tail. All 3840 reused path pairs were checked. Every updated image record must match the new release. No exception for production.',
    single_version_test=p,peak=q)
(here/'validate.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
assert ok,(errors,q['errors'])
