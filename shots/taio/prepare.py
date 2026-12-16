"""Make the Sun Ki bank sections and building register from the shared LandsD outline."""
import csv,json,math,os,random
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import pyogrio
import pyarrow.parquet as pq
from pyproj import Transformer
from shapely import affinity,LineString,get_parts

ROOT = Path(__file__).parent
LAND = 'https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building'
PANG = 'https://www.epd.gov.hk/eia/files/applications/en/pp_211/eia_1876/progress/action_1937/EIA%20HTML/Volume%201/EIA_Tai%20O_10_Cultural%20Heritage.htm'
PHOTO = 'https://commons.wikimedia.org/wiki/File:Tai_O_stilt_houses_05-06-2022.jpg'
BRIDGE = 'https://www.td.gov.hk/en/traffic_notices/index_id_86397.html https://sslo.cedd.gov.hk/en/whatsnew/index-id-134.html https://www.openstreetmap.org/way/1202242138'
lines={i:p for i,_,p in json.loads((ROOT/'canal.json').read_text())}
E,N=lines[244106712][1]
o=(804000+E,813000+N)
ll=Transformer.from_crs(2326,4326,always_xy=True)
cs,sn=math.cos(math.radians(35)),math.sin(math.radians(35))
def xy(x,y):
    return (x-E)*cs+(y-N)*sn, -(x-E)*sn+(y-N)*cs
def lonlat(x,y):
    return [round(c,7) for c in ll.transform(o[0]+cs*x-sn*y,o[1]+sn*x+cs*y)]

gpkg = next(Path('data/age').glob('Building_Outline*.gpkg'))
df = pyogrio.read_dataframe(gpkg,layer='Building',bbox=(803730,812990,804070,813350))
ages=pq.ParquetFile('assets/age/buildings.parquet').read(columns=['csuid','year','year_estimated'],use_threads=False).to_pandas(use_threads=False).set_index('csuid')
zones = {1109186631:(-1,7,65.2),1109182405:(-1,87,109.5),1109176991:(-1,120,259.5),
         1109178103:(-1,269,288),1109685264:(1,7.4,138),1810135808:(1,139,149),
         1810135806:(1,151.5,156),1109183948:(1,159.5,165),1109184241:(1,173,179),
         1109185130:(1,184,194),1109183013:(1,197.5,207.8),1810135804:(1,207.9,211),
         1109179770:(1,216,231)}
items,rows=[],[]
for b in df.sort_values('BuildingID').itertuples():
    p=affinity.rotate(affinity.translate(b.geometry,-o[0],-o[1]),-35,origin=(0,0))
    ident=int(b.BuildingID)
    x,y=p.centroid.coords[0]
    front=ident in zones
    if not front and not(16<y<288 and abs(x-9)<min(65,.70*y+8) and p.area>11 and p.bounds[1]>0):continue
    rng=random.Random(ident)
    age = ages.loc[b.BuildingCSUID] if b.BuildingCSUID in ages.index else None
    dated = age is not None and math.isfinite(age.year) and not age.year_estimated
    start = int(age.year) if dated else int(b.DateCreate.year)
    z0 = round(float(b.BaseHeight),2) if math.isfinite(b.BaseHeight) else (3.46 if front else 3.1)
    top = round(float(b.TopHeight),2) if math.isfinite(b.TopHeight) else round(z0+(3.6 if front else rng.uniform(2.7,4.5)),2)
    if top-z0 < 1.2:continue
    rec=dict(id=ident,year=start,base=z0,top=top)
    short='左岸' if x<10 else '右岸'
    note=[f'CSDI {b.BuildingCSUID}']
    if not dated:note.append('落成年不详，暂按首次建档年估计')
    if not math.isfinite(b.TopHeight+b.BaseHeight):note.append('高度估计')
    if front:
        side,lo,hi=zones[ident]
        count=max(1,round((hi-lo)/5.65))
        limits=[lo]+[lo+(hi-lo)*i/count+rng.uniform(-.82,.82) for i in range(1,count)]+[hi]
        spans=[]
        for a,c in zip(limits,limits[1:]):
            vals=[]
            for frac in (.16,.36,.5,.64,.84):
                v=a+(c-a)*frac
                cross=p.intersection(LineString([(-90,v),(95,v)]))
                if not cross.is_empty:
                    l,_,r,_=cross.bounds
                    vals.append((l,r) if side>0 else (r,l))
            if not vals:continue
            edge,rear=sorted(vals,key=lambda v:v[0]*side)[len(vals)//2]
            spans.append([round(v,2) for v in (edge,a,c,min(16.,max(3.,abs(edge-rear))))])
        rec.update(side=side,spans=spans)
        note.append(f'按临水轮廓划分 {len(spans)} 个棚屋段，分户、外梯、灯具和木桩为估计')
    else:
        rec['ring']=[[round(a,2),round(c,2)] for a,c in max(get_parts(p),key=lambda g:g.area).simplify(.18).exterior.coords[:-1]]
        if len(rec['ring'])<3:continue
    items.append(rec)
    rows.append([f'taio_{ident}',f'大澳{short}{"棚屋" if front else "后排村屋"} {ident}',str(start) if dated else '估计'+str(start),'',round(top-z0,2),'C',LAND+(' '+PANG if front else ''),*lonlat(x,y),'。'.join(note)])
bridge=[xy(*pt) for pt in lines[1202242138]]
rows += [['taio_tam','大澳宝珠潭桥可见跨段',2026,'',6.8,'B',BRIDGE,*lonlat(*[sum(k)/2 for k in zip(*bridge)]),'2026年5月4日启用。全长约120米、净宽约3米，本镜头仅建过河段。高程估计。'],
         ['taio_marsh','新基水道潮间带','估计1945','','','B',LAND+' https://commons.wikimedia.org/wiki/File:Tai_O_fisherman%27s_village.jpg',*lonlat(10,40),'非建筑。水道早于本片。局部剖面与这一潮位下的泥滩边缘为估计。'],
         ['taio_boats','大澳小艇与停泊舢板','估计2022','',2.3,'C',PHOTO+' https://www.discoverhongkong.com/eng/place-to-go/travel.guide-tai-chung-bridge.html',*lonlat(10,27),'可移动物件，按照片年代登记，具体船龄、尺寸、航迹估计。']]
(ROOT/'sites.json').write_text(json.dumps(dict(origin=o,bridge=bridge,blocks=items),separators=(',',':')))
with (ROOT/'rows.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('id name start end height grade source lon lat notes'.split())
    w.writerows(rows)
for b in items:
    if 'spans' in b:print(b['id'],b['spans'])
print('Camera',lonlat(7.8,0),lonlat(7.8,4.2),len(items),'blocks',sum(len(b.get('spans',())) for b in items),'bays',bridge)
