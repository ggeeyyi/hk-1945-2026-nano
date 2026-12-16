# 从本地文件重建正式镜头

[local.tsv](local.tsv) 按项目根的相对路径列出脚本、建场数据、4K 字幕、字源和合成依赖。已用静态导入分析、逐处文件读取检查和文件元数据核对，36 份建场数据共 522,444,994 字节，90 个 4K 字幕层共 14,281,256 字节，均存在且非空。清单核对路径，仅对建场数据和字幕列出字节数，未在另一台机器重放。根目录启动场景 `film.blend` 由主程序另行生成与检查，迁移时一同保留。

## 已有中间文件时

1. 在各计算节点上保持同一目录结构和文件版本。根目录 [render_frames.py](../../render_frames.py) 通过自身位置优先载入 `tools/film`、`tools` 和项目根。按 [engine.py](../../tools/film/engine.py) 的 `build`，每段从空场景建立，山顶每 180 帧分段，余下按镜头。场景依赖清单内的 `scene`、`inputs`、`titles` 三组文件。阶段一快照、实拍照片和旧渲染帧都不参与建场。
2. [geometry.py](../../tools/film/geometry.py) 读取 **`tools/stage1/xy.npy`** 和 `assets/terrain/original5.npy`。只带 `tools/film/xy.npy` 会缺投影。地表另读 `dem.npz`、`land.npy`，山顶读 `first.npy`、`arrival.npz`，狮子山及尖沙咀用首末年岸线。尖沙咀夜灯直接取 `shore-2026.npy`。
3. 维港三处视角共用普通楼、屋顶、地标与船舶。地标从中环、金钟湾仔、九龙各自的 `rows.csv` 取年代，山顶另读前两区 `clear.csv`。总表 `timeline.csv` 供核查。地表九期 `surface-年份.png` 同时保留，按时间混合。狮子山坡脚还读 `assets/osm/roads.npy`。
4. [look.py](../../tools/film/look.py) 在合成末端按 `stage2/audit/type/3840/镜头-整年.png` 叠字。山顶 1945–2026 每年一张，西贡和狮子山各两张，其余各一张。保留这一目录可直接使用现有字层。若复查阶段二，另带 960 和 1280 两套字层，预览还需 `stage2/perf/instances.py`。

## 只有上游数据时的加工顺序

以下均以项目根为工作目录。按 [机器约定](../../AGENTS.md) 在计算节点使用项目 Python 环境，依赖见 [版本表](../../stage2/requirements.txt)。原始数据与许可见 [CREDITS](../../CREDITS.md)，基础命令见 [阶段一重建](../../stage1/REBUILD.md)。

| 次序 | 所需材料及生成步骤 |
| --- | --- |
| 1 | [地形](../../assets/terrain/SOURCES.md)、[OSM](../../assets/osm/SOURCES.md)、[建筑年代](../../assets/age/SOURCES.md) 分别提取地形、道路与建筑。运行 `tools/stage1/project.py` 生成投影。保留 `data/osm/hk.osm.pbf` 和 `data/age/Building_Outline_Public_v20261119_converted.gpkg`，多个脚本取首个匹配文件，避免同目录混放不同快照。 |
| 2 | 依 [海岸](../../assets/coast/SOURCES.md) 准备 `current.wkb` 及分区脚本。先执行 `tools/stage1/shore.py init`，再无参数执行，得到全港海陆、首次成陆和九期岸线。 |
| 3 | 按 [中环](../../assets/central/SOURCES.md)、[金钟湾仔](../../assets/east/SOURCES.md)、[九龙](../../assets/kowloon/SOURCES.md)、[启德](../../assets/kaitak/SOURCES.md)、[尖沙咀](../../shots/tst/SOURCES.md) 备齐轮廓与五张清场表。金钟先 `roads.py` 后 `prepare.py`。 |
| 4 | 按 [城市](../../assets/city/SOURCES.md) 依次执行 `assets/city/prepare.py`、`assets/city/paving.py`、`assets/east/old.py`。最后一步依赖前面的楼群和成陆格网，更新旧营房与区域年表。 |
| 5 | [连续岸线](../../stage2/coast/README.md) 的 `bake.py` 从首次成陆格网与分区生成 `arrival.npz`。[屋顶](../../stage2/urban/README.md) 的 `roof.py` 从 `data.npz` 生成按轮廓索引的 `roof.npy`。源数据改变须同步重做。 |
| 6 | [西贡](../../shots/saikung/SOURCES.md) 和 [青马](../../shots/tsing/SOURCES.md) 各自先 `survey.py` 后 `prepare.py`。[狮子山](../../shots/lion/SOURCES.md) 用 `prepare.py`，[大澳](../../shots/taio/SOURCES.md) 先 `locate.py` 后 `prepare.py`。[昂坪](../../shots/ngong/SOURCES.md) 的模型数据随代码提供。 |
| 7 | 如需重做字层，见 [字牌说明](../../stage2/audit/README.md) 和 [原检查记录](../../stage2/audit/title.log)。`stage2/audit/title.py 3840` 使用 Pillow 与 `data/fonts/NotoSansCJKsc-Regular.otf`，保留同目录 LICENSE。 |

## 跨机器运行

- Blender 4.5.17 LTS 提供 bpy、bmesh、mathutils、NumPy 和标准库。CUDA 驱动、Blender 与计算节点调度环境由目标机器提供。每个进程只暴露一张 CUDA 卡，程序会检查数量。外部 Python 3.12 环境按版本表重建，避免复制绑定旧路径的虚拟环境。
- 渲染与合成从项目根启动，输出目录解析后须在项目内。保持 `--revision` 和画质模式一致。合成保留相邻的逐帧 PNG 与 JSON，使用 [assemble.py](../../assemble.py)、[检查模块](../../stage2/audit/check.py) 及外部 Python 的 NumPy、Pillow、imageio-ffmpeg 和可执行的 FFmpeg。

## 最终修订

首轮的 37 份脚本、36 份建场数据与 90 张字幕是旧版清点数。新版另外保留 stage3 中 6 份 film.py 和 streets/blocks.png。山顶改用 urban、landmarks、streets、cladding，西贡和狮子山改为各自新版。其余镜头仍可调用旧版模块。补改后包括 timeline.csv、[旧址基高和轮廓](../urban/terraces.npz)在内共 172 个文件，见 [resources.sha256](../resources.sha256)。保留原目录结构，节点开工前从根目录校验清单。1945 路面遮罩随项目提供，生成逻辑为 stage3/streets/film.py 的 bake 函数，实际路向和路宽有估计。重建时先完成[聚贤居估年和旧址基高修订](../fix/README.md)，再生成路面遮罩。

场景快照仅提供 4861 的真实模型及已求值灯光。各帧的生产入口会加载项目脚本和数据库，按与绝对帧关联的区间重建。已交付的场景无需再次打包。若将来另立版本，tools/film/package.sh 在 GPU 节点重算清单、重建并覆盖场景，需保留原版并一并更新 release.txt，对新版本另用帧目录。
