# 中环核心与历代前滨

阶段一交接。范围为港岛中环至金钟力宝中心以西，以山顶、狮子山、尖沙咀三个共用机位为准。主场景调用 `assets/central/model.py` 的 `build(ctx)`，由主场景设置机位、光照、气氛、水和 Cycles。此模块没有独立相机或专用世界。1 单位为 1 米，东为 X，北为 Y。平面坐标使用 EPSG:2326 减去 E835000、N817000，Z 使用香港主水平基准。台账 height 是离地高度，不能直接当成屋顶高程。建筑按单体基底读入高程，外墙向山坡下方埋入少量余量。

## 资料、权利与测量

1. [香港特区政府空间数据共享平台 CSDI，地政总署楼宇资料](https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html)和屋宇署入伙记录由项目共用模块取得。见 `assets/age/sources.json` 中的实取链接及 SHA-256，项目中使用 Building Outline 2026-11-19 版。数据来自香港特别行政区政府及 CSDI 平台，香港特别行政区政府及相关机构保留数据及副本的知识产权。按 [CSDI 使用条款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC) 引用，采用公开数据免费使用和署名要求。测算、基座分割和复原均由本项目作出，不代表官方实测建筑立面或官方认可。
2. © OpenStreetMap contributors。[OSM 版权及署名](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。项目共用 `data/osm/hk.osm.pbf`。按需可重建的 `data/central/footprints.csv` 是在此版本上截取及计算的 OSM 对照数据，依 ODbL 使用。列 way 对应 OSM 路径编号。摩天轮采用 [OSM 323202868](https://www.openstreetmap.org/way/323202868) 地基矩形中心与长轴。[中环中心 148228888](https://www.openstreetmap.org/way/148228888) 的星形边缘用于核对八角截面。旧中银、文华酒店和太子大厦参考各自 way 的高座轮廓。其余现存地标主体坐标来自地政总署。
3. 逐项文献、原址、名称和时间见 `rows.csv`。古物咨询委员会、古迹办、政府刊物、香港工程师学会、业主、高楼中心、M+、院校及 Gwulo 网页仅用来查独立事实和核对外形，保留原作者权利。没有复制图纸、照片、影像、网页正文或其模型。少量二手楼高查 [香港楼高列表](https://en.wikipedia.org/wiki/List_of_tallest_buildings_in_Hong_Kong)，来源作者和修订记录随链接可查，原文遵循 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。本模块只记录数值、地址与复核意见。
4. 从共享 `assets/age/buildings.parquet` 读取建筑 ID 和多边形。取最小旋转外接矩形中心，位置反投影为 WGS84 经度、纬度，局部 X 轴角度归约到约 ±45°。楼身平面按 0.6 米容差简化，轮廓内部用相对米数。塔身、裙楼取不同外框，楼层高差、顶饰和主体的取舍在台账备注。旧址优先取 Gwulo 历史地点地图点或同址重建前后的用地关系。旧楼的宽、深、姿态和屋冠轮廓为照片与位置资料约束下的估计，并非逐栋实测。

## 日期、结构与校核

- 核心塔楼使用公开建筑高度。机构落成记载与入伙纸不同的情况，优先以项目业主或工程、文保机构的竣工记录为准。若无更直接的记录，用高楼中心的 completion 年。无确定拆除年份的项目在 end 标出“估计”。阶段一按完整年份左闭右开筛选，不做提前生长，拆卸年起不显示。
- 旧汇丰按[高楼史表](https://en.wikipedia.org/wiki/List_of_tallest_buildings_in_Hong_Kong)取 1981 年退场，实际拆清日未核，[Gwulo 地点页](https://gwulo.com/hsbc-hq-building-3rd-generation)列 1984。旧楼取 70 米，离地最高的主体位于立面中央。新楼据[香港工程师学会](https://hkie.org.hk/ea/en/project/11)用双层钢桁架、四道主桅架及向南北退阶的分跨，1985 年 11 月落成。
- 旧中银据[古咨会评估第 1 页](https://www.aab.gov.hk/filemanager/aab/common/historicbuilding/en/89_Appraisal_En.pdf)于 1951 年建成，分行同年 11 月 19 日迁入。新中银据[中银香港](https://www.bochk.com/en/aboutus/corpprofile/boctower.html)采用屋面 315 米、双桅顶 367.4 米，据[高楼中心](https://www.skyscrapercenter.com/building/building/287)以 1990 作为落成年。[设计事务所说明](https://www.pcf-p.com/projects/bank-of-china-tower/)支持 52 米见方和四棱柱递减的结构。各转折、斜屋面起止标高、棱柱相序和桅杆间距为近似。
- [怡和大厦](https://www.skyscrapercenter.com/building/jardine-house/2407) 1973 年、178.5 米。立面圆窗按 46 排、每排 38 个呈现，可见数量与窗距近似。[交易广场](https://www.skyscrapercenter.com/complex/240)双塔 188 米、第三座 144 米，测量相连曲线楼身和核心。[M+ 馆藏建筑图资料](https://www.mplus.org.hk/en/collection/archives/drawings-exchange-square-19831988-hong-kong-ca12-2/)用于核对玻璃与花岗石分带。平台按现状轮廓划入 1985 及 1988 两期，分界估计。
- [港铁](https://www.mtr.com.hk/ch/corporate/properties/tcl_hongkong.html)和[新鸿基地产](https://www.shkp.com/Content/Uploads/SHKPQuarterly/2020q3/tc/PDF/SHKPQTY_2020q3_ENTC_4-8.pdf#page=4)均记一期于 1998 年落成，优先于高楼中心的 1999。二期 2003 年，建筑高按[高楼中心](https://www.skyscrapercenter.com/building/building/205) 412 米。两塔用不同的实测平面、纵肋及分段收分曲线，冠顶翼片依比例估计。商场与香港站平台按 1998、2003 年分期，未核实各小段完工月份。
- The Henderson 的[业主](https://www.hld.com/en/properties-in-hong-kong/properties-for-lease/the-henderson)给约 190 米。[高楼中心](https://www.skyscrapercenter.com/building/id/33294)记录为 182.5 米，模型使用后者以统一与其他现代塔楼建筑高度的口径。模型按地政署基底尺度放样曲线截面，逐层轮廓为估计。[机电署](https://www.emsd.gov.hk/safepark/en/trivia/trivia1.html)确认摩天轮在 2014 年 12 月开放，高 60 米、42 厢。以整年为粒度，运营商交替短暂停运不影响轮体。
- 天星码头、皇后码头各代都保留独立位置。[古咨会皇后码头评估](https://www.aab.gov.hk/filemanager/aab/common/129meeting/AAB_Paper129_queen_annexb_e.pdf)支持旧码头约 1955 年初拆、新址 1954 年 6 月启用，和 U 形柱廊的处理。近岸桥引道按同年岸线补足，旧皇后码头延长约 20 米，二代铺小段接岸平台。二代码头的 [Gwulo 地图点](https://gwulo.com/node/5167)与概化的 1955 至 2007 年岸线约有 17 米偏差，期间前缘可能与地面重合。保留公开位置。爱丁堡广场天星码头钟楼顶约 25mPD，扣除估计 3.5mPD 地面。2006 年钟楼拆除后改为[复古式 7、8 号码头](https://www.news.gov.hk/isd/ebulletin/tc/category/infrastructureandlogistics/060829/features/html/060829tc06001.htm)。
- 社团会所、政务建筑、酒店、教堂及其他附属塔楼用实测楼身与分段主形体，穹顶、钟塔和旧楼屋顶高度无法核实的均已在台账标为估计。首轮重点是体量。分格、发光窗、构件和颜色为远景简化，尚不具备建筑测绘或近景精度。

## 交接及重建

`clear.csv` 是主程序去重矩形。经纬度为十进制度，w、d 对应 width、depth（米），deg 以局部正 X 为基准逆时针为正。附属楼另列子矩形。首层只给旧码头主体占地，后加的低矮引道不另作建筑清除区。`geometry.json` 中的每个 parts 条目的 id 是共享数据的 age_ 编号，旧址估测写空。共 46 项 A、5 项 B，58 个矩形；统计含 6 个平台分段，不能解读成 51 座塔楼。

从项目根目录运行，先执行项目共用 age、osm、coast、terrain、stage1 数据准备。下列检查不输出相机图像，实际 Cycles 对照图由主场景统一调度。

```sh
./gpu run 'export OSMIUM_POOL_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 && .venv/bin/python assets/central/survey.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ARROW_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 && .venv/bin/python assets/central/catalogue.py && .venv/bin/python assets/central/check_shore.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 && blender -b --factory-startup -t 8 --python-exit-code 1 -P assets/central/test.py'
```

`test.json` 记录 9 个年代白天及 2026 夜间的 Blender 实测，没有使用渲染器。程序逐一比对输出几何的名称、落成年、拆除年、最高顶点相对基底的高度与台账，检查索引和有限数值，并在 1945、1975、2026 夜间调用 Blender mesh.validate。容差 0.03 米只说明生成的网格符合台账，不能据此推断真实高度的精度。`shore.json` 对照初次可见年平面轮廓和同期海岸，所有非码头在陆地，五座码头（含组合体）均有接岸部分。这是模型内部相交检查，未量化实际水线误差。
