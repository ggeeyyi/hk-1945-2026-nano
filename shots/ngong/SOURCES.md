# 昂坪 · 99–107 秒

`model.py` 提供 `camera(ctx)`、`terrain(ctx,x,y,z)` 和 `build(ctx)`，供主场景在 5941–6420 帧使用。香港 1980 方格网（EPSG:2326）扣 E 835000、N 817000，单位米，z 按香港主水平基准。只使用共用天空、太阳、雾色、地形、色彩管理和合成器。山腰三片稀疏云为局部体积散射。所有主体都由几何生成。

## 实景与许可

| 内部参考 | 拍摄者与许可 | 用途 |
|---|---|---|
| [Ngong Ping 360 and Tian Tan Buddha](https://commons.wikimedia.org/wiki/File:Ngong_Ping_360_and_Tian_Tan_Buddha.jpg) · `data/ngong/view.jpg` | Cara Chow（Charlotte1125），2006-10-09，[CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/)，缩至 720×530，缩图沿用同一许可 | 主参考。佛像、车厢、山脊同框。2006 年尚无 2014 年万佛宝殿，黄昏光线按本片时间统一变化。 |
| [Big Buddha Lantau](https://commons.wikimedia.org/wiki/File:Big_Buddha_Lantau.JPG) · `data/ngong/portrait.jpg` | Seader，[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)，Commons 500px 缩图 | 正视的五官、肩线、右手、衣褶、莲瓣与台阶。 |
| [Big Buddha, Ngong Ping, Lantau Island, Hong Kong](https://commons.wikimedia.org/wiki/File:Big_Buddha,_Ngong_Ping,_Lantau_Island,_Hong_Kong.jpg) · `data/ngong/profile.jpg` | Firstac5，2009-09-16，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)，Commons 500px 缩图 | 斜侧的低头姿态、长耳、手掌与膝部前后距离。 |

照片仅用于内部对照。不作贴图，不进影片，不随交付包分发。下列文献用于查证事实和尺度，不复制其中的图文。两种公用地理数据采用以下来源与条款。

- © OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)。沿用 [OSM 组记录](../../assets/osm/SOURCES.md) 的 Geofabrik 香港 2026-12-13 快照，提取数据按 ODbL 1.0 提供。项目留存 `survey.py`、`survey.txt` 和原始 PBF 以复核。OSM 建筑与索道定位不是竣工测绘。
- 香港特别行政区政府地政总署测绘处经 DATA.GOV.HK 提供的 [5 米数字地形模型](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-5m-grid-dtm/resource/620c4f4f-eac4-472f-9074-dffa2ad596fd)，见[使用条款](https://data.gov.hk/en/terms-and-conditions)与[地形组记录](../../assets/terrain/SOURCES.md)。原始资料和副本的知识产权归香港特别行政区政府及相关机构所有。摄影机附近以原始格点核高程，模型仅在天坛中心约 33 米内及登山阶梯带削平台。改动由本项目负责。

## 年份、尺度与取舍

- [香港佛教团体资料](https://buddhaland.org.hk/)记载 1989 年完成圆顶，1993-12-29 开光。时间轴按 1993 年落成启用。[香港工程师学会](https://hkie.org.hk/ea/tc/project/7)和[离岛民政事务处](https://www.islands.gov.hk/tc/explores-tai-o-tian-tan-buddha-statue.php)均给出含基座约 34 米。[宝莲大佛资料](https://www.somanhing.com/gotowalk/dist/outisland/lantau/polin/buddha.pdf)把佛身单列为 23.181 米，连莲座为 26.4 米，据此取天坛 7.6 米、莲座 3.219 米。项目采用 [OSM 大佛节点](https://www.openstreetmap.org/node/2335541040) WGS84 113.9050121°E、22.2539630°N，局部 (-26754.92,-4176.96)。DTM 地面约 483 米，展台面取 483.5 米，模型发髻最高 517.50 米。三层基座外半径 26.5 米，OSM 平面最小二乘半径约 26.27 米。按[昂坪360的说明](https://www.np360.com.hk/tc/things-to-do/nearby-attractions/big-buddha)保留右手无畏印、左手予愿印。面朝方向取两列石阶测得的 42.70–43.00° 中间值约北偏东 42.8°，属于轴线推测。工程师学会记 268 级，OSM 两列登山石阶各标 250 级，入口另有一段 18 级。模型外梯按 268 级，内梯独立近似，未核实级数的统计范围。衣褶、发髻、两手、六天母与花瓣均按照片和人体比例重构，未做激光扫描。
- [宝莲禅寺沿革](https://had18.huluhk.org/article-detail.php?id=237)记现大雄宝殿于 1970 年重建、万佛宝殿于 2014 年落成。寺院 1906 年始建时间不代用作现殿年份。按 [OSM 大雄宝殿](https://www.openstreetmap.org/way/46486825)和[万佛宝殿](https://www.openstreetmap.org/way/486775882)的轮廓定位。万佛宝殿采用[城规会网上规划申请所列案例](https://www.tpb.gov.hk/en/plan_application/A_YL-TT_751/Planning_Statement_2.pdf#page=37)约 33 米和[当时报章](https://dw-media.tkww.hk/epaper/tkp/20141106/B17_Screen.pdf)的七开间重檐。现大雄宝殿高度暂估 18 米，待竣工测量数据核实。只构造两座主要殿堂的体量。
- [运营方概览](https://www.np360.com.hk/tc/about-np360/overview)确认缆车于 2006-09-18 正式开幕，线路长 5.7 公里。取 [OSM 索道](https://www.openstreetmap.org/way/26351045)镜内跨段，起点[七号塔](https://www.openstreetmap.org/node/1234252768)，终点[六号塔](https://www.openstreetmap.org/node/2335541110)，平距 967.81 米。塔高 46 米和 27 米取自 OSM 标签，未核对标签所引的历史工程图。锚点 z 分别约 486 和 601 米。按[双缆结构说明](https://www.np360.com.hk/media/juwpbvkq/20160301np360-annual-media-luncheon-press-release-eng-final.pdf#page=4)分别建承载索和牵引索。以约 25 分钟的[全程车程](https://www.np360.com.hk/en/visitor-information/faqs)估平均速度 3.8 米每秒。双线间距 7.4 米、跨中弧垂 37 米、舱宽约 2.1 米、含吊架约 5 米均为视觉估计。仅生成取景内一节车厢和所在跨段。车内旅客是无身份的剪影，几何依赖镜头进度。
- 山脊树冠按共享 DTM 和可见范围布置，固定随机种子。树冠高度、云位与漂移为美术估计。此镜头只呈现 2026 年。

## 机位反推与复核

主照片 EXIF 记录 Nikon COOLPIX S3 实际焦距 14.3 毫米、等效 86 毫米。720 像素宽的缩图中，佛顶约 (225,211)，底座约 y=278，水平中心占画幅 31%。按高度 34 米、可见高约 67 像素和 36 毫米水平片门，近似距离为 34×86×720÷36÷67 ≈ 873 米。在六至七号塔连线及高程剖面上，对应离七号塔约 260 米的观察区间。单张照片缺少 GPS，照片经过保存编辑，原始裁切量和原相机运动无法确定。这里给出的区间是由视角和物体尺度反推的估计。

为横幅保留整套吊架、手势和佛座，镜头向北后移至距大佛约 1,007–1,029 米的位置，车厢距离约 70 米。固定 192 毫米，等效于参考视角约 2.23 倍的长焦取景。佛像横向维持约 32%，投影高度增至 226–231 像素。主参考照片人物和佛像间雾感更重，车厢上方被裁掉，影片对两者做了取舍。镜头只沿索道平移，平面行程 24.96 米，随缆线升高约 1.91 米。相机位置随 `u` 解析计算，瞄准 (-26789.23,-4178.76,492.5)。

| 帧 | 机位 x,y,z 米 | 佛顶 x,y 像素 | 舱体中心 x,y 像素 |
|---|---|---|---|
| 5941 | -26800.948, -3171.039, 490.203 | 407,190 | 1057,509 |
| 6181 | -26795.576, -3159.746, 491.135 | 410,192 | 917,488 |
| 6420 | -26790.227, -3148.499, 492.112 | 412,194 | 772,463 |

[计算记录](layout.log)显示，480 个机位的舱体包围盒都在框内，最左缘 x=626。按 5 米 DTM 粗采样，从机位到佛座前 97.5% 的视线没有穿过地形。第 6181 帧大雄宝殿与万佛宝殿中心分别投在 x≈−2031、−2302 像素。原照片把左下角的橙色屋顶标为宝莲禅寺，与两主殿的测图位置不符，屋顶具体归属未核实。凤凰山峰顶附近的 DTM 最高格点为 933 米，位于镜轴左约 45.28°，本镜头水平视场仅 10.71°。两座主殿和凤凰山主峰均在画外。画内为真实木鱼峰山脊、云层、大佛、索道，没有挪动山峰或殿堂。

## 两轮复查

首轮三张 Cycles 图的佛像和车厢相对位置与实景一致，手势、吊架与石阶可辨。但树冠呈尖顶多面体，佛面过暗，文字在长焦下变成白线。第二轮保留机位和物体位置，替换为 1,030 组不规则常绿阔叶树冠，降低局部高度并调亮面部，主场景修正文字深度。三张图均可读地名，末帧车厢也未遮挡佛像。下一阶段仍需细化舱内剪影、玻璃反射、林冠轮廓、阶梯和云边缘。此处没有渲染序列。

## 复现

先按地形和 OSM 组说明生成 `assets/terrain/original5.npy` 与 `data/osm/hk.osm.pbf`，并由主程序备好地理投影系数。只在已开节点从项目根目录运行。

```sh
./gpu run 'export OPENBLAS_NUM_THREADS=1 OSMIUM_POOL_THREADS=1; .venv/bin/python shots/ngong/references.py && .venv/bin/python shots/ngong/survey.py > shots/ngong/survey.txt && .venv/bin/python shots/ngong/layout.py > shots/ngong/layout.log'
./gpu run 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b --factory-startup -t 8 --python-exit-code 1 -P shots/ngong/check.py > shots/ngong/check2.log'
```

`check.py` 只搭建场景和检查几何，不渲染。第二轮共 239,117 个修改器前面片，Blender 4.5.17 的 mesh.validate 检查通过。已测 1969、1970、1992、1993、2005、2006、2013、2014 与 2026 的年度切换。主程序按 `--round 1` 和 `--round 2` 调用这两个模型版本，成果位于 `stage1/r01/` 及 `stage1/r02/`。

## 第三轮总场景校准

总场景采用第三轮。依据第二轮独立审查对远近比例的意见，改用 135 mm，眼位向车厢推进，保留原有索道及佛像坐标。调整两座殿堂的正脊，使脊顶计入半径后与 18 m 估计值和 33 m 记录一致。中间帧佛像投影约 164 px，车厢框宽约 288 px，右坡重新入画。主殿和凤凰山顶仍在取景之外。复核命令为 `./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/ngong/layout.py 3'`。[480 个机位的检查](../../stage1/checks/ngong.log)已通过，机位见 [CONVENTIONS.md](../../CONVENTIONS.md)。
