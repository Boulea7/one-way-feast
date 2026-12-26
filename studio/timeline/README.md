# 单程食旅 · Blender 剪辑台

[下载完整工程](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-studio.zip) · [先看影片](https://boulea7.github.io/one-way-feast/?view=film) · [拍摄与混音说明](https://github.com/Boulea7/one-way-feast/tree/main/studio/film)

把 ZIP **全部解压到一个新文件夹**，用 Blender 5.3.1 打开 `edit.blend`。允许加载文件自带的界面布局，就会看到左侧导览、右侧预览和下方时间线。无需插件、联网或运行脚本。项目停在第 124 帧，先看清片头和字幕，再决定从哪里开始。

鼠标移到时间线上，按 **Home** 查看全部片段，**Shift + ←** 跳到开头，**空格** 播放或暂停。也可直接点击时间尺。主画面是 3840 × 2160、24 fps，共 2,016 帧。预览速度取决于电脑的 4K 解码能力，声音优先同步。默认导出路径为同一文件夹的 `renders/`。

## 从标题到片尾

先试着在第 44 秒预览冰岛。画面上金线连起商店，每秒一个玻璃音。关掉第 7 轨的眼睛图标，解说字幕消失，地名、站次和里程还在。再关掉第 5 轨、打开第 4 轨，听八个音符怎样经过立体声声场。

| 轨道 | 打开时 | 用途 |
|---|---|---|
| 07 中文字幕 | 开 | 26 张透明图，可移动、缩短、替换或隐藏。解说文稿另见 `media/zh-Hans.vtt`、`media/en.vtt`。 |
| 06 主画面 | 开 | 13 个剪辑片段，共用一条无声 4K 视频，留有左右调节余量。 |
| 05 原混音 | 开 | 普通话合成旁白、配乐和拟音，均已调好电平。 |
| 04 纯乐混音 | 关 | 只有配乐与拟音。 |
| 03 旁白 | 关 | 经剪辑和动态处理的普通话单声道。 |
| 02 配乐 | 关 | 立体声原创曲《子午线》。 |
| 01 拟音 | 关 | 食材、车轮、桥缝、翻页与气流声。 |

用时间线左侧的轨道开关切换。**05 和 04 只选一条**。要自己混音，先关闭这两条，再从较低的音量开始打开 01 至 03。分轨相加不会自动重建原片的旁白避让、均衡和限幅。

## 打开三维镜头

在 `scenes/` 单独打开任一工程，切换到相机视图，可拖动时间轴、移动灯光、调整物体材质或改变机位。每个文件可独立使用。表中时间采用片头起算的分秒，镜头切点处有时间标记。

| 时间 | 段落 | 三维文件或制作方法 |
|---|---|---|
| 00:00 | 芝麻、面包与炸鸡 | `02-prologue.blend` |
| 00:07 | 两个招牌的全球门店数 | `01-food.blend` 的两座餐点转台 |
| 00:10 附近 | 夏威夷与美国本土 | 球面投影。叠化中点附近在第 245 帧分段。 |
| 00:14 | 三条必经支路 | `03-bridges.blend` |
| 00:24 | 四份地图和门店点阵 | 程序生成粒子与正射地球 |
| 00:32 | 从北美转向东亚 | `04-globe.blend` |
| 00:44 | 冰岛八站 | `05-iceland.blend` |
| 00:54 | 肯德基 | `06-kfc.blend` |
| 00:58 | 麦当劳 | `07-mcd.blend` |
| 01:02 | 两家一起吃 | `04-globe.blend` |
| 01:06 | 跨越太平洋 | `08-pacific.blend` |
| 01:14 | 端上餐桌的地球 | `09-finale.blend` |
| 01:20 | 片尾 | 署名、数据许可与项目网址 |

三个品牌比较镜头的透视机位由 [cut.py](https://github.com/Boulea7/one-way-feast/blob/main/studio/globe/cut.py) 在渲染时设置。投影、数据图形和文字由[后期脚本](https://github.com/Boulea7/one-way-feast/tree/main/studio/film)生成。剪辑工程直接读取成片的 H.264 画面流，打包时没有重新编码。片中图表、标签及转场已经合成，解说字幕使用与横版相同的字形，淡入淡出由 Blender 关键帧控制。修改三维工程后需要重新渲染并替换相应画面。仅播放剪辑不会触发三维渲染。

需要移动工程时，请将整个解压目录一起移动，保留 `media/` 和 `scenes/` 的层次。可在解压根目录执行 `shasum -a 256 -c SHA256SUMS` 检验文件。

## 从仓库重新打包

剪辑台仅在制作时依赖 Python、Blender 5.3.1、FFmpeg、ffprobe 和 zstd。按影片制作说明备好场景、音轨、中文字体和 4K 双音轨版本。从仓库根目录执行以下命令。

```sh
nice -n 19 .venv/bin/python -B studio/timeline/package.py \
  --art "$HOME/.cache/one-way-feast/art" \
  --master .local/deliverables/one-way-feast-4k-clean.mp4
```

默认输出到 `~/.cache/one-way-feast/art/timeline/one-way-feast-studio.zip`。可用 `--output` 指定输出目录。每次构建保留独立工作目录与检查帧。程序逐个复制明确列出的素材，比较有声和无声文件中的视频流，移动工作目录后重开工程，检查各切点、声画分轨、字幕和相对路径。13 段各抽一帧与 FFmpeg 读出的画面比对，另验片头字幕开关和全片混音。打包前核查三份地球工程的门店表和路线指纹，并扫描各场景的本机路径。

## 数据与署名

球面连线用于比较访问顺序，门店有缺漏，不能用于导航。含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，合并数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。冰岛地形来自 [Náttúrufræðistofnun](https://www.natt.is/en/resources/open-data) 的 ÍslandsDEM 和 IS 50V，按 CC BY 4.0 署名，片中高差经过放大。完整署名与数据许可见包内 `NOTICE.txt` 和[项目仓库](https://github.com/Boulea7/one-way-feast)。公开展示地图时请保留署名。
