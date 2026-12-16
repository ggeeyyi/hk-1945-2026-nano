"""Hand fit low-rise proxy blocks to HD30 precincts and reject overlaps."""
from pathlib import Path
import numpy as np,csv,json
from shapely import box,Polygon
from shapely.affinity import rotate
from pyproj import Transformer
D=Path('assets/east')
inv=Transformer.from_crs(2326,4326,always_xy=True)
blocks=[]
def row(label,end,x,y,w,d,angle,n,dx,dy):
    for j in range(n):
        blocks.append((label,end,x+j*dx,y+j*dy,w-(j%3)*2,d,angle))
row('旧海军船坞西岸仓库',1960,-232,-1205,74,20,74,4,26,7)
row('旧海军船坞乾坞沿岸',1960,-86,-1185,60,17,75,3,23,7)
row('旧海军船坞南仓',1962,-218,-1302,60,18,-16,3,62,-17)
row('旧海军船坞厂房',1962,-78,-1361,75,22,-40,4,18,24)
row('旧海军船坞东岸',1962,173,-1342,71,19,51,3,20,-16)
row('旧海军船坞南缘',1965,-33,-1443,70,20,52,3,24,-17)
row('威灵顿兵房',1979,117,-1446,84,16,-3,4,96,-5)
row('威灵顿兵房',1979,106,-1515,80,17,-3,4,96,-5)
row('威灵顿兵房',1979,180,-1390,62,15,51,4,47,1)
row('威灵顿兵房附属楼',1979,92,-1480,49,14,-2,7,56,-3)
row('维多利亚兵房',1980,50,-1578,67,17,-5,3,78,-6)
row('维多利亚兵房',1984,48,-1614,54,16,-8,4,68,-7)
row('维多利亚兵房',1984,45,-1667,52,14,-14,4,65,-9)
row('维多利亚兵房',1982,-106,-1565,61,16,-37,3,64,-30)
row('维多利亚兵房',1983,-180,-1626,51,14,-8,4,62,2)
row('维多利亚兵房',1983,-222,-1592,46,13,-11,4,57,-4)
row('维多利亚兵房',1982,-182,-1713,48,15,-12,3,59,-2)
row('域多利兵房山坡附楼',1986,-269,-1684,49,14,-14,4,65,-7)
row('添马舰岸侧低楼',1976,-138,-1238,52,20,-16,3,57,-19)
row('添马舰岸侧低楼',1995,8,-1326,67,22,-16,3,85,21)
row('添马舰岸侧低楼',1995,12,-1290,53,19,-16,3,79,20)
row('添马舰岸侧低楼',1995,30,-1220,48,18,-16,3,63,19)
land=np.load('assets/city/first.npy',mmap_mode='r')
src='https://data.gov.hk/en-data/dataset/hk-landsd-openmap-historical-maps https://www.amo.gov.hk/filemanager/amo/common/form/HIA_Report_RB_rev.pdf#page=62'
structures={};entries=[];used=[]
city=np.load('assets/city/data.npz')
x,y,start0,end0,ix,offset,v=[city[k] for k in ('x','y','start','end','ix','offset','xy')]
for i in np.where((start0<=1995)&(abs(x)<610)&(y>-1900)&(y<-930))[0]:
    n=ix[i];p=Polygon(v[offset[n]:offset[n+1]])
    if p.is_valid: used.append((p,start0[i],end0[i]))
for r in json.loads((D/'forms.json').read_text()).values():
    for p in r['parts']:
        used.append((Polygon(p['p']),r['start'],r['end'] or 9999))
for j,(label,end,x,y,w,d,a) in enumerate(blocks):
    h=[8.4,11.6,8.7,12.6,14.1,9.7][j%6]
    p=rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),a)
    start=1963 if '添马' in label else 1945
    if any(land[round((v+5500)/4),round((u+5500)/4)]>start-1900 for u,v in list(p.exterior.coords)+[(x,y)]):continue
    occupied=[q for q,s,e in used if s<end and e>start and q.distance(p)<40]
    selected=None
    for scale in (1,.79,.63):
        for ax,ay in ((0,0),(-8,0),(8,0),(0,8),(0,-8),(-16,0),(16,0),(0,-16),(0,16),(-12,-12),(12,12)):
            u,v0=x+ax,y+ay
            r=rotate(box(u-w*scale/2,v0-d/2,u+w*scale/2,v0+d/2),a)
            if any(land[round((v1+5500)/4),round((u1+5500)/4)]>start-1900 for u1,v1 in list(r.exterior.coords)+[(u,v0)]):continue
            if any(r.distance(q)<.75 for q in occupied):continue
            selected=(u,v0,r,w*scale)
            break
        if selected:break
    if not selected:continue
    x,y,p,w=selected
    used.append((p,start,end))
    if '船坞' in label or '添马' in label:
        url='https://www.amo.gov.hk/filemanager/amo/common/form/south_island_line_awb_final_report_v2.pdf#page=38'
    else:url='https://hkp.lcsd.gov.hk/en?id=53'
    name='old'+str(j).zfill(3)
    lon,lat=inv.transform(x+835000,y+817000)
    structures[name]=dict(x=x,y=y,w=w,d=d,a=a,h=h,j=j,start=start,end=end)
    entries.append(['east_'+name,label+' · '+str(j+1),'估计'+str(start),'估计'+str(end),h,'C',src+' '+url,round(lon,7),round(lat,7),'HD30 1947 区域复原，单体布局、楼高及拆建年份估计。起年为片中可见起点。'])
(D/'historic.json').write_text(json.dumps(structures))
with (D/'rows.csv').open() as f:rows=[r for r in csv.reader(f) if not r[0].startswith('east_old')]
with (D/'rows.csv').open('w',newline='') as f:csv.writer(f).writerows(rows+entries)
print('old blocks',len(entries))
