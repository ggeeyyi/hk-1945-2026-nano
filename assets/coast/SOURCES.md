# 维港岸线与启德填海

## 调用与覆盖

计算节点项目 Python 可直接调用 `from assets.coast.coast import land` 及 `land(1974.25)`。返回 Shapely Polygon 或 MultiPolygon，坐标为 HK80 / EPSG:2326 扣去 E 835000、N 817000 后的米制平面坐标。Blender 端由主程序读取预处理后的地形与水陆掩膜。海平面、陆地高度、岸壁做法由地形模块和镜头负责。

- 现状文件 `current.wkb` 覆盖全港，外包框约为 X −34,483 至 28,516，Y −15,322 至 29,905。北界按香港范围封闭。若镜头需要深圳，须另加边界外地形。岛屿等形成 864 个陆地多边形。内陆水域包含在这个海陆外包范围内，水库、河道、池塘需结合高程和当地水体模块另处理。
- 历史变化覆盖主机位附近维港，包括西九龙、昂船洲、尖东、红磡、土瓜湾、启德、观塘、港岛北岸。分析窗取 X −5,000 至 8,000，Y −2,000 至 6,000。其他地方保留现状，西贡东坝由当地镜头另行修正，赤鱲角、将军澳及新界沿岸等不在本轮历史复原范围。不能用本模型推算全港历年面积。尖沙咀码头桥臂在 OSM 上部分计作实地，当地镜头组另以地形切口和桥面修正。
- 数据取现代实地外缘向内扣除尚未完成的工程。1945 年主要参照 1947 年旧图，香港岛北角以东等细节依 1957 年全港图、楼宇记录和现状作估计。全港底图采用 OSM 截至 2026 年 12 月 13 日的快照，各段实测或更新日期不同。旧时有岸外栈桥或独立小岛、后来被拆除或侵蚀且位于现代陆域外的，不一定会在此海陆多边形中出现。
- `fronts.py` 保留 30 个有名称的分区与工程阶段，勾绘线为旧岸，另一条线在海侧闭合。较后分区优先，叠合部分只算一次。各区按浮点年份从旧岸向外扩张，启德跑道沿实测方位推进。模型将连续施工压缩为稳定、可按任意顺序求值的推进过程。只在有工程记录和地图支撑的年份设控制，不将插值声称为逐年观测。1997 年等竣工年份以完整年度表示。部分工程的造地、道路完工和设施启用并非同年，`rows.csv` 写明区别，未知竣工年标“估计”。历史地面高程未核实，height 留空。
- `annual.csv` 记录 82 个年度的有效性与相对 1945 年的本模型新增面积。1945 至 2026 年累计约 15.084 平方公里，涉及港岛北岸与整个九龙湾多个分区。旧图比例、扫描配准和手工勾绘均带来误差，工程边界、起止时间和中间进度为 B 档概化。表示米制坐标的数字位数不代表测量精度。

## 数据与署名

1. © OpenStreetMap contributors，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 授权，见 [OpenStreetMap 版权页](https://www.openstreetmap.org/copyright)。来自共用 [Geofabrik 香港区域](https://download.geofabrik.de/asia/china/hong-kong/) 的 `data/osm/hk.osm.pbf`。读取 1,608 条 natural=coastline，以及香港行政边界 [relation 913110](https://www.openstreetmap.org/relation/913110)。处理后 WKB 保留 ODbL 署名与相同许可。合并后只取最大的完整行政外环来封闭新界海岸线，忽略香港界外的零碎线段与面积不足 10 平方米的独立环。未按地籍确认岛屿或填海边界。
2. © 香港特别行政区政府、地政总署，数据由 [DATA.GOV.HK 历史地图](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-historical-maps) 提供，原资料及副本的知识产权归香港特别行政区政府及有关机构所有。按 [DATA.GOV.HK 使用条款](https://data.gov.hk/en/terms-and-conditions) 使用，须注明政府、有关机构及平台。只保留本地校准与测读，不将历史底图放入影片或分发包。原始档名、URL、大小与 SHA-256 见 `data/coast/download.log`。
3. 地政总署与屋宇署楼宇资料详见 `assets/age/sources.json` 及 [CSDI 楼宇资料](https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html)。本模块只读取共用处理结果作地理检查和人工校正，无重复下载。对照用的船厂、南昌邨、美孚新邨、早期北角及观塘工业建筑等为岸线提供完成时间上限。
4. 工程文字、报告与历史档案只核实事实及日期，保留原机构权利，不复制原图或文章。每个分区的直接资料见 `rows.csv`。主要依据如下。

| 区域 | 地图与工程依据 |
| --- | --- |
| 中环、爱丁堡广场及旧海军船坞 | 1938 HG36 仅作补充。1947 HD30 可见码头、岸墙及船坞。[古物咨询委员会皇后码头评估](https://www.aab.gov.hk/filemanager/aab/common/129meeting/AAB_Paper129_queen_annexb_e.pdf) 记载主要工程 1953 至 1968 年。[中环填海三期环评](https://www.epd.gov.hk/eia/files/applications/en/pp_688/eia_1492/progress/action_3487/report/vol1/vo_1.htm) 指出现有码头搬迁前要维持渡轮服务。 |
| 金钟、湾仔、铜锣湾 | HD30 的旧避风塘、告士打道、奇力岛和海军船坞。[沙中线环评 4.45、4.49、4.57](https://www.epd.gov.hk/eia/files/applications/en/pp_193/eia_1788/progress/action_2338/HTML/Sec%204.htm) 载明 1965 至 1972 年湾仔北工程。[加路连山历史研究](https://www.tpb.gov.hk/en/plan_application/A_H7_186/Conservation_Management_Plan_1.pdf#page=33) 支持原避风塘 1951 至 1953 年填海。 |
| 中环湾仔新填海 | [土木工程拓展署五期记录](https://www.cedd.gov.hk/eng/about-us/achievements/land/regional-development/s3-central-and-wan-chai-reclamation/index.html)。中环一、二期与会展新翼三段官方面积分别为 20、5.3、7.0 公顷，本模型不重复计算后的平面近似约 20.1、5.2、7.4 公顷。三期按 2003 至 2011 年，旧码头水域分段延后。 |
| 九龙湾与启德 | 1947 HD28 旧场、1963 HD25 与 1970 HE08。参考 [民航处简史](https://www.cad.gov.hk/chinese/kaitak.html)、[启德环评 12.4.22](https://www.epd.gov.hk/eia/files/applications/en/pp_152/eia_1704/progress/action_2683/EIA/EIA_HTML/S12_Cultural_Heritage.htm) 及 [1974 年公告档案第 7 页](https://hkintexts.histsyn.com/series/histsyn-fco40-engine/items/TNAG-0513-FCO40-578-Development-of-Kai-Tak-airport-in-Hong-Kong-1974?p=7)。采用 1974 年延长，与民航处摘要所写 1975 年有异。机场组测得跑道 13 端 (2856, 3724)，方向相对正东 −43.85°。跑道 2,529 米与 3,390 米各自另留岸边缓冲。南停机坪扩建对应东北岸凸出地段为推测。 |
| 尖沙咀、红磡与观塘 | HD28、HD25、HE08 对照保留钟楼和丽晶所在老码头用地。[东铁延线环评 4.7.3](https://www.epd.gov.hk/eia/files/applications/en/pp_16/eia_1442/progress/action_3558/r0561203.htm) 对照历史地图与航照。[沙中线环评附录 11.3 第 62 页](https://www.epd.gov.hk/eia/files/applications/en/pp_191/eia_1790/progress/action_2328/EIA/pdf/Appendices/Section%2011/Appendix%2011.3%20-%20Sediment%20Sampling%20and%20Testing%20Plan.pdf#page=62) 提供东九龙工程分期。[起动九龙东工业遗产研究图 2](https://www.ekeo.gov.hk/filemanager/ekeo/common/sustainable-growth/20160704IHS_final_report_web.pdf#page=8) 给出观塘工业区约 1954 至 1962 年。 |
| 西九龙及昂船洲 | HD28、HA26、HE08，保留油麻地旧防波堤。[立法会 2018 年合约表](https://www.legco.gov.hk/yr18-19/english/panels/dev/papers/dev20181023cb1-1058-1-e.pdf#page=3) 载 1991 至 1995 年多个开工日期。[立法会 2025 年材料](https://www.legco.gov.hk/yr2024/english/bc/bc10/papers/bc1020250120cb1-66-2-e.pdf#page=8) 记载全工程约 340 公顷及 2003 年最后一期。本轮将大部分主区简化为 1990 年代完成，周围船厂、昂船洲、货柜码头等另划分，范围和官方统计口径有差异。 |
| 其他沿岸 | HA26 的北角、鲗鱼涌与昂船洲轮廓供远景判断。[土力工程处研究第 63 号](https://www.cedd.gov.hk/filemanager/eng/content_210/er63.pdf#page=23) 与 [土木工程拓展署地质教材](https://hkss.cedd.gov.hk/hkss/en/publications-and-resources/educational-materials/hong-kong-geology/chapter-9/index.html) 补充荔枝角湾及货柜码头分期。 |

## 复建与核验

原始 PBF 由 osm 组统一下载，先准备 `data/osm/hk.osm.pbf`。勾绘坐标是可编辑的记录，直接保存在 `fronts.py`。历史图归档仅供人工复核时下载，已有 ZIP 自动跳过。下列命令均从项目根目录执行。

```bash
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GDAL_NUM_THREADS=1; .venv/bin/python assets/coast/download.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OSMIUM_POOL_THREADS=1; .venv/bin/python assets/coast/current.py --refresh'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; .venv/bin/python assets/coast/verify.py && .venv/bin/python assets/coast/audit_sites.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1; .venv/bin/python assets/coast/inspect_coast.py 1945 1955 1965 1975 1985 1995 2005 2015 2026'
```

若需复查旧图测点，可用 `./gpu run 'export OPENBLAS_NUM_THREADS=1 GDAL_NUM_THREADS=1; .venv/bin/python assets/coast/maps.py HD30 -3000 -2100 3000 0 --width 1200 --step 250'`。更换图号和局部范围即可，红线为 HK80 减原点的米制网格。所有内部测绘小图只在 `data/coast/` 使用。`check*_revised.jpg` 为修订后 GIS 叠加图，绿灰为当年陆地，浅蓝为以后填海区，接近白色为水面。它们不参与渲染。

- `verification.json` 汇总年度有效性、指定时点位置、启德跑道全长与两侧偏轴 99 米、独立乱序重算等检查。全部 82 个整数年几何有效。厘米级网格布尔运算在较长岸线上会引入极小面积差，最大全年局部减少约 2.31 平方米。八个抽样年份以逆序清缓存重算得到逐字节相同的 WKB。未逐帧核验所有子帧。
- `audit_sites.py` 需要 `assets/age/buildings.parquet`。仅检查分析窗内 1945 年以后新增陆域、现状有陆地、年份无争议且非估计、2018 年及以前落成、高度至少 15 米的楼宇中心。记录在 `sites.json` 与 `sites.csv`。资料既用于校准也用于复验，不能据此推断其他地点的误差范围。部分年代需由施工前后的照片再细化。丽晶酒店另验两块 1979 年完整平面轮廓，均无落水。A 档中心另按 `central/east/kowloon/kaitak` 已登记的非估计落成年复查，码头等架空 B 档不适用。
