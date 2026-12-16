# 从项目数据重建阶段一

所有命令在项目根目录发起。按 [AGENTS.md](../AGENTS.md) 先检查 `./gpu status`，有计算任务才用 `./gpu start`。把同一批任务一次提交，检查 `./gpu jobs` 和各自日志。完成后 `./gpu stop`。以下为复建示例，本阶段交付的图和验证结果已经在工作区。

## 由年份或帧号生成静帧

已备好项目数据，无需联网。年参数只用于第二幕，范围 1945–2026。给定年份决定当期建筑、海岸、镜头日照和年份牌。相机和太阳按同年的对应帧求值。下例可独立运行，开关节点另按机器约定执行。示例名称重用时应换新名字和输出目录。

```bash
./gpu bg -g hk-year-1995-demo 'bash tools/stage1/run.sh --year 1995 --samples 192 --save --out stage1/rebuild/example-1995'
```

指定帧号时，用时间模块的实际浮点年，严格复用本次取样时刻。下列四组包含所有入选的 33 帧。需要充分并行时，把山顶按年份拆到不同的任务，外景按镜头或年代拆分，同一镜头的三张由同一进程执行。每个后台名字、每个输出文件均须唯一。

```bash
./gpu bg -g hk-peak-demo 'bash tools/stage1/run.sh --round 5 --samples 192 --save --out stage1/rebuild/peak --frames 901 1526 1970 2415 2859 3304 3748 4193 4861'
./gpu bg -g hk-lion-tst-demo 'bash tools/stage1/run.sh --round 4 --samples 192 --save --out stage1/rebuild/city --frames 361 541 720 5041 5251 5460 7261 7711 8160'
./gpu bg -g hk-ngong-tsing-demo 'bash tools/stage1/run.sh --round 3 --samples 64 --save --out stage1/rebuild/lantau --frames 5941 6181 6420 6421 6631 6840'
./gpu bg -g hk-saikung-taio-demo 'bash tools/stage1/run.sh --round 2 --samples 48 --save --out stage1/rebuild/coast --frames 1 181 360 5461 5701 5940 6841 7051 7260'
```

[启动脚本](../tools/stage1/run.sh)调用 Blender 4.5.17，线程限制为 8，按分配卡留存显存及利用率。它使用 [render.py](../tools/stage1/render.py)、[时间](../tools/stage1/timing.py)、[统一几何接口](../tools/stage1/geometry.py)、[地形和水面](../tools/stage1/landscape.py)、[山顶坡面](../tools/stage1/hills.py)、[普通楼](../tools/stage1/urban.py)和[光色与合成](../tools/stage1/look.py)。CUDA 由项目已有的 [cuda_setup.py](../tools/cuda_setup.py) 开启。保存 PNG、1280 宽 JPEG、场景元数据及指定的静态快照。快照依赖项目里的字体与地表遮罩，保留相对路径。改年份需用脚本重建。阶段一没有 8,160 帧动画或正式渲染命令。

当前代码用于重建最终选择。早期试稿图片、每帧参数、当时保存的快照和日志保留，旧轮次参数可复现保留的主要机位分支。但数据修订和共享模块没有逐轮冻结，旧稿不保证重新出图一致。不得用旧稿混入后续序列。

## 如需从归档原始数据重制中间文件

1. [Python 版本锁](requirements.txt)对应项目 .venv。若缺失，只能在计算节点用 python3 建立项目虚拟环境并从该文件安装。数据在 data/，不要重复下载。按[地形](../assets/terrain/SOURCES.md)、[OSM](../assets/osm/SOURCES.md)、[建筑与年代](../assets/age/SOURCES.md)各自说明准备全港格网、道路、建筑物及年代补表。运行 `./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python tools/stage1/project.py'` 生成 Blender 用的局部投影系数。
2. 根据[海岸](../assets/coast/SOURCES.md)从香港 PBF 建立现状多边形，以旧图控制的分区重建历史地形。先运行 `./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python tools/stage1/shore.py init'`，再运行 `./gpu bg hk-shore-rebuild 'OPENBLAS_NUM_THREADS=1 .venv/bin/python tools/stage1/shore.py'`。等它成功生成 82 年首次成陆格网及九个取样年岸线后再生成普通楼。
3. [中环](../assets/central/SOURCES.md)、[金钟湾仔](../assets/east/SOURCES.md)、[九龙](../assets/kowloon/SOURCES.md)、[启德](../assets/kaitak/SOURCES.md)及[尖沙咀](../shots/tst/SOURCES.md)分别制作形体与清场范围。金钟先执行 roads.py 和 prepare.py，old.py 等下一步。自然镜头按[来源索引](../CREDITS.md)各自的 SOURCES.md 制备局部模型。照片仅做检查，渲染不读照片。
4. 依次运行下列命令。第一条完毕才运行第二条。金钟老军营要读取普通楼和成陆结果以避免重叠。第三条在全部分项 rows.csv 最终就绪后重建年表。

```bash
./gpu bg hk-parcels-rebuild 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GDAL_NUM_THREADS=1; .venv/bin/python assets/city/prepare.py && .venv/bin/python assets/city/paving.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python assets/east/old.py'
./gpu run '.venv/bin/python tools/stage1/timeline.py'
```

## 验证

几何检查用 Blender 后台构建，不做实际渲染。下列命令按顺序执行。普通楼检查与渲染共用 active_parcels，另从 CSV 独立读取起止年逐项交叉校验。第一行检查海岸和西贡，后续生成年度几何、港内设施和高度排序的证据。最后一行核验图像并更新本地目录。

```bash
./gpu run 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; .venv/bin/python assets/coast/verify.py && .venv/bin/python shots/saikung/check.py && .venv/bin/python shots/ngong/layout.py 3'
./gpu run 'OPENBLAS_NUM_THREADS=1 blender -b --factory-startup -t 8 --python-exit-code 1 -P tools/stage1/verify_mesh.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 blender -b --factory-startup -t 8 --python-exit-code 1 -P stage1/check-harbour/check.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 blender -b --factory-startup -t 8 --python-exit-code 1 -P tools/stage1/rank_all.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python tools/stage1/validate.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 blender -b --factory-startup -t 8 --python-exit-code 1 -P tools/stage1/verify_scenes.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python tools/stage1/gallery.py'
```

[输出选择配置](../tools/stage1/selection.py)和图集检查读取阶段一原目录。若另存文件，复查时指向相应结果。内部并排检查示例为 `./gpu run '.venv/bin/python tools/stage1/sheets.py 5 peak'`。脚本只缩排已有图片，不绘制任何影片画面。[重复性检查](../tools/stage1/replay.py)比较同一帧的图像和元数据，[精度诊断](../tools/stage1/precision_test.py)用于重开选定的 2026 静态快照。[监控汇总](../tools/stage1/gpu_stats.py)只统计 run.sh 采集的样本，阶段均值以 [usage.txt](usage.txt) 为准。
