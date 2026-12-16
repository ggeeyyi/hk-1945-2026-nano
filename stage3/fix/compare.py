"""Direct original-vs-new for other shots, studio test vs packaged for the edited shot."""
from pathlib import Path
from PIL import Image,ImageChops
import csv,json
from hashlib import sha256
import numpy as np
root=Path('stage3/fix')
bench=root/'final64/bench'
rows=[]
sig=Path('stage3/release.txt').read_text().strip()
cases=sorted(bench.glob('[0-9][0-9][0-9][0-9].json'))
assert len(cases)==64
for point in sorted((root/'lookB').glob('[0-9][0-9][0-9][0-9].json')):
    meta=json.loads(point.read_bytes())
    assert meta['release']==sig and meta['samples']==192
    assert meta['sha256']==sha256(point.with_suffix('.png').read_bytes()).hexdigest()
    seal=meta.pop('record_sha256')
    assert seal==sha256(json.dumps(meta,sort_keys=True,allow_nan=False).encode()).hexdigest()
for src in cases:
    current=json.loads(src.read_bytes())
    target=root/'lookB' if current['shot']=='peak' else root.parent/'bench'
    if not (target/src.name).exists() and current['shot']=='peak':continue
    prior=json.loads((target/src.name).read_bytes())
    keys=['frame','shot','eye','target','lens','year','az','alt','samples','label_sha256','shutter','seed','exposure','width','height']
    assert all(current[field]==prior[field] for field in keys)
    path=src.with_suffix('.png')
    with Image.open(path) as a,Image.open(target/path.name) as b:
        hist=ImageChops.difference(a.convert('RGB'),b.convert('RGB')).histogram()
        h=np.array(hist).reshape((3,256)).sum(axis=0)
    rows.append(dict(frame=current['frame'],shot=current['shot'],reference=str(target/path.name),
                     max_delta=np.nonzero(h)[0][-1],p99=np.searchsorted(h.cumsum(),.99*h.sum()),
                     mae=float(np.average(np.arange(256),weights=h)),over_4=int(h[5:].sum())))
with (root/'comparison.csv').open('w') as fp:
    w=csv.DictWriter(fp,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for peak in (False,True):
    sub=[r for r in rows if (r['shot']=='peak')==peak]
    print('peak' if peak else 'others',len(sub),{field:max(r[field] for r in sub) for field in ('max_delta','mae','p99','over_4')})
assert len(rows)==48 and max(r['p99'] for r in rows)<=1
