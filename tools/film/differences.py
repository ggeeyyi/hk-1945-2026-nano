from pathlib import Path
from PIL import Image
import numpy as np,sys,json
a,b=map(Path,sys.argv[1:3])
out={}
for path in sorted(b.glob('[0-9][0-9][0-9][0-9].png')):
    if not (a/path.name).is_file():continue
    x,y=[np.asarray(Image.open(p),dtype=np.int16) for p in (a/path.name,path)]
    d=np.abs(x-y)
    out[path.name]=dict(mae=round(d.mean(),6),p99=float(np.percentile(d,99)),maximum=int(d.max()),changed=int(np.count_nonzero(d)),avg=[round(m.mean(),3) for m in (x,y)])
print(json.dumps(out,ensure_ascii=False))
(b/'compare.json').write_text(json.dumps(out,indent=2))
