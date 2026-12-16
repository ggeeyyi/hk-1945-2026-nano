"""Build archive-to-model register and exclusion rectangles in WGS84."""
from pathlib import Path
import csv
import math
from pyproj import Transformer
from model import STRIPS, AXIS, THRESHOLD, CLEAR

to_geo = Transformer.from_crs(2326, 4326, always_xy=True)
folder = Path(__file__).parent
cad='https://www.cad.gov.hk/english/kaitak.html'
date='https://www.info.gov.hk/gia/general/201112/16/P201112160245.htm'
hist='https://www.landsd.gov.hk/landsd_psi_data/SMO/data/Kowloon-Peninsula-(Batch-{}).zip'
amo='https://www.amo.gov.hk/filemanager/amo/common/form/20130824_ltsb_preservation_corridor.pdf#page=27'
cross='https://www.epd.gov.hk/eia/files/applications/en/pp_233/eia_1784/progress/action_2358/EIA/html/25445_HHS_Section%204_Cultural%20Heritage.htm'
eia='https://www.epd.gov.hk/eia/files/applications/en/pp_152/eia_1704/progress/action_2683/EIA/EIA_HTML/S12_Cultural_Heritage.htm'
extend='https://hkintexts.histsyn.com/series/histsyn-fco40-engine/items/TNAG-0513-FCO40-578-Development-of-Kai-Tak-airport-in-Hong-Kong-1974?p=7'
legco='https://www.legco.gov.hk/yr20-21/english/fc/pwsc/papers/p21-09e.pdf#page=91'
cargo='https://www.emsd.gov.hk/minisites/new_hqs_commemorative_booklet/htm_en/04/s07.htm'
ct='https://www.archsd.gov.hk/media/exhibition/kai-tak-cruise-terminal-building/kaitakcruiseterminalbuilding.pdf#page=2'
berth='https://gia.info.gov.hk/general/201503/25/P201503250683_0683_143998.pdf#page=2'
stad='https://www.info.gov.hk/gia/general/202503/01/P2025030100504.htm'
proposal='https://www.cstb.gov.hk/file_manager/tc/documents/policies/Panel_paper_on_KTSP_with_Annexes_chi.pdf#page=15'
panel='https://news.now.com/home/local/player?newsId=550377'
airside='https://www.snohetta.com/projects/airside'
tunnel='https://www.td.gov.hk/en/transport_in_hong_kong/tunnels_and_bridges_n/location_map/index.html'
toll='https://www.info.gov.hk/gia/general/202412/04/P2024120400415p.htm'
junk='https://www.hkmaritimemuseum.org/post/chi-junk-hk?lang=zh'
port='https://www.hkmaritimemuseum.org/permanent-b-deck/details'
boxship='https://www.hkmpdb.gov.hk/publications/Supplement2019LOW.pdf#page=21'
cruiser='https://www.mardep.gov.hk/filemanager/en/share/aboutus/pdf/pac/pacp5_14.pdf'
def way(w):
    return 'https://www.openstreetmap.org/way/'+str(w)
def geo(x,y):
    a,b = to_geo.transform(x+835000,y+817000)
    return f'{a:.7f}',f'{b:.7f}'
def point(m):
    return (THRESHOLD[0]+math.cos(math.radians(AXIS))*m,
            THRESHOLD[1]+math.sin(math.radians(AXIS))*m)
rows=[]
def reg(key,name,xy,s,e,h,src,note,grade='B'):
    rows.append(('kaitak_'+key,name,s,e,h,grade,' '.join(src),*geo(*xy),note))

for i, (a,b,r,w) in enumerate(STRIPS):
    reg('old'+str(i+1),'启德旧机场'+('西北－东南','西南－东北')[i]+'跑道',
        tuple((x+y)/2 for x,y in zip(a,b)),1945,1958,0,(amo,cross,hist.format(1)),
        f'1943–45年建设，取1945年已有两条交叉跑道。末端圆心按1947年HD28量读，圆心距约{math.dist(a,b):.0f}米，宽约{w}米。0指铺面，高程估计。')
reg('prewar','启德旧候机设施与机库',(3150,4280),'估计1946',1965,12,(cad,hist.format(1),cross),'战前设施及战后重建有别，起年、位置与高度估计，旧候机楼拆卸年据民航处。')
reg('strip13','启德机场13/31跑道首期',point(1264.5),1958,1974,0,(cad,hist.format(1),hist.format(2)),'西北－东南，长2529米，1974年纳入延长段。0指铺面，宽约61米与高程估计。')
reg('strip31','启德机场13/31跑道延长及关闭',point(1695),1974,1998,0,(extend,eia,cad,date),'1970年底动工。当年公告指1974年6月1日启用，环评亦记1974。民航处简史记1975，长度取其3390米。1998年7月6日停航，地面铺装仍保留。0指铺面。')
reg('disused','启德机场停航后未拆铺面',point(1695),1998,'估计2010',0,(date,'https://www.info.gov.hk/gia/general/200708/10/P200708100231.htm',berth),'停航后旧混凝土及柏油色块仍在。改造分段，2010为简化切换年份。0指铺面。')
reg('terminal','启德客运大楼与控制塔',(3270,4190),1962,'估计2005',29,(cad,hist.format(1),legco),'1962年新楼，1981年四期。2004年4月至2006年9月合约含拆卸，具体拆卸年与塔高估计。')
reg('apron','启德客运大楼扩建及登机廊桥',(3330,4060),1974,'估计2005',12,('https://www.histsyn.com/2023/01/EYB1974.html?m=1',cad,legco),'1974年年报记登机廊桥等竣工。高度、廊桥数目与拆卸时点估计。')
reg('cargo','启德空运货站一号楼',(3830,3990),1976,'估计2005',21,(cad,cargo),'启用据民航处。外形、方位、高度及拆除年份估计。')
reg('cargo2','启德空运货站二号楼／机电工程署总部',(4015,3765),1991,'',32,(cargo,way(182999841)),'后改建机电工程署总部，保留原建筑。高按OSM八层估计。')
reg('north','海底隧道红磡入口',(1647,909),1972,'',8,(tunnel,way(45740459),way(681882518)),'全隧道约1.9公里，双管各两线。入口外露高度与形状估计。')
reg('south','海底隧道铜锣湾入口',(1888,-916),1972,'',8,(tunnel,way(33679999),way(673101210)),'南端两管入口连线中点。入口外露高度与形状估计。')
reg('canopy','红磡隧道收费广场顶棚',(1623,1092),'估计1972',2024,6,(tunnel,toll,way(184429295)),'2023年7月起易通行，2024年12月前亭、岛和上盖拆完。初设年份、高度、亭位数量与具体拆除月份估计。')
reg('cruise','启德邮轮码头大楼',(4960,1634),2013,'',30,(ct,berth,way(209720470)),'建筑署资料为850米×70米、三层加屋顶花园。高取OSM height，泊位分别于2013年6月及2014年9月启用。','A')
reg('airside','启德AIRSIDE',(3456,4319),2023,'',213,(airside,way(1212412229)),'设计方记2023年9月开放、楼高213米、五个连接体量。低座和平台各级高度估计。','A')
reg('stadium','启德体育园主场馆',(3379,3357),2025,'',65,(stad,panel,way(609099609),way(1037933569)),'2025年3月1日开幕，五万座。开合顶高度取OSM中央屋盖height，非竣工测绘。蓝紫三角金属板与南侧玻璃窗。','A')
reg('arena','启德体育园体艺馆',(3312,3735),2025,'',40,(stad,proposal,way(1339751141)),'一万座。建筑高度按设计参考剖面约46米主水平基准减场地面估计，非竣工测绘。')
reg('youth','启德体育园青年运动场',(3111,3604),2025,'',26,(stad,way(609099607),way(1037933568)),'五千座。看台高按OSM附属轮廓，场地与雨篷按远景简化。')
reg('sail','维港木帆船与舢板群',(-680,0),'估计1945','估计1991',22,(junk,),'场景点景集合，非首航或绝迹年份。渐减时段、桅杆高度、位置、数量均估计。','C')
reg('freight','维港杂货船与驳船群',(-2270,130),'估计1950','',26,(port,),'场景点景集合，非首航年份。桅杆高度、位置、船型、数量均估计。','C')
reg('containers','维港集装箱船群',(-3120,635),'估计1972','',32,(boxship,),'1969年首班定期货柜船，1972年首个货柜码头。点景起年、船桥高度、数量和位置估计。','C')
reg('liners','启德邮轮泊位船只',(5052,1439),'估计2013','',54,(berth,cruiser),'点景邮轮，非特定航班。尺寸、泊位与出现时点估计。','C')
with (folder/'rows.csv').open('w',encoding='utf-8',newline='') as stream:
    output=csv.writer(stream,lineterminator='\n')
    output.writerow('id,name,start,end,height,grade,source,lon,lat,notes'.split(','))
    output.writerows(rows)
with (folder/'clear.csv').open('w',encoding='utf-8',newline='') as stream:
    output=csv.writer(stream,lineterminator='\n')
    output.writerow('id,lon,lat,width,depth,deg,start,end'.split(','))
    for key,x,y,w,d,r,s,e in CLEAR:
        output.writerow(('kaitak_'+key,*geo(x,y),w,d,r,s,e))
