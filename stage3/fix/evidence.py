"""Trace the selected 1945 parcels to the unmodified official building records."""
from pathlib import Path
import csv,json,sqlite3,numpy as np
import pyarrow.parquet as pq
here=Path('stage3/fix')
pts=json.loads((here/'before/hits.json').read_text())
hits={r['id'].split('_old')[0]:r for r in reversed(pts) if 'id' in r}
archive=next(Path('data/age').glob('*.gpkg'))
db=sqlite3.connect(archive.resolve().as_uri()+'?mode=ro',uri=True)
db.execute('pragma temp_store=memory')
tab={r['id']:r for r in csv.DictReader(open(here/'before/timeline.csv'))}
source={r['id']:r for r in pq.read_table('assets/age/buildings.parquet',columns=['id','csuid','name','height','body_base_mpd','top_mpd','base_mpd','year','year_source','storeys'],use_threads=False,filters=[('id','in',list(hits))]).to_pylist()}
ids=[k[4:] for k in hits]
q='('+','.join(['?']*len(ids))+')'
terms=db.execute('SELECT BuildingCSUID, DataProviderID,WorksDate FROM BuildingWorksHistory WHERE WorksType="Completion Date" AND BuildingCSUID in '+q,ids).fetchall()
raw={a:(b,c,d) for a,b,c,d in db.execute('SELECT BuildingCSUID,BaseHeight,TopHeight,Storeys FROM Building WHERE BuildingCSUID in '+q,ids)}
rows=[]
for k,h in hits.items():
    t=tab[k];prev=tab[h['id']]; src=source[k]
    yr=t['start'];base,top,floors=raw[src['csuid']]
    terms0=[prov+' '+date for csid,prov,date in terms if csid==src['csuid']]
    if src['year_source']=='BD_completion':assert any(y.endswith(yr) for y in terms0)
    assert abs(float(t['height'])-(top-src['base_mpd']))<.02
    assert abs(float(prev['height'])-h['h'])<.01 and prev['start']=='估计1945'
    assert float(yr.removeprefix('估计'))>1945
    row=dict(x=h['pixel'][0],y=h['pixel'][1],parcel=h['row'],proxy=h['id'],begin=prev['start'],end=prev['end'],estimated_h=prev['height'],old_base=round(h['wallbase'],2),terrain_at_hit=h['ground'],later_id=k,name=t['name'],start=yr,base_mpd=src['base_mpd'],top_mpd=top,height=t['height'],body_base_mpd=base,storeys=floors,completion=' / '.join(terms0),source=t['source'])
    print(h['row'],t['name'],yr,round(float(t['height']),1),'original',base,top,floors,'lookup',terms0)
    rows.append(row)
with open(here/'sources.csv','w') as fp:
    w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('HSBC',tab['central_hsbc0']['height'])
