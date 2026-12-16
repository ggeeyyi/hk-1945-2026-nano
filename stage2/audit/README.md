# 预览序列与字牌检查

以下命令从项目根目录执行。所有检查只读取指定目录。逐张文件的帧号取文件名末尾的整数，按绝对帧号排序。以点开头的写入中间文件会略过。输出放在 stage2/audit 下，每次复查指定不同子目录方便保留旧报告。默认使用两条解码线程和一条分析线程。长片用后台命令，点选片段可用同步命令。

## 调用

```sh
./gpu bg audit-preview '.venv/bin/python -B stage2/audit/check.py stage2/preview --metadata --out stage2/audit/preview'
./gpu run '.venv/bin/python -B stage2/audit/check.py stage2/preview --partial --start 721 --end 1300 --out stage2/audit/progress-peak'
./gpu run '.venv/bin/python -B stage2/audit/check.py stage2/test01 --size 1280x720 --metadata --partial --out stage2/audit/test01'
./gpu run '.venv/bin/python -B stage2/audit/test_check.py'
```

- 正式测试段使用相同命令，将输入路径换成对应帧目录，参数改为 `--size 3840x2160 --start A --end B`，A 和 B 均包含。默认 960×540、1–8160。只检查选定范围。无同名 JSON 时不加 `--metadata`。渲染程序先将 PNG 改为正式名再写 JSON，巡检时刚生成的单帧可能暂缺 JSON，完整验收再加该参数核查。
- `--partial` 允许乱序生成阶段缺片，完整记录缺失范围为 pending。未渲染的前后两段不会当成邻帧。所有有效连续段都纳入计算。最终验收去掉该参数，确保所选范围每一帧都已出现。整片齐备时应有 8160 张图、8151 次同镜头相邻比较、8 处转场。
- `--glob "taio*.jpg"` 可检查带前缀的 JPEG 小图。阶段一旧字幕用 `--font 15`，新版用默认 18，诊断用无字画面可选 `--font 0`。字体尺寸按 1280 宽折算。 `--workers 0` 串行。 `--samples 0` 关闭异常缩略图，默认最多四张、上限八张。证据小图只含原图缩印、帧号、标注框和报警说明，不进入影片。
- 返回值 0 表示没有硬错误。1 表示有硬错误，或指定 `--strict` 时存在待看画面。2 表示命令行输入无效。全片或指定连续段须检查 summary.json 的 missing_count、errors、decoded、comparisons，不应仅凭进程退出码宣称通过。

## 输出和判读

- summary.json 汇总缺失区间、实查范围、镜头统计、剪接处亮度差、缩略图索引与年份模板首选命中数。events.csv 按绝对帧号列出问题和待复核点，缺片单位为连续区间。frames.csv 包含逐帧解码 RGB 的 SHA-256 及各项测量。light.csv 按秒和镜头汇总平均亮度与运动量。跨镜头时单独记录亮度差，场景变化本身不能当作曝光闪烁。
- 硬错误包括空目录、同一帧号出现多个候选、缺帧、PNG 分块 CRC 或完整性错误、解码失败、尺寸错误、场景近乎全黑、全图解码 RGB 完全相同。近黑判定剔除字牌后，亮度峰值 ≤3，或平均 <1.3 且超过 9 的像素不足 0.02%。精确相同会跨整段查找，包括非相邻重复。
- 每帧缩至 256×144，使用 Rec.709 权重，所有亮度和差值单位为 8 位码值。md、md4、md16 为与同一镜头前 1、4、16 帧的平均绝对差。pulse 为三帧二阶差，记录在第三帧。peak_tile 与 block 指 16×9 网格中变化最大的单元及从左上角开始的零基索引。山顶另算右下角 tree_md、tree_max、tree_green，对应近景树冠所在范围，前两项衡量变化、后一项为偏绿像素占比，不能等同于树木面积。
- vx、vy 由 16 个局部亮度梯度最小二乘位移取中位数，jerk 是相邻位移差的模，单位为折算至 960 宽的像素。它们用于筛查突然位移，缺少纹理时估计会退化。局部阈值采用中心帧前后各 12 帧的中位数和绝对中位差，加固定上下限，具体值见 check.py 的 inspect_rows。连续四次 md 低于 0.035 时查近似冻结。低采样粒噪、快速反光和极细楼体会影响判断。异常只是复查线索，无法据此证明每一座楼都没有跳变。
- 年份采用独立整数计算，读取 1945–2026 的 82 个字形模板中相关度最高的一项。confidence 记录最高匹配分数超过预期年份的差值，零表示预期年份并列或最佳。text_corr、label_corr 是预期年份与地名字形的归一化相关度。字形偏移折算到 1280 宽，连续同一文字移动超过 1.5 px 列为复查。弱字、与预期年份差距超过 0.035 的候选需看原图。地名按指定字形匹配，不做开放词汇识别。
- `--metadata` 对照同名 JSON 的文件字节哈希、帧号、年份、镜头名、横向尺寸、Cycles、GPU、GPU 降噪、AgX 和 GPU 合成声明。记录实际相机和太阳数值，复核相邻帧太阳方位或高度变化超过 0.18° 的情况。山顶检查眼位、目标、焦距变化。狮子山和西贡按相同归一进度比较两次的数值机位，只对相邻且已有的早期相机参数做线性插值，完全不插值影像。位差 >1 cm、角差 >0.002° 或焦距差 >0.0001 mm 列复查。JSON 声明不能替代显卡实测。
- 这些值只反映画面内容、给定帧号和可选的场景记录。不能据 PNG 推断相机的实际快门或证明视频帧率，编码后的帧数和解码结果另行核查。

## 透明字牌

```sh
./gpu run 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B stage2/audit/title.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B stage2/audit/check_title.py'
```

title.py 只制作供 Blender 合成器使用的透明字层。按 1280、960、3840 顺序，各写 90 个带直通 Alpha 的全幅 RGBA PNG，文件位于 type/宽度/镜头-年份.png。按 1280 宽，字号 18，左边距 50，单行年份下边距 41，双行年份与地名基线距底部 66 和 41。仅用项目 data/fonts/NotoSansCJKsc-Regular.otf，许可见 data/fonts/LICENSE。check_title.py 逐帧交叉检查所有 8160 个时间点与样式选择，另查 270 个透明层的 CRC、尺寸、位置和字形相关度。详见 title.log。

test_check.py 只取既有阶段一渲染图。用内存中的文件索引重复引用同一原图来测试重复帧和近冻结，跳过若干索引测试缺片，交换现有年份图确认报警，不另生成片源。结果见 tests.log。layout-mismatch/ 为故意用新字号测试旧图的阳性对照，smoke/ 用正确旧字号复查。test01/ 是首轮实图抽查，测试静帧未覆盖绝大部分帧号，pending 与连续序列验收分开解释。
