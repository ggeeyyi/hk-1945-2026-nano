"""Kowloon landmark registry and footprint extraction. Run from the project root."""
from survey import lands,polygon,to_geo,root
from opdates import dates
from shapely.geometry import Polygon
from shapely.ops import polylabel
import csv,json,math
op=dates()
csdi="https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html"
union="https://www.skyscrapercenter.com/complex/458"
cc="https://www.lcsd.gov.hk/en/hkcc/35A/35A_exhibition.html https://www.lcsd.gov.hk/en/hkcc/aboutus/growingwithtime.html"
pen="https://www.peninsula.com/en/-/media/news-room/about-us/story_bureau_phk_fact_sheet_gold_08flr_20190923.pdf"
ot="https://www.oceanterminal.com.hk/en/index.php https://www.legco.gov.hk/yr07-08/english/hc/papers/hc1130cb1-333-e.pdf"
mp="https://www.mplus.org.hk/en/the-building/history/ https://www.mplus.org.hk/en/the-building/design/"
nw="https://nwd.com.hk/corporate/about-NWD/milestones https://www.hkexnews.hk/listedco/listconews/sehk/2011/0929/ltn20110929070.pdf https://webmedia.nwd.com.hk/drupal/sites/default/files/ar2012e_0.pdf https://www.tpb.gov.hk/en/meetings/MPC/Minutes/m370mpc_e1.pdf"
art="https://hk.art.museum/en/web/ma/resources/hong-kong-art-research-portal/exhibitions/2004-2018.html"
phase=[]
items=[]
areas=[]
def xy(p):
    return tuple(round(i,7) for i in to_geo(p.x+835000,p.y+817000))

def feature(key,name,ids,start=None,height=None,base=None,source='',note='',end=None,grade='A',form=None,custom=None,skip=()):
    uid='kowloon_'+key
    primary=ids[0] if ids else None
    rec=op.get(primary)
    if start is None:
        assert rec,(primary,name)
        start=int(rec[1][:4])
    r=lands.loc[primary] if primary else None
    if base is None: base=float(r.BaseHeight)
    if height is None: height=round(float(r.TopHeight)-base,1)
    pieces=[]
    for n,i in enumerate(ids or [None]):
        if custom is None:
            part=lands.loc[i]
            g=polygon(part.geometry)
            z0,z1=float(part.BaseHeight),float(part.TopHeight)
        else:
            g=Polygon(custom)
            z0,z1=base,base+height
        if n==0: center=xy(g.centroid)
        def rt(h): return round(h,2) if math.isfinite(h) else None
        pts=[(round(x,2),round(y,2)) for x,y in g.simplify(.6).exterior.coords[:-1]]
        if not g.exterior.is_ccw: pts.reverse()
        assert Polygon(pts).is_valid
        pieces.append(dict(id=i,xy=pts,x=rt(g.centroid.x),y=rt(g.centroid.y),z=rt(z0),top=rt(z1)))
        if n in skip: continue
        rect=g.minimum_rotated_rectangle
        a,b,c,*_=rect.exterior.coords
        w,h=math.dist(a,b),math.dist(b,c)
        angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        # Exact OBJECTID is authoritative; keep the backup collision rectangle
        # modest on irregular sites so public land in a concavity survives.
        xyz=rect.centroid
        frac=g.area/rect.area
        if i and frac<.70:
            xyz=polylabel(g,tolerance=.35)
            r=xyz.distance(g.exterior)
            w=min(w,3.0*r)
            h=min(h,3.0*r)
        areas.append((uid+(f"_{n}" if n else ""),*xy(xyz),round(w+1,1),round(h+1,1),round((angle+90)%180-90,2),start,end,int(part.OBJECTID) if i else ''))
    refs=source+(' ' if source and primary else '')+(csdi if primary else '')
    if primary:
        note+=(f' 地政总署 BuildingID {primary}。')
        if rec: note+=f' 入伙纸 {rec[2]}，{rec[1]}。'
    phase.append((uid,name,start,end,height,grade,refs,*center,note.strip()))
    items.append(dict(id=uid,key=key,form=form or key,start=start,end=end,z=base,height=height,pieces=pieces))
def tower(key,name,ids,base,style,year=None,height=None,ref='',note=''):
    feature(key,name,ids,year,height,base,ref,note,form=style)

feature('pen','半岛酒店旧翼',[1108244288],1928,source=pen,note="现存旧楼基底及屋面高差，用于战前体量。")
feature('pentower','半岛酒店增建后塔',[1108244290],1994,source=pen+" https://www.peninsula.com/en/hong-kong/superlative-luxury-transport",note="双停机坪，包含机房及楼顶平台。")
feature('terminal','海运大厦及指形码头',[1108244254],1966,source=ot,grade='B',note='码头全长381米，1966年建筑侧廓按现存主体近似，2017年加建的观景端单列。')
feature('deck','海运大厦延伸部分及观景台',[],2017,20.0,4.3,"https://partnernet.hktb.com/filemanager/hktradeupdate/4035/file/171023_HC%20OTE%20Press%20Release_Eng.pdf",note='四层，高度估计。占地按地政总署 BuildingID 1108244254 西端。',custom=[(18,316),(28,270),(81,281),(71,327)],grade='B')
tower('star','星光行',[1108244317,1108247467],3.6,'star')
tower('marco','海港城马哥孛罗香港酒店',[1108244278,1108247463,1108247454],4,'ribbon')
tower('ocean','海港城海洋中心',[1108244202,1108247442],3.4,'ribbon')
tower('sheraton','香港喜来登酒店',[1108244285,1108247457],3.7,'ribbon')
feature('nw1','新世界中心一期及新世界酒店',[],1978,56,4,nw,"业主记录1978年12月完工，2010年停业，2012年年报确认拆卸已完成。拆卸具体日期不详。高度与两期占地划分估计，按现维港文化汇地块重建。",2012,custom=[(1112,246),(1175,282),(1170,369),(1086,361)])
feature('nw2','新世界中心二期',[],1980,54,4,nw,"业主记录1980年1月完工，2012年年报确认拆卸已完成。高度与两期占地划分估计。",2012,custom=[(978,215),(1066,221),(1112,246),(1086,361),(969,351)])
feature('regent','香港丽晶酒店（后曾名洲际）',[1108244404,1810079329],1980,base=4,source="https://www.ihgplc.com/en/news-and-media/news-releases/2023/a-first-glimpse-at-the-wholly-reimagined-regent-hong-kong-by-visionary-designer-chi-wing-lo",note="采品牌记载的1980年首开业年，现有上层入伙纸较晚。",form='ribbon')
feature('space','香港太空馆',[1108244351,1108244354],1980,26.2,3.8,"https://hk.space.museum/en/web/spm/about-us.html","以建筑轮廓东翼外缘及官方23米内球幕直径估计外壳高，数据中的13米标高只作墙檐。")
feature('culture','香港文化中心',[1108244369,1108244353,1108244358,1108244367,1108244393,1108247477,1108244389,1108244372,1108244368,1108244416,1108244386],1989,source=cc,note="主厅标高60.5米，曲顶及斜撑按轮廓和旧照近似。")
feature('art','香港艺术馆尖沙咀馆舍',[1810141373],1991,source=art,note="1991年迁此，2015至2019年整修，主体保留。初期占地以现状回推。")
feature('artroof','香港艺术馆重开及顶层扩建',[1108244397],2019,base=3.9,source=art,note="高度自地面计。")
feature('arcade','海港城港威商场早期平台及办公楼群',[1108244071,1108244007,1108244111,1108243752,1108243838,1108243931,1108247316],1983,base=4.3,note="1983年两期办公楼，平台沿用现状外框，港威高塔另按1994、1999分期。")
for key,suffix,i in [('gate1','1',1108243661),('gate2','2',1108243686),('gate3','英国保诚',1108243808),('gate5','5',1108243964),('gate6','6',1108244087)]:
    tower(key,'港威大厦'+suffix+'座',[i],4.3,'gateway')
tower('peking','北京道一号',[1108244233,1108247443],4.3,'peking')
feature('elements','九龙站上盖平台（圆方地块）',[1108247065],2000,grade='B',note='首段平台2000年入伙，随各期住宅和办公楼逐段延至2007年。1998年铁路地下部分未表现。')
for i,n in zip([1108242238,1108242281,1108242334,1108242124,1108241993,1108241964],[1,2,3,5,6,7]):
    tower(f'water{n}',f'漾日居第{n}座',[i],4.7,'water',height=142,ref=union)
for i,n,h in zip([1108241290,1108241386,1108241547,1108241632,1108241698],[1,2,3,5,6],[256,236,218,212,206]):
    tower(f'sor{n}',f'擎天半岛第{n}座',[i],4.7,'sorrento',height=h,ref=union)
feature('harbour','君临天下三连塔',[1108242685,1108242723,1108242729],height=251,base=4.7,source=union+' https://www.skyscrapercenter.com/building/the-harbourside/838')
feature('arch','凯旋门四座及桥廊',[1108242673,1108242611,1108242507,1108242714],height=231,base=4.7,source=union+' https://www.skyscrapercenter.com/pdf/building/1086')
for i,n in zip([1108241818,1108242108],[1,2]):
    tower(f'cul{n}',f'天玺第{n}座',[i],5.9,'cullinan',2008,270,union+' https://www.skyscrapercenter.com/building/the-cullinan-'+('i/675' if n==1 else 'ii/676'),'按 CTBUH 完工年，入伙纸较早。')
feature('icc','环球贸易广场',[1108242547,1108242482],2010,484,6,union+' https://www.kpf.com/project/international-commerce-centre https://www.shkp.com/Content/Uploads/SHKPQuarterly/2020q3/tc/ebook/7/',"建筑高度484米，顶端标高490米。北侧裙楼按主塔完工一并表示。")
feature('vic','港景峰三座',[1108242978,1108242873,1108242814],base=4.7,note="地坪按邻区4.7米近似，三座共同裙房简化。")
tower('langham','朗豪坊办公楼',[1108235214],4.8,'langham',height=255,ref="https://www.skyscrapercenter.com/complex/227")
tower('master','名铸',[1108244035,1108247384],4.5,'master',height=257,ref="https://www.skyscrapercenter.com/company/1767")
tower('k11office','维港文化汇主塔（K11 Atelier 与瑰丽酒店）',[1810178226],5.5,'k11office',height=272.5,ref='https://www.skyscrapercenter.com/building/victoria-dockside/9349',note='采用2017年主塔竣工年份，不代表酒店开业。')
tower('musea','维港文化汇 K11 Musea 及寓馆',[1810178253,1810178263],5.5,'musea',note='按2018年入伙纸，商场于翌年开业。')
feature('station','高铁香港西九龙站',[1810178835],2018,source="https://www.hyd.gov.hk/en/information_corner/trivia/largest_railway_station/ https://www.highspeed.mtr.com.hk/res/pdf/Self-guided_Leaflet_EN.pdf",grade='B',note='只表现地面部分及曲面玻璃顶。')
feature('igc','高铁西九龙站上盖环球汇（IGC）',[1910276986,1910276987,1910276985,1910276984,1910276988],2025,base=8.5,source='https://www.shkp.com/zh-HK/media/press-releases/20260724',note='采用2025年入伙纸，环球汇中文名于2026年公布，局部上盖构造简化。')
feature('xiqu','西九戏曲中心',[1810171621],2019,source="https://www.legco.gov.hk/yr19-20/english/panels/wkcd/papers/wkcd20200106cb1-290-3-e.pdf")
feature('mplus','M+博物馆',[1910209596,1910211562,1910209598,1910209592],2021,base=6,source=mp,note="2020年12月24日入伙纸，按2021年正式开馆展示，含同年管理局大楼。")
feature('palace','香港故宫文化博物馆',[1910221818,1910221915],2022,base=4.7,source="https://www.hkpm.org.hk/en/about/press-release/hong-kong-palace-museum-officially-opens-doors-to-public",note="按2022年开放年。")
feature('hkcity','中港城金色幕墙楼群及皇家太平洋酒店',[1108243517,1108243423,1108243295,1108243285,1108243401,1108243575,1108243595],1988,base=3)
feature('chinaferry','中港客运码头及中港城基座',[1109609304],1988,grade='B',source='https://www.legco.gov.hk/yr04-05/english/panels/tp/papers/tp0527cb1-1607-1e.pdf',note='码头和基座按地政总署现状共同外框。')
feature('harbourfront','红磡海名轩三连塔',[1108242697,1108242613,1108242532,1108247191],2003,232.6,4,'https://www.skyscrapercenter.com/building/harbourfront-landmark/1078','采用 CTBUH 完工年和建筑高度，入伙纸为2001年12月，地政总署屋面标高235.1米。')
marine='https://www.amo.gov.hk/en/heritage-trails/maritime-silk-road-trail/theme-2/former-marine-police-headquarters-compound/index.html'
feature('marine','前水警总部主楼及马厩',[1108244259,1108244261,1108247450],1884,source=marine,note='1920年代初加建第三层，片中按三层处理。主楼自平台起算。沿用今平台轮廓近似原山丘。')
feature('roundhouse','前水警总部报时塔',[1108244325,1108247466],1885,source=marine,note='1885年1月启用，1907年移交时间球装置，塔楼保留。高度从平台算起。')
feature('signal','讯号山大包米讯号塔',[1108244224],1907,18.9,32.8,'https://www.amo.gov.hk/en/heritage-trails/maritime-silk-road-trail/theme-2/signal-tower-at-blackhead-point/index.html','原塔12.8米，1927年增高约6.1米并建穹顶，1933年停用报时装置。片中按加建后的四层塔身。')

if __name__=='__main__':
    assert len(set(i[0] for i in phase))==len(phase)
    for path,header,data in [('rows.csv','id,name,start,end,height,grade,source,lon,lat,notes',phase),('clear.csv','id,lon,lat,width,depth,deg,start,end,objectid',areas)]:
        with (root/path).open('w',newline='',encoding='utf8') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header.split(','))
            w.writerows(data)
    (root/'geometry.json').write_text(json.dumps({'entries':items},ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')
    print(len(phase),'landmarks',len(areas),'bounds')
