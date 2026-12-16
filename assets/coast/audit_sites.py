"""Compare non-estimated survey years with centre points of reclaimed-land sites."""
from coast import *
import pyarrow as pa
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
import pyarrow.parquet as pq
import numpy as np
import json

df=pq.read_table('assets/age/buildings.parquet', columns=['name','id','year','year_source','geometry','height'], use_threads=False,
                 filters=[('year_estimated','=',False),('year_conflict','=',False),('year','<=',2018),('height','>=',15)]).to_pandas(use_threads=False)
geom=s.from_wkb(df.geometry.values)
centres=s.centroid(geom)
x=s.get_x(centres)-835000
y=s.get_y(centres)-817000
points=s.points(x,y)
g=s.box(-5000,-2000,8000,6000)
s.prepare(present())
s.prepare(land(1945))
ix=g.contains(points) & present().contains(points) & ~land(1945).contains(points)
df=df.loc[ix].copy()
df['x']=x[ix]
df['y']=y[ix]
df['area']=s.area(geom[ix])
df['d']=0.
print('matched',len(df))
for yr,sub in df.groupby('year'):
    l=land(yr).intersection(g)
    pts=s.points(sub.x,sub.y)
    df.loc[sub.index,'d']=s.distance(pts,l)
errors=df[df.d>1].copy().drop(columns='geometry')
errors['vol']=errors.area*errors.height
errors=errors.sort_values('vol',ascending=False)
errors.to_csv(base/'sites.csv',index=False)
print('outside',len(errors))
print(errors.head(25).to_string(index=False,float_format='%.0f'))
stats=dict(matched_non_estimated_age_records=len(df),outside_more_than_1m=len(errors),
           minimum_height_m=15,maximum_included_year=2018)
path=Path('assets/kowloon/geometry.json')
if path.exists():
    hotel=next(v for v in json.loads(path.read_text())['entries'] if v['key']=='regent')
    tests=[]
    for building in hotel['pieces']:
        area=s.Polygon(building['xy'])
        tests.append(dict(id=building['id'],area_m2=round(area.area,2),
                          outside_1979_m2=round(area.difference(land(1979)).area,2)))
    stats['regent_hotel']=tests
(base/'sites.json').write_text(json.dumps(stats,indent=2)+'\n')
