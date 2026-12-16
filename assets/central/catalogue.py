"""Compile asset registry, clearance rectangles and measured per-part footprints.

This runs in the regular project venv. The render module only reads geometry.json.
Source: Hong Kong Lands Department Building Outline via the shared age extract.
"""
import csv
import json
import math
from pathlib import Path
from lands import df, inspect, to_ll
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient

here=Path(__file__).resolve().parent
lands_url='https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html'
tall='https://en.wikipedia.org/wiki/List_of_tallest_buildings_in_Hong_Kong'
arch='https://www.aab.gov.hk/filemanager/aab/common/'
trail='https://www.amo.gov.hk/en/heritage-trails/cw-trails/central/'
rvd='https://www.rvd.gov.hk/doc/en/urban.pdf'
qp_doc=arch+'129meeting/AAB_Paper129_queen_annexb_e.pdf'
ex_doc='https://www.mplus.org.hk/en/collection/archives/drawings-exchange-square-19831988-hong-kong-ca12-2/'
star_doc='https://www.news.gov.hk/isd/ebulletin/tc/category/infrastructureandlogistics/060829/features/html/060829tc06001.htm'
osmlink='https://www.openstreetmap.org/way/'
mtr='https://www.mtr.com.hk/ch/corporate/properties/tcl_hongkong.html'
def ctb(p):return 'https://www.skyscrapercenter.com/building/'+p
def gw(p):return 'https://gwulo.com/'+p
def piece(k):
    i='age_'+str(k)
    if i.isdigit() or len(i)==14: i+='T20050430'
    return inspect(i,df.loc[i])
def site(lon,lat,w,d,ang,base=3.7):
    return dict(id='',lon=lon,lat=lat,w=w,d=d,ang=ang,base=base)
def exchange_podium(first):
    p=piece('3432516118P20060312')
    ang=math.radians(p['ang'])
    co,si=math.cos(ang),math.sin(ang)
    local=Polygon([(x*co+y*si,-x*si+y*co) for x,y in p['poly']])
    split=local.intersection(box(-10,-60,110,60) if first else box(-110,-60,-10,60))
    x1,y1,x2,y2=split.bounds
    x,y=(x1+x2)/2,(y1+y2)/2
    p['poly']=[[(u-x)*co-(v-y)*si,(u-x)*si+(v-y)*co] for u,v in orient(split).exterior.coords[:-1]]
    p['w']=x2-x1
    p['d']=y2-y1
    cx,cy=df.loc[p['id']].geometry.minimum_rotated_rectangle.centroid.coords[0]
    p['lon'],p['lat']=[round(v,7) for v in to_ll(cx+x*co-y*si,cy+x*si+y*co)]
    return p
def short(k):
    ang=-math.radians(k['ang'])
    co,si=math.cos(ang),math.sin(ang)
    k['poly']=[[round(x*co-y*si,3),round(y*co+x*si,3)] for x,y in k.get('poly',[])]
    return k
rows=[]; crows=[]; info=[]
def add(code,name,start,end,height,parts,src,note='',grade='A',pads=()):
    key='central_'+code
    objects=[short(p if isinstance(p,dict) else piece(p)) for p in parts]
    first=objects[0]
    sources=src+([lands_url] if any(p['id'] for p in objects) else [])
    a,b=[int(str(t).replace('估计','')) if t else None for t in (start,end)]
    rows.append([key,name,start,end,height,grade,' '.join(sources),first['lon'],first['lat'],note])
    for j,p in enumerate(objects):
        w,d=pads[j] if j<len(pads) and pads[j] else (p['w'],p['d'])
        crows.append([key if j==0 else key+'_'+str(j),p['lon'],p['lat'],round(w,2),round(d,2),p['ang'],a,b])
    info.append(dict(id=key,kind=code,start=a,end=b,height=height,parts=objects))

# Early skyline. Retain former structures even where a different building stands today.
add('gov','港督府（今香港禮賓府）',1855,None,26,[3425415523],[trail+'section-c/c22/index.html','https://www.heritage.gov.hk/filemanager/heritage/en/content_253/Chapter2-Understanding.pdf#page=56'],'地政署主体高10.5m，战时改装的塔顶总高据六层尺度估计26m。')
add('cathedral','聖約翰座堂',1849,None,27,[3450915529],['https://www.amo.gov.hk/en/historic-buildings/monuments/hong-kong-island/monuments_60/index.html'],'地政署主堂高14.9m，方钟楼总高估计27m。')
add('club0','香港會舊會所',1897,1981,24,[site(114.16105,22.281505,35,49,-16,4)],[gw('hong-kong-club-building'),trail+'section-a/central-a4/index.html',lands_url],'据旧会所图估计屋冠24m。中心据原址重建楼外框估计。')
add('prince0','第一代太子大廈',1904,'估计1962',25,[site(114.1591631,22.281225,51,68,-15.74)],[gw('node/2640'),lands_url],'同址估计，约25m。拆卸各说有别，取Gwulo编者采用的1962。')
add('gpo0','畢打街舊郵政總局',1911,1977,30,[site(114.157785,22.282456,48,49,36.7)],[gw('node/3034')],'1976迁出，1977拆卸。塔尖高估计30m，Gwulo地图点。')
add('court','舊最高法院（今終審法院）',1912,None,33,[3458315777],[trail+'section-a/central-a5/index.html'],'地政署主檐18.6m，中央穹顶和顶饰总高估计33m。')
add('star0','雪廠街對出第二代中環天星碼頭',1912,'估计1958',20,[site(114.159189,22.282437,26,82,-16,3.5)],[gw('comment/22933'),star_doc],'1957迁出，Gwulo图证指旧栈桥至少留至1958年初。钟楼高度和栈桥长宽估计。','B')
add('queen0','第一代皇后碼頭',1925,1955,10,[site(114.16025,22.28238,16,55,-16,3.5)],[qp_doc,gw('node/5120')],'据古咨会图1至图2在今爱丁堡广场停车场附近定位。中心、宽长和顶高估计。','B')
add('hsbc0','第三代滙豐總行',1935,1981,70,[site(114.159611,22.28042,60,35,-15.4)],[tall,'https://history.hsbc.com/collections/snapshots/advertising-through-the-ages/lions-on-the-move',gw('hsbc-hq-building-3rd-generation')],'13层。按高楼史表取1981年退场，实际拆清日未核，Gwulo地点页列1984。中心取其旧楼地图点，形体据历史外观估计。')
add('boc0','中國銀行大廈（德輔道中）',1951,None,76,[3454715722],[arch+'historicbuilding/en/89_Appraisal_En.pdf',tall,osmlink+'107314523'],'古咨会第1页记1951年建成，分行于1951年11月19日迁入。17层，地政署楼身73.7m，楼顶76m据历代最高楼表。')
add('queen','第二代皇后碼頭',1954,2008,6.5,[site(114.1618,22.283058,37,23,-16,3.55)],[qp_doc,gw('node/5167')],'2007封闭，拆卸至2008。U形开敞柱廊，跨度和屋脊高估计。','B')
add('star','愛丁堡廣場天星碼頭及鐘樓',1957,2006,21.5,[site(114.160609,22.283557,29,78,-16,3.5)],[gw('comment/59910'),'https://www.info.gov.hk/gia/general/200701/24/P200701240136.htm','https://www.pland.gov.hk/file/resources/approved_pb/others/pdf/TheComprehensiveDevelopmentAreaZone_Site3_of_theNewCentralHarbourfront_en.pdf#page=14'],'钟楼顶约25mPD，减估计地面3.5mPD。2006年12月拆钟楼，具体栈桥尺寸估计。','B')
add('scb0','舊渣打銀行總行',1959,1986,71,[site(114.1590253,22.2804277,22,54,-15.44,3.1)],[gw('media/48163'),'https://research.cuhk.edu.hk/en/publications/notes-on-hong-kong-tall-buildings-2/',lands_url],'同址18层，估计高度71m。')
add('hall','香港大會堂（高座、低座及迴廊）',1962,None,54,[3461315919,3469115940,3465915909],[arch+'historicbuilding/en/52_Appraisal_En.pdf'],'地政署高座顶57.7mPD，低座顶21.9mPD，减基底3.7mPD。')
add('hilton','香港希爾頓酒店',1963,'估计1996',87,[site(114.1605,22.27978,61,37,-16,7.2)],['https://www.upi.com/Archives/1995/04/30/Hong-Kong-Hilton-closes/8523799214400/','https://en.wikipedia.org/wiki/Hong_Kong_Hilton',tall],'据报道1963开业，1995关门。拆卸年表有1995和1996两说。中心、朝向据门牌及旧址估计，87m据拆楼列表。')
add('mandarin','文華酒店（今香港文華東方酒店）',1963,None,92,[3445915874],['https://photos.mandarinoriental.com/is/content/MandarinOriental/corporate-hong-kong-PK-hotel-history','https://www.skyscrapercenter.com/pdf/building/19408',osmlink+'107324775'],'酒店方确认1963年开业。按高楼中心92m，地政署主体约79.7m。阳台于2006年翻新封闭。')
add('prince','第二代太子大廈',1965,None,80.4,[3442015820],[rvd,osmlink+'107324768'],'1965年据差估署与楼宇记录。地政署屋顶高差80.4m。')
add('murray','美利大廈',1969,None,91,[3454815458],['https://www.devb.gov.hk/en/issues_in_focus/conserving_central/murray_building/index.html'],'原政府办公楼，酒店改建竣工年份未当作新建年。高差据地政署现状。')
add('jardine','康樂大廈（今怡和大廈）',1973,None,178.5,[3444516024],[ctb('jardine-house/2407'),'https://webfile.hkland.com/assets/presentations-and-webcasts/2025/en/pre250915.pdf#page=7'],'业主与高楼中心均列1973。圆窗阵列保留。')
add('furama','富麗華酒店',1973,'估计2002',110,[site(114.1618056,22.28125,40,38,-16,4.7)],[tall,gw('Furama-Hotel-Hong-Kong'),ctb('aia-central/2147')],'旧楼表记2002，另记2001年底开拆。塔身、旋转餐厅及进深估计。')
add('hutchison','和記大廈',1974,2019,101,[site(114.162578,22.281064,52,30,-16,5.1)],[ctb('hutchison-building/41591'),'https://www.rvd.gov.hk/doc/en/urban_201504.pdf#page=347',lands_url],'取同址长江二期中心，平面比例估计。')
add('gpo','康樂廣場郵政總局',1976,None,26.2,[3446816065],['https://www.districtcouncils.gov.hk/central/doc/2024_2027/tc/committee_meetings_doc/ttc/31692/20260528_TTC_Paper_23_2026.pdf'],'地政署高差26.2m。2026仍保留。')
add('world','環球大廈',1980,None,105.3,[3430115966],[gw('node/3034'),rvd],'畢打街旧邮政总局原址，1980及屋顶高差据地政署、屋宇署匹配记录。')
add('club','香港會所大廈',1984,None,87.4,[3463015827],[ctb('the-hong-kong-club-building/13061')])
add('hsbc','第四代滙豐總行',1985,None,178.8,[3447515691],[ctb('hong-kong-and-shanghai-bank/2408'),'https://hkie.org.hk/ea/en/project/11'],'1985年11月落成，1986启用。四组主桅杆与跨层钢桁架。')
add('ex1','交易廣場第一座及相連核心',1985,None,188,[3434916064,3436216090],['https://www.skyscrapercenter.com/hong-kong/exchange-square-1/2030/',ex_doc],'按楼群原图建连体平面，第二座另列。')
add('ex2','交易廣場第二座',1985,None,188,[3433916108],[ctb('exchange-square-2/2031'),ex_doc])
add('ex3','交易廣場第三座',1988,None,144,[3424916181],[ctb('three-exchange-square/10440'),ex_doc])
add('boc','中銀大廈（花園道）',1990,None,367.4,[3468315577],['https://www.bochk.com/en/aboutus/corpprofile/boctower.html',ctb('building/287')],'1989年封顶，按高楼中心1990落成。屋面315m，桅杆顶367.4m，52m方形四组棱柱。')
add('scb','渣打銀行大廈',1990,None,187,[3442015710],['https://www.skyscrapercenter.com/hong-kong/standard-chartered-bank/2075/',gw('media/48163')],'入伙记录1989，按高楼中心落成口径。')
add('garden','花旗銀行廣場一座（今冠君大廈）',1992,None,205.5,[3457815511],[ctb('citibank-plaza-1/1563')])
add('icbc','花旗銀行廣場二座（今中國工商銀行大廈）',1992,None,164.3,[3463615510],['https://www.rvd.gov.hk/doc/tc/urban_201204.pdf#page=97'],'高度据地政署屋顶高差。')
add('cosco','中遠大廈',1997,None,228,[3380016308],[ctb('cosco-tower/1143')],'地政署主体201.7m，顶高据高楼中心，入伙数据为1998。')
add('center','中環中心',1998,None,346,[3398216188],[ctb('the-center/343'),osmlink+'148228888','https://www.discoverhongkong.com/eng/place-to-go/travel.guide-the-center.html'],'八角星形平面据OSM，主体291.7m据地政署，尖顶346m据高楼中心。',pads=[(58,58)])
add('ifc1','國際金融中心一期',1998,None,210,[3421316246],[mtr,'https://www.shkp.com/Content/Uploads/SHKPQuarterly/2020q3/tc/PDF/SHKPQTY_2020q3_ENTC_4-8.pdf#page=4',ctb('one-international-finance-centre/1470')],'港铁、发展商和入伙记录一致为1998年底，优先采用。高楼中心另列1999。')
add('ck','長江集團中心',1999,None,282.8,[3458315630],['https://www.skyscrapercenter.com/hong-kong/cheung-kong-centre/618/'],'高楼中心1999，现状地政署关联记录2004不作竣工年。')
add('chater','遮打大廈',2002,None,137,[3437915919,'3436515923P20060312'],[ctb('chater-house/21291')])
add('ifc2','國際金融中心二期',2003,None,412,[3445416270],[ctb('building/205'),'https://www.building.hk/feature/2004_04ifc2.pdf'],'取高楼中心建筑高度412m，OSM 415.8m。穹冠与外翅分段收窄。')
add('fsh','香港四季酒店',2005,None,165,[3418416414],[ctb('four-seasons-hotel-hong-kong/3022')])
add('fsp','四季匯',2005,None,205,[3423516385],[ctb('four-seasons-place/1575')])
add('aia','美國國際集團大廈（今友邦金融中心）',2005,None,185,['3471615826T20050511'],[ctb('aia-central/2147')],'富丽华酒店原址。')
add('star4','第四代中環天星碼頭（7、8號及鐘樓）',2006,None,25,[3465316464,'3474316428T20060926','3467216382T20060926'],[star_doc,'https://www.info.gov.hk/gia/general/200805/07/P200805070147.htm'],'地政署两翼高差13.0与15.8m，复古钟楼总高估计25m。','B')
add('wheel','香港摩天輪',2014,None,60,[site(114.1617456,22.2853034,15,56,19.69,4)],['https://www.emsd.gov.hk/safepark/en/trivia/trivia1.html',osmlink+'323202868'],'机电署60m及42厢。OSM地基外框中心和长轴，厢体与轮缘截面估计。')
add('ck2','長江集團中心二期',2024,None,205.5,['3479515799T20240426'],[ctb('b/44864')])
add('henderson','The Henderson',2024,None,182.5,['3474915699T20240424'],[ctb('id/33294'),'https://www.hld.com/en/properties-in-hong-kong/properties-for-lease/the-henderson'],'统一用高楼中心182.5m，发展商约190m，地政署主体168.6m。外壳各层曲面据紫荆花意象近似。')

add('exbase','交易廣場公共裙樓（首兩座）',1985,None,15.3,[exchange_podium(True)],[ex_doc,ctb('exchange-square-2/2031')],'据1985首两座落成年和现状地政署外框，分期界线估计。')
add('exbase3','交易廣場公共裙樓（三座擴建）',1988,None,15.3,[exchange_podium(False)],[ex_doc,ctb('three-exchange-square/10440')],'公用基座完整轮廓据地政署。西段分期界线估计。')
add('ifcbase1','香港站及國際金融中心一期裙樓',1998,None,30.6,['3421916245P20060312',3432516207],[mtr],'商场1998至2003分期落成。香港站南侧主体归入1998期，界线估计。')
add('ifcbase2','國際金融中心商場北側擴建',2003,None,40.6,['3428516348P20050905'],[mtr],'据港铁分期与地政署基座，覆盖北侧平台。')
add('fsbase','四季酒店公用平台',2005,None,9.3,['3417916354P20050905'],[mtr],'按酒店建成年登记。')
add('gardenbase','花旗銀行廣場平台',1992,None,9.2,['3461815535P20050819'],['https://www.rvd.gov.hk/doc/tc/urban_201204.pdf#page=97'],'按两座塔楼建成年登记。')

if __name__=='__main__':
    for name,header,items in [('rows','id,name,start,end,height,grade,source,lon,lat,notes',rows),('clear','id,lon,lat,width,depth,deg,start,end',crows)]:
        with (here/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(items)
    (here/'geometry.json').write_text(json.dumps(info,ensure_ascii=False,allow_nan=False,indent=1)+'\n')
    print(len(rows),'timeline items,',len(crows),'rectangles')
