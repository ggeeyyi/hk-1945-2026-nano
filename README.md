# 香港 1945–2026 · 制片源码

Source code of *Hong Kong 1945–2026*, a 136-second 4K 60 fps film (8,160 frames) rendered with Blender 4.5 LTS and Cycles. Every shot is rebuilt from scripts and geodata at render time. This repository holds the scripts of the delivered version: scene generation, per-frame rendering, assembly of the film, and data preparation. It contains no film, rendered frames, third-party data, fonts or reference photographs. The notes below (in Chinese) say how to obtain or rebuild what is missing, what was checked for this publication, and which steps were not re-tested.

**制作过程网页**（图层、机位、流程、数据来源）：<https://ggeeyyi.github.io/hk-1945-2026-making/>

## 影片

- 3840 × 2160，60 fps，8,160 帧，136 秒，H.264，无声。
- Blender 4.5.17 LTS，Cycles（CUDA），GPU OpenImageDenoise 降噪，AgX，GPU 合成器。正式画质每帧 192 采样，快门 180°。
- 没有手工搭好的场景：每个镜头在渲染时由脚本从数据建出来，太平山顶一段每 180 帧重建一次。年份、太阳和机位都由帧号算出，见 [tools/film/timing.py](tools/film/timing.py)。

| 时间（秒） | 帧 | 镜头 | 代号 |
|---|---|---|---|
| 0–6 | 1–360 | 西贡东海岸，1945 | `saikung` |
| 6–12 | 361–720 | 狮子山，1945 | `lion` |
| 12–84 | 721–5040 | 太平山顶，1945 → 2026 | `peak` |
| 84–91 | 5041–5460 | 狮子山，2026 | `lion` |
| 91–99 | 5461–5940 | 西贡万宜水库东坝，2026 | `saikung` |
| 99–107 | 5941–6420 | 大屿山昂坪 | `ngong` |
| 107–114 | 6421–6840 | 青马大桥 | `tsing` |
| 114–121 | 6841–7260 | 大澳 | `taio` |
| 121–136 | 7261–8160 | 尖沙咀 | `tst` |

## 版本

本仓库是正式交付版本（revision 4）的脚本。发布签名是 `289f0e8df5055ae7733f348230697ef17c19e1979224ec6ce222368200adbaa3`（[stage3/release.txt](stage3/release.txt)），成片每一帧的记录里都写着这个值。签名由渲染程序在开工时从核心脚本和 [stage3/resources.sha256](stage3/resources.sha256) 算出。

建场和渲染用到的 43 个脚本、组片和开工检查用到的 7 个文件，和交付时逐字节相同，可以这样核对：

```sh
grep '\.py$' stage3/resources.sha256 | sha256sum -c --quiet -
grep -v 'film.blend$' stage3/launch.sha256 | sha256sum -c --quiet -
```

为公开只改了三处，其余文件都是原样：

- [stage3/snapshot/check.py](stage3/snapshot/check.py)（检查脚本，不参与渲染）删去两行制作机器上的绝对路径。
- [CONVENTIONS.md](CONVENTIONS.md) 删去一处人名。
- [CREDITS.md](CREDITS.md) 开头加了一段公开仓库说明，原文未动。

## 仓库内容

共 362 个文件、约 2.1 MB，其中 Python 294 个（36,522 行）、shell 19 个。

| 位置 | 内容 |
|---|---|
| [render_frames.py](render_frames.py) | 渲染入口 |
| [tools/film/](tools/film) | 成片的引擎：`engine.py` 建场并逐帧渲染，`geometry.py`、`landscape.py`、`look.py`、`timing.py` 是共用的几何、地形水面、光色合成和时间模块；另有包装和检查脚本 |
| [tools/stage1/](tools/stage1) | 投影、岸线栅格、年表汇总，以及阶段一的静帧渲染和检查 |
| [assets/](assets) | 按区域或类别分的数据准备和建模：地形 `terrain`、OpenStreetMap `osm`、建筑与年代 `age`、海岸 `coast`、普通楼 `city`、中环 `central`、金钟湾仔 `east`、九龙 `kowloon`、启德 `kaitak`、山顶参考 `peakref` |
| [shots/](shots) | 六个外景镜头的数据准备和模型：`saikung`、`lion`、`ngong`、`tsing`、`taio`、`tst` |
| [stage2/](stage2)、[stage3/](stage3) | 成片用的各模块 `film.py`（楼群、外立面、地标、船、树、天空、水面、岸线、街区和各外景），以及各轮的试验版本、检查和计时脚本 |
| [stage0/](stage0)、[stage1/](stage1) | 环境检查脚本、阶段一的检查脚本和重建说明 |
| [assemble.py](assemble.py) | 查全帧序列并合成 mp4 |
| `stage3/` 下的发布文件 | `resources.sha256`（渲染输入清单）、`launch.sha256`、`release.txt`、`predict/blocks.csv`（全片分块表）、`worker.py`、`preflight.py`、`assets/`（依赖说明） |
| 各 `SOURCES.md`、[CREDITS.md](CREDITS.md) | 每项数据的来源、版本、校验值、做法和局限；参考照片的署名表 `refs.csv`、`rights.csv` |
| `shots/{lion,ngong,saikung,tst}/rows.csv`、`shots/tst/clear.csv`、`assets/peakref/rows.csv` | 手工整理的地标登记表和清场范围，没有生成脚本，所以随仓库提供 |

不在仓库里的：

- 成片和渲染帧。
- 渲染要读的全部数据文件（见下一节），以及原始下载。
- 参考照片和含照片的对照图。它们只用于制作期间的内部比对，不分发。
- 字体文件、Python 环境、第三方工具。
- `film.blend`。它是第 4861 帧的场景快照，方便打开查看；渲染程序一开始就清空场景并从脚本和数据重建，画面不依赖它的内容。
- 制作期间的过程文档、试渲图和日志。

## 依赖

- **Blender 4.5.17 LTS**（官方 Linux x64 包）和 NVIDIA 显卡。脚本要求每个渲染进程只看到一张 CUDA 卡。制作用的是 NVIDIA H100 80GB，驱动 535.216.03。Blender 自带的 Python 里只用到标准库、bpy、mathutils 和 NumPy。
- **外部 Python 3.12**，用于数据准备、检查和组片：

  ```sh
  python3 -m venv .venv && .venv/bin/pip install -r stage2/requirements.txt
  ```

  [stage1/requirements.txt](stage1/requirements.txt) 与它相同，只少一个 imageio-ffmpeg。组片用 imageio-ffmpeg 自带的 FFmpeg（libx264）。
- **字体** Noto Sans CJK SC Regular，放到 `data/fonts/NotoSansCJKsc-Regular.otf`，只在生成字幕层时用。来源和许可见 [CREDITS.md](CREDITS.md)。

## 需要单独准备的数据

渲染要读 129 个数据文件，共 562.8 MB，都不在仓库里。清单和交付时的 SHA-256 在 [stage3/resources.sha256](stage3/resources.sha256) 里不以 `.py` 结尾的行。

| 数据 | 文件 | 大小 | 生成脚本 | 上游 |
|---|---|---|---|---|
| 地形 | `assets/terrain/original5.npy`、`dem.npz` | 367.3 MB | `assets/terrain/prepare.py` | 地政总署 5 米数字地形模型 |
| 道路栅格 | `assets/osm/roads.npy` | 55.2 MB | `assets/osm/` 的 `fetch.py`、`extract.py`、`road_mask.py` | OpenStreetMap（Geofabrik 香港裁切，2026-12-13 快照） |
| 城区和岸线栅格 | `assets/city/` 的 `data.npz`、`first.npy`、`land.npy`、`shore-1945.npy`、`shore-2026.npy` | 79.8 MB | `tools/stage1/shore.py`、`assets/city/prepare.py` | 地政总署 Building、屋宇署楼龄记录、差饷物业估价署楼宇名称、OpenStreetMap，以及按历史地图勾的分期岸线 |
| 地表贴图 | `assets/city/surface-<年>.png`，9 张 | 11.7 MB | `assets/city/paving.py` | 同上 |
| 年表 | `timeline.csv` | 20.7 MB | `tools/stage1/timeline.py` | 汇总各分项的 `rows.csv` |
| 地标表 | `assets/central`、`east`、`kowloon` 下 10 个 csv 和 json | 0.3 MB | 各目录的 `catalogue.py`、`roads.py`、`prepare.py`、`old.py`、`register.py` | 见各目录 `SOURCES.md` |
| 外景镜头 | `shots/lion`、`saikung`、`taio`、`tsing`、`tst` 下 6 个文件 | 3.5 MB | 各目录的 `survey.py`、`locate.py`、`prepare.py` | 地形、OpenStreetMap、建筑轮廓 |
| 岸线推进、屋顶、投影 | `stage2/coast/arrival.npz`、`stage2/urban/roof.npy`、`tools/stage1/xy.npy` | 4.7 MB | `stage2/coast/bake.py`、`stage2/urban/roof.py`、`tools/stage1/project.py` | 上面的数据 |
| 1945 旧址基高、街区贴图 | `stage3/urban/terraces.npz`、`stage3/streets/blocks.png` | 5.4 MB | `stage3/fix/grounding.py`、`stage3/streets/film.py` | 上面的数据 |
| 字幕层 | `stage2/audit/type/3840/*.png`，90 张 | 14.3 MB | `stage2/audit/title.py 3840` | Noto Sans CJK SC |

原始下载放在 `data/` 下，由脚本取得：地形 `assets/terrain/prepare.py`（缺文件时下载）、OpenStreetMap `assets/osm/fetch.py`（按日期取 Geofabrik 的 `hong-kong-261213.osm.pbf` 并核对摘要）、建筑轮廓和楼龄 `assets/age/fetch.py`、历史地图 `assets/coast/download.py`。每项的文件名、版本、校验值和使用条款见对应的 `SOURCES.md` 和 [CREDITS.md](CREDITS.md)。

## 重建数据的顺序

下表按制作期间的说明整理（[stage3/assets/README.md](stage3/assets/README.md)、[stage1/REBUILD.md](stage1/REBUILD.md) 和各 `SOURCES.md`，带环境变量的完整命令在那里）。**这一整节本次发布没有重跑**，见“没有复测的部分”。命令都从仓库根目录执行。

| 次序 | 内容 | 脚本（按先后） |
|---|---|---|
| 1 | 地形、道路和建筑、年代补表、局部投影 | `assets/terrain/prepare.py`、`verify.py`；`assets/osm/fetch.py`、`extract.py`、`road_mask.py`；`assets/age/fetch.py`、`build.py`、`supplement.py`；`tools/stage1/project.py` |
| 2 | 现状岸线、历年海陆和首次成陆格网 | `assets/coast/download.py`、`current.py --refresh`；`tools/stage1/shore.py init`，再不带参数运行 `tools/stage1/shore.py` |
| 3 | 中环、金钟湾仔、九龙、启德、尖沙咀的轮廓和清场表 | `assets/central/survey.py`、`catalogue.py`；`assets/east/roads.py`、`prepare.py`；`assets/kowloon/register.py`；`assets/kaitak/survey.py`、`catalog.py`；`shots/tst/survey.py` |
| 4 | 普通楼、地表贴图、金钟旧营房 | `assets/city/prepare.py`、`assets/city/paving.py`、`assets/east/old.py` |
| 5 | 连续岸线推进、屋顶 | `stage2/coast/bake.py`、`stage2/urban/roof.py` |
| 6 | 外景镜头 | 西贡和青马各自先 `survey.py` 后 `prepare.py`；狮子山 `prepare.py`；大澳先 `locate.py` 后 `prepare.py`；昂坪的数据写在模型代码里 |
| 7 | 年表 | `assets/coast/verify.py`（写出海岸的 `rows.csv`），再 `tools/stage1/timeline.py` |
| 8 | revision 4 的补改 | `stage3/fix/centre.py`、`stage3/fix/grounding.py`，再把 `stage3/streets/film.py` 当脚本运行 |
| 9 | 字幕层 | `stage2/audit/title.py 3840` |

说明里的 `./gpu run '命令'`、`./gpu bg 名字 '命令'` 是制作环境里把命令发到计算节点执行的包装，重建时直接执行引号里的命令即可，带 `-g` 的要用显卡。

## 渲染

每个进程只给一张卡，从仓库根目录执行。下例渲染 3421 到 3480 帧，含两端；`--frames 181 2859` 可以改成指定若干帧。

```sh
export CUDA_VISIBLE_DEVICES=0
export TMPDIR="$PWD/.cache/tmp" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=8
mkdir -p "$TMPDIR"
blender -b --factory-startup -t 8 --python-exit-code 1 -P render_frames.py -- --start 3421 --end 3480 --out frames
```

- 每帧写出 `frames/NNNN.png`、1280 宽的 JPEG 和一份 JSON 记录。重复同一命令只渲染缺失或校验不过的帧。
- 输出目录必须在仓库目录内。`--mode` 可选 `final`（默认，3840 宽、192 采样）、`test`、`preview`。预览模式还会读 `stage2/audit/type/960/` 的字幕层。
- 正式制作时的命令是 `blender -b film.blend …`，其余参数相同。全片按 [stage3/predict/blocks.csv](stage3/predict/blocks.csv) 分成 255 段、32 个单卡进程；`python stage3/worker.py N` 打印第 N 个进程的命令，不执行。[stage3/preflight.py](stage3/preflight.py) 在开工前核对清单、分块表和命令，它需要 `film.blend` 和全部数据与清单一致。
- 正式渲染连同重渲共 89.4 GPU 小时。
- **已知问题：黑帧。** 在制作机器的部分节点上，GPU 合成这一步会让整帧变成全黑：采样结束后多花约 20 秒，写出的 PNG 全黑，而 JSON 记录完整，程序会把它当成已完成的帧。正式渲染有 1,155 帧因此重渲。当时把 NVIDIA 着色器缓存（`__GL_SHADER_DISK_CACHE_PATH`）从共用的网络盘改成每个进程私有的本地目录，之后的作业正常；但本次发布验证时，带着私有缓存在另一个节点上又出现了一次，原因没有查清。渲染后请检查画面内容（例如平均亮度），不要只看记录。`assemble.py --check-only` 会把平均亮度低于 2.5 的帧报为错误。

## 组片

```sh
.venv/bin/python -B assemble.py frames --check-only --out film/hk-1945-2026.mp4
.venv/bin/python -B assemble.py frames --out film/hk-1945-2026.mp4
```

第一条检查 8,160 帧是否齐全、可解码、记录与签名一致；第二条合成 H.264（CRF 13、BT.709、yuv420p、无音轨）并复查。

## 本次发布核对了什么

2026-12-15，在一份全新的仓库副本里做了入口和单帧验证，脚本只用仓库里的，数据用交付时已有的那一份原样放回：

1. 43 个建场渲染脚本和 7 个启动、组片文件与交付清单逐字节一致。
2. 放回数据和 `film.blend` 后，172 项资源和 8 个启动文件全部与清单一致；`stage3/preflight.py` 通过，签名仍是上面的发布签名，255 段命令覆盖 1–8160 帧不缺不重。
3. 用正式制作的命令在一张 H100 上渲染第 181（西贡）、2859（山顶 1985）、8160（尖沙咀夜景）三帧，和交付的帧逐像素比较：全部通道值相差不超过 1 个 8 位码值，PSNR 64.5–67.3 dB，记录里的签名、镜头、年份、采样等字段全部相同。跨进程渲染本来就不保证逐位相同。
4. 用上面“渲染”一节的命令（不带 `film.blend`）渲染第 6181 帧（昂坪），同样比较：通道值相差不超过 1，PSNR 66.4 dB，签名和记录字段相同。

验证中有一次作业落在另一个节点上，第 181 帧渲成了全黑：平均亮度 0.08，采样结束后多花了约 22 秒，而记录完整、签名正确。这和正式渲染时遇到的 GPU 合成黑帧是同一种表现（见“渲染”一节），那次作业在这一帧就停了，没有走到第 4 项。换节点重跑后第 181 帧和第 4 项都通过。上面的结论只对实际比较过的这四帧成立。

## 没有复测的部分

- **从上游下载并重建数据**（“重建数据的顺序”整节）。脚本和说明是制作时用的那一份，但没有在另一台机器上从头重放过。上游数据会更新：Geofabrik 的按日期快照可能下架，政府数据集会换版本。数据换了版本，建筑、道路和岸线的细节会和成片不同，文件摘要和签名也会变。
- **revision 4 的补改步骤**。`stage3/fix/centre.py` 会和 `stage3/fix/before/` 里补改前的备份比对，`stage3/fix/grounding.py` 要读 `stage3/fix/before/terrain.npz`（由 `stage3/fix/trace.py` 在 Blender 里从补改前的场景导出）。这些中间文件不在仓库里，照原样运行会失败，需要先自己生成对应的备份和导出。
- **数据与交付时不逐字节相同时的流程**。这时要用 `tools/film/freeze.py` 重新生成 `stage3/resources.sha256`，签名随之改变；`tools/film/package.sh` 会重新生成清单和 `film.blend`。`stage3/release.txt`、`stage3/launch.sha256` 和 `stage3/preflight.py` 的检查对应的是交付版本，换了数据后不再适用。
- **全片重渲和组片**。本次只渲染了上面几帧，`assemble.py` 没有在公开副本上运行。
- **各阶段的检查、计时和试验脚本**。它们原样保留，很多要读不在仓库里的试渲图、日志和记录。

## 关于仓库里的说明文档

[CONVENTIONS.md](CONVENTIONS.md)、各 `SOURCES.md`、[stage1/REBUILD.md](stage1/REBUILD.md)、`stage2` 下三份 README 和 [stage3/assets/README.md](stage3/assets/README.md) 是制作期间写的工作说明，原样保留。其中提到的 `AGENTS.md`、`PROMPT.md`、`STATE.md`、`issue.md`、`REPORT.md`、`vendor/`，以及指向图片、日志和 `data/` 的链接，对应的文件不在本仓库里。

## 来源与许可

数据来源、署名和使用范围见 [CREDITS.md](CREDITS.md) 和各 `SOURCES.md`。地理数据来自香港特别行政区政府有关部门和 © OpenStreetMap contributors（ODbL 1.0），本仓库不分发这些数据。

本仓库目前没有附开源许可证。
