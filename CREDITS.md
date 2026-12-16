# 公开仓库说明

本仓库只公开影片的制片源码和来源记录，**不包含**任何第三方数据、由其加工出的数据文件、参考照片、字体文件、渲染帧或成片。下面“香港 1945–2026 · 来源与使用范围”是制作期间写下的原文，原样保留，阅读时请注意三点：

- 原文写于公开之前，其中“本阶段只在项目内部使用，没有对外上传、发布或交付数据包”说的是当时的情况。现在公开的只有代码和文字记录，数据仍未对外分发。OpenStreetMap 数据按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供，© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)；香港特别行政区政府及有关机构拥有其原始资料及副本的知识产权。按本仓库脚本自行取得并加工这些数据时，请遵守各自的条款。
- 原文里指向 `timeline.csv`、`data/`、`stage0/ENVIRONMENT.md` 等的链接，对应的文件不在本仓库里：`timeline.csv` 和各数据文件要按 [README](README.md) 的步骤自行生成，`data/` 是原始下载和内部参考照片的存放处，照片不分发。字体的许可见 [Noto CJK 的 LICENSE](https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE)。
- 各分项的 `SOURCES.md`、参考照片的署名表（`refs.csv`、`rights.csv`）和抽查表（`stage1/history-check/reviewed.csv`）随仓库提供。

---

# 香港 1945–2026 · 来源与使用范围

资料于 2026-12-14 UTC 在计算节点取得或核查，保存在本项目。每项对应的直接来源在 [timeline.csv](timeline.csv) 的 source 列，多个链接以空格分隔。原始文件的名称、版本、校验值和使用方法见下列分项说明。

## 地理数据

**香港特别行政区政府及有关机构拥有其原始资料及副本的知识产权。** 地形、历史地图及楼宇资料由香港特别行政区政府地政总署测绘处、屋宇署、差饷物业估价署经 [DATA.GOV.HK](https://data.gov.hk/en/terms-and-conditions) 提供，建筑空间数据同时由 [Common Spatial Data Infrastructure (CSDI) Portal](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC) 提供。按各平台条款使用，保留来源、政府及有关机构的产权声明，适用其中免责及赔偿条款。数据按现状提供。转换、抽样、合并、估年、修正及历史重建由本项目负责，政府部门未审定画面。上述声明不授予第三方照片或著作的复制权。

| 数据 | 使用与记录 |
|---|---|
| 地政总署 [5 米数字地形模型](https://www.landsd.gov.hk/en/spatial-data/open-data/kf_dtm.html) | [地形](assets/terrain/SOURCES.md)保留 5 米原格、10 米处理格和桥下地面修正。山高用[地理资料表](https://www.landsd.gov.hk/doc/en/Pamphlet/hk_geographic_data_sheet.pdf)等复核。 |
| [香港历史地图](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-historical-maps) | [海岸](assets/coast/SOURCES.md)以 HD28、HD30、HA26、HD25、HE08 等约束勾线和年代，结合环评与工程档案。旧图本身仅留作内部校准。 |
| 地政总署 [Building](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building)、屋宇署 [Building information and age records](https://data.gov.hk/en-data/dataset/hk-bd-opendata-building-information)、差饷物业估价署 [Names of Buildings](https://data.gov.hk/en-data/dataset/hk-rvd-tsinfo_rvd-names-of-buildings) | [GIS 轮廓、高程和入伙记录](assets/age/SOURCES.md)及[体量生成方法](assets/city/SOURCES.md)。区域筛选、分期和旧街区代理已改变原始数据。 |
| © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) | [Geofabrik 香港裁切](https://download.geofabrik.de/asia/china/hong-kong/)截至 2026-12-13 21:20:59 UTC，涉及岸线、路网、索道、设施定位、楼宇和少量 start_date。[提取和校验说明](assets/osm/SOURCES.md)。 |

OpenStreetMap 数据及相应衍生数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。若日后公开使用，须保留署名、许可及相应的数据库共享义务，向接收者提供适用的机器可读数据或足以重建变更的资料。结合[影片署名说明](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines#TV,_film,_or_video_productions)复核随片署名方式和合并数据的许可。本阶段只在项目内部使用，没有对外上传、发布或交付数据包。

## 建筑、工程和自然场景

建筑和工程的年份、尺寸与轮廓参考业主档案、[高楼中心](https://www.skyscrapercenter.com/)、古物古迹办事处、古物咨询委员会、香港年报、博物馆、民航处、路政署、水务署、土木工程拓展署、渔护署及各项环评。仅查阅公开事实及实景比例。各来源保留原著作权，未将第三方建筑模型、文字、图片或图纸植入影片。

- [中环及旧址](assets/central/SOURCES.md) · [金钟和湾仔](assets/east/SOURCES.md) · [九龙及西九](assets/kowloon/SOURCES.md) · [启德、海隧及港内船只](assets/kaitak/SOURCES.md) · [独立抽查的 32 组来源](stage1/history-check/reviewed.csv)
- [西贡、东坝](shots/saikung/SOURCES.md) · [狮子山](shots/lion/SOURCES.md) · [昂坪](shots/ngong/SOURCES.md) · [青马及机场](shots/tsing/SOURCES.md) · [大澳](shots/taio/SOURCES.md) · [尖沙咀](shots/tst/SOURCES.md)

## 参考照片仅供本项目内部比对

照片、缩图与含照片的并排检查页留在 data/ 内部资料区，不用作贴图、天空、背景或成片内容，不随成果分发。链接可供回查。图像署名和许可按各图来源页分别记录，不能把同一网站视作统一授权。Gwulo 仅查看网页预览，未获出版授权，参见 [Gwulo 说明](https://gwulo.com/node/9959)。

| 位置 | 照片来源和许可记录 |
|---|---|
| 太平山顶 | [九张逐项题名、来源和实际时间](assets/peakref/refs.csv)与[署名及授权](assets/peakref/rights.csv)。含 IWM 馆藏、Alison. 和 David 在 Gwulo 的藏图、René Haas、RudolphChen、Dan Lundberg、Nesnad、Exploringlife 与 GAOSJ kwoaM MAOWE。部分为公有领域、CC0 或 Creative Commons 相应版本，两张 Gwulo 预览保留权利。[机位核对](assets/peakref/SOURCES.md)。 |
| 西贡及狮子山 | [西贡](shots/saikung/refs.csv)为 Underwaterbuffalo 的海上照片。[狮子山](shots/lion/refs.csv)包括 Sparky the Neon Cat 的 1947 年照片及 Nhk9 等山脊和岩崖资料。2016 西贡照片仅验证自然地物和现代堤坝，未作为 1945 年水道证据。 |
| 昂坪、青马、大澳和尖沙咀 | [昂坪](shots/ngong/refs.csv)、[青马](shots/tsing/refs.csv)、[大澳](shots/taio/refs.csv)、[尖沙咀](shots/tst/refs.csv)列出实拍来源。各照片版本及限制详见上文同名分项记录。 |

## 字体和软件

- [Noto Sans CJK SC Regular](https://github.com/notofonts/noto-cjk/tree/main/Sans/OTF/SimplifiedChinese) 用于年份、地名和内部目录，随项目保存的 [SIL Open Font License 1.1](data/fonts/LICENSE) 适用。字体未改名、未修改。
- Blender 4.5.17 LTS、Cycles CUDA、Intel Open Image Denoise、AgX。环境、blender-skills 和 rust-blender-mcp 的安装与限制见[阶段零记录](stage0/ENVIRONMENT.md)。未依赖交互服务。数据处理库见 [Python 依赖](stage1/requirements.txt)，工具仍适用各自原许可。

## 阶段二补核

[太古地产年报](https://www.swireproperties.com/-/media/images/swireproperties/sustainable-development/sustainabilityreports/sd-strategy-highlights-in-pdf/annual-report/ar2011.ashx#page=153)、[上市资料](https://ir.swireproperties.com/en/ir/listdocs/listdocs.pdf#page=127)、[高楼中心单体页](https://www.skyscrapercenter.com/hong-kong/lippo-tower/2114/)和 [M+ 档案](https://www.mplus.org.hk/en/collection/archives/drawings-and-document-bond-centre-now-lippo-centre-19841988-queensway-admiralty-hong-kong-ca8-7/)只对照事实、登记链接。无原文及图片再利用授权假定。地图和楼宇记录沿用阶段一列明的来源和许可。合成字体继续用项目已有的思源黑体系列 Noto Sans CJK SC。编码通过项目虚拟环境的 imageio-ffmpeg 调用 FFmpeg 和 libx264，无外部素材混入影片。

玛丽医院新临床大楼的建造节点复查 [发展局](https://www.info.gov.hk/gia/general/202611/13/P2026111300247p.htm) 和[医管局 2024–25 年报](https://www3.ha.org.hk/CC_Publication/HA_Annual_Report_2024-25.pdf#page=61)。只用日期事实，未转载文稿或图片。
