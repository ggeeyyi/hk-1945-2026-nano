"""Assemble the production register, preserving estimates as explicit text."""
import csv,json,collections,re
from pathlib import Path
D=Path('stage1/checks')
HEAD='id,name,start,end,height,grade,source,lon,lat,notes'.split(',')
counts=collections.Counter()
files={}
seen=set()
with Path('timeline.tmp').open('w',encoding='utf8',newline='') as out:
    w=csv.DictWriter(out,fieldnames=HEAD)
    w.writeheader()
    for p in sorted([*Path('assets').glob('*/rows.csv'),*Path('shots').glob('*/rows.csv')]):
        n=0
        for r in csv.DictReader(p.open(encoding='utf-8-sig')):
            if not r['id']: continue
            if r['id'] in seen: raise ValueError(('duplicate',r['id'],p))
            seen.add(r['id'])
            assert r['grade'] in ('A','B','C') and 'http' in r['source'],(p,r)
            if r['grade']=='C' and ('估' in r['notes'] or '估' in (r['start']+r['end']+r['height'])):
                counts['C_estimated']+=1
            counts[r['grade']]+=1
            n+=1
            w.writerow(r)
        files[str(p)]=n
Path('timeline.tmp').replace('timeline.csv')
report=dict(counts=counts,files=files,total=sum(files.values()))
print(report)
(D/'counts.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
