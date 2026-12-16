# 九龙与西九龙地标 · 第一阶段

本模块交付 55 组时序对象，其中 50 组 A 档、5 组 B 档。逐项位置、日期、高度及出处在 [rows.csv](rows.csv)。[geometry.json](geometry.json) 供 Blender 读取，地理坐标已投影到 EPSG:2326 并扣除 (835000,817000)，Z 为香港主水平基准标高，单位米。每组第一个构件的占地质心用于登记，经纬度仅表示建模锚点。模型用 [model.py](model.py) 中的 build(ctx) 生成，机位、空气、海面、灯光由主程序统一控制。主机位、狮子山及尖沙咀的参照图由相应镜头模块保管。

## 数据权属

香港特别行政区政府地政总署及 [CSDI Portal](https://portal.csdi.gov.hk/) 提供 [Building 建筑物及入伙纸资料](https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html)。数据及其副本的知识产权归香港特别行政区政府及相关机构所有，使用受 [CSDI Portal 使用条款](https://p1static.csdi.gov.hk/csdi-webpage/doc/TNC) 约束。条款第 3 条允许在遵守条款、明确标示政府与门户来源、承认知识产权并承担相关责任的条件下免费商用与非商用。原始快照沿用 age 模块在 data/age/ 下的 Building_Outline_Public_v20261119_converted.gpkg。下载脚本及校验值见同项目 [assets/age](../age/)。

其他资料仅供核对落成年份、高度与外观特征。原网页、文字、图件和照片版权归各自权利人所有。这里未复制、贴入或重发任何照片，也未下载外部模型。模型使用 CSDI 轮廓和自行编写的三维几何。

## 查证及取舍

- [水警总部及报时塔](https://www.amo.gov.hk/en/heritage-trails/maritime-silk-road-trail/theme-2/former-marine-police-headquarters-compound/index.html) 1884、1885 年就位。1945 年呈现加建后的三层门廊，时间球已于 1907 年移交。[讯号山塔](https://www.amo.gov.hk/en/heritage-trails/maritime-silk-road-trail/theme-2/signal-tower-at-blackhead-point/index.html) 原高 12.8 米，1927 年加高约 6.1 米。原水警总部旧山丘高程按现存平台近似。
- [半岛酒店官方资料](https://www.peninsula.com/en/-/media/news-room/about-us/story_bureau_phk_fact_sheet_gold_08flr_20190923.pdf) 分出 1928 年旧楼与 1994 年增建塔，双停机坪只在增建塔出现。旧翼轮廓与高度取现存地籍资料，不能还原早年屋顶每处改动。
- [海运码头营办方](https://www.oceanterminal.com.hk/en/index.php) 及 [立法会资料](https://www.legco.gov.hk/yr07-08/english/hc/papers/hc1130cb1-333-e.pdf) 确认 1966 年海运大厦的指形码头长 381 米。码头西端 2017 年按[海港城公布的延伸及观景台](https://partnernet.hktb.com/filemanager/hktradeupdate/4035/file/171023_HC%20OTE%20Press%20Release_Eng.pdf) 加建，室外平台及四层外形简化，单独高度估计 20 米。[中港客运码头](https://www.legco.gov.hk/yr04-05/english/panels/tp/papers/tp0527cb1-1607-1e.pdf) 于 1988 年启用，办公酒店组团的入伙纸为 K23/88。港威商场平台沿用现存外缘，按各期高楼独立建模，未逐年拆分每层商铺。
- [香港文化中心](https://www.lcsd.gov.hk/en/hkcc/35A/35A_exhibition.html) 于 1989 年揭幕。参考[历史图片说明](https://www.lcsd.gov.hk/en/hkcc/aboutus/growingwithtime.html)、[音乐厅剖面](https://www.lcsd.gov.hk/en/tech/common/venue_drawing/hkcc-ch-dwg.pdf)和地政总署 Auditoria Building 平面与标高，设向海内凹的弧廊及两端抬起的曲屋顶，弯曲程度为近似。[太空馆](https://hk.space.museum/en/web/spm/about-us.html) 1980 年启用，官方 23 米是内投影幕直径，外壳高度由现状占地及檐口估计。艺术馆按 [1991 年迁入及 2019 年重开](https://hk.art.museum/en/web/ma/resources/hong-kong-art-research-portal/exhibitions/2004-2018.html) 两期表现。
- [新世界发展里程碑](https://nwd.com.hk/corporate/about-NWD/milestones) 记录一期 1978 年 12 月、二期 1980 年 1 月完工。[2011 年业绩公告](https://www.hkexnews.hk/listedco/listconews/sehk/2011/0929/ltn20110929070.pdf) 记载 2010 年停业且已动拆，[2012 年报第 17 页](https://webmedia.nwd.com.hk/drupal/sites/default/files/ar2012e_0.pdf) 确认拆卸完成。模型两期均在 2012 年消失，实际拆卸月份和先后未核实。楼形和高度为明确估计，参考[城规会 370 次会议第 6 页](https://www.tpb.gov.hk/en/meetings/MPC/Minutes/m370mpc_e1.pdf)的早年 52–61 米标高范围以及今维港文化汇地块。丽晶酒店按 [IHG 记载](https://www.ihgplc.com/en/news-and-media/news-releases/2023/a-first-glimpse-at-the-wholly-reimagined-regent-hong-kong-by-visionary-designer-chi-wing-lo) 1980 年开业。维港文化汇主塔采用 [CTBUH 272.5 米](https://www.skyscrapercenter.com/building/victoria-dockside/9349)及 2017 年竣工，商场和寓馆按 2018 年入伙纸。酒店开业日与楼体完工日有区别。
- [九龙站上盖各塔高度表](https://www.skyscrapercenter.com/complex/458) 补足地政资料未计入的装饰顶冠。ICC 采用 484 米建筑高度、490 米顶标高，按 [KPF 设计说明](https://www.kpf.com/project/international-commerce-centre)塑造收角、基座外张和北面玻璃廊，按[新地项目记录](https://www.shkp.com/Content/Uploads/SHKPQuarterly/2020q3/tc/ebook/7/) 及主塔 PR4/2010(OP) 在 2010 年显示。2007 年较低的早期部分未单列。天玺两座按 CTBUH 2008 年完工，2007 年已有入伙纸。凯旋门保留空洞和高处弧形连接层，实际通廊高程、君临天下连接楼层与机房造型均为轮廓近似。
- 西九[高铁站](https://www.hyd.gov.hk/en/information_corner/trivia/largest_railway_station/) 只表现 2018 年地面部分及[弧形采光顶](https://www.highspeed.mtr.com.hk/res/pdf/Self-guided_Leaflet_EN.pdf)。[环球汇](https://www.shkp.com/zh-HK/media/press-releases/20260724) 采用 2025 年入伙纸，名称发表于 2026 年。[M+](https://www.mplus.org.hk/en/the-building/history/) 按首次公众开放年 2021 年，入伙纸 HK58/2020(OP) 签发于 2020 年 12 月 24 日。采用[展厅基座和南向薄板塔楼](https://www.mplus.org.hk/en/the-building/design/)独立建模。[故宫文化博物馆](https://www.hkpm.org.hk/en/about/press-release/hong-kong-palace-museum-officially-opens-doors-to-public) 2022 年开馆，外墙斜度近似。海名轩采用 [CTBUH](https://www.skyscrapercenter.com/building/harbourfront-landmark/1078)建筑高度和 2003 年登记完工年份，年表另记 2001 年的入伙纸。
- 没有单独列出建筑师或营办方资料的地标，依据楼体编号关联 Building、BuildingRelateOPStructure、OPStructure、OP 取得入伙日期、现状占地、基底及顶标高。登记高度通常是屋顶与街面高差，住宅塔楼共用平台时从组团地面算起。入伙纸代表法律上可使用该建筑的时间，未必等于商业开业日。幕墙节奏、屋面设备、窗格、斜顶均为本阶段近似。渲染只用空场景重新构建的几何，未引入依赖上一帧的模拟。

## 复建

在项目根目录且 age 共享源已就绪时执行下列命令。若只有 building.zip，先完成 age 模块的 GeoPackage 解包步骤。

```bash
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python -B assets/kowloon/register.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; blender -b --factory-startup -t 3 --python-exit-code 1 -P assets/kowloon/verify.py > assets/kowloon/verify.log 2>&1'
```

register.py 导出 rows.csv、clear.csv 和 geometry.json。clear.csv 里 106 个现状构件带地政总署 OBJECTID 去重，其余三项是历史体量或从现有外框分出的码头延伸。复杂凹多边形的辅助避让矩形会收窄，精确去重以 OBJECTID 为准。survey.py 接受 BuildingID 列表，输出当前地块位置、标高和简化平面。around.py 以本地 x、y 及两个半宽为一组查询邻近地块。

[verify.log](verify.log) 的检查在 Blender 4.5.17 中调用主程序几何接口。1945 至 2026 每个整年另加 2011.99 共 83 个采样，逐项比较模型可见对象与 CSV 登记期，验证最高点与登记值相差不超过 0.025 米，约束每年总面数。七个年代额外在 Blender 建立临时网格，检查非有限坐标、无效面索引和零面积面。1945 年 4 组 5,033 面，2026 年 53 组 97,924 面。此检查仅覆盖九龙模块，不能验证资料本身的历史偏差、相邻场景穿插或画面匹配。丽晶酒店地块的早期陆地掩膜已交主场景修正。主场景另行统一渲染对照。

## 主场景联调

首轮预览 stage1/r01/peak_r01_f4861.jpg 中可见画面左侧环球贸易广场及其前方 M+，海运码头长轴向海突出，半岛酒店和弧廊在远景中仅占数个像素。stage1/r01/tst_r01_f7261.jpg 中机位与文化中心弧廊未相交。该轮载入 96,640 面的模块，后续补入前水警总部和报时、讯号两塔，2026 年模型增加 1,284 面。早期陆地掩膜曾将丽晶酒店中心比开业时间晚四年计作陆地。重新读取主场景修正后的 assets/city/first.npy 后再次抽取 109 个建模构件中心，未发现中心在出场后才上岸的情况。核对范围限于质心，局部岸线、边坡和栈桥基础仍需更细检查。
