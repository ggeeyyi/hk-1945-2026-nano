"""F-20. Only one undated, enclosed 5.1 m component. Preserve all other rows exactly."""
import csv,io,hashlib,json,sqlite3
from pathlib import Path
import numpy as np
import shapely as sh
import pyarrow.parquet as pq
here=Path('stage3/fix')
central='age_3361216075T20060816'
podium='age_3358816105P20060713'
towers=['age_3357416101T20060711','age_3360616097T20060711']
ids=[central,podium]+towers
db=sqlite3.connect(next(Path('data/age').glob('*.gpkg')).resolve().as_uri()+'?mode=ro',uri=True)
dates=db.execute("select BuildingCSUID,WorksDate from BuildingWorksHistory where WorksType='Completion Date' and DataProviderID='BD' and BuildingCSUID in (?,?,?,?)",[k[4:] for k in ids]).fetchall()
assert len(dates)==3 and all(('age_'+k in ids[1:]) and v.endswith('2006') for k,v in dates)
src=pq.read_table('assets/age/buildings.parquet',filters=[('id','in',ids)],use_threads=False)
objs={row['id']:row for row in src.to_pylist()}
a,b=[objs[k] for k in ids[:2]]
inner,outer=[sh.from_wkb(r['geometry']) for r in [a,b]]
fraction=inner.intersection(outer).area/inner.area
assert fraction>.99999 and b['base_mpd']<a['base_mpd']<a['top_mpd']<b['top_mpd']
assert a['year'] is None and b['year']==2006
meta=dict(id=central,related_site=podium,bd_completions=dates,contained_area_m2=inner.area,intersection_fraction=fraction,
          component_mpd=[a['base_mpd'],a['top_mpd']],podium_mpd=[b['base_mpd'],b['top_mpd']],inferred_year=2006)
for path in ['assets/city/rows.csv','timeline.csv']:
    p=Path(path)
    raw=p.read_bytes().splitlines(keepends=True)
    i,= [j for j,v in enumerate(raw) if v.startswith((central+',').encode())]
    r=next(csv.reader([raw[i].decode()]))
    assert r[2] in ('估计1951','估计2006') and r[4]=='5.1'
    r[2]='估计2006'
    r[6]='https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building https://data.gov.hk/en-data/dataset/hk-bd-opendata-building-information'
    r[9]='无独立竣工年。5.1米构件在聚賢居裙楼 age_3358816105P20060713 轮廓及标高范围内，暂按同址裙楼与两座塔楼竣工年估计，原邻域估值1951弃用。'
    s=io.StringIO(newline='')
    csv.writer(s,lineterminator='\r\n' if raw[i].endswith(b'\r\n') else '\n').writerow(r)
    raw[i]=s.getvalue().encode()
    t=p.with_suffix('.change');t.write_bytes(b''.join(raw));t.replace(p)
    if path.startswith('assets'):index=i-1
    assert sum(x!=y for x,y in zip(raw,(here/'before'/path).read_bytes().splitlines(keepends=True),strict=True))==1
dpath=Path('assets/city/data.npz')
d=dict(np.load(dpath))
assert d['start'][index] in (1951,2006) and d['estimated'][index] and d['kind'][index]==0
d['start'][index]=2006
before=dict(np.load(here/'before'/dpath))
assert sum(np.count_nonzero(before[k]!=d[k]) for k in d)==1
if not np.array_equal(d['start'],np.load(dpath)['start']):
    tmp=dpath.with_name('centre.npz');np.savez(tmp,**d);tmp.replace(dpath)
meta['index']=index
(here/'centre.json').write_text(json.dumps(meta,indent=2)+'\n')
print(meta)
