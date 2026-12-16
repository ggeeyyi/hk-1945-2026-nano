# 启德、红磡海底隧道及维港船只

阶段一体量，供山顶和狮子山主场景使用。尖沙咀只调用港内船只和隧道口。天星小轮由 `shots/tst/` 创建。本目录不创建机位、灯、水、世界或独立影片帧。

## 坐标、地形和计数

本地 X、Y 为香港 1980 方格网减 E 835000、N 817000，单位米。所有经纬度均先量读平面坐标，再用 pyproj 由 EPSG:2326 转到 EPSG:4326。小数位只为复算，旧地图人工量读误差可达数十米。`model.py` 暴露 `build(ctx)` 和 `terrain(ctx,x,y,z)`，按年份平整机场范围内的已有陆地，保留海岸组的海域掩膜。以机场图所示约 15 英尺海拔加主场景水位 1.25 米，取场地 5.82 米主水平基准。旧机场及现代地块也简化为这个标高。隧道入口使用当地地形。船只使用统一海面高度。`clear.csv` 提供 21 个分期矩形用于避开普通楼宇。

`rows.csv` 共 22 行。A 档 3 个，B 档 15 项，C 档 4 组均为估计的船只点景。B 档把同一跑道的首期、延长和停用状态分成三行。C 档按组计，不能当作有入伙记录的四栋楼。旧场草坪、滑行道、停车坪、机位上的飞机和同一设施的附属部件合并记在相应设施名下。机场停航以 1998 年 7 月 6 日为界，表内整年 1998 不等于年初。启用、停用均由 `ctx.year` 直接决定。阶段一未实现逐秒施工动画、飞机飞行、船尾水纹和磨损材质。

## 数据与许可

- 历史图由海岸组统一下载。香港特别行政区政府地政总署 [历史地图目录](https://www.landsd.gov.hk/en/spatial-data/open-data.html)，九龙半岛 [第一批](https://www.landsd.gov.hk/landsd_psi_data/SMO/data/Kowloon-Peninsula-(Batch-1).zip) 和 [第二批](https://www.landsd.gov.hk/landsd_psi_data/SMO/data/Kowloon-Peninsula-(Batch-2).zip)。资料来源为香港特别行政区政府地政总署及 DATA.GOV.HK，知识产权归香港特别行政区政府及有关机构所有。使用遵循 [DATA.GOV.HK 使用条款](https://data.gov.hk/en/terms-and-conditions)。地图裁片只留在 data/kaitak 用于内部量读。
- 现状轮廓与位置 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，原始数据见 data/osm/hk.osm.pbf。按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 署名，分发其派生数据库时按同许可共享。各用到的 way 链接见 rows.csv。除上述开放数据外，下列网页和档案仅核查事实与外形，不复制照片、文字或设计图到画面或交付包。

## 史实、量读和局限

- [古物古迹办事处年表](https://www.amo.gov.hk/filemanager/amo/common/form/20130824_ltsb_preservation_corridor.pdf#page=27) 与[环境保护署收录的文物评估](https://www.epd.gov.hk/eia/files/applications/en/pp_233/eia_1784/progress/action_2358/EIA/html/25445_HHS_Section%204_Cultural%20Heritage.htm) 记载 1943–1945 年修建跑道，1945 至 1958 年旧场有两条交叉铺面。采用 1947 年 HD28 的两对圆心 (3324,4890) 至 (4380,4168)、(2896,3936) 至 (4219,4464)，含端部的总轮廓与可用跑道长度有别。铺面宽度根据当年图示估计。旧场建筑在图上缺少细部，按战后重开时出现群组处理，机库位置、重建时点均估计。
- [民航处启德简史及历年照片](https://www.cad.gov.hk/english/kaitak.html) 支持 1958 年 2529 米、1962 年新候机楼、1965 年旧楼拆卸、1976 年货站和 1981 年客运楼四期。根据 HD25-1963、HE08-1970 与 [现状西南海岸](https://www.openstreetmap.org/way/1352305061)，跑道起点取 (2856,3724)，方向从正东向南转 43.85°。宽 61 米、机场标高和机位布局另参考 [VATSIM 历史模拟图](https://vathk.com/pdf/VHHX_ALL.pdf#page=1)，仅作场景参考。[政府档案处 1998 年图册](https://www.grs.gov.hk/ws/erp/album/kta-en.html) 可对照停机坪。
- 延长年份存在分歧。[1974 年 5 月 28 日同期公告的档案转录，英国 FCO 40/578 第 7 页](https://hkintexts.histsyn.com/series/histsyn-fco40-engine/items/TNAG-0513-FCO40-578-Development-of-Kai-Tak-airport-in-Hong-Kong-1974?p=7) 记载 1970 年底动工、6 月 1 日投入使用。[启德发展环评 12.4.22](https://www.epd.gov.hk/eia/files/applications/en/pp_152/eia_1704/progress/action_2683/EIA/EIA_HTML/S12_Cultural_Heritage.htm) 同样记作 1974 年。民航处简史记为 1975 年，古迹办年表分别列了两年。本场景与岸线组统一采用 1974 年，长度取民航处的 3390 米。仅表现主要阶段，未还原逐次小修和入口内移。
- [档案处公告](https://www.info.gov.hk/gia/general/201112/16/P201112160245.htm) 说明机场于 1998 年 7 月 6 日关闭。先移除飞机及有效标线，保留旧铺面。[立法会工程记录](https://www.legco.gov.hk/yr20-21/english/fc/pwsc/papers/p21-09e.pdf#page=91) 所列 2004–2006 合约含拆除客运大楼，取 2005 为估计年。按 [2007 年重建海堤公告](https://www.info.gov.hk/gia/general/200708/10/P200708100231.htm) 和后续改造，旧铺面整体淡出点暂取 2010，非全部铺面同年拆除。货站一号楼位置和拆除时间待核。[机电工程署纪念册](https://www.emsd.gov.hk/minisites/new_hqs_commemorative_booklet/htm_en/04/s07.htm) 确认二号楼 1991 年开用和改建后保留。旧机场场内细节均为远景近似。
- [建筑署的邮轮大楼说明](https://www.archsd.gov.hk/media/exhibition/kai-tak-cruise-terminal-building/kaitakcruiseterminalbuilding.pdf#page=2) 给出 850 米 × 70 米、三层加屋面花园。现状 [OSM 209720470](https://www.openstreetmap.org/way/209720470) 高 30 米，最小旋转矩形测长约 832 米，取建筑署全长，中心采用长轴中点附近，屋面按带状绿地和分段高差简化。[2015 年政府统计注 4](https://gia.info.gov.hk/general/201503/25/P201503250683_0683_143998.pdf#page=2) 记载两泊位分别于 2013 与 2014 年开用。船只为示意停靠。
- [设计方 Snøhetta](https://www.snohetta.com/projects/airside) 记载 AIRSIDE 于 2023 年 9 月开幕，五个体量逐级抬高至 213 米。按 [OSM 1212412229](https://www.openstreetmap.org/way/1212412229) 的包围框取基座与轴向，低座及较矮楼体高度估计。
- [启德体育园开幕公告](https://www.info.gov.hk/gia/general/202503/01/P2025030100504.htm) 确认 2025 年 3 月 1 日开幕及三个主场地。[外墙施工实录](https://news.now.com/home/local/player?newsId=550377) 可见弧形外墙三角面板。主场馆 [OSM 外圈](https://www.openstreetmap.org/way/609099609) 为 281 米 × 226 米，[中央开合屋盖](https://www.openstreetmap.org/way/1037933569) 高度标为 65 米。青年运动场看台按 [OSM 1037933568](https://www.openstreetmap.org/way/1037933568) 高 26 米。体艺馆用 [早期参考剖面](https://www.cstb.gov.hk/file_manager/tc/documents/policies/Panel_paper_on_KTSP_with_Annexes_chi.pdf#page=15) 估计 40 米。这些数据未以竣工测量复核。
- [运输署](https://www.td.gov.hk/en/transport_in_hong_kong/tunnels_and_bridges_n/location_map/index.html) 核实 1972 年通车和双管各两线结构。入口中点由 OSM 两管道路转入地下的端点平均得到。仅做露出路面部分，上盖形状、高度和车道细节估计。[政府答复](https://www.info.gov.hk/gia/general/202412/04/P2024120400415p.htm) 证实 2023 年改用易通行，2024 年底前收费亭与顶棚已拆。
- [香港海事博物馆](https://www.hkmaritimemuseum.org/post/chi-junk-hk?lang=zh) 提供木帆船及舢板兴衰的年代背景。[港口发展资料](https://www.hkmpdb.gov.hk/publications/Supplement2019LOW.pdf#page=21) 记载 1969 年已有定期货柜船，1972 年首个货柜码头落成。采用 1972 年引入货柜船。[海事处航道说明](https://www.mardep.gov.hk/filemanager/en/share/aboutus/pdf/pac/pacp5_14.pdf) 记载启德邮轮码头投用后大型邮轮通过维港。航迹、尺寸、密度、外形和更替速度均为镜头点景估计，不代表具体航次。

## 重建与复核

在海岸组和 OSM 组的数据就绪，主程序已生成 `tools/stage1/xy.npy` 与共享地形后，按项目根目录执行。日常载入模型无须重复制作地图裁片。

```sh
./gpu run 'export OPENBLAS_NUM_THREADS=1 OSMIUM_POOL_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python assets/kaitak/survey.py maps && .venv/bin/python assets/kaitak/survey.py osm > data/kaitak/osm.log'
./gpu run 'export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python assets/kaitak/catalog.py && .venv/bin/python assets/kaitak/check.py > assets/kaitak/coverage.log && .venv/bin/python assets/kaitak/check_tracks.py > assets/kaitak/traffic.log'
./gpu run -g 'OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 blender -b --factory-startup -t 8 --python-exit-code 1 -P assets/kaitak/check_blender.py > assets/kaitak/blender.log 2>&1'
```

- `coverage.log` 检查 16 个时点。比较模块占地与相应年份海岸线，船与地相交或建筑入水超过 1 平方米时报错。首次发现 1976 年一号货站伸海约 965 平方米，改用西北侧约 57 米处的陆地。核对 A 档相对高度 213、65、30 米。没有验证建筑互相遮挡、物件面向或真实航道通行。
- `traffic.log` 在相关片段每 0.5 秒检查本模块非系泊木船和货船的旋转外接矩形，留 2 米缓冲，已排除 4 个冲突初始船位。未包含其他模块天星小轮及所有连续子帧。
- `blender.log` 在 Blender 4.5.17 用主程序 Context 与材质合批载入 17 组几何并调用 Mesh.validate，无渲染。第二轮模块峰值为 15,796 面。真实构图以主程序统一 Cycles 静帧为准。
- 第一轮检查了山顶 f0901、f1970 及狮子山 f0541、f5251 的小图。狮子山左侧可见 1945 两跑道交会与现代体育园白色屋顶。山顶远处的新跑道在霾中很浅，旧岸线附近船只偏少。第二轮旧场加深草地、提亮混凝土，增加铺面接缝与新机场海堤。旧海旁补入 18 艘有各自退出年份的舢板及帆船。镜头由主程序控制，未改变地标比例或位置来强行露出。
