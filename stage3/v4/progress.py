from pathlib import Path
from collections import Counter
import json,time
for name,expected in [('v4/clips/saikung',120),('v4/clips/peak',120),('bench',64),('v4/preview',8160)]:
    folder=Path('stage3')/name
    files=sorted(folder.glob('[0-9][0-9][0-9][0-9].json'))
    print(name,len(files),'/',expected,'remaining',expected-len(files))
    if name=='bench':
        data=[json.loads(p.read_text()) for p in files]
        groups=json.loads(Path('stage3/plan.json').read_text())
        for i,frames in enumerate(groups):
            rows=[d for d in data if d['frame'] in frames]
            print(i+1,sorted(set(d['shot'] for d in rows)),len(rows),'/',len(frames),'avg',round(sum(x['total_s'] for x in rows)/max(1,len(rows)),1))
