"""Compile georeferenced, dated features and their clearance boxes.
Source GIS © Government of the Hong Kong SAR, Lands Department, CSDI Portal.
Any OSM geometry © OpenStreetMap contributors (ODbL 1.0) is in roads.json.
"""
import csv,json,math
from pathlib import Path
import pyogrio,pyproj
from shapely import Polygon
from shapely.affinity import translate
from shapely.geometry.polygon import orient
D=Path('assets/east')
P=next(Path('data/age').glob('Building_Outline_Public_v20261119*.gpkg'))
g=pyogrio.read_dataframe(P,layer='Building',bbox=(834000,814900,837950,816950)).set_index('OBJECTID')
lonlat=pyproj.Transformer.from_crs(2326,4326,always_xy=True).transform
def ll(x,y): return [round(n,8) for n in lonlat(x+835000,y+817000)]
roads=json.loads((D/'roads.json').read_text())
LAND='https://portal.csdi.gov.hk/csdi-webpage/dataset/landsd_rcd_1637211194312_35158'
TT='https://www.skyscrapercenter.com/'
TC='https://www.tourism.gov.hk/symphony/textonly/english/participating/participating_hk_'
def tc(n): return TC+str(n)+'.html'
def cvu(m): return TT+'building/'+m
SW='https://www.swireproperties.com/en/about-us/history-and-milestones/'
OFFICES='https://ir.swireproperties.com/en/ir/listdocs/listdocs.pdf#page=127'
PAC=TT+'complex/393'
LIP=TT+'complex/311'
LPDES='https://www.mplus.org.hk/en/magazine/exploring-the-hong-kong-architecture-archives-of-wong-ouyang/'
TAMAR='https://www.aud.gov.hk/pdf_e/e61ch04.pdf#page=17'
LEG='https://www.legco.gov.hk/tc/about-legco/history-art-and-architecture.html'
BYP='https://www.hyd.gov.hk/en/our_projects/road_projects/6579th/index.html'
ROADMAP='https://www.hyd.gov.hk/en/information_corner/hyd_factsheets/doc/e_bypass.pdf'
HALL='https://hkie.org.hk/ea/en/project/80'
WINGS='https://hkie.org.hk/ea/en/project/10'
LINK='https://www.hiphing.com.hk/en/projects/details.php?id=12'
CP='https://www.arup.com/globalassets/downloads/arup-journal/the-arup-journal-1993-issue-4.pdf#page=16'
OSM='https://www.openstreetmap.org/way/'
records=[]
boxes=[]
geom={}
def ring(q):
    return [[round(x,2),round(y,2)] for x,y in orient(q,1).exterior.coords[:-1]]
def clear(name,shape,start,end,oid):
    rect=shape.minimum_rotated_rectangle
    p=rect.exterior.coords
    x,y=rect.centroid.coords[0]
    w=math.dist(p[0],p[1]);d=math.dist(p[1],p[2])
    theta=math.degrees(math.atan2(p[1][1]-p[0][1],p[1][0]-p[0][0]))
    boxes.append(['east_'+name,*ll(x,y),round(w+1.6,2),round(d+1.6,2),round((theta+90)%180-90,4),start,end,oid])
def fetch(oid):
    q=g.loc[oid]
    s=translate(q.geometry,-835000,-817000).simplify(0.36)
    assert s.geom_type=='Polygon'
    return s,dict(p=ring(s),base=float(q.BaseHeight),top=float(q.TopHeight),oid=oid,ref=q.BuildingCSUID)
def add(name,label,start,h,oid,sources,notes='',pods=(),end='',grade='A',base=None,ctr=None,override=None):
    s,part=fetch(oid)
    allparts=[part]
    if override is not None: s=Polygon(override)
    clear(name,s,start,end,oid)
    for j,p in enumerate(pods):
        sh,f=fetch(p)
        allparts.append(f)
        clear(f'{name}_{j+1}',sh,start,end,p)
    x,y=ctr or s.centroid.coords[0]
    b=base if base!=None else min(t['base'] for t in allparts)
    if h is None:
        h=round(part['top']-b,1)
        notes+=' 高度按地政总署顶标高减基座地坪。'
    geom[name]=dict(start=start,end=end or None,h=h,x=round(x,2),y=round(y,2),z=b,parts=allparts)
    records.append(['east_'+name,label,start,end,h,grade,' '.join(sources+[LAND]),*ll(x,y),notes+' 地政总署 OBJECTID '+','.join(str(f['oid']) for f in allparts)+'。'])
add('flag','旗杆屋（今茶具文物馆）',1846,None,178624,['https://www.amo.gov.hk/en/historic-buildings/monuments/hong-kong-island/monuments_36/index.html'],'主楼质心，后翼按现状简化，未分战后修复。',ctr=(-215.3,-1485.5))
add('bank','金钟美银中心（原金门大厦）',1975,146,169602,[cvu('bank-of-america-tower/10058')],'入伙纸 H193/75。',pods=[122795])
add('pow','威尔斯亲王大厦（今驻港部队大厦）',1979,113,181229,[tc(13),'https://en.wikipedia.org/wiki/Chinese_People%27s_Liberation_Army_Forces_Hong_Kong_Building'],'旧添马舰海旁的倒杯形塔楼。',pods=[232247])
add('hope','合和中心',1980,222,264885,['https://www.hopewellholdings.com/eng/hhl_milestones_1971_1980.htm',cvu('hopewell-centre/1325'),'https://www.discoverhongkong.com/eng/place-to-go/travel.guide-hopewell-centre.html'],'采用发展商落成记录；高楼数据库列 1981 年、建筑高 222 米。地政总署塔顶测绘标高 220.2 mPD 与建筑高度基准不同。',pods=[334197])
add('shk','新鸿基中心（加层前）',1980,193,173088,[cvu('sun-hung-kai-centre/18352')],'按高楼数据库列的原建筑年，入伙纸 H51/82 较晚。终年为加层替换。',pods=[102323],end=1991)
add('shk_91','新鸿基中心（加层后）',1991,214.5,173088,[cvu('sun-hung-kai-centre/1363')],'1991 年加层，替换原体量。',pods=[102323])
add('far','远东金融中心',1982,176.1,169851,['https://www.wongouyang.com/projects/far-east-finance-centre/',cvu('far-east-finance-centre/2477')],'入伙纸 H155/82，金色幕墙与端部核心筒。',pods=[184273])
add('qgo_low','金钟道政府合署低座',1985,58,180767,[tc(12)],'高度估计，地政总署合并记录高低座，低座范围按东北部平面拆分。',grade='B',override=[(-67,-1524),(-59,-1514),(-18,-1547),(-38,-1573),(-57,-1559),(-34,-1549)])
add('qgo','金钟道政府合署高座',1986,198.7,180767,[tc(12),TT+'hong-kong/queensway-government-office-building/1743/'],'高座位于合署西南。',ctr=(-73,-1572))
for k,lab,oid,h in [('lip1','一座（东南，高塔）',169858,186),('lip2','二座（西北，矮塔）',169855,172)]:
    add(k,'奔达中心（今力宝中心）'+lab,1988,h,oid,[LIP,LPDES,'https://www.lippocentre.com.hk/html/home.php?_screen=Introduction+And+Building+History&_title=Building+Profile'],'编号随地政总署，不沿用旧塔号。按高楼数据库 1988 年竣工与建筑高，入伙纸 H121/87(MTR) 较早。管理处近似楼高口径另见来源说明。',pods=[234270] if k=='lip1' else (),base=5.8)
add('pp1','太古广场一座及商场裙楼',1988,161.8,262826,[cvu('one-pacific-place/3222'),OFFICES,SW],'一期按发展商 1988 年记录，地政总署把一期、二期部分楼座和商场合并标注入伙纸。',pods=[235278])
add('jw','太古广场香港万豪酒店楼座',1988,164.5,176163,[PAC,cvu('jw-marriott-and-the-upper-house/3100')],'入伙纸 H122/88。',pods=[176381])
add('conrad','太古广场港丽酒店',1990,198.9,254437,[cvu('conrad-hong-kong/1730'),'https://ir.swireproperties.com/en/ir/reports/ar2025.pdf#page=218'],'发展商物业表 1990，二期整体至 1991 年完成。',pods=[235505],base=6.1)
add('pp2','太古广场二座连港岛香格里拉酒店',1990,213.1,264916,[cvu('shangri-la-hotel/1379'),OFFICES,SW,'https://www.rvd.gov.hk/doc/en/urban.pdf#page=339'],'差饷物业估价署和办公室落成年为 1990，酒店 1991 年营业，高楼数据库列 1991。按同塔办公室落成年载入体量。',pods=[235469,235668],base=6.1)
add('pp3','太古广场三座',2004,182,7156,[PAC,OFFICES],'入伙纸 HK54/2004(OP)。')
add('h1','香港会议展览中心一期展厅',1988,None,254595,[HALL,tc('06')],'按会展基座范围及平台标高，四幢上盖另列。')
for k,lab,yr,ht,oid,url in [
 ('grand','君悦酒店',1989,132,254780,'grand-hyatt-hong-kong/14547'),
 ('ren','万丽海景酒店',1989,148.9,254779,'renaissance-harbour-view-hotel/10039'),
 ('apart','会展中心服务式公寓',1990,164.9,254783,'grand-hyatt-serviced-apartments/3035'),
 ('office','会展广场办公大楼',1990,181.3,254781,'convention-plaza-office-tower/2258')]:
    add(k,'会展一期上盖'+lab,yr,ht,oid,[HALL,cvu(url)],'按单塔落成及建筑总高度，首层坐落于 56 mPD 会展平台。',base=3.7)
add('cp','中环广场',1992,373.9,98245,[cvu('id/277'),CP,tc('05'),OSM+'27087018'],'含桅杆，屋顶约 310 米，位置按塔体平面质心，裙楼按地政总署。',ctr=Polygon(roads['27087018']['pts']).centroid.coords[0])
add('h2','香港会议展览中心新翼（二期）',1997,None,124558,[WINGS,'https://www.som.com/projects/hong-kong-convention-and-exhibition-centre/'],'双曲屋盖按总轮廓和测绘最高点拟合，建筑师列 55 米，测绘高差 66.7 米。南端连接中庭另列。',ctr=(873,-940),override=[(783,-967),(804,-845),(858,-810),(965,-862),(972,-1018),(795,-1030)])
add('bridge','会展新翼连接通道（扩建前）',1997,38,124558,['https://www.info.gov.hk/gia/general/200510/21/P200510210103.htm',WINGS,LINK],'桥宽和高度估计，位置取两期之间。施工期保留行人通道，终年指扩建版替换。',end=2009,grade='B',override=[(858,-1150),(891,-1148),(882,-1002),(849,-1004)])
add('link','会展连接中庭扩建',2009,55,124558,[LINK,'https://www.wongouyang.com/projects/hong-kong-convention-and-exhibition-centre/'],'高度估计，连接两期展厅并跨越道路。',grade='B',override=[(816,-1149),(933,-1136),(942,-1018),(797,-1025)])
add('citic','中信大厦',1997,126,277674,[cvu('citic-tower/17784')],'入伙纸 H45/97。',pods=[232069])
add('revenue','税务大楼',1990,180.8,125329,[tc('08'),cvu('wd/2272')],'以物业结构高度为准，天台广告牌无文字。')
add('imm','入境事务大楼',1990,180.8,125553,['https://www.tourism.gov.hk/symphony/english/participating/participating_hk_06.html',TT+'hong-kong/immigration-tower/2271/'],'以物业结构高度为准，天台广告牌无文字。')
add('tamar','添马政府总部（东西翼及天桥）',2011,125.5,322225,[TAMAR,cvu('central-government-offices/17783')],'门洞以地政总署轮廓内院及审计署布局图定位。',pods=[26144])
add('ce','添马行政长官办公室',2011,None,320001,[TAMAR],'政府总部西北独立低层楼体。',grade='B')
add('leg','立法会综合大楼（扩建前）',2011,63,315072,[TAMAR,LEG,'https://www.legco.gov.hk/general/english/sec/reports/c_2023.pdf#page=20'],'高度估计，按现状反扣四层约 16 米，终年指扩建替换。',end=2025,grade='B')
add('leg_25','立法会综合大楼（扩建后）',2025,None,315072,[LEG],'2025 年底扩建完成。',grade='B')
add('hotel','合和酒店（合和中心二期）',2024,210,334317,['https://www.hopewellholdings.com/eng/hhl_milestones.htm',cvu('hopewell-centre-ii/5291')],'现状三翼式高座、商业裙楼及南翼。',pods=[334225,334318])
for k,lab,oid,wid in [('west','西面通风楼',335368,590550684),('mid','中部通风楼',335369,567856155),('east','东面通风楼',307063,590550680),('shaft','东面排风口',274913,590550679)]:
    add('cwb_'+k,'中环及湾仔绕道'+lab,2019,None,oid,[BYP,ROADMAP,OSM+str(wid)],'按通车年启用，实际施工完成年份未单列。',grade='B')
records.append(['east_cwb','中环及湾仔绕道及东区走廊连接路',2019,'','','B',BYP+' '+ROADMAP+' '+OSM+'288198074'+' '+OSM+'160554419',*ll(-611.47,-603.05),'按 2019 年 1 月 20 日通车，位置为中环隧道西口。全长 4.5 公里，隧道段 3.7 公里。表现地表引道及洞口，路面高程估计，地下区段不绘。'])
with (D/'rows.csv').open('w',newline='') as out:
    w=csv.writer(out);w.writerow('id,name,start,end,height,grade,source,lon,lat,notes'.split(','));w.writerows(sorted(records,key=lambda r:int(str(r[2]).replace('估计',''))))
with (D/'clear.csv').open('w',newline='') as out:
    w=csv.writer(out);w.writerow('id,lon,lat,width,depth,deg,start,end,objectid'.split(','));w.writerows(boxes)
(D/'forms.json').write_text(json.dumps(geom,ensure_ascii=False,indent=1))
print(len(records),'features,', len(boxes),'clearance rectangles')
