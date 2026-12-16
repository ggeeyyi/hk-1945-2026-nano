# 西贡东海岸与万宜东坝

## 机位与参考照片

两镜从破边洲东北近岸朝西北看。岩岬在画面左侧，远处是官门海峡东口。1945 年水面延伸至远山，2026 年从近到远依次为消波块、围堰和土黄色主坝。取景方向使朝东的崖壁早上迎光，下午逆光。相机高度为 5.62 mPD，按全片海面换算，镜头中心离水面 4.37 米。

[Underwaterbuffalo 2016 年从海上拍摄的东坝第 49 图](https://commons.wikimedia.org/wiki/File:High_Island_Reservoir_East_Dam_49.jpg)同时可见破边洲、围堰、主坝和北岸山脊。缩至 720 × 432 后，用图上岩岬最右水线点 (310,250)、堤脚北端 (673,244)、主坝中部 (390,200)、锚石上缘及两侧山脊线手动取样。把 5 米格网的地形点投影到针孔相机，用稳健最小二乘法调整机位、朝向和水平视角。脚本和逐点记录见 [solve.py](solve.py)、[solve.log](solve.log)。

- 单张照片没有足够信息唯一确定相机。估计原船位为本地坐标 (22251.7,7289.2,5.62)，约 114.380597°E、22.357608°N。北起顺时针方位 306.60°，仰角 1.83°。36 毫米水平画幅等效焦距 35.21 毫米。传感器尺寸及裁切未知，照片里的物理焦距 3.31 毫米未直接代用。拟合的岩岬最右点 (311,249)、堤脚北端 (672,243)、主坝中部 (388,200)。远山、部分岩坡的局部误差可达约 17 像素。
- 影片将船位向西北前移约 148 米，抵近岩柱。实际焦距 30 毫米，方位 309°，仰角 3°。相机中心取 (22121−29u,7369+23u,5.62)，其中 u 为两镜各自的 0 至 1 进度。镜头沿直线移动 37.01 米。起点 WGS84 约 114.379329°E、22.358331°N，终点约 114.379048°E、22.358539°N。方向与焦距固定。相同轨迹分别走 6 秒与 8 秒，速度有别。没有输入视频，轨迹为镜头设计，不能从照片实测。
- [refs.csv](refs.csv) 的年份表示目标镜头年份。两镜故意采用同一摄影基准。没有取得 1945 年或 2026 年同机位的照片。1945 年岸线另用 1957 年地形图校验。2016 年图中的主坝与围堰作为排除项。

## 地形和年代证据

| 依据 | 应用与局限 |
|---|---|
| [地政总署 5 米 DTM](https://www.landsd.gov.hk/en/spatial-data/open-data/kf_dtm.html)，[原始数据](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-5m-grid-dtm) | 由共用模块提供 [original5.npy](../../assets/terrain/original5.npy)。用当地 2019 修订格网切出山、岩岬及堤坝，按香港主水平基准计高。破边洲岛顶附近格点 (22015,7370) 为 52 米。5 米格网不足以分辨单根岩柱和峭壁唇口。 |
| [地政总署历史地图](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-historical-maps) | 使用海岸模块下载的 HIST-HA26-1957，图上标有 KWUN MUN。见 data/saikung/historic.jpg，红色方格每 500 米一格。按图手描水道两岸，东口套合现存岬角。手描点存于 prepare.py。1957 年距目标年 12 年，图线宽且有概括，实际边界可有几十米以上偏差。旧淹没区用两岸到水道的距离估算斜坡，水下统一降至 −2 米以露出海面，未复原海底。1974 年前后按东围堰截流区分，1978 年显示完整坝体。没有模拟施工各步骤或库水逐年水位。 |
| [坝顶道路](https://www.openstreetmap.org/way/85848325)、[南侧接路](https://www.openstreetmap.org/way/103001305)、[堤脚海岸](https://www.openstreetmap.org/way/967753401)、[海崖](https://www.openstreetmap.org/way/548349800) | 复用 data/osm/hk.osm.pbf。裁出相关线段。坝顶中心线连同南侧接头约 484.57 米，围堰外侧直段约 470.28 米。主坝基础和道路断面为估计。 |
| [水务署里程碑](https://www.wsd.gov.hk/en/about-us/our-milestone/index.html)、[1978 香港年报转录](https://www.histsyn.com/2023/01/EYB1978.html)、[水务署东坝尺寸](https://www.wsd.gov.hk/filemanager/common/pdf/PublicRelation/High%20Island%20Reservoir.pdf) | 主坝以 1978 年 6 月竣工为准。水务署[钓鱼水塘简介](https://www.wsd.gov.hk/en/customer-services/other-customer-services/fishing-in-reservoirs/brief-introduction-of-reservoirs/high-island-reservoir/index.html)另记全工程 1979 年完成。资料给出东坝长约 485 米，结构全高约 106 米，平均海面以上约 64 米。模型路面 65.42 mPD，外墙最高 66.2 mPD。只建可见段，无深基础。 |
| [1974 香港年报转录](https://www.histsyn.com/2023/01/EYB1974.html)、[水务署《点滴》108 期](https://www.wsd.gov.hk/filemanager/common/droplet/droplet_issue_108.pdf) | 1974 年东围堰截流，随后处理渗水。其顶高从 DTM 估计约 18 mPD，模型护壁最高 17.92 mPD。 |
| [水务署万宜水库导览](https://www.wsd.gov.hk/filemanager/en/content_1884/G23-124%20High%20Island%20Reservoir_0511.pdf)、[土木工程拓展署香港地质](https://hkss.cedd.gov.hk/hkss/filemanager/en/content_120/HK-Geology-A-400-million-year-journey.pdf#page=94) | 锚形石每件约 25 吨，约 7000 件分布在堤上。按混凝土体积和照片估计每件轴向约 3.9 米。构造两端相互垂直的丁字头。外露坡面 13 排，每排 184 件，共 2392 件，位置、旋角和接触为程序近似。背坡、深水和重叠下层省略。未找到独立铺装完成年，按工程完成年估计。 |
| [渔护署海上观察说明](https://enjoyleisure.afcd.gov.hk/en-US/whats-on/BoatTourtoHongKongGeopark)、[地质公园岩柱介绍](https://www.geopark.gov.hk/en/about_us/news/20231020_Top10_Natural_Wonders_of_HK)、[破边洲](https://www.geopark.gov.hk/en/about_us/news/20241230_Po_Pin_Chau_Section) | 流纹质火山岩约 1.4 亿年前形成。根据该区岩柱平均直径约 1.2 米，设置 1.33 米节距。横切、弯曲和崩积块石均为估计。东北岸实景较破碎，最整齐的风琴壁在背面。近景增强柱状结构以使之可辨。地质步道内侧海蚀洞不在此机位可视范围。 |

## 署名与使用

- 地政总署测绘处，香港特别行政区政府，经 [DATA.GOV.HK](https://data.gov.hk/en/terms-and-conditions) 提供数字地形及历史地图。原始资料及副本的知识产权归政府及有关机构。项目自行抽样、描绘、修正地貌，对改动及不准确处负责。具体条款和测量局限参照 [terrain](../../assets/terrain/SOURCES.md)。
- © OpenStreetMap contributors，[版权说明](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。Geofabrik 香港截取。这里 OSM 线段裁切与投影转换数据按相同许可提供，变换脚本已留存。详见 [OSM](../../assets/osm/SOURCES.md)。
- 水务署、地质公园、渔护署及历史年报页面只查事实，未转用其照片、图表或插画。渔护署[版权说明](https://enjoyleisure.afcd.gov.hk/en-US/copyright-notice)。
- 所有实景照片和预选缩略图仅在 data/saikung/ 作内部核对。按原比例缩小、转 JPEG，未植入场景，不随影片分发。相机主图 d22.jpg 与备选 d21 至 d31 是 [Underwaterbuffalo 的第 48 至 58 图](https://commons.wikimedia.org/wiki/Category:Dolosse_at_East_Dam,_High_Island_Reservoir)，2016，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。每图详情页保存在同名 HTML 中。另有 [Minghong，破边洲](https://commons.wikimedia.org/wiki/File:Po_Pin_Chau_1.jpg)和[坝址全景](https://commons.wikimedia.org/wiki/File:East_Dam,_High_Island_Reservoir_2.jpg)、[TK](https://commons.wikimedia.org/wiki/File:High_Island_(Hong_Kong).jpg)、[小鲸](https://commons.wikimedia.org/wiki/File:Man_Yee_Highland_Reservoir_East_Dam.jpg)，均取 CC BY-SA 4.0 许可。[eric_ho](https://commons.wikimedia.org/wiki/File:破邊洲_-_panoramio.jpg) 的 p27.jpg 按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 使用。[ImMrDrake](https://commons.wikimedia.org/wiki/File:PoPinChau.JPG) 的 p25.jpg 为公有领域。

## 复建与检查

使用项目根目录下共用环境及上述三个原始数据集。重建运行在计算节点。场景只需 model.py、axis.json、terrain.npz 与共用地形和主程序。地图与照片仅供核验。共用渲染由主程序执行。

```sh
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GDAL_NUM_THREADS=1; .venv/bin/python shots/saikung/survey.py && .venv/bin/python shots/saikung/prepare.py && sha256sum -c shots/saikung/maps.sha256 && .venv/bin/python shots/saikung/check.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; .venv/bin/python shots/saikung/solve.py'
./gpu run -g 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/shots/saikung"; blender -b --factory-startup -t 8 --python-exit-code 1 -P shots/saikung/check_blender.py'
```

如需重新提取 1957 年对照图，运行 `./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/saikung/ref_check.py historic'`。主图存在时直接使用 data/saikung/d22.jpg。缺图时可按保留的 d22.html 运行 `./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/saikung/references.py d22'`。

[check.log](check.log) 检查两年代岩柱、块石坐标相等，在 360 和 480 帧的归一化取样上比较两条轨迹，还检查 1974 与 1978 前后的显示边界，以及 5 米网格上水道两端的水体连通性。1945 年连通，2026 年断开。重建后的轴线及两期高程数据各自与原检查值相符。[blender.log](blender.log) 验证两版合批网格，1945 年 112189 面，2026 年 202018 面，Blender 4.5.17 的网格校验未触发修复。

首轮中间帧的岸线与两层堤坝可辨，尖锥状的碎石过于重复，岩柱过于平直。首轮模型在 [r01_model.py](r01_model.py)。第二轮改为倾斜、局部弯曲的柱状节理，增加斜切裂面并修改滩石拓扑。复查第二轮首镜开头及第三幕西贡尾帧，锚石与坝顶成层，海峡变迁清楚。表面磨损、潮痕、水线浪花和山坡覆盖细节仍需后续处理。
