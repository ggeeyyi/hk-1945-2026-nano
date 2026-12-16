# 香港 OpenStreetMap 数据

© OpenStreetMap contributors · [数据署名及版权说明](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。[Geofabrik 香港区](https://download.geofabrik.de/asia/china/hong-kong/)提供区域裁切。

2026-12-14 UTC 下载。核查了下载站的 ODbL 1.0 标注、OSM 版权说明、[OSMF 影片署名指南](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines#TV,_film,_or_video_productions)和 ODbL 第 4.3 至 4.6 节。项目内部使用，未对外发布。这组提取和变换后的 OSM 数据按 ODbL 1.0 提供。若以后公开使用衍生数据库或据之生成的作品，需向接收者提供相应机器可读的衍生数据库，或提供重建所需的完整变更与方法，并遵守 ODbL 的署名及相同方式共享要求。本目录的脚本覆盖下述加工步骤，后续合并或编辑须另留记录。

影片分发时建议在随片数字说明或片尾署名中保留 “© OpenStreetMap contributors, https://www.openstreetmap.org/copyright (ODbL 1.0)”。若 OSM 地图本身成为画面主角，还须按影片指南核对画面署名。此处只提供数据，未往影片画面加字。

## 原始快照

- `data/osm/hk.osm.pbf` 来自[固定日期文件](https://download.geofabrik.de/asia/china/hong-kong/hong-kong-261213.osm.pbf)。[当日最新链接](https://download.geofabrik.de/asia/china/hong-kong/hong-kong-latest.osm.pbf)重定向至该版本，PBF 头记录截至 2026-12-13 21:20:59 UTC。在线旧版可能轮换，优先复用项目内存档。区域边缘按 Geofabrik 裁切及其保留的完整要素，不能当作行政区界。
- 文件 38,074,117 字节。[发布方当日 MD5](https://download.geofabrik.de/asia/china/hong-kong/hong-kong-latest.osm.pbf.md5) 为 `104e996ea3ffee70882cb24a360ac342`，下载后核对通过。本地进一步计算的 SHA-256 为 `c9344c23f89b9095ac8319c8b990854ea310a0c5982b0d2de9d36288d2360630`。后续脚本同时检查长度和两个摘要。
- 共计 1,608 条 `natural=coastline` 线，海岸模块负责闭合及年代调整。本目录只统计这些线。

## 可复建脚本

在项目根目录、计算节点已由主程序申请且项目的 `.venv` 就绪时运行。第一条在本地文件已存在时只做校验。第二条生成矢量及统计，第三条生成市区材质掩膜。软件版本和各文件摘要见 [stats.json](stats.json) 与 [roads_stats.json](roads_stats.json)。

```sh
./gpu run 'export HOME="$PWD/data/osm" TMPDIR="$PWD/data/osm" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1; .venv/bin/python assets/osm/fetch.py'
./gpu run 'export HOME="$PWD/data/osm" TMPDIR="$PWD/data/osm" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1; .venv/bin/python assets/osm/extract.py'
./gpu run 'export HOME="$PWD/data/osm" TMPDIR="$PWD/data/osm" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1; .venv/bin/python assets/osm/road_mask.py'
```

## 建筑和道路

GeoParquet 平面坐标为香港 1980 方格网 EPSG:2326，单位米，全坐标。进入场景时扣去 E 835000、N 817000 一次。输入为 WGS84 经纬度，采用 pyproj 转换，保留多边形内环。脚本在输出前核对非空性、几何类型、有限坐标、有效性，并对写入后的几何逐坐标和属性逐项回读比较。

- `buildings.parquet` 收录 `building` 标签有值且不等于 `no` 的组装面，排除仅有 `building:part` 的单独零件。119,749 个原始面中 119,745 个可直接组装，拆开多部件后得到 119,778 个 Polygon，含 642 个内环。字段为 `id,name,height,levels,start_date,building,geometry`。ID 以 w 或 r 开头，分别表示 way 和 relation，多面追加 .1、.2 等。可据此回查 [OSM way 示例](https://www.openstreetmap.org/way/25590249)。名称优先使用 name，缺失时取中文、英文名。缺失字符串写为空串，缺失数值写为 NaN。
- `height` 来自原 height 标签，默认米，显式英尺和英寸转米。`levels` 仅解析单一数值的 building:levels。歧义值留空并在统计中保留原标签。1,948 个面有数值高度，其中 3 个为零。59,270 个面有数值层数，其中 83 个为零。零值不宜直接拉伸。934 个面有 start_date，其中 390 个是纯四位年份。其余可能包含月日或限定语，均保留原文。OSM 更新日期不能代作落成年份。本模块无楼高或年份补估。
- 31 项发生几何重复。主表按来源 ID 保留，以便核实关系和外环标签。2,644 个 roof、607 个 construction 和 340 个 ruins 均需在实例化前筛选。面数不能作为独立在用楼宇数。OSM 高度的屋顶、尖顶口径可能与地标资料不一致。优先采用核实过的专项资料。
- `buildings_repaired.parquet` 单独保存 4 条自交 way 的估计修正面。对原闭合线投影后执行 Shapely make_valid，仅保留各自面积最大的连通部分，均超过修复后总面积的 99%。主表未自动合并这些面。源 ID、原因和舍弃面积见 stats.json。帝后華庭三座的 OSM 层数与地政资料有出入，应由楼龄模块处理。
- `roads.parquet` 包含 186,938 个带 highway 且无 area=yes 的 LineString，字段 `highway,geometry`。其中含步行、室内和拟建线路。等长的 `roads_tags.parquet` 以相同行序存 `id,bridge,tunnel,indoor,layer,start_date,location,name`。请在筛选和排序之前按行关联，仅 5,045 条带 start_date。

## 市区道路材质

`roads.npy` 为 uint8 单通道，形状 (6901, 8001)。第一行在南侧，行号向北、列号向东递增。样本 [i,j] 的中心位于场景坐标 (−5500 + 2j, −5500 + 2i) 米，最东北端在 (10500, 8300)。此掩膜已使用局部原点。在场景使用前按年份、陆地和建筑遮挡另行筛选，本表仅反映当前道路。

| 像元值 | 路型 | 每条中心线的估计全宽（米） | 像元数 |
| --- | --- | --- | ---: |
| 0 | 无保留道路 | 无 | 52,438,823 |
| 1 | primary、secondary | 10.5、8.5，连接线 5.8、5.5 | 985,872 |
| 2 | tertiary、tertiary_link、residential、unclassified、living_street、service | 7、5、5.8、5.5、4、3.5 | 1,458,564 |
| 3 | motorway、trunk | 12、11，连接线 7、6.5 | 331,642 |

只纳入表中道路标签及指定连接线。排除步行道、施工或拟建、已标注的桥梁、隧道、室内道路、非零 layer 和非地表 location。带 6 米缓冲的范围内余 29,958 条线。分向车道各按自身中心线加宽。按道路半宽做圆端缓冲，以像元中心落在面内为准栅格化，交叉处优先级从高到低为 3、1、2。上述宽度用于视觉表现，缺失标签、车道分隔和标高差会导致遮罩局部误差。

检查覆盖前每类道路所有范围内顶点映射到的最近像元，共 170,902 个顶点检查点均落在相应类别。写出后回读核对类型、形状、取值、完整像元数组。道路级别和 start_date 的缺失不能证明某条路在历史年份已经存在。
