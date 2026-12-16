from pathlib import Path
from PIL import Image
import numpy as np
import json,itertools
D=Path('stage1')
folders=['r05','checks/replay','checks/repeat-frame','checks/repeat-year','checks/repeat-alone']
data={}
for s in folders:
    p=D/s/'peak_r05_f4861.png'
    if not p.exists():continue
    meta=json.loads(p.with_suffix('.json').read_text())
    if not data:m=meta
    for k in ('stats','eye','target','az','alt','year','frame','samples','shot','lens','engine','oidn_gpu','transform','composite'):
        assert m[k]==meta[k]
    data[s]=np.array(Image.open(p),dtype=np.int16)
out=[]
for i,j in itertools.combinations(data,2):
    err=np.abs(data[i]-data[j])
    out.append(dict(first=i,second=j,mae=float(err.mean()),maximum=int(err.max()),changed_channels=int((err>0).sum()),changed_pixels=int((err.max(axis=2)>0).sum())))
    print(i,j,err.max(),round(err.mean(),6),np.count_nonzero(err))
(D/'checks/differences.json').write_text(json.dumps(out,indent=2))
out=[]
for version in ('AUTO','FULL','NODITHER','FIXED','PREFILTER','FIXEDDITHER'):
    files=[D/f'checks/precision/{version}{i}/peak.png' for i in (1,2)]
    if all(p.exists() for p in files):
        x,y=[np.asarray(Image.open(p),dtype=np.int16) for p in files]
        err=np.abs(x-y)
        ref=np.abs(x-data['r05'])
        out.append(dict(compositor=version,mae=float(err.mean()),maximum=int(err.max()),different=int((err>0).sum()),vs_r05_max=int(ref.max()),vs_r05_mae=float(ref.mean())))
if out:print(out);(D/'checks/precision.json').write_text(json.dumps(out,indent=2))
