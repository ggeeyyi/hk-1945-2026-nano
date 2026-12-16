"""Parse Blender's Cycles progress stamps. No GPU activity is inferred from a stamp."""
from pathlib import Path
import csv,re,sys
from collections import defaultdict

base=Path('stage3/fix/meter')
partial='--partial' in sys.argv
groups={'preview':('fix-prev-',24,4320),'benchmark':('fix-bench-',8,64)}
report=[]
for mode,(prefix,jobs,expected) in groups.items():
    seen=set()
    for j in (range(721,5041,180) if mode=='preview' else range(1,jobs+1)):
        path=Path('logs')/f'{prefix}{j}.log'
        if not path.is_file() and partial: continue
        work={}
        with path.open() as f:
            for line in f:
                if line.startswith('Fra:'):
                    m=re.match(r'Fra:(\d+).*?Time:(\d+):(\d+\.\d+)',line)
                    if not m:continue
                    k=int(m[1])
                    row=work.setdefault(k,dict(bvh_s=0))
                    now=60*int(m[2])+float(m[3])
                    if 'Updating Scene BVH' in line:
                        if 'bvh_start' not in row:row['bvh_start']=now
                    elif 'bvh_start' in row:
                        row['bvh_s']+=now-row.pop('bvh_start')
                    if 'Sample 0/' in line: row.setdefault('first_sample_s',now)
                    if '| Finished' in line:row['finish']=now
                elif line.startswith('DONE '):
                    parts=line.split()
                    k=int(Path(parts[1]).name)
                    assert k not in seen,(path,k)
                    seen.add(k)
                    row=work.pop(k)
                    setup_s=row['first_sample_s']
                    samples_s=row['finish']-setup_s
                    render=float(parts[4])
                    assert 0<=row['bvh_s']<=setup_s and 0<=samples_s and setup_s+samples_s<=render+.02
                    report.append(dict(mode=mode,job=j,frame=k,build_s=float(parts[3]),before_sample_s=setup_s,
                        bvh_s=round(row['bvh_s'],3),samples_to_finish_s=round(samples_s,3),
                        after_finish_s=round(render-row['finish'],6),render_s=render))
    if not partial:assert len(seen)==expected,(len(seen),expected)
    rows=[r for r in report if r['mode']==mode]
    sums={key:sum(r[key] for r in rows) for key in ('before_sample_s','bvh_s','samples_to_finish_s','after_finish_s','render_s')}
    print(mode,len(rows),'frames, measured call seconds',round(sums['render_s'],3),'percent',
          {k:round(100*v/sums['render_s'],2) for k,v in sums.items()})
if not partial:
    with (base/'path_time.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(report[0]));w.writeheader()
        w.writerows(sorted(report,key=lambda row:(row['mode'],row['frame'])))
