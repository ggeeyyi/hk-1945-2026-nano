# 阶段一 · 楼宇轮廓、高程和年代

2026-12-14 从计算节点取数。主表为 `assets/age/buildings.parquet`，可独立使用。补表 `supplement.csv` 按 `id` 补年份，保留 `estimated`、`source` 和 `notes`。主场景按实际入镜范围、同期陆地和 A 档覆盖关系筛选后统一生成 C 档时间表，避免在这里重复登记同一座楼。主表与补表均未合并 OSM。

## 来源与授权

- 香港特别行政区政府地政总署 [Building](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building)。使用 [CSDI 建筑物框架空间数据](https://portal.csdi.gov.hk/geoportal/?lang=en&datasetId=landsd_rcd_1637211194312_35158) 的 [GeoPackage](https://static.csdi.gov.hk/csdi-webpage/download/common/e77ba9a8bbe713f3ed280338c09aea7c142c51c3ba8baeb692535f5ef4d06a03)，版本 2026-11-19，比例尺 1∶1000。[元数据](https://portal.csdi.gov.hk/csdi-webpage/metadata/landsd_rcd_1637211194312_35158/html) 标称平面位置精度约 0.015 至 1.5 米。按[数据规格](https://static.csdi.gov.hk/csdi-webpage/view/common/bb278f600bab3a0d532e8830786ae6fb4ceb575af68c32c077cfbcf334e64204)读取近似顶部和底部标高、名称、建筑物共同空间单位识别码及竣工、入伙记录。
- 香港特别行政区政府屋宇署 [Building information and age records](https://data.gov.hk/en-data/dataset/hk-bd-opendata-building-information)，[CSV](https://static.csdi.gov.hk/csdi-webpage/download/0e55c533715b5da3ae0ca6e6024e90b4/csv) 和[字段说明](https://static.csdi.gov.hk/csdi-webpage/view/0e55c533715b5da3ae0ca6e6024e90b4/sds_view)。51,354 个独立楼座编号，其中 50,575 个有入伙纸日期。
- 香港特别行政区政府差饷物业估价署 [Names of Buildings](https://data.gov.hk/en-data/dataset/hk-rvd-tsinfo_rvd-names-of-buildings)，[港岛及九龙](https://www.rvd.gov.hk/datagovhk/bnb-u.xml)、[新界](https://www.rvd.gov.hk/datagovhk/bnb-nt.xml)及[数据字典](https://www.rvd.gov.hk/datagovhk/data_dictionary_names_of_buildings.pdf)。两册共 20,104 条，只作补查。名册年代可能指原有建筑、机构或整座屋苑的某个阶段，参见[署方说明](https://www.rvd.gov.hk/doc/sc/urban.pdf#page=7)。
- 补表另有 32 项逐项查核，逐行给出来源链接。包括[建筑署](https://www.archsd.gov.hk/en/exhibition/police-headquarters-at-arsenal-street%2C-wan-chai.html)、[审计署](https://www.aud.gov.hk/pdf_e/e51ch08.pdf)、[政府旅游事务署](https://www.tourism.gov.hk/symphony/english/participating/participating_hk_06.html)、[香港年报](https://www.histsyn.com/2023/01/EYB1987.html)、[古物古迹办事处](https://www.amo.gov.hk/en/heritage-trails/cw-trails/central/section-a/central-a5/index.html)等。此处仅按文字资料核查事实，没有复制照片或出版物。

请在引用的副本及成果所附说明中保留下列署名和条款链接。

> 香港特别行政区政府及有关机构拥有原始数据的知识产权。数据由香港特别行政区政府地政总署、屋宇署、差饷物业估价署经 [DATA.GOV.HK](https://data.gov.hk/en/terms-and-conditions) 提供，建筑空间数据同时经 [Common Spatial Data Infrastructure (CSDI) Portal](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC) 提供，适用各平台使用条款。项目另行处理了空间关联、基底和年份。

两平台按条款允许商业及非商业免费浏览、下载、复制和分发，要求标明来源和知识产权，并规定赔偿及免责事项。参见 [DATA.GOV.HK 条款](https://data.gov.hk/en/terms-and-conditions)、[CSDI 条款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC) 和 [CSDI 署名问答](https://portal.csdi.gov.hk/csdi-webpage/info/FAQ)。对比统计另使用 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。对比脚本读取共享 OSM 资产，另存汇总统计。

## 主表与可见性

| 字段 | 解释 |
|---|---|
| `id`、`csuid`、`name`、`kind` | `age_` 加地政总署原始识别码。优先中文名，依次查英文名、默认别名、屋宇署地址，无名留空。类型为 Tower 或 Podium。 |
| `geometry` | EPSG:2326 原始米坐标，X 东、Y 北，未扣原点。仅有效 Polygon，保留内孔。坐标使用前按项目约定减去 E 835000、N 817000 一次。 |
| `top_mpd`、`body_base_mpd` | 地政总署约计楼顶及楼体底部的香港主水平基准标高，米。塔楼原始底部可能位于平台之上，也可能接近地面。 |
| `podium_id`、`base_mpd`、`height` | 至少半个塔楼轮廓叠在较低裙楼上且裙楼底不高于塔底 0.5 米以上时，共用裙楼基底。其余采用原始基底。高度为楼顶减公共底部。渲染时按公共底部整体拉伸可免悬空。见下文局限。 |
| `year`、`year_source` | 竣工年或入伙纸代理年份。空年及空高度为 NaN，无来源为空串。 |
| `bd_block`、`storeys` | 供复核的屋宇署楼座编号示例（多对一时取字符串序最前一项）及地政总署 Building 原表层数。楼层数缺失未自行推算。 |
| `year_estimated`、`year_conflict`、`demolition_conflict` | 分别标明按点位配年、多条年份冲突、现行记录与拆楼记录并存。无年份时估计标记为假，下游自行补年仍须标估计。 |
| `bridge` | 非空为按位置判别的疑似桥塔，共 13 条，涉及昂船洲、青马、汀九、汲水门。普通建筑生成应排除这些记录。 |

筛选现役塔楼 213,382 条及裙楼 9,053 条。其余 44,667 条开敞结构及 74,961 条临时结构不作永久楼宇。修复 8 个无效轮廓并拆分多面，丢弃 2 个小于 0.01 平方米的碎片。15,539 个塔楼对应裙楼。原始高程缺失 9 条，另将 16 个高度不足 1 米的异常值置空，原标高保留供复核。这里的高度描述测绘体量，塔尖、避雷针、桅杆、楼顶设施、共享裙楼高差和山坡上的真实接地线均可能造成偏差。A 档地标应使用对应单体资料。

按以下顺序选择年份。

1. 按 BuildingCSUID 关联 `BuildingWorksHistory` 的 `Completion Date`。屋宇署 53,403 条，房屋署 2,135 条，建筑署 85 条，分别为 `BD_completion`、`HD_completion`、`ArchSD_completion`。
2. 依次联接 `BuildingRelateOPStructure`、`OPStructure` 和 `OP`。屋宇署 `NSEARCH1_E` 与 BuildingStructureID 对应，入伙纸号 `NSEARCH2_E` 与 OPNo 相同且有日期时取 `NSEARCH3_E`，补 293 条 `BD_block_OP`。其次使用独立表的 OPDate，补 10 条 `LandsD_OP`。同一优先级有多个年份时用较晚年，201 个冲突项列在 `year_conflicts.csv`。工程历史表里以 `OP Date` 命名的 53,412 条竟全落在 2019 至 2020，已排除。建档日 DateCreate、修改日 DateStamp 及豁免证明日期也未采用。
3. 剩余屋宇署点转至 EPSG:2326，只接受无既有编号关联、严格落在唯一同类轮廓内、同一轮廓的候选年份一致且该轮廓原先无年的情况。共 784 条 `BD_point`，按估计处理。无最近邻强配。

共 44 条现役轮廓另带 2019 至 2020 年拆除记录，存在与工程表类似的异常。保留冲突标记，未按这些记录自动拆楼。444 个塔楼的记录年早于下方裙楼，可能反映分期、扩建或重新领证，不能直接把裙楼日期提前。主表用于现存建筑，无法还原已拆除的旧城。

## 统计和补查

| 范围 | 轮廓 | 有高度 | 主表有年 | 主表无年 | 另有补年 |
|---|---:|---:|---:|---:|---:|
| 全港 | 222,435 | 222,410 | 56,710 | 165,725 | 2,114 |
| 主城区检查框 | 43,704 | 43,698 | 27,300 | 16,404 | 1,374 |

检查框按质心位于 E 830000 至 844000、N 813000 至 823000 划定，范围大于实际取景。框内高于 40 米的 9,220 个轮廓有 8,802 个主表年份。主表用地政及屋宇署原始标识关联 55,926 个年份。如果合并补表，则全港有 58,824 个日期，163,611 个仍缺失。详细见 `quality.json`、`review.csv`、`supplement_stats.json`。

补表只填主表未知年。估价署按最具体一级中英文名同时匹配，要求两册中的名称组合唯一，地政表同名轮廓最多 5 个且质心外框对角线不超过 100 米。已知同组年份相差超过一年或有拆除冲突时不自动补。10,302 条已有年份的对照中，9,817 条年份相同，9,988 条差不超过一年。补表含 2,082 条按双语名推断的记录，另有 32 条以编号、地址和政府文献单独核查的记录，合计 2,090 条标估计。将 `estimated` 标记和源链接带进时间表。所有补查以主表原始轮廓为准，未重建早期原貌。估价署称战前的 84 个候选中有 13 个已关联战后日期，`prewar_candidates.csv` 仅供审查。8 处另有确切年份或限定年份范围的建筑已逐一查证写入补表。

`rvd_differences.csv` 收录已有日期与估价署相差超过一年的 314 项。例如长江集团中心两署入伙关联为 2004，估价署为 1998。机构进驻、正式开幕、入伙及改建发证时点可能不同。A 档建筑始终按独立确证的年份与形体制作，并屏蔽重复的地政楼体。

## OSM 对照

`comparison.json` 内按同一米制坐标比较。主城区 OSM 有 31,612 个轮廓，正高度仅 1,319 条，618 条具可抽取的 1800 至 2026 年格式日期。排除在建、屋顶、废墟等标签后，仅 781 个轮廓距政府表超过 1.5 米。取相互覆盖至少 70% 且一对一的 18,064 对，存在 66 个政府缺年而 OSM 可供复核的候选。双方可比日期 256 对，175 对一致、237 对差不超过一年。824 对有双边高度，高度绝对差中位数 1.80 米，90 分位数 15.71 米。建议优先政府建筑，OSM 仅补通过筛选的缺口。

## 复建

从项目根运行，使用共用 Python 环境。下载脚本仅补缺失文件并核实原始 ZIP 和 XML 的 SHA-256。当前快照的 URL 和校验值见 `sources.json`、`rvd_sources.json`。政府更新文件后需保留原快照或重新核查字段、日期，再刷新清单。主表和补表均不依赖 OSM。第三条只做交叉检查，需先有 `assets/osm/buildings.parquet`。

```bash
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 GDAL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python assets/age/build.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 GDAL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python assets/age/supplement.py'
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 GDAL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; .venv/bin/python assets/age/compare.py'
```

已在节点重新完整运行，主表回读验证 EPSG、结构、每行数据和几何，未发现重复 id 或完全重复轮廓。两次构建的 GeoParquet 的 SHA-256 均为 `2e3eef739607fc63d896efe34af2f4bd0779947dabc64cb09dd469a5b32b1f4f`。OSM 比较统计两次也一致。补表 id 无重复、未覆盖已知年，所有链接均已写入。主表由 GeoPandas 1.2.1、PyArrow 26.0.1、Pandas 3.1.2、Pyogrio 0.13.0 在 Python 3.12 下生成。
