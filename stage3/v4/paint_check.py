"""Check adjacent RGB differences inside projected paint boxes. Includes occluders."""
import csv, json, statistics
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
here=Path(__file__).resolve().parent
out=[]
for job in json.loads((here/'paint.json').read_text()):
    start,end=job['begin'],job['last']
    prev=None; local=[]
    for f in range(start-12,end+13):
        with Image.open(here/'preview'/f'{f:04}.png') as img:
            assert img.size==(960,540)
            patch=img.crop(job['rect'])
        if prev is not None:
            d=ImageStat.Stat(ImageChops.difference(patch,prev))
            local.append(dict(name=job['name'],to_frame=f,mae=round(statistics.mean(d.mean),6),
                               max_abs=max(c[1] for c in d.extrema),boundary=int(f in [start,end])))
        prev=patch
    print(job['name'], 'count',len(local),'median',statistics.median(row['mae'] for row in local),
          'worst',max(local,key=lambda r:r['mae']), 'boundaries',[row for row in local if row['boundary']])
    out+=local
with (here/'paint.csv').open('w',newline='') as fp:
    writer=csv.DictWriter(fp,fieldnames=list(out[0]));writer.writeheader();writer.writerows(out)
