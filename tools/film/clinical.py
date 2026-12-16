"""Correct an occupation-permit spatial join without changing old parcel random seeds."""
import numpy as np,csv,json
from pathlib import Path
d=Path('assets/city')
fn=d/'rows.csv'
a=dict(np.load(d/'data.npz'))
with fn.open() as fh: rows=list(csv.DictReader(fh))
k=next(i for i,r in enumerate(rows) if r['id']=='age_3155414771T20250819')
r=rows[k]
assert len(rows)==len(a['ix']) and a['start'][k] in (1958,2025) and abs(a['h'][k]-161.3)<.01
assert abs(a['x'][k]+3445)<10 and abs(a['y'][k]+2229)<10
a['start'][k]=2025
a['estimated'][k]=True # two dates of substantial completion, neither a single opening date
a['wall'][k]=11
r['start']='估计2025'
r['notes']='玛丽医院新楼。原1958年入伙记录属前身，剔除误配。按发展局2025年初建筑工程大致完成，医管局年报为2024年12月，未将全面营运作为建成年。'
r['source']=' '.join(dict.fromkeys(r['source'].split()+['https://www.info.gov.hk/gia/general/202611/13/P2026111300247p.htm','https://www3.ha.org.hk/CC_Publication/HA_Annual_Report_2024-25.pdf#page=61']))
with (d/'rows.tmp').open('w',newline='') as o:
    w=csv.DictWriter(o,fieldnames=r.keys());w.writeheader();w.writerows(rows)
np.savez(d/'clinical.npz',**a)
(d/'rows.tmp').replace(fn);(d/'clinical.npz').replace(d/'data.npz')
print(k,rows[k],a['start'][k])
