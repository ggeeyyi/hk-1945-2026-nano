# 香港地形

## 资料、许可和署名

供项目 CREDITS.md 采用的署名如下。

> 香港地形源自香港特别行政区政府地政总署测绘处，经 DATA.GOV.HK 提供的 Digital Terrain Model (DTM)，5 米方格。原始资料及其副本的知识产权归香港特别行政区政府及相关机构所有。本项目转换坐标、抽样，估计部分桥面之下的地面并校正局部高程。改动和历史呈现由制作方负责。

- [DATA.GOV.HK 的 ASC 资源](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-5m-grid-dtm/resource/620c4f4f-eac4-472f-9074-dffa2ad596fd)与[原始 ZIP](https://www.landsd.gov.hk/landsd_psi_data/SMO/data/Whole_HK_DTM_5m.zip)。于 2026-12-14 取得。按 [DATA.GOV.HK 使用条款](https://data.gov.hk/en/terms-and-conditions)，免费供商业及非商业用途下载、复制和分发，须遵守使用条件，明示来源、承认资料及副本的产权、为政府、有关机构及 DATA.GOV.HK 署名，并遵守条款中的赔偿责任规定。资料按现状提供，无准确度担保。
- [地政总署规格](https://www.landsd.gov.hk/en/spatial-data/open-data/kf_dtm.html)说明原生为香港 1980 方格网、香港主水平基准，原始格距 5 米，精度为 90% 置信水平下 ±5 米。使用 2014 年 1–2 月、2015 年 1 月的航空照片，2017 年出版，2019 年 3 月修订。ZIP 内的 ASC 时间戳为 2019-03-11。资料网页上 2024 年的更新时间不能代表地面测量时间。[资料说明](https://www.landsd.gov.hk/en/spatial-data/open-data.html)指出植被、架空道路、桥梁可能计入标高。
- 山高参考地政总署 [Hong Kong Geographic Data，第 9 节](https://www.landsd.gov.hk/doc/en/Pamphlet/hk_geographic_data_sheet.pdf)。鸡公岭最高处采用政府[八乡及大榄郊野公园资料第 5 页](https://www.hiking.gov.hk/console/public/uploads/trail/5db6848b95b4d.pdf#page=5)的主峰 585 米，与 5 米网格局部极大值一致。地理资料表中同名山岭另列 572 米，已在 rows.csv 保留差异。表中高度均属约数。
- 定位搜索起点主要取自[土木工程拓展署地名表 Mountains](https://www.cedd.gov.hk/eng/about-us/organisation/geo/pub_info/memoirs/geology/glossaryofplace/index.html)。马鞍山、青山、蚺蛇尖、笔架山、紫罗兰山参考测绘处的三角网测站 [661](https://www.geodetic.gov.hk/summarysheet/661.pdf)、[90](https://www.geodetic.gov.hk/summarysheet/90.pdf)、[63](https://www.geodetic.gov.hk/summarysheet/63.pdf)、[73](https://www.geodetic.gov.hk/summarysheet/73.pdf)、[204](https://www.geodetic.gov.hk/summarysheet/204.pdf)。仅取水平位置定位，标石顶部高度并非山高。另以 Neihou [西高山](https://neihou.app/en/mountains/high-west-492/)和[柏架山](https://neihou.app/en/mountains/mount-parker-1151/)的地名中心辅助选区。这些页面只作事实核对，未将地图、照片、文档或第三方图层植入场景。成品经纬度全部由该 DTM 峰点换算。

## 使用方式

在项目根目录、已获分配的计算节点上复建和核验。首次复建会在本地没有 ZIP 时下载一次。已有文件会先核对 SHA-256。需要项目的 Python 3.12 环境、NumPy、pyproj 和 curl。执行过程中处理文件使用同目录临时文件，成功后才切换栅格。

```bash
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; .venv/bin/python assets/terrain/prepare.py && .venv/bin/python assets/terrain/verify.py && sha256sum -c assets/terrain/SHA256SUMS'
```

| 路径 | 用法 |
|---|---|
| `data/terrain/Whole_HK_DTM_5m.zip` 与 `.asc` | 原始 ArcInfo ASCII Grid，首行在北，西南角坐标是格边，首格中心需加半格 |
| `assets/terrain/original5.npy` | 原样保留高程的南起二维 int16，9601 行 × 12751 列，格距 5 米。可用 `np.load(path,mmap_mode="r")` 按近景切片 |
| `assets/terrain/dem.npz` | 共用南起二维 float32 数组 `z`，4801 行 × 6376 列。标量 `x0=-35000`、`y0=-17000`、`step=10`。每二格取原格心，另有下述局部校正 |
| `rows.csv` | 19 个自然山峰登记为 B，落成和拆除年不适用，留空。高度列为参考山高，备注列为实际网格山高 |
| `control.csv`、`sea.csv`、`bridge_tests.csv` | 5 米与 10 米版本的峰点、海面及桥底复测 |

两种数组同属香港 1980 方格网，EPSG:2326。局部 X 向东，Y 向北，单位米。西南格心 E 800000、N 800000，东北格心 E 863750、N 848000。局部原点 E 835000、N 817000。索引 `z[i,j]` 的局部坐标为 `(x0 + j*step, y0 + i*step)`，高程单位为 mPD。采样时建议做双线性插值。界外在主场景按水下基面处理。

## 校正及检验

1. 10 米版从西南格心开始，同相位每隔两点抽样。原网格的数据范围为 −26 至 958 米，10 米版为 −25 至 957 米。无缺测。远山覆盖大帽山、凤凰山和其他港内山脉及离岛，未拼接香港境外的地形。
2. 直接从原栅格识别出青马大桥、汲水门大桥、马湾连接段、汀九桥、昂船洲大桥与蓝巴勒海峡跨线道路的高架桥面。沿局部横截面由两侧原高程做线性插值，只向下修正，在两头渐变接回地面。10 米版共变动 10,387 个格点。岸上接线与桥下地面属于估计。四座大桥跨海段中央共 3,178 个样点的最高值从 59–86 米降到 0 米，详见 bridge_tests.csv。没有主张全港所有高架桥均已移除。
3. 柏架山的自然高程参考 532 米。峰顶东北两处 E 840850 N 814345 和 E 841070 N 814390 附近有小范围突起，原网格最高 545 米。[旅发局资料](https://www.discoverhongkong.com/eng/place-to-go/travel.guide-mount-parker.html)说明此山有两处雷达站，但突起成因未经实地核实。对两个中心半径 35 米内高于 532 米的 4 个格点限顶，未调整其他峰高。5 米版保留所有原值。
4. 校验脚本在地名或测站附近 350 米半径内取局部峰点，若并列则取离起点最近一格。control.csv 的 offset 仅表示地名或参考站到格点的距离。与 19 个参考山高对照，最终网格的平均绝对差为 1.32 米，最大绝对差为 4 米。这些样本包含已校正的柏架山，不能据此推定全域精度。大帽山 957 米、太平山 552 米、狮子山 494 米、凤凰山 933 米、飞鹅山 600 米。狮子山与凤凰山均比资料表低 1 米。
5. 维港等六处海面样方、四处跨海桥下样方各 100 × 100 米，最终全为 0 米。这个值代表地形底面，未提供海床测深。由主程序统一设水面 1.25 mPD。

## 年代和适用范围

本模块只提供地形。原始 DTM 包含部分现代树冠、路堤、施工坑、采石场及水库，不反映 1945 年的全部裸地。西九龙施工坑可达 −25 米。东区走廊和深圳湾公路大桥仍有海上高值。机场第三跑道、东涌等较新填海区在该航空摄影日期尚属海面。需叠加项目各年代岸线、道路及场地修正。水库内陆独立水面、东坝修正和历史地貌由地点模块负责。若在跨海段改用 5 米采样，建议先将全图转 float32，再调用 prepare.py 中的 `remove_decks(z, 5)` 清理桥面。
