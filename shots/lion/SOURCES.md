# 狮子山两镜 · 阶段一

使用项目 HK80 局部米制坐标，原点 E835000 N817000。主场景只在 `shot == "lion"` 时引入此模块。镜头共用城市、海水、港湾、光位、能见度及曝光，狮子山模块自身只构造西肩地表、岩块、草灌与机位。

## 地形与年代

- 主峰和西端狮头分开定位。[地政总署 2026 年地理资料表第 9 节](https://www.landsd.gov.hk/doc/en/Pamphlet/hk_geographic_data_sheet.pdf)列狮子山约 495 mPD。主峰由 `assets/terrain/rows.csv` 的 `terrain_14` 统一登记。5 米原始格网在局部 (2320–2330,6760) 测得最高值 494 mPD。西端狮头控制点 (2080,6675,490) 约在主峰以西 245 米，WGS84 经度 114.1847575、纬度 22.3521899。此处保留实测网格，未另造 495 米的狮头。
- 资料来自香港特别行政区政府地政总署测绘处，经 DATA.GOV.HK 提供的 [Digital Terrain Model，5 米方格](https://data.gov.hk/en-data/dataset/hk-landsd-openmap-5m-grid-dtm/resource/620c4f4f-eac4-472f-9074-dffa2ad596fd)。资料与副本的知识产权归香港特别行政区政府及有关机构所有。按照 [DATA.GOV.HK 条款](https://data.gov.hk/en/terms-and-conditions)署名、保留权利及责任说明，[规格](https://www.landsd.gov.hk/en/spatial-data/open-data/kf_dtm.html)给出 90% 置信度下 ±5 米精度。原始地表基于现代航照，历史山坡和植被高度有误差。共用文件和原始下载见 [地形组记录](../../assets/terrain/SOURCES.md)。
- [渔农自然护理署狮子山郊野公园资料](https://www.afcd.gov.hk/english/country/cou_vis/cou_vis_cou/cou_vis_cou_lr/cou_vis_cou_lr.html)记录山脊东西向、西侧有陡崖、狮头朝西，说明日占期间和战后初期树木大量损失、1947 年起恢复林地。[土力工程处香港地质资料](https://hkss.cedd.gov.hk/hkss/en/publications-and-resources/educational-materials/hong-kong-geology/chapter-9/index.html)用于理解花岗岩节理、片状剥落和岩塔。此两网页仅作事实核对，未复制其照片。
- 近景窗口为 x=1840–2410，y=6480–6900。主地形在窗口内下移，边缘留埋入式接缝。局部曲面以原 5 米格为依据，保留窗口内部 7,875 个原始点。局部加密至 0.25 米是插值和外观细分，未增加测量精度。凸岩、裂隙、丛草位置和林冠为估计。1945 年保留草与零星低灌。1947 年后用年份驱动灌木覆盖率及尺度，58 年达到完整示意值。这段曲线没有逐年植被清查支持。真实林木的细节留待后续阶段。
- 启德、九龙、维港和港岛地标一律取共用模型。片中不另放现代登山标志、护栏、输电设施或塔架。气象效果由主场景统一控制。

## 参考照片与机位

无原始视频。照片只在 `data/lion/` 作内部对照，不用作纹理，不随影片或公开成果分发。参考图对应年份、作者、地址和本地文件见 [refs.csv](refs.csv)。

1. [1947 年狮子山望启德](https://gwulo.com/media/28218)，照片来源标注 Sparky the Neon Cat / Flickr，Klaus 提交至 Gwulo。640 × 376 的网页缩略图比目标年晚两年，保留作项目内部核对，未取得对外再利用的授权。[Gwulo 使用说明](https://gwulo.com/node/9959)要求外部出版前向权利方核实。利用 [启德组](../../assets/kaitak/model.py) 从 1947 年地政地图 HD28 量得的两跑道端点，读图四点 (286,284)、(161,208)、(580,240)、(113,224)，在三个山脊候选点拟合。西段 (2135,6675,493) 角度较近，水平传感器 36 毫米时焦距约 52.55 毫米，方位 148.61°、俯 7.03°。坐标分量均方根误差 6.17 像素，见 [fit_1947.json](fit_1947.json)。因远景覆盖、缩略图及圆端定位，不能唯一确定拍摄位置。
2. Nhk9 [2019 年由狮子山顶望九龙](https://commons.wikimedia.org/wiki/File:Kowloon_Peninsula_from_Lion_Rock_Summit.jpg)与[崖缘照片](https://commons.wikimedia.org/wiki/File:Lion_Rock_Cliff.jpg)均为 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。以 720 × 405 图片上 28 个港岛山脊控制点及环球贸易广场横坐标，结合 5 米地形和 [九龙组](../../assets/kowloon/rows.csv)的 ICC 坐标拟合。主峰附近 (2325,6760,496) 的估算焦距 31.99 毫米，方位 192.96°、俯 6.01°。山脊纵坐标均方根误差为 1.23 像素，ICC 横向偏差 1.47 像素，见 [fit.json](fit.json)。这张照片早于目标年七年，覆盖九龙半岛、港岛山脊和维港，不能核验其后新建筑。
3. Fredlyfish4 的 [2013 年西侧狮子头](https://commons.wikimedia.org/wiki/File:Lion_Rock_from_west.JPG)与[启德原址](https://commons.wikimedia.org/wiki/File:Site_of_Kai_Tak_Airport_from_Lion_Rock.JPG)按 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 署名。用于核对岩体、灌丛及机场旧址，现代植物不外推到战时。Commons 图片仅缩小和 JPEG 转码，权利保留。
4. 另查阅的 Commons 候选图只作选片，作者与许可见 `data/lion/commons_*.json`。Pop & Zebra [2018 年的启德方向照片](https://unsplash.com/photos/aerial-photography-of-city-CrYbjiaiJtY)依 [Unsplash 许可](https://unsplash.com/license)作内部能见度参考，未用作标定。

## 前三轮两镜共用的飞越

按归一化进度 u 设置 s=u+0.42u(1−u)。西北侧起点为 (2010,6776,524)，终点在西侧山肩上方 (2064,6697,502)。两镜同用 `eye=start+s·(54,−79,−22)`，目标点由视点加 (43.4120,−246.2019,−57.7170) 得到，方位 170°，俯 13°，水平 36 毫米传感器、焦距 23.2 毫米。两组照片是静态地面视点，飞行轨迹为构图设计。为将两张照片中心相隔约 44° 的内容连同前景岩崖放进同一幅画面，扩大了视角并向下俯拍。视点从北侧飞近西端山肩，前景给出西端岩顶、岩壁和坡面。面向九龙的视角与从九龙仰望整座伏狮的视角相反，无法同时看见完整的南侧轮廓。时长按镜表分别 6 和 7 秒，路径相同、实际速度随片段时长变化。

[projection.json](projection.json) 列出五个位置的坐标、归一化画面投影和仰俯关系。61 个采样进度中，两年代的相机参数逐项相同。狮头顶部的横坐标约为画宽 21%，启德两条旧跑道的四端落在画宽 7%–43%、自上而下 43%–52% 处。启德四端对原始地形在 y>6000 区域的视线净空最小约 5 米。Blender 按每个年代 61 × 4 次射线实测，244 条均避开近景模型。此检查覆盖局部山体、灌木和岩块，不含城市、远景或大气。2026 年使用相同坐标进行几何复核，场景中没有新建旧跑道。

## 复建

先由地形组产生 `assets/terrain/original5.npy`，启德模型、主场景程序和 Python 环境由各自模块提供。下列步骤在计算节点运行，最后一步只建模与检查，不出图。

```bash
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/lion/references.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/lion/calibrate.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/lion/prepare.py'
./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/lion/check.py'
./gpu run -g 'export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; blender -b --factory-startup -t 8 --python-exit-code 1 -P shots/lion/validate.py'
```

`prepare.py` 生成 [surface.npz](surface.npz)。Blender 运行时只读该文件、[model.py](model.py)、[weathered.py](weathered.py) 和项目公共模块，不需要参考照片、SciPy 或互联网。版本、网格面数和射线结果见 [validation.json](validation.json)。正式对照由主场景统一渲染。

## 主场景联调记录

`./gpu run 'OPENBLAS_NUM_THREADS=1 .venv/bin/python shots/lion/inspect_stills.py 1'` 复查首轮六帧元数据，并用主程序已有的 JPEG 合成内部检查表。脚本不生成任何新镜头。第二轮只需将末尾参数改为 2。六帧分别为 361、541、720 和 5041、5251、5460。表格保存在 `data/lion/review_rNN.jpg`，成对测量在本目录 `measurements_rNN.json`。

**R01**　1945 年三个取样点都能从山肩上方看到左上方的旧机场、九龙市区与海面。和 1947 年照片相比，成片视角向右涵盖的范围更宽，左侧斜向跑道较清楚，横跨的另一条跑道和周边村田偏弱。2026 年三个取样点中，城市已接近山脚，右侧可见环球贸易广场和港岛山脊，较 2019 年手持视点更高、面向更东。前景岩顶随飞近下移，与历史画面相同。岩块过方，迎光端尤明显。小石分布也较零散，复绿后的灌木偏颗粒化。首尾两对机位差为零，541 和 5251 摄影位置相差 1.96 厘米，源于 360 帧和 420 帧时长各自取最接近中间的整帧。比较同一连续进度时，位置与视轴无差异。

**R02 的修改**　保留相同机位和测量曲面。当轮次不低于 2 时，[weathered.py](weathered.py)以数组倾斜节理面裁切近景岩块，使轮廓不再规整，并加入细小裂纹、减少碎石、扩展山肩上灌丛的冠幅。第一轮模型仍可用 `--round 1` 复查。两轮 Blender 局部网格都通过检查，含局部地表的面数从首轮 152,113 和 244,533 调整为 155,691 和 245,211。

**R02、R03 的复查**　第二轮两期共有六张主程序静帧，岩体轮廓较首轮自然，1945 年左上方两条交叉跑道更清楚。第二轮迎光岩面的深色材质在 5251 和 5460 帧局部形成网格状锯齿。第三轮撤去这层分面深色，只保留真实凹陷和节点纹理，三对图中的裂缝较连续，构图和近景高度未变。受 5 米地形和估计灌木形状限制，岩顶细部和林冠仍可见模型化的纹理。1945 年旧机场和城区间的田地、村落较 1947 年老照片简略。

**R04 的上升机位**　前三轮全程可见跑道，狮头一直处于左下。导演另设从北侧上升到山肩上方的方案，使用相同 s，视点 (2033,6795,480)+s·(28,−98,27)，方位 166°，俯角由 8° 增至 13°，水平等效焦距 24.5 毫米。西端狮头控制点从画宽 41%、自上而下 23% 移至画宽 19%、自上而下 95%。近景岩崖和灌木挡住开头的旧机场，进度一半时四端露出三个，约四分之三时四个全露出。61 个进度点投向旧跑道四端，115/244 条视线不被近景遮挡。ICC 在右侧画幅外。详见 [projection_r04.json](projection_r04.json) 和 [validation.json](validation.json)。本轮同时加入局部树冠分枝，1945 年和 2026 年的局部总面数为 164,811 和 758,331。现代近景超过 25 万面建议目标，成本和效果按整镜衡量。

**R04 实际静帧**　[三对机位的测量记录](measurements_r04.json)显示，首尾两对机位的实测差为零。中段 541 和 5251 因整数帧取样进度有别，相差 2.10 厘米。开头西端岩顶越过远山轮廓，山下城区在右侧，1945 年稀草地与 2026 年复绿的对比也最明显。中段可见岩缘和港岛山脊。结尾岩顶离开画面中心，1945 年左侧清晰露出两条交叉跑道，符合 1947 年飞机场照片中的形态。2026 年对应区域密集住宅升起，西九龙最西的高楼不在取景范围。若优先表现越岭，推荐本轮。2026 年的灌木仍带圆团感，1945 年的山下田地和村落仍偏少。此两项作为后续完善项。
