"""Build age-constrained parcel meshes. Proxies occupy sites before surviving structures."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','GDAL_NUM_THREADS'):os.environ[k]='1'
import geopandas as gp, shapely as s, numpy as np, pandas as pd
import math,csv,json,sys
from pyproj import Transformer
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from shapely import affinity
D=Path('assets/city')
src='https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building'
op='https://data.gov.hk/en-data/dataset/hk-bd-opendata-building-information'
osm='https://www.openstreetmap.org/copyright'
hist='https://data.gov.hk/en-data/dataset/hk-landsd-openmap-historical-maps'
tr=Transformer.from_crs(4326,2326,always_xy=True)
inv=Transformer.from_crs(2326,4326,always_xy=True)
def prepare():
    g=gp.read_parquet('assets/age/buildings.parquet')
    p=s.centroid(g.geometry.values)
    x=s.get_x(p)-835000;y=s.get_y(p)-817000
    keep=(g.bridge.to_numpy()=='')&(x>=-5300)&(x<10300)&(y>-5200)&(y<8150)&(g.geometry.area.to_numpy()>18)
    g=g[keep].reset_index(drop=True)
    print('surveyed segments',len(g),flush=True)
    supp=pd.read_csv('assets/age/supplement.csv').set_index('id')
    extra=g.id.isin(supp.index)&g.year.isna()
    g.loc[extra,'year']=g.loc[extra,'id'].map(supp.year)
    g.loc[extra,'year_estimated']=g.loc[extra,'id'].map(supp.estimated)
    g.loc[extra,'year_source']='RVD_match'
    print('supplement',int(extra.sum()),flush=True)
    # Fill missing years only where a single OSM building covers the same site.
    og=gp.read_parquet('assets/osm/buildings.parquet')
    og=og[og.start_date.str.fullmatch('(?:18|19|20)[0-9]{2}')].reset_index(drop=True)
    a,b=s.STRtree(g.geometry.values).query(og.geometry.values,predicate='intersects')
    shared=s.area(s.intersection(og.geometry.values[a],g.geometry.values[b]))
    ii=(shared/np.maximum(og.area.to_numpy()[a],g.area.to_numpy()[b])>.70)&(g.year.isna().to_numpy()[b])
    g.loc[b[ii],'year']=og.start_date.to_numpy()[a[ii]].astype(float)
    g.loc[b[ii],'year_source']='OSM'
    print('OSM dates',ii.sum(),flush=True)
    # All-time exclusions for overlapping landmark shells. No future monument is shown as a generic tower.
    import sqlite3
    with sqlite3.connect(str(next(Path('data/age').glob('*.gpkg')))) as db:
        keys=pd.read_sql('select OBJECTID,BuildingCSUID,BuildingID from Building',db)
    kw=json.loads(Path('assets/kowloon/geometry.json').read_text())
    ids=[p['id'] for e in kw['entries'] for p in e['pieces'] if p.get('id')]
    assigned=set(keys.loc[keys.BuildingID.isin(ids),'BuildingCSUID'])
    central=json.loads(Path('assets/central/geometry.json').read_text())
    assigned.update(p['id'].replace('age_','') for e in central for p in e['parts'] if p.get('id'))
    assigned.add('3436216090T20050430')
    excluded=g.csuid.isin(assigned).to_numpy().copy()
    reserved=np.zeros(len(g),'i')
    objids=set()
    tree=s.STRtree(g.geometry.values)
    n=0
    for path in sorted(list(Path('assets').glob('*/clear.csv'))+list(Path('shots').glob('*/clear.csv'))):
        with path.open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                n+=1
                x,y=tr.transform(float(row['lon']),float(row['lat']))
                a,b=float(row['width'])/2,float(row['depth'])/2
                z=affinity.rotate(s.box(x-a,y-b,x+a,y+b),float(row['deg'] or 0))
                ii=tree.query(z,predicate='intersects')
                jj=ii[s.area(s.intersection(g.geometry.values[ii],z))/s.area(g.geometry.values[ii])>.26]
                if row.get('end'):
                    reserved[jj]=np.maximum(reserved[jj],int(float(row['end'])))
                else:excluded[jj]=True
                if row.get('objectid'):
                    objids.update(int(q) for q in row['objectid'].replace(',',' ').split() if q.isdigit())
    excluded|=g.csuid.isin(keys.loc[keys.OBJECTID.isin(objids),'BuildingCSUID']).to_numpy()
    reserved=reserved[~excluded]
    print(n,'clearance polygons / removed',excluded.sum(),flush=True)
    g=g[~excluded].reset_index(drop=True)
    footprints=s.orient_polygons(s.simplify(g.geometry.values,.65,preserve_topology=True))
    pts=s.centroid(footprints)
    x=s.get_x(pts)-835000;y=s.get_y(pts)-817000
    longitude,latitude=inv.transform(x+835000,y+817000)
    h=g.height.to_numpy().copy()
    z=g.base_mpd.to_numpy().copy()
    z=np.where(np.isfinite(z),np.maximum(3.5,z),5.)
    unknownH=~np.isfinite(h)
    h=np.where(unknownH,7,h)
    start=g.year.to_numpy().copy()
    unknown=~np.isfinite(start)
    # Unknown ages get a deterministic local cohort estimate with a height-based lower bound.
    coords=np.c_[x,y,np.minimum(h,140)*2]
    _,idx=cKDTree(coords[~unknown]).query(coords[unknown],k=7)
    start[unknown]=np.median(start[~unknown][idx],axis=1)
    start[unknown]=np.maximum(start[unknown],np.where(h[unknown]>150,1980,np.where(h[unknown]>70,1964,1950)))
    j=np.rint((y+5500)/4).astype('i');i=np.rint((x+5500)/4).astype('i')
    if (D/'first.npy').exists() and '--draft' not in sys.argv:
        land=np.load(D/'first.npy',mmap_mode='r')[j,i].astype('i')+1900
    else:
        if '--draft' not in sys.argv:raise RuntimeError('First-land-year grid required')
        land=np.full(len(x),1945)
    # Do not backdate modern podiums or the airport redevelopment.
    delayedOld=reserved>start
    start=np.maximum(np.maximum(start,reserved),np.where(land>1945,land+1,0)).astype('i')
    delayed=(land>1945)&(np.nan_to_num(g.year.to_numpy(),nan=3000)<=land)
    approx=unknown|unknownH|g.year_estimated.to_numpy()|delayed|delayedOld
    area=s.area(footprints)
    rings=s.get_exterior_ring(footprints)
    ns=s.get_num_coordinates(rings)-1
    v=s.get_coordinates(rings)
    mask=np.ones(len(v),bool);mask[(ns+1).cumsum()-1]=False
    v=(v[mask]-[835000,817000]).astype('f')
    offsets=np.r_[0,ns.cumsum()].astype('i')
    idx=np.arange(len(x))
    valid=(start<=2026)&(h>1.5)&(ns>2)
    # Earlier urban envelopes use 1947/57/70 map districts, not the whole 2026 city.
    downtown=(y<-300)&(y>-2020)&(x<3750)&(z<135)
    kln=(y>50)&(y<4800)&(x<2450)&(x>-1800)&(z<65)
    east=(x>=2400)&(x<3700)&(y>900)&(y<3600)&(z<42)
    northpoint=(x>2800)&(x<4900)&(y<650)&(y>-1600)&(z<60)
    old=(downtown|kln|east|northpoint)
    rng=np.random.default_rng(1945)
    q=rng.random(len(x))
    pioneer=old&(q<np.where(downtown,.96,np.where(kln,.85,.56)))
    early=np.where(pioneer,1945,np.where(z<55,1954,1966)+rng.integers(0,19,size=len(x)))
    early=np.maximum(np.maximum(early,reserved),np.where(land>1945,land+2,1945))
    swap=np.maximum(early,1959+rng.integers(0,20,size=len(x)))
    eligible=valid&(g.kind.to_numpy()=='Tower')&(area<4900)&(z<155)&(x<8050)&(y<5850)&(y>-3100)
    ends=start-1
    m1=eligible&(early<ends)&(early<swap)
    m2=eligible&(swap<ends)
    ix=np.concatenate((idx[valid],idx[m1],idx[m2]))
    begin=np.concatenate((start[valid],early[m1],swap[m2]))
    end=np.concatenate((np.full(valid.sum(),9999),np.minimum(ends,swap)[m1],ends[m2]))
    heights=np.concatenate((h[valid],(rng.integers(2,5,m1.sum())*3.3+1.1),
                 (rng.integers(5,12,m2.sum())*3.15+1.5)))
    kind=np.repeat(np.arange(3),[valid.sum(),m1.sum(),m2.sum()])
    est=(kind>0)|approx[ix]
    seed=rng.integers(0,10000,len(ix))
    wall=np.where(kind==1,seed%4,np.where((begin<1978)|(kind==2),4+seed%5,
                  np.where((heights>95)&(seed%8<4),10+seed%4,5+seed%5)))
    np.savez(D/'data.npz',xy=v,offset=offsets,ix=ix.astype('i'),x=x[ix].astype('f'),y=y[ix].astype('f'),z=z[ix].astype('f'),
             h=heights.astype('f'),wall=wall.astype('i'),start=begin.astype('i'),end=end.astype('i'),kind=kind.astype('i'),
             land=land[ix].astype('i'),estimated=est)
    def lines():
        ids=g.id.to_numpy();names=g.name.to_numpy();sources=g.year_source.to_numpy()
        for k,j in enumerate(ix):
            pre=kind[k]; direct=not pre
            url=src
            if pre:url+=' '+hist
            elif sources[j]=='OSM':url+=' '+osm
            elif 'BD' in sources[j]:url+=' '+op
            elif sources[j]=='RVD_match':url+=' '+supp.at[ids[j],'source']
            reason=('估计旧街区2–4层' if pre==1 else '估计战后混凝土街区') if pre else (('邻域估计年份' if unknown[j] else str(sources[j])) + ('；岸线晚于记录，保守推迟' if delayed[j] else '') + ('；估计高度' if unknownH[j] else ''))
            if not pre and bool(g_conflict[j]):reason+='；来源日期冲突'
            if not pre and delayedOld[j]:reason+='；旧址设施拆除后显示'
            yield (ids[j]+('_old'+str(pre) if pre else ''),('旧楼估计' if pre else (names[j] or ids[j])),
                   ('估计' if est[k] else '')+str(begin[k]),('估计'+str(end[k]) if pre else ''),round(heights[k],2),'C',url,
                   round(longitude[j],7),round(latitude[j],7),reason)
    g_conflict=g.year_conflict.to_numpy()
    with (D/'rows.csv').open('w',encoding='utf8') as out:
        w=csv.writer(out);w.writerow('id,name,start,end,height,grade,source,lon,lat,notes'.split(','));w.writerows(lines())
    counts=dict(current=int(valid.sum()),old=int(m1.sum()),middle=int(m2.sum()),estimated=int(est.sum()),coast_delay=int((delayed&valid).sum()),excluded=int(excluded.sum()),records=len(ix))
    (D/'counts.json').write_text(json.dumps(counts,indent=2))
    print(counts,flush=True)
if __name__=='__main__':prepare()
