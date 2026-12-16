# 太平山卢吉道取景与年代照片

本目录登记相机依据和片外参考。原场景不调用这里的图片。照片、拼图和带照片的对照记录只限项目内查阅，不能发布、外传、嵌入场景或放入交付包。所有图像缓存留在 `data/peakref/` 下。照片没有落成年份，`rows.csv` 只有统一表头，不增加对象数。

## 机位与构图

香港旅游发展局介绍了[卢吉道观景点](https://www.discoverhongkong.com/eng/place-to-go/travel.guide-lugard-road-lookout.html)。以 [OpenStreetMap 节点 4140175192](https://www.openstreetmap.org/node/4140175192) 的[地图点位](https://mapcarta.com/N4140175192)取 114.146810°E、22.278170°N，约为香港 1980 方格网 E833169.58、N815478.72，项目局部 X −1830.42、Y −1521.28 米。独立近景定位依据包括 2026-10-04 的实拍文件位置 114.146811°E、22.278164°N，以及 [Benh LIEU SONG 2022-05-29 的日景全景](https://commons.wikimedia.org/wiki/File:Hong_Kong_Harbour_Lugard_Road,_Day.jpg)（CC BY-SA 2.0，GPS 114.146824°E、22.278113°N，Panini 拼接只用于方位复核）。地政总署 5 米地形最近一格为 412 米。该处为崖边小径，方格高程无法直接等同摄影师脚下路面高程。

按项目 36 毫米传感器横向宽度做针孔拟合，主点设在照片中心。手工读入两张 720 × 540 的日间照片上可见塔顶。使用世界坐标点至影像的透视投影，用 SciPy 最小二乘、soft_l1 损失拟合。误差是将横竖残差合并计算的像素均方根。原片焦距、裁切、镜头畸变、建筑顶层至基址标高差和拍摄坐标精度都会影响反算。

|照片与约束|高度 mPD|方位角|俯角|横向等效焦距|误差|
|---|---:|---:|---:|---:|---:|
|2015 卢吉道中段，8 点，固定观景点平面坐标|399.3 m|58.21°|11.79°|26.08 mm|2.36 px|
|2015 换用地形网格和地标登记高度复核|400.9 m|58.18°|11.92°|26.08 mm|2.79 px|
|2026 观景点，6 点，固定摄影 GPS 平面坐标|384.0 m|46.84°|15.31°|24.66 mm|1.17 px|

2015 基准高度来自各楼约略屋顶标高。在不固定观景点的解中，位置向西南移约 190 米，焦距变为 29.5 毫米，误差只下降 0.22 像素。单张照片不足以唯一确定机位，故优先采用地图和两张 GPS 照片共同支持的平面位置。2026 的偏低结果也说明高度不能精确到米。坐标、逐点读值、替代解与预期投影见 `camera.py` 和 `camera.json`。

建议第二幕全程固定机位，X −1830.42、Y −1521.28、Z 610 米，方位 60°，俯角 12.3°，滚转 0°，水平 36 毫米等效焦距 20.4 毫米。相对实拍提高约 200 米以分开环球贸易广场和狮子山，拓宽视野容纳合和中心。此为取景建议，最终参数以根目录 CONVENTIONS.md 为准。1280 × 720 理想透视下，ICC 顶点约为 (151,237)，狮子山顶 (153,213)，IFC2 顶点 (620,295)，启德 1974 年跑道中心 (582,265)，中银大厦顶点 (981,322)，合和中心顶点 (1215,332)。大帽山相对机位在北偏西约 9°，在该构图左侧之外。地形、楼顶和遮挡仍须用实际渲染核对。

控制点来自项目的 `assets/osm/buildings.parquet`，按建筑轮廓质心取平面坐标。依次为 OSM way 25590249、25589595、148554945、148554953、32530560、42293714、64897826 和 25604760，© OpenStreetMap contributors，[ODbL](https://www.openstreetmap.org/copyright)。复核使用 `assets/terrain/original5.npy` 和 `assets/terrain/control.csv`，原始数据及知识产权归香港特别行政区政府地政总署测绘处和相关机构，署名见 [terrain 记录](../terrain/SOURCES.md)。其他投影检查点参照 `assets/kaitak/rows.csv`、`assets/kowloon/rows.csv`、`assets/east/rows.csv`、`assets/central/rows.csv`，港面与近岸点为示意位置，不用作建筑登记。

## 照片及使用范围

`refs.csv` 的 year 是渲染目标年份。实际年代和判断依据写在 notes，`rights.csv` 逐件登记作者、许可、网页、预览图地址与本地文件 SHA-256。全部在 2026-12-14 核查。各图取景角度和画幅不同，只有部分可用于像素对齐。

|目标|照片来源与年代|使用范围和对照要点|
|---|---|---|
|1945|[Oakes J / No 9 Army Film & Photographic Unit，IWM SE 6470](https://commons.wikimedia.org/wiki/File:The_British_Reoccupation_of_Hong_Kong_SE6470.jpg)，约 1945|Commons 标为公有领域。说明指太平山，题名和[复港组图](https://commons.wikimedia.org/wiki/Category:Liberation_of_Hong_Kong)支持复港时期。文件日期字段给出宽泛的 1945–1975，未查明单张拍摄日，不以其推定楼宇落成年。|
|1955|[Alison. 上传，View from Lugard Road](https://gwulo.com/media/14494)，1954|前一年。卢吉道向东，旧中银与旧汇丰均可核对。保留原站公开预览供内部查阅。|
|1965|[David，1965 View over Central & Harbour from The Peak](https://gwulo.com/media/19408)，约 1965|供图者按太子大厦和星光行工地推断。可核对中环、金钟港池和对岸。保留原站公开预览供内部查阅。|
|1975|[René Haas，View from the Peak 1978 2](https://commons.wikimedia.org/wiki/File:View_from_the_Peak_1978_2.jpg)，1978-11-12|CC BY-SA 4.0。晚三年，康乐大厦轮廓清晰，不能用来判断 1975 年铁路总站状态。|
|1985|[RudolphChen，HK 1985](https://commons.wikimedia.org/wiki/File:HK_1985.jpg)，1985-08-04|CC BY-SA 3.0。偏西，核对信德中心、油麻地避风塘、西九龙填海前岸线。|
|1995|[Dan Lundberg，1996 #264-32](https://commons.wikimedia.org/wiki/File:1996_-264-32_Hong_Kong_Victoria_Peak_%285069137770%29.jpg)，约 1996|CC BY-SA 2.0。原图题名与年代分类标为 1996，EXIF 的 2010 是 HP Scanjet 数码化年份。沿维港东望。|
|2005|[Nesnad，View from Victoria Peak](https://commons.wikimedia.org/wiki/File:Viewfromvictoriapeak-feb7-2005.jpg)，2005-02-07|CC BY 4.0。左侧见国金二期，中部为长江集团中心和中银大厦。|
|2015|[Exploringlife，卢吉道中段日景](https://commons.wikimedia.org/wiki/File:Overlook_Hong_Kong_Island_north_coast,_Victoria_Harbour_and_Kowloon_from_middle_section_of_Lugard_Road_at_daytime.jpg)，2015-08-19|CC BY-SA 4.0。主校准照。|
|2026|[GAOSJ kwoaM MAOWE，卢吉道 509](https://commons.wikimedia.org/wiki/File:HK_Tai_Ping_Shan_太平山_山頂_Peak_Victoria_盧吉道_Lugard_Road_view_October_2026_N13P_509.jpg)，2026-10-04|CC0。GPS 与观景点在一米以内，拍摄方位更偏西，适合核对 ICC、IFC 和西九龙。|

两张 Gwulo 图只读取 640 像素普通页面预览，不下载大图，不取得任何再使用权。[Gwulo 说明](https://gwulo.com/node/9959)要求发布、用于书籍网站或其他项目须联系权利人。没有取得该类授权，照片及其对照拼图不得用于成片和外部分发。Commons 缩略图在项目内等比缩小为最大 720 像素并转存 JPEG，保留每张原文许可的独立署名与链接。CC BY 需署名并标注改动，CC BY-SA 另有改编后相同方式共享条件。未对外发布任何照片。

两处排除依据值得保留。[Hongkong Central 1955](https://commons.wikimedia.org/wiki/File:Hongkong_Central_1955.jpg) 的说明指出画面含 1959 年落成的渣打银行大厦，不能用于 1955 对照。[Gwulo 1975 条目 16737](https://gwulo.com/media/16737) 缩略图实为室内挂画，不是山顶照片。

## 复核方式

从项目根目录在计算节点执行，依赖共用虚拟环境。下载仅限列入清单的网页预览，已有文件会复用。若源站限流则按站点要求延后重试。以 `rights.csv` 记录的校验值为准，源站更新缩略图会改变校验值。

```sh
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python assets/peakref/photos.py build && .venv/bin/python assets/peakref/camera.py'
```

核对九张照片时，只需查看 `data/peakref/contact.jpg`。全程没有将实景图用作渲染输入，投影计算只生成数字，不生成影片画面。
