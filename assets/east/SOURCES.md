# 金钟至湾仔北 · 阶段一体量

`model.py` 给山顶、狮子山和尖沙咀镜头提供 `build(ctx)`。按 `start <= ctx.year < end` 选择楼体，未填终年表示保留。每个时段直接从数据生成，无上帧依赖。全片的镜头、陆地和水面由总场景控制。本模块没有相机、图片材质、单独世界或渲染器。

- [rows.csv](rows.csv) 共 94 条，27 条 A、11 条 B 和 56 条 C。每条列出来源链接和位置依据。新鸿基中心、会展连接通道和立法会按改建日期各有两条记录，终年表示体量替换。2026 年有 35 条生效。
- [clear.csv](clear.csv) 有 53 个矩形，涉及 47 个地政总署建筑对象。合并时首先按 `objectid` 移除相同现存建筑，避免入伙登记时间和地标竣工时间不同造成的重复。矩形在局部 X/Y 方向按轮廓最小旋转矩形外放 0.8 米，`deg` 为逆时针角，中心经纬度为 WGS84。较不规则的裙楼或设施可能覆盖附近的小建筑，去重时宜优先采用对象编号。
- [forms.json](forms.json) 为经简化的分层轮廓、基准面高程、测绘顶高、地政总署编号及生效年份。地政总署数据为香港 1980 方格网 EPSG:2326，计算时减 E 835000 和 N 817000，单位米，东为 X 正、北为 Y 正。高程采用香港主水平基准。塔楼与裙楼分列时，建筑总高从街道或裙楼地坪算起。坡地侧面可能被地形挡住。轮廓简化容差 0.36 米，位置通常取高座平面质心。旗杆屋、会展新翼及金钟道合署按主楼中心或分块中心，中环广场采用塔身质心。
- [roads.json](roads.json) 存放绕道和中环广场塔身的 OSM 平面。线简化容差 1.4 米。绕道只建地表引道、高架梁和支承、洞口及通风设施。隧道段只留数据，避免在港面铺设公路。
- [historic.json](historic.json) 存放金钟旧区低层建筑代理。1945、1955 年各 51 栋，1965、1975 年各 39 栋，1985 年 6 栋，1995 年起全部退场。实际单体资料不足，所有楼高、年代、数目与位置均为估计。屋脊高约 8.4–14.1 米，沿街道及旧海岸排列，军营和船坞内部保留开敞用地。现有同区域的普通楼由城市模块另行统计。

## 原始数据与使用条件

建筑轮廓、测绘高程和入伙纸关联表来自 **香港特别行政区政府地政总署，经 Common Spatial Data Infrastructure (CSDI) Portal 提供**。[建筑物数据页](https://portal.csdi.gov.hk/csdi-webpage/dataset/landsd_rcd_1637211194312_35158)和[使用条款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)。政府及有关机构持有原数据和副本的知识产权。条款允许按条件免费商业和非商业使用，须清楚标注政府和平台来源及知识产权，受其免责与赔偿条款约束。使用共用 `data/age/Building_Outline_Public_v20261119_converted.gpkg` 的 Building 层，按 `BuildingCSUID`、`BuildingStructureID` 和 `OPNo` 核对入伙数据。原档版本、摘要与政府开放资料署名见 [age 目录](../age/SOURCES.md)。

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，经 [Geofabrik 香港区](https://download.geofabrik.de/asia/china/hong-kong/) 取得。截至 2026-12-13，详见 [OSM 原始快照记录](../osm/SOURCES.md)。`roads.json` 按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供，保留 way 编号。若公开使用相关衍生数据库或成片，应保留署名和许可链接，并按许可提供可机读衍生数据或完整重建方法。

© 香港特别行政区政府及有关机构。地政总署 [1947 年湾仔旧图 HIST-HD30](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-historical-maps) 经 DATA.GOV.HK 提供，受[平台使用条款](https://data.gov.hk/en/terms-and-conditions)约束，标注政府、机构与平台来源及权利。共用原档见 [coast 资料](../coast/SOURCES.md)，仅在 `data/east/` 存了区域定位小图，不用于画面或随片分发。按图上兵房、旧船坞和道路分界布置估计低楼。该旧图没有逐幢军营平面。用[罗拔时楼历史影响评估的旧图](https://www.amo.gov.hk/filemanager/amo/common/form/HIA_Report_RB_rev.pdf#page=62)、[旧船坞考古报告](https://www.amo.gov.hk/filemanager/amo/common/form/south_island_line_awb_final_report_v2.pdf#page=38)及[香港公园发展史](https://hkp.lcsd.gov.hk/en?id=53)交叉判断用地变化。1979 年开始分区移交和重建，用不同的终年近似陆续清拆。所有原数据均在项目内复用，未重新下载。

其余链接仅用于核对个别历史、外观和尺寸事实。原网页、照片、图纸仍归相应权利人所有，本模块未复制原文、图片或完整第三方数据库。参考素材不贴入场景，不在影片里叠字。楼体接缝、立面颜色和金属细节为简化重构，未以工程图复原。

## 采用口径与局限

| 对象 | 依据及影响 |
| --- | --- |
| 旗杆屋、威尔斯亲王大厦 | 旗杆屋按[古迹办](https://www.amo.gov.hk/en/historic-buildings/monuments/hong-kong-island/monuments_36/index.html)的 1846 年、两层廊柱和斜屋顶建模，后翼按现状简化。威尔斯亲王大厦按[旅游事务署](https://www.tourism.gov.hk/symphony/textonly/english/participating/participating_hk_13.html)的 1979 年和公开楼高 113 米建模，收腰、上挑与窗带按实物比例拟合。 |
| 金钟道政府合署、力宝中心 | [旅游事务署](https://www.tourism.gov.hk/symphony/textonly/english/participating/participating_hk_12.html)将低座和高座分列 1985、1986 年。地政总署合并轮廓，低座取约 58 米的估计值。力宝按[M+ 设计档案](https://www.mplus.org.hk/en/magazine/exploring-the-hong-kong-architecture-archives-of-wong-ouyang/)做八角柱、错位悬挑和架空裙楼。地政总署一座为东南较高塔，二座在西北。[高楼数据库](https://www.skyscrapercenter.com/complex/311)列高低塔为 186 和 172 米，1988 年落成。两座入伙纸为 1987 年，[管理处](https://www.lippocentre.com.hk/html/home.php?_screen=Introduction+And+Building+History&_title=Building+Profile)给出的近似高度为 172 和 166 米。本片采用高楼数据库的建筑高度和竣工日期，编号跟随地政总署。 |
| 太古广场 | [太古地产物业资料](https://ir.swireproperties.com/en/ir/listdocs/listdocs.pdf#page=127)确定一座、二座、三座为 1988、1990、2004 年。二座下半部为办公室，上半部为香格里拉酒店。[差饷物业估价署](https://www.rvd.gov.hk/doc/en/urban.pdf#page=339)列 1990 年，[高楼数据库](https://www.skyscrapercenter.com/building/shangri-la-hotel/1379)将酒店标为 1991 年。按同幢楼的办公室落成年生成，未把开业单列为另一次建造。保留西侧弧形平面、南侧港丽曲线、北侧办公楼和东侧酒店的不同座向。 |
| 合和中心、新鸿基中心 | 合和用[业主](https://www.hopewellholdings.com/eng/hhl_milestones_1971_1980.htm)的 1980 年及[高楼数据库](https://www.skyscrapercenter.com/building/hopewell-centre/1325)的 222 米，数据库年份为 1981。圆柱直径取约 45 米，塔顶设置外扩旋转餐厅和退台。新鸿基中心采用 [1980 年 193 米](https://www.skyscrapercenter.com/building/sun-hung-kai-centre/18352) 和 [1991 年 214.5 米](https://www.skyscrapercenter.com/building/sun-hung-kai-centre/1363) 两个独立阶段。 |
| 会展一期及附属上盖 | [工程师学会](https://hkie.org.hk/ea/en/project/80)确认一期 1988 年启用。按 CSDI 的 56 mPD 平台定位展厅。酒店分别在 1989 年、公寓和办公楼在 1990 年生成，保留 L 形酒店及内庭。上盖楼高采用[各座塔楼记录](https://www.skyscrapercenter.com/complex/762)的单体建筑高度。 |
| 会展二期及连接通道 | [工程师学会](https://hkie.org.hk/ea/en/project/10)列 1997 年 6 月完成。[SOM](https://www.som.com/projects/hong-kong-convention-and-exhibition-centre/)概述高度 55 米。采用地政总署 70.3 mPD 高点与 3.6 mPD 地面之差 66.7 米拟合屋脊。曲面节点由外形插值，非实测屋盖结构。按[承建商](https://www.hiphing.com.hk/en/projects/details.php?id=12)关于施工期间保留通行和 2009 年落成的资料，把原窄通道替换为[三层扩建式中庭](https://www.wongouyang.com/projects/hong-kong-convention-and-exhibition-centre/)，原通道及中庭高度分别估计为 38、55 米。 |
| 中环广场 | [Arup 1993 年工程记录](https://www.arup.com/globalassets/downloads/arup-journal/the-arup-journal-1993-issue-4.pdf#page=16)给出 1992 年完工、基座 30.5 米、塔身 235.4 米、屋盖上方桅杆 64 米。[高楼数据库](https://www.skyscrapercenter.com/building/id/277)给出总高 373.9 米。以 [OSM way 27087018](https://www.openstreetmap.org/way/27087018) 的三角切角塔身及 CSDI 裙楼分别建模。塔冠、金色竖带和桅杆分开生成。 |
| 添马 | [审计署报告](https://www.aud.gov.hk/pdf_e/e61ch04.pdf#page=17)确定 2011 年布局及主楼东西翼。门洞从平面内院拟合，过梁高度估计。立法会办公楼按[官方扩建记录](https://www.legco.gov.hk/tc/about-legco/history-art-and-architecture.html)于 2025 年改为测绘现高 79 米，较早高度按减去四层估计为 63 米。 |
| 中环及湾仔绕道 | 按[路政署](https://www.hyd.gov.hk/en/our_projects/road_projects/6579th/index.html) 2019 年 1 月 20 日通车时间载入。[项目路线图](https://www.hyd.gov.hk/en/information_corner/hyd_factsheets/doc/e_bypass.pdf)给出总长 4.5 公里、隧道段 3.7 公里。通风楼以通车时间作启用时间。引道路宽、洞口截面与高架标高按车道数量和轮廓估计，未重建地底或完整匝道交织。 |

## 复建及核验

先由主程序准备公共虚拟环境、原始快照、投影近似和 5 米地形。在项目根运行。第一条复建 A/B 数据和清除表。主场景按清除表生成 `assets/city/data.npz` 和 `assets/city/first.npy` 后，用第二条复建 C 档候选。第三条在 Blender 中构建真实几何做模块检验，不渲图。

```sh
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_MAX_THREADS=1; .venv/bin/python assets/east/roads.py && .venv/bin/python assets/east/prepare.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; .venv/bin/python assets/east/old.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; blender -b --factory-startup -t 8 --python-exit-code 1 -P assets/east/test.py'
```

使用 `./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; mkdir -p data/east; .venv/bin/python assets/east/map_detail.py HD30 -500 -1950 700 -950 --step 100 --width 990'` 可复核历史图，脚本源自项目 `assets/coast/maps.py`，仅修改输出目录。`old.py` 用四角和中心验证陆地，若与同期本模块地标、通用 C 档及已选历史低楼重叠，则小范围移位、缩短或舍弃。改动共用城市数据后应重新检查入选数量。旧楼记录无需加入 `clear.csv`，避免反过来把当前建筑物或早年普通楼全数排除。

[test.log](test.log) 记录 1945–2026 每个整数年份、28 个起止年份的边界检查及三次乱序复建比对。楼体最高点减去地坪高后，与登记高度相差小于 0.005 米，仅表示建模与年表对齐。实际资料中的测绘误差、设计和竣工口径不同仍然存在。2026 年额外以 Blender `Mesh.validate` 和三角剖分检查，夜间约 5.1 万面。

首轮主程序 [2026 山顶](../../stage1/r01/peak_r01_f4861.jpg) 使用 20.4 mm 和 36 mm 水平画幅。中环广场桅顶约落在像素 (993,271)，与远方高楼亮度相近。会展北翼在右侧海旁，太古广场曲面位于右下。力宝塔顶投影约在 (986,394)、(968,402)，被近处楼群遮挡。保留真实经纬度。[尖沙咀末帧](../../stage1/r01/tst_r01_f8160.jpg) 主要朝中环，力宝及添马在画面中左，湾仔会展和中环广场已经超出左侧画幅。机位、镜头时序与实景对照统一由主场景和镜头作者登记。

[第二轮山顶 2026 年](../../stage1/r02/peak_r02_f4861.jpg) 采用较低机位。中环广场的玻璃和屋冠颜色调暗后，三角塔冠和上方细桅杆可从中银大厦后方辨认。会展翼形轮廓在海旁，力宝中心仍大部分被遮挡。旧区低楼仅改变 1995 年以前的部分画面。

阶段二复查 [业主年报办公楼表](https://www.swireproperties.com/-/media/images/swireproperties/sustainable-development/sustainabilityreports/sd-strategy-highlights-in-pdf/annual-report/ar2011.ashx#page=153)和[上市资料第 12、127 页](https://ir.swireproperties.com/en/ir/listdocs/listdocs.pdf#page=127)分别支持二座办公楼 1990 年、酒店 1991 年。差估署电子地名录对应记录是 1988、1990，见 stage2/verification/rvd.csv，不能用该条证明办公楼 1990。力宝综合页的高度与[单体竣工资料](https://www.skyscrapercenter.com/hong-kong/lippo-tower/2114/)分列，和 1987 年入伙纸有差异。保留业主和单体资料的日期。
