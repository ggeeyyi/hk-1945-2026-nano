# 协作约定

按 PROMPT.md 的分工要求，在首次派工前定下以下约定。阶段零只检查环境，不制作影片镜头。下文阶段一机位表记录实拍拟合与选定机位的差别。

- 统一采用香港 1980 方格网（EPSG:2326），平面原点取 E 835000、N 817000。X 向东、Y 向北、Z 向上，1 Blender 单位为 1 米。Z 按香港主水平基准，水面高程由共用海水模块指定，其他高程先统一基准。
- 帧号 `f=1…8160`，秒数 `t=(f-1)/60`，子帧也用此式。全片只读同一时间模块给出的浮点 `year=1945+81*clamp((t-18)/60,0,1)`，年份标签取整年。太阳以正北为 0°，向东为正，按 (秒、方位角、高度角) 控制点 (0,85,2)、(12,96,10)、(46,180,70)、(78,257,19)、(107,272,3)、(114,275,0)、(121,278,-6)、(136,285,-16) 分别作保形三次插值。此为全片共享的艺术光位，后续统一校准。快门 180°，随机种子固定，帧不能依赖之前的运行状态。
- `vendor/` 放第三方软件，`tools/` 放共用脚本，`stage0/` 放环境证据。后续原始数据放 `data/`，资产放 `assets/<区域或类别>/`，镜头放 `shots/<镜头>/`，对照图按 `<镜头>_rNN_fNNNN.png` 和对应小图保存。正式帧放 `frames/`，成片放 `film/`。每人只写明确分配的目录。主场景、timeline.csv、CONVENTIONS.md、STATE.md 和总报告由主 agent 维护。
- 资产交付可从主场景直接引用的 .blend 集合或构建模块、数据和固定机位的 Cycles 对照图，注明单位、时序、来源和局限。阶段零的交接仅需配置、检查输出和测试证据。
- 全片由主场景统一提供色彩、天空大气和海水。Cycles CUDA、GPU OpenImageDenoise、GPU 合成、AgX、AgX - Medium High Contrast、曝光 0 EV、Gamma 1。共用大气按能见度控制湿霾，共用水面按区域调浑浊度和颜色（东部蓝绿，港内与西部灰绿），各镜头不另设世界或水面。阶段零的空场景只用测试世界背景，无影片资产。

## 阶段一接口（2026-12-14）

重新读项目 AGENTS.md 与 PROMPT.md 后执行。仅阶段一。所有人只写自己获分配的目录，不再派人，不开关节点，不改公共文件。计算、网络下载、Python、批量操作仅走 ./gpu run 或 ./gpu bg，GPU 任务均 -g，Blender -t 8。每个子任务同时最多 3 CPU 线程，设 OPENBLAS_NUM_THREADS=1，禁止重复下载。主 agent 提供 .venv/bin/python（numpy scipy pandas shapely pyproj requests beautifulsoup4 pillow rasterio osmium pyogrio geopandas）。原始资料仅存 data/<任务名>/，代码、加工数据和证据放 assets/<任务名>/ 或 shots/<任务名>/。地形由 terrain 负责，osm 负责统一的香港 OSM PBF，age 负责年份和楼高。资料先核许可，记录链接和条款；真实照片仅在 data/ 下用于内部对照，不随成果分发。每项提供相对路径可复现的脚本、SOURCES.md（出处、许可、估计、局限和复建命令）和 rows.csv。CSV UTF-8 标题为 id,name,start,end,height,grade,source,lon,lat,notes。id 带目录前缀，start/end 落成/拆除的实际年份（无拆除留空，估计写“估计1950”之类），height 米，无法核实必须在 notes 明示。可用多个直接来源以空格分隔。渲染阶段一的调度、主场景和对照图由主 agent 统一执行，模型作者只测试模块，不重复渲图。已核实无 refs/ 视频。
 
### 模型与镜头构建
每个模块在自己目录下写 model.py，主脚本从项目根动态载入后调用 build(ctx)，Blender 4.5 内只有标准库、bpy、mathutils 与 numpy 可用，禁止依赖场景状态。ctx.year 为浮点，ctx.shot 取 peak/lion/saikung/ngong/tsing/taio/tst，ctx.u 为本镜头归一化进度 0..1，ctx.frame、ctx.night、ctx.round、ctx.sea（1.25 m）。ctx.xy(lon,lat) 返回约定坐标的 (x,y)，ctx.z(x,y) 返回当前地形高程。ctx.visible(start,end=None) 按 start<=year<end；各自负责年代筛选。所有位置用本项目局部米制坐标，别二次减原点。每个镜头模块另提供 camera(ctx) 返回 (eye_xyz, target_xyz, lens_mm) 水平 36 mm 传感器，成对镜头只按 ctx.u 计算，运动轨迹完全相同。各地点模型需要时暴露 terrain(ctx, x, y, z) 用 numpy 数组返回修正后的 z，可在地形上开洞或削平台；请提前沟通范围。主程序负责基础地形、大气、水、城市、年份、镜头调用，若本地点需单独地形请联系。地标模块统一用于 peak/lion/tst。自带相对坐标可以在 build 中变换。
 
主程序提供以下即时几何方法，全部自动合批（无返回值），mat 为 sRGB 十六进制字符串 '#aabbcc'，或如下预设键名 stone/concrete/cream/roof/brick/metal/glass/dark/green/gold/white/light/window（最后两者用于灯光与窗户），亦可传 bpy 材质。可以自行用 bpy 创建复杂模型，勿逐物体调用耗时 ops。ctx.box(name, center_xyz, size_xyz, mat, rot=0) 绕 Z 弧度，ctx.cyl(name, a_xyz, b_xyz, radius, mat, n=12, r2=None) 圆柱或截锥，ctx.mesh(name, verts, faces, mat) 顶点为 (x,y,z)，面为索引列表，ctx.poly(name, xy_list, z0, z1, mat) 拉伸无孔简单多边形，ctx.sphere(name, center_xyz, radii_xyz, mat, n=12) 椭球，ctx.line(name, pts_xyz, radius, mat, n=6) 管线。优先保留轮廓特征、比例、相对位置和主机位可见结构。阶段一简单材质，必要倒角等由通用着色统一补。单个地点尽量不超 25 万面；控制开销。每项模型另交实测经纬度、参考图与相机说明以登记。
 
参考照片交接由镜头作者提供 assets/peakref/ 或 shots/<任务>/refs.csv，标题为 year,title,url,path,notes；path 是从根开始的 data/... 本地对照 JPEG，不要大图，建议 720px 宽；来源要可追溯，注明与目标年的差异。主 agent 处理并排内部检查和汇总。对照照片绝不可放进场景或交付包。

## 阶段一选定机位和轨迹

2026-12-14。没有用户参考视频。照片限定地形、视线、主体大小和遮挡，运动由本片设计。以下优先于分区早期建议值，精确的 33 个样本见 [cameras.csv](stage1/cameras.csv)。位置是本文开头的局部 XYZ，单位米。水平片门 36 mm，镜头焦距单位 mm。方位从格网北顺时针，仰角向上为正。每镜第一帧到末帧以 u 从 0 到 1 线性映射，包含端点，q=u+0.42u(1−u)。配对镜头时长不同，按同一 u 复用同一个函数。

| 镜头和使用帧 | 实拍反推 | 选定机位和运动 |
|---|---|---|
| 西贡 1–360、5461–5940，r02 | [2016 海上照片](shots/saikung/SOURCES.md)以岩岬和堤脚拟合 (22251.7,7289.2,5.62)，306.6°，仰 1.83°，35.21 mm | (22121−29u,7369+23u,5.62)，309°，仰 3°，30 mm。前移至离崖更近的海面，全程 37.01 m。1945 用旧图校岸，两次用同样的岩柱和镜头。 |
| 狮子山 361–720、5041–5460，r04 | [1947 跑道和 2019 山脊](shots/lion/SOURCES.md)分别约 148.61°、52.55 mm 和 192.96°、31.99 mm，前者西段、后者主峰，山脊观测点不同 | (2033+28q,6795−98q,480+27q)，166°，俯 8+5q 度，24.5 mm。用西北侧上升轨迹，让岩顶先越过远山，随后揭开九龙湾。初选的下降轨迹只留在 r01–03 中。 |
| 卢吉道 721–5040，r05 | [2015 八个屋顶与 2026 GPS](assets/peakref/camera.json)。约束平面位置后，2015 对应 399.26 mPD、58.21°、俯 11.79°、26.08 mm，误差约 2.36 px。2026 原照视轴 46.84°，约 24.66 mm。两者均是拟合值 | (−1830.420,−1521.283,417.5)，58.2°，俯 12.1°，25.8 mm。地形近点约 412 mPD。旧建议 610 m 和中间试验 444 m 已弃用。第二幕全程锁定，无推拉。 |
| 昂坪 5941–6420，r03 | [2006 照片](shots/ngong/SOURCES.md)用等效 86 mm、佛像高度与图高估算原距离约 873 m，沿索道位置不唯一 | 135 mm。以 (−26795.32,−3182.45,490.72) 为中点，位移为模型的 rope(350+24.96(u−0.5))−rope(350)，瞄准 (−26801.5,−4178.76,495.2)。沿索方向 24.96 m，升约 1.91 m。首两轮 192 mm。 |
| 青马 6421–6840，r03 | [2011 照片](shots/tsing/SOURCES.md)取八个控制点，约 (−8624,7299.3,86.9)，214.78°，俯 1.85°，25.51 mm，重投影误差 1.25 px | (−8606,7245,142+28u)，218°，俯 6.8°，22.5 mm。升起后可看到马湾楼顶外更远的岸线。 |
| 大澳 6841–7260，r02 | [新基桥 2022 实拍](shots/taio/SOURCES.md)按 EXIF 及 16 个山脊点求方向，4∶3 照片等效 26 mm 换水平片门 27.04 mm | (−30986.281,−3987.356,6.2)+4.2u·(−sin35°,cos35°,0)，向 323.5°，俯约 2°，27.04 mm。 |
| 尖沙咀 7261–8160，r04 | [钟楼、轮渡和中环](shots/tst/SOURCES.md)依首帧钟楼与海旁、末帧 2016 年全景 24 mm 和中银、国金两塔位置校准 | 全程 24 mm。令 a=min(1,u/0.92)，p=a²(3−2a)。眼位 (489−124p,269−238p,25.8+17.2p³)，方位 192.25+13.43p 度，仰角 2+1.8p−5sin²(πp) 度。末约 1.2 秒停机，船随时间独立移动。 |

### 时间和构建约定

- [timing.py](tools/stage1/timing.py)管理年份、日照和镜头。年界选到达该年的第一帧，首末停留取中点。由帧求得的年份保留小数，字幕和静帧岸线使用当时整年。单独指定年份时，山顶的几何使用给定年份，太阳取对应帧。启德停航的分界为 1998+186/365。
- [render.py](tools/stage1/render.py)从数据重新生成场景，年份保存在场景自定义属性 year。每个 .blend 是已求值的静态快照，改年份时重跑构建。不得手改快照作为上游数据。选定轮次在 [selection.py](tools/stage1/selection.py)，数据和镜头接口详见 [重建说明](stage1/REBUILD.md)。
- 海面统一 1.25 mPD，正北方位、同一太阳曲线、同一世界和色彩配置。体量测试使用 [look.py](tools/stage1/look.py) 的距离雾、区域水色、GPU Defocus 和轻量 Fog Glow。8,160 帧均按 60 fps 定义，当前只交静帧。成片的时序、动态细节和逐帧一致性待下阶段验证。

## 阶段二及三协作接口（2026-12-14 15:56 UTC）

先读新 AGENTS.md，PROMPT.md，issue.md 和本节。阶段二完成后自动进入三。主 agent 独占开关节点、总场景、issue.md、总表、STATE 与 REPORT，分工人只写各自目录，向主 agent 报告发现的每个问题（含已修的）。勿再派人，禁止上传。已装共享 .venv。计算、下载、安装、解压、批处理、Python 全走 ./gpu，Blender -t 8，必须用 GPU 的任务加 -g，不设可见设备。每人同时一条命令，普通 Python 限 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1，-B 不写外部缓存。所有渲染均由主程序统一提交，子任务只做无渲染构建和资料、检查，有需要先告诉我。只看少量 JPEG，限制会话图片。只读 stage1 及其历史代码和资产，包括 shots、assets。新模型和辅助程序只写 stage2/<分工名>/，可导入旧模块复用。写清改动和验证。第一版以 5–8 分钟内集成为目标。每人将本地模块试建通过后及时汇报，未听到修改请求前固定接口及文件。

工具目录 tools/film/，项目根和该目录在 sys.path 首位，保留 geometry、timing、look 原有接口。各分区以 from stage2.<名> import film 载入，Python namespace 目录。Context 与阶段一相同，另有 ctx.revision（1 起，视觉改稿），ctx.round=6，ctx.preview（低采样序列），ctx.shot、ctx.frame、ctx.u、ctx.year、ctx.az、ctx.alt、ctx.night、ctx.sea=1.25、ctx.eye、ctx.target、ctx.lens、ctx.visibility、ctx.haze、ctx.stats。眼位沿用选定镜头。世界、全港地形、海面、灯光基调、曝光、标题、合成、批处理、渲染由总程序管理。颜色十六进制 sRGB，方位从格网北顺时针。禁止为分镜重设世界、另建大水面或改变曝光。
 
每个镜头只初始化一次，随后每帧更新。模型在自身首次调用时建立未来可以用到的结构，不能假设从第一帧开始。外景为固定年代，只有 peak 序列会走过 82 年。ctx.on_frame(fn) 注册 fn(ctx) 回调，所有模型初始化后第一帧及其后每张都会调用（回调中不可再注册回调）。当次 ctx.frame 是整数，光位、相机、年份和 u 已更新。任何依赖时间的材质、几何用直接解析值更新，禁止使用帧间有记忆的模拟或每帧重建场景。动态船只/车厢等请独立出物体或空父级，使用 ctx.key_object(ob, fn) 预生成对象级关键帧，fn(f) 输入真实绝对帧号（当前镜头第一至最后），返回 (世界或父级下的位置三元组,XYZ欧拉弧度三元组,缩放三元组)。基础状态应确定，不得依赖任务起帧。ctx.mesh、box 等无返回值，ctx.flush('组名') 将提交并清空之前合批的部件，阶段二返回新物体列表。可使用 geometry.direct、geometry.link。由主程序为大部分普通小型硬表面追加几何倒角，地标另行处理。材质公共入口 look.material(ctx,key)，look.atmosphere(ctx,g,principled) 负责统一距离雾。保留 C 楼、通用实体、海水、地表四类入口。所有组件仅使用 4.5.17 原生接口，禁止查找项目外文件。

### 阶段二机位与分段补充

青马第二版把眼位设为 (−8606,7245,112+18u)，朝 218°，俯 4.5°，22.5 mm，以露出远塔塔顶。昂坪不改机位，缆索估计弧垂调至 37.31 m。山顶从 721 起固定 180 帧一个构建区间，镜头外景按整段预备运动曲线。渲染端点仍以命令行传入的首尾（含两端）为准。场景只按绝对时间求值。年度字幕来自同一 Noto Sans CJK SC，透明字层只在 GPU 合成器末端叠入。1280 基准字号 18，年号距左约 50、基线距底 41，有地名时年号上移 25。正式版只换分辨率与采样预算，不换曝光、时钟或物理快门。

## 阶段三交付和检查，17:01 UTC

沿用上述规则。计算节点已在，按本轮指定任务各自只能写 stage3/<分工名>/，不再派人、不启动渲染、不用 GPU 或联网、不看任何图片。一次一个命令。只读项目内指定脚本和结果，计算用 ./gpu run 配合 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B。由我统一构建 film.blend、改根脚本并提交 64 个基准帧。输出 stage3/bench/NNNN.{png,json,jpg}，单帧参数沿用当前 tools/film/engine.py JSON，附加状态只供核对。8 个后台进程每 0.5 秒采集 nvidia-smi，stage3/gpu/ 纳秒起时-卡号.csv，格式同 stage2/gpu/，仅用于 64 帧。其他检查分目录监测。正式 frames 和 film 不写帧或提交。各人发现问题告诉我，由我登记。复核时只交付和本次任务有关的必要材料。

### 阶段三追加修订 17:05 UTC

按指示，阶段二追加 F-12 至 F-17 必须现在修。仅为这轮修订允许按指定目录写新模型，旧 stage2/ 各模块保留，统一时我选新版接入。新目录 stage3/某名/film.py 相对导入时旧资产引用必须指向原路径。遵守原坐标、投影、年份、摄影机、光线、海水、旧资产、质量和性能限制。只对明确分配工作，不得自行渲染、改公用脚本或阶段二文件。必要时用 ./gpu run 在计算节点以 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 运行 blender -b --factory-startup -t 4 --python-exit-code 1 做无 GPU 试建。独立审查仍由不同人员执行。主程序将在 --revision 4 使用指定模型，测试定稿后复验实际基准。标明估计。各自汇报实际问题、改动与验收。

### 最终版本

时间、物理快门、气氛、暖冷、胶片曲线及镜头轨迹保持不变。revision 4 仅对前五镜的模型和材质升级。两次狮子山和两次西贡通过 stage3 同名模块建立，山顶依次接入 stage3/urban、cladding、streets、landmarks。对角度、街道、改造材质的限制见 stage3/REVIEW.md。后四镜构建逻辑和数据沿用第三轮。完整制作使用第四版脚本和冻结清单，不能将阶段二的成片小样复制进正式帧目录。按绝对帧加载重建，便于在分配到的不同显卡上重试同一段。提交与复核入口见 stage3/README.md。
