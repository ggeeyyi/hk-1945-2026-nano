"""Extract visible point, line, and polygon evidence. Run once from project root."""
import csv, json
from pathlib import Path
import numpy as np
import geopandas as gpd
import pyarrow as pa
from pyproj import Transformer
from shapely.geometry import LineString, Polygon
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
out=Path('shots/tsing')
age=gpd.read_parquet('assets/age/buildings.parquet')
osm={i:p for i,t,p in json.loads(Path('data/tsing/evidence.json').read_text())}
inv=Transformer.from_crs(2326,4326,always_xy=True).transform
data={}
def fixed(p):
    return np.round(np.asarray(p)-np.array([835000,817000]),3).tolist()
def outline(g,tol):
    return fixed(list(g.simplify(tol).exterior.coords)[:-1])
csdi='https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html'
bd='https://static.csdi.gov.hk/csdi-webpage/view/0e55c533715b5da3ae0ca6e6024e90b4/sds_view'
tb='https://www.hyd.gov.hk/en/information_corner/hyd_factsheets/doc/e_Tsing_Ma_Bridge.pdf'
kb='https://www.hyd.gov.hk/en/information_corner/hyd_factsheets/doc/e_Kap_Shui_Mun_Bridge.pdf'
hz='https://www.hyd.gov.hk/en/road_and_railway/road_network/new.html'
hk='https://www.info.gov.hk/info/sar5/eoverview3.htm'
hk2='https://www.hongkongairport.com/hkianews/2013issue060/hkianews2013issue060.pdf'
hk3='https://www.hongkongairport.com/en/media-centre/press-release/2022/pr_1619'
t2='https://www.hongkongairport.com/en/media-centre/press-release/2026/pr_1868'
rows=[]
def add(key,name,yr,h,gr,sources,coords,note):
    lon,lat=inv(*coords)
    rows.append(['tsing_'+key,name,yr,'',h,gr,' '.join(sources),f'{lon:.8f}',f'{lat:.8f}',note])
def way(i):
    return 'https://www.openstreetmap.org/way/'+str(i)
for key,x1,x2,span,name,h,src,ways in [
    ('tmb',824800,826450,1377,'青马大桥',206,tb,[916956799,916956800]),
    ('ksm',823500,824000,430,'汲水门大桥',150,kb,[635348629])]:
    b=age.cx[x1:x2,822500:823900]
    g=b[b.height>120].copy()
    assert len(g)==4
    c=g.centroid
    c=np.array([c.x,c.y]).T
    c=c[c[:,0].argsort()]
    a,d=c[:2].mean(axis=0),c[2:].mean(axis=0)
    dist=np.linalg.norm(d-a)
    assert abs(dist-span)<1
    ax=(d-a)/dist
    ctr=(a+d)/2
    data[key]=dict(center=fixed(ctr),ax=ax.tolist(),pylons=fixed(c),ids=list(g.id))
    print(name,'centres',a,d,'raw span',dist,'axis',ax)
    add(key,name,1997,h,'B',[src,csdi]+list(map(way,ways)),ctr,
        f'1997年5月通车。塔中心取地政总署四塔脚质心，实测跨距{dist:.2f}m，建模归一至{span}m。'+
        ('全长2160m，206m计至索鞍，公铁双层。' if key=='tmb' else '全长820m，斜拉索176根。'))
    if key=='tmb':
        tmb_a=ctr-ax*1183.5
        tmb_b=ctr+ax*976.5
    else:
        ksm_b=ctr+ax*375
viaduct=[ksm_b,*((np.array(osm[26321818])+np.array(osm[26321823][::-1]))[1:-1]/2),tmb_a]
v=LineString(viaduct)
data['viaduct']=fixed(viaduct)
print('Ma Wan alignment length',v.length)
add('viaduct','马湾高架道',1997,'','B',[kb,way(26321818),way(26321823)],v.interpolate(.5,normalized=True).coords[0],
    f'路政署全长503m，六跨；铁路中线接桥端后实长{v.length:.1f}m。路面标高约53–60mPD，地政总署DTM拟合，结构本身高度未核。')
data['islet']=outline(Polygon(osm[29595779]),1.)
data['shore']=fixed(osm[1544485943][8:][::-1])
roads=gpd.read_parquet('assets/osm/roads.parquet').cx[826261:826417,823600:824060]
data['access']=[fixed(g.coords) for g in roads[roads.highway=='service'].geometry]
data['houses']=[]
# Keep the real tall silhouette and named low-rise structures facing the water.
mw=age.cx[824100:824770,823255:824150]
mw=mw[(mw.year.notna())&mw.height.notna()&(mw.year_estimated==False)&(mw.year_conflict==False)&(mw.demolition_conflict==False)&
      ((mw.height>36)|((mw.geometry.area>450)&(mw.name!='')))]
for r in mw.itertuples():
    g=r.geometry
    pt=g.centroid
    add(r.id,r.name or r.id,int(r.year),round(float(r.height),1),'C',[csdi,bd],(pt.x,pt.y),
        f'马湾。记录 {r.csuid}，{r.year_source}，顶标高{r.top_mpd:.1f}mPD。')
    data['houses'].append([int(r.year),float(r.base_mpd),float(r.top_mpd),outline(g,.65),r.id])
print('Ma Wan footprint count',len(mw))
# HK airport + Hong Kong link road. OSM centre lines include displaced thresholds.
data['strip']=[]
for key,name,yr,a,b,src in [('07R','南跑道',1998,510284409,4956469,hk),('07C','中跑道（原北跑道）',1999,1338810691,4956468,hk2),('07L','新北跑道',2022,1034755023,1034755024,hk3)]:
    t=np.array([osm[a][0],osm[b][-1]])
    c=t.mean(axis=0)
    e=(t[1]-t[0])/np.linalg.norm(t[1]-t[0])
    data['strip'].append([yr,fixed([c-1900*e,c+1900*e])])
    add(key,'赤鱲角机场'+name,yr,'','B',[src,way(a),way(b)],c,'场坪标高约7mPD，结构高度未核。按OSM跑道轴绘3.8km，南北端停止道简化。')
rear=list(LineString(osm[617729395]).simplify(24).coords)
data['reclamation']=fixed(rear)
data['terminals']=[]
for k,year,label,url in [
 ('1134919631T20050430',1998,'赤鱲角香港国际机场一号客运大楼',hk),
 ('1167119735T20250917',2026,'赤鱲角机场新二号客运大楼离境设施',t2),
 ('1302919914T20180305',2018,'港珠澳大桥香港口岸旅检大楼',hz)]:
    r=age[age.csuid==k].iloc[0]
    pt=r.geometry.centroid
    data['terminals'].append([year,float(r.base_mpd),float(r.top_mpd),outline(r.geometry,4)])
    add(k,label,year,round(float(r.height),1),'B',[url,csdi],(pt.x,pt.y),
        f'采用启用年份，现状建筑轮廓与楼高用地政总署 {k}。'+('1998年7月6日机场启用，现轮廓含后续改建。' if year==1998 else ''))
hzmb=[572611768,704635448,485524079,485524081,555261353,555261354,704635452,704635451,704635441,704635443,889563312,263954725]
data['hzmb']=[fixed(list(LineString(osm[i]).simplify(7).coords)) for i in hzmb]
add('hzmb','港珠澳大桥香港连接路海上桥段',2018,'','B',[hz,way(572611768),way(704635448)],
    LineString(osm[572611768]).interpolate(.5,normalized=True).coords[0],
    '2018年10月24日通车。只绘香港段可视远景，路面标高估计16–27mPD，结构高度未核。')
(out/'geometry.json').write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
with (out/'rows.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f)
    w.writerow('id,name,start,end,height,grade,source,lon,lat,notes'.split(','))
    w.writerows(rows)
print('rows',len(rows))
