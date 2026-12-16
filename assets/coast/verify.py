"""Write timeline contributions and independent geometric checks. No rendering."""
from coast import base, land, present, zones
from fronts import MAP, OSM, rw
from pyproj import Transformer
from pathlib import Path
import csv
import json
import shapely as s

to_geo=Transformer.from_crs(2326,4326,always_xy=True).transform
from_geo=Transformer.from_crs(4326,2326,always_xy=True).transform
box=s.box(-5000,-2000,8000,6000)

def rows():
    with (base/'rows.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow('id name start end height grade source lon lat notes'.split())
        for p in zones():
            xy=p['footprint'].representative_point()
            lon,lat=to_geo(xy.x+835000,xy.y+817000)
            note=f"成陆过程模型估计 {p['start']} 至 {p['finish']} 年。{p['note']} 边界按图估计，代表点非精确中心，地表高程取地形模块，未查到历史高程。"
            sources=' '.join(dict.fromkeys(p['sources']+[MAP,OSM]))
            w.writerow(['coast_'+p['key'],p['title'],p['record'],'','','B',sources,
                        f'{lon:.7f}',f'{lat:.7f}',note])

def geometry():
    ref=land(1945)
    prev=s.Polygon()
    labels=[1945,1955,1965,1975,1985,1995,2005,2015,2026]
    checks=[]
    for y in range(1945,2027):
        g=land(y)
        assert g.geom_type in ['Polygon','MultiPolygon'] and g.is_valid,(y,s.is_valid_reason(g))
        tile=box.intersection(g)
        lost=prev.difference(tile).area
        assert lost<5,(y,lost)
        prev=tile
        checks.append(dict(year=y,mask_valid=g.is_valid,
                       modelled_added_ha=round((g.area-ref.area)/10000,4),lost_m2=round(lost,4)))
    with (base/'annual.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,checks[0].keys())
        writer.writeheader()
        writer.writerows(checks)
    jumps=[]
    for p in zones():
        y=p['finish']
        v=land(y-1e-6)
        g=land(y)
        assert v.is_valid and g.is_valid
        delta=abs(v.area-g.area)
        jumps.append((delta,y,p['key']))
    assert max(jumps)[0]<30,max(jumps)
    # Deliberately use a non-monotone input order with cold caches.
    ordered=[1995.375,1945,1957.562,1972.75,1985,2015,2006.99,2026]
    hashes={y:s.to_wkb(land(y)) for y in ordered}
    land.cache_clear()
    assert all(s.to_wkb(land(y))==hashes[y] for y in reversed(ordered))
    return dict(valid_annual_masks=len(checks),peak_added_ha={a['year']:a['modelled_added_ha'] for a in checks if a['year'] in labels},
                maximum_one_year_land_loss_m2=max(a['lost_m2'] for a in checks),maximum_delta_over_last_microyear_m2=round(max(jumps)[0],4),
                independent_replay='byte-identical for eight years including four fractional values')

def sites():
    # Raw HD28-1947 runway centreline control points supplied by the airport survey.
    old=[[(3324,4890),(4380,4168)],[(2896,3936),(4219,4464)]]
    for a in old: assert land(1945).covers(s.LineString(a))
    assert not land(1945).intersects(s.LineString([rw(200,0),rw(3390,0)]))
    for y,L in [(1958,2529),(1965,2529),(1970,2529),(1974,3390),(1995,3390),(2026,3390)]:
        for d in (-99,-31,0,31,99):
            seg=s.LineString([rw(0,d),rw(L,d)])
            assert land(y).covers(seg),(y,L,d,seg.difference(land(y)).length)
    assert not land(1970).covers(s.Point(rw(2700,0)))
    for x,y,year,status in [
        (-511,-1272,1945,True),(518,209,1945,True),(-286,-980,1945,False),
        (-408,-925,2005,False),(-408,-925,2011,True),
        (1080,-1185,1955,False),(1080,-1185,1972,True),
        (-46,-1132,1979,True),(56,-1146,1985,False),(56,-1146,1997,True),
        (865,-867,1990,False),(865,-867,1997,True),
        (-545,-732,1990,False),(-545,-732,1998,True),
        (-471,1228,1985,False),(-471,1228,2005,True),
        (1580,850,1945,False),(1580,850,1975,True),
        (2380,1130,1975,False),(2380,1130,2005,True)]:
        assert bool(land(year).covers(s.Point(x,y)))==status,(x,y,year,status)
    return 'HD28 old runways, both 13/31 lengths, ±99 m taxiway offsets and 19 site checks passed'

def landmarks():
    hot=[]
    seen=0
    for mod in ['central','east','kaitak','kowloon']:
        f=Path(f'assets/{mod}/rows.csv')
        if not f.exists():continue
        for row in csv.DictReader(f.open(encoding='utf-8')):
            if row['grade']!='A' or not row['start'].isdigit() or not row['lat'] or not row['lon']:continue
            x,y=from_geo(float(row['lon']),float(row['lat']))
            q=s.Point(x-835000,y-817000)
            if not box.contains(q): continue
            yr=max(1945,int(row['start']))
            d=land(yr).distance(q)
            seen+=1
            if d>1:hot.append((row['id'],yr,round(d,2)))
    return dict(tested_A_centres=seen,outside_more_than_one_metre=hot)

if __name__=='__main__':
    rows()
    result=dict(reclamation_masks=len(zones()),modern_land_parts=len(present().geoms),
                geometry=geometry(),sites=sites(),registered_landmarks=landmarks())
    print(json.dumps(result,indent=2,ensure_ascii=False))
    (base/'verification.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
