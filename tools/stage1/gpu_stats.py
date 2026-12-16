"""Summarize run.sh GPU telemetry separately from the wrapper's node-wide 5s average."""
from pathlib import Path
import csv,collections,json,statistics
groups=collections.defaultdict(list)
jobs=[];by_time=collections.defaultdict(dict)
for file in sorted(Path('stage1/gpu').glob('*.csv')):
    rows=[]
    for r in csv.reader(file.open()):
        if len(r)!=5:continue
        try:gpu,util,mem,power=map(float,r[1:])
        except ValueError:continue
        groups[int(gpu)].append((util,mem,power))
        by_time[r[0].split('.')[0]][int(gpu)]=util
        rows.append(util)
    if rows:jobs.append([file.name,len(rows),round(statistics.mean(rows),2),max(rows)])
def stats(seq):
    return dict(n=len(seq),avg_util=round(statistics.mean(u for u,m,p in seq),2),max_util=max(u for u,m,p in seq),peak_mib=max(m for u,m,p in seq),peak_watts=max(p for u,m,p in seq))
per={k:stats(v)for k,v in groups.items()}
sec=[sum(v.values())/8 for v in by_time.values()]
summary=dict(per_card=per,monitored_jobs=len(jobs),job_samples=stats(sum(groups.values(),[])),eight_card_active_window_estimate=round(statistics.mean(sec),2),seconds_with_monitor=len(sec),seconds_8_processes=sum(len(v)==8 for v in by_time.values()),highest_one_second_average=max(sec))
print(summary)
Path('stage1/checks/gpu.json').write_text(json.dumps(summary,indent=2))
with open('stage1/checks/gpu.csv','w') as out:
    w=csv.writer(out);w.writerow(['file','samples','mean_utilization','max_utilization']);w.writerows(jobs)
