# 大澳 · 新基桥北望

阶段一镜头 6841–7260，时间 114–121 秒。所有模型和脚本保留在项目内。主程序提供测绘地形、光线、海面、合成和标记。这里的坐标单位均为米。

## 机位反推

主对照为 [LN9267，2022-06-05](https://commons.wikimedia.org/wiki/File:Tai_O_stilt_houses_05-06-2022.jpg) 的正面水道照片。其右岸白栏杆、绿艇、相邻两部登水梯与 [Marym1718，2025-10-04](https://commons.wikimedia.org/wiki/File:Tai_O_fisherman%27s_village.jpg) 的低潮照片对应。后者的 EXIF 位于 113.863803°E、22.255439°N，对应 E803997.66、N812994.70。该手机点位只限定附近桥段。用 [新基桥](https://www.openstreetmap.org/way/244106712) 折点和地政总署两岸建筑确定构图，不直接把另一张照片的 GPS 当作主照机位。

主照原图 4032 × 3024，iPhone 11 Pro Max，EXIF 物理焦距 4.25 mm，35 mm 等效 26 mm。按相同对角视角换成水平宽 36 mm 的相机，焦距约为 26 × 36 × 5 ÷ (4 × √(36² + 24²)) = 27.04 mm。两侧不裁切，16:9 取竖向中心。手工取 720 × 540 对照图上 16 个左侧及后方山脊点，按 5 m DTM 射线最高仰角拟合偏航和俯角。起点假设 6.2 mPD、无额外树冠时，拟合方位 323.60°、俯角 1.96°，角度残差换算约 7.18 px。树冠、镜头校正、手机定位和遮挡均带来误差。此为构图估计，相机高度来自桥上视点与木桩透视关系估计。

取新基桥折点 E804007.33、N813008.17 定义局部原点，前方方位角 325°，右方 55°。相机在折点右侧 7.8 m，前进 4.2 m，全程高度 6.2 mPD，约高于共用水面 4.95 m，向 323.5° 看，俯角约 2°，焦距固定。没有视频可恢复运动，为配合全片采用线性推进。首尾 WGS84 分别为 113.8639585°E、22.2556014°N 和 113.8639350°E、22.2556324°N。

## 数据、许可和估计

- 香港特别行政区政府地政总署 [Building](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building) 及 [Common Spatial Data Infrastructure (CSDI) Portal](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)，适用所链 CSDI 使用条款。原始资料知识产权归香港特别行政区政府及相关机构。使用共用的 2026-11-19 Building Outline GPKG、年龄表与地政总署 [5 m DTM](https://www.landsd.gov.hk/landsd_psi_data/SMO/data/Whole_HK_DTM_5m.zip)。数据版本、获取命令、条款另见 assets/age、assets/terrain 对应记录。
- 基于 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 的香港摘录，来源为项目内共用的 Geofabrik 下载，ODbL 1.0。canal.json 是 OSM 局部坐标摘录，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 处理。新基桥和 [宝珠潭桥](https://www.openstreetmap.org/way/1202242138) 定位取自此处。OSM 两岸线没有逐户对应棚头，采用地政总署的临水建筑外边界配合实照，局部下切原地形。潮沟、退潮泥滩的剖面是视觉估计，保留行船水深。
- 64 个 CSDI 轮廓包括 13 组临水建筑和 51 个背后建筑。13 组沿岸按剖面和估计户宽划分成 78 段。分段、木桩、外梯、个别檐高、屋顶、灯位、船和人物均为体量估计。后排保留简化外轮廓。楼龄表没有核实到这些村屋的实际落成年份，用 DateCreate 建档年作保守的存在时点估计，全部在 rows.csv 标明。屋高优先取 TopHeight 减 BaseHeight。缺失时采用临水房 3.6 m 或后排 2.7–4.5 m 的估值。棚屋主檐按组高变化，少量屋顶加建高于组高。避免把 CSDI 合并轮廓的分段数当作实测户数。
- [香港环保署大澳工程环评 10.3.28](https://www.epd.gov.hk/eia/files/applications/en/pp_211/eia_1876/progress/action_1937/EIA%20HTML/Volume%201/EIA_Tai%20O_10_Cultural%20Heritage.htm) 说明木构、临河外挑平台、金属围护及弧顶。[离岛区大澳棚屋介绍](https://www.islands.gov.hk/en/explores-tai-o-tai-o-stilt-houses.php) 说明棚头使用方法。[旅发局大涌桥介绍](https://www.discoverhongkong.com/eng/place-to-go/travel.guide-tai-chung-bridge.html) 佐证小艇进出水道。仅用于理解结构和生活方式。
- [运输署通告](https://www.td.gov.hk/en/traffic_notices/index_id_86397.html) 确认远端宝珠潭桥 2026 年 5 月 4 日开放。[土木工程拓展署工程说明](https://sslo.cedd.gov.hk/en/whatsnew/index-id-134.html) 给出净宽约 3 m、总长约 120 m。仅按 OSM 过河段约 49 m 建远景桥面、桥墩及栏杆，栏顶约 6.8 mPD 为估计，坡道和转动细节不在机位近景可见范围。
- 对照照片文件均为 720 像素宽的小样，局限于 data/taio/ 供内部比较。没有用作纹理或背景，禁止随影片交付。2022a、[2022b](https://commons.wikimedia.org/wiki/File:Tai_O_Stilt_Houses_22-06-2022.jpg) 作者 LN9267，2025 作者 Marym1718，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 缩小。[2024](https://commons.wikimedia.org/wiki/File:Tai_O_2024.jpg) 作者 Flexagoon，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 缩小。照片年份和用途逐项见 refs.csv。

## 重建与检查

先完成共用 data/osm/hk.osm.pbf、data/age/Building_Outline*.gpkg、assets/age/buildings.parquet 和 assets/terrain/original5.npy 的准备。以下命令从项目根目录执行，脚本按顺序运行且不渲染。实际出图由主程序调度。

```sh
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OSMIUM_POOL_THREADS=1; .venv/bin/python shots/taio/photos.py && .venv/bin/python shots/taio/locate.py && .venv/bin/python shots/taio/prepare.py && .venv/bin/python shots/taio/solve.py && .venv/bin/python shots/taio/verify.py'
```

- 一轮共 103524 面。实照相对构图中左侧近山和后方低山、两岸消失口、右岸系泊小艇、登水梯均可辨。6841 左岸树状体过于规整，7051 棚底很黑，7260 船首下缘被裁约 2.6%，尾迹呈断绳状。已保留一轮模型分支。
- 二轮共 229070 面。补登水梯旁的灯具及实景点光，用共用水面材质的低凸细波替代硬边尾流，缩小树冠并打散，调整船速至约 2.25 m/s。verify.py 对 420 帧数值检查小艇投影，以船身网格、部分构件包围点和简化停泊区域估计净距，另对三帧检查船下地形。最小画面下缘留白约 9.9%，采样估计最近间距 0.54 m，不能视为完整物理碰撞检测或水深测量。
- 二轮 6841 的山脊、两岸夹角、右岸斜停小艇和外梯能与 2022a 照片对应，近山左沿仍过陡。7051 的平台下方木桩与泥滩可辨，小船处于两排系艇之间。7260 的船头完整入画，水面能反射棚头灯光。相较实照，左侧球形树冠明显，棚户间的屋顶和梯栏还偏整齐。船员为体量占位，未制作细节、真实湿泥和船行水波模拟。
- 在计算节点重跑数据处理后，canal.json、sites.json、rows.csv 的 SHA-256 均与初次结果相同。Blender 独立重建两轮共六个场景时，镜头位置和本模块面数与主流程元数据一致，见 check.log。另存 skyline.log、trajectory.log、locations.log、sections.log。
