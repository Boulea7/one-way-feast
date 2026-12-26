# 单程食旅 · 84 秒制作手记

[横版正片](https://boulea7.github.io/one-way-feast/?view=film)　[竖屏预告](https://boulea7.github.io/one-way-feast/?view=vertical)　[九个建模工程](../SCENES.md)　[剪辑时间线](../timeline/)　[原声](../SOUND.md)

第一镜贴着芝麻飞过，最后一镜从地球表面一路拉到餐桌。中间的尺度变化服务于一个问题，怎样把「每家店都去一次」变成能算、能复查的一条线？

## 分镜

| 时间 | 画面与动作 | 对应声音 |
|---|---|---|
| 00–07 | [微距](../prologue/)从芝麻拉开，面包、芝士和肉饼分层落下。炸鸡桶在另一焦平面。 | 食材着地、面包回弹，第一句提出问题。 |
| 07–14 | [两个转台](../food/)让位给财报总数，再移向夏威夷与美国本土之间的海面。 | 数字落定后留一次换气。 |
| 14–24 | [三座岛](../bridges/)代表现实路网的三个尽头。车走过的桥亮起，重走的一段由金变红。 | 车轮前后碾过桥缝。 |
| 24–32 | 四束粒子汇成地球。动画开始的粒子用于表达来源，收束后的每个点取自坐标表。 | 翻页声衔接原始候选数与筛选后的样本数。 |
| 32–44 | [地球](../globe/)旋转，镜头从北美退到远轨。左侧分别画出最短弧和一条开放路径。 | 第 32 秒弦乐接过开场动机。 |
| 44–54 | [冰岛地形](../iceland/)上出现八个落点，依次从 Selfoss 前往 Reykjanesbær。 | 八个玻璃音，每秒到一站。 |
| 54–66 | 镜头沿孟加拉湾、美国东海岸和欧洲移动，三组数字各有四秒。 | 钢琴、玻璃音，最后两者交织。 |
| 66–74 | [跨越太平洋](../pacific/)，先看最长一段，再比较整条合并路线和可证明的距离下界。 | 气流掠过立体声场。 |
| 74–80 | [地平线拉远](../finale/)，地球落在餐盘中央。按每天三家、全年无休折算年数。 | 最后一行台词结束，音乐独自停留。 |
| 80–84 | 项目地址、制作与数据来源。 | 主音 D 收尾，留出尾响。 |

## 视觉参考

- Eames 的 [Powers of Ten](https://eamesfoundation.org/work/powers-of-ten-and-the-relative-size-of-things-in-the-universe/) 启发了微距与轨道视角的呼应。这里把餐盘留到最后揭晓。
- Daniel Schiffer 的[食物拍摄幕后](https://www.youtube.com/watch?v=uL3SWSm97-I)提供了近景、食材动作和声音对齐的思路。片中两份餐点的网格、材质和动画均为本项目制作。
- Vox 的[世界地图投影解释](https://www.youtube.com/watch?v=kIID5FDi2JQ)启发了球面与平面图的分工。量距使用球面，印刷图采用摩尔威德等面积投影。
- NASA 的 [Black Marble](https://science.nasa.gov/svs/black-marble-2016/) 提供夜侧光点的明暗参考。本片亮点来自门店经纬度。地表以 Natural Earth 制作，没有拿城市夜光代替餐厅。
- Neil Halloran 的[数据纪录片](https://www.youtube.com/watch?v=DwKPFT-RioU)提供从单个标记退到总量、再回到个体的叙事参考。冰岛段只展示八家店，观众可在[挑战页](https://boulea7.github.io/one-way-feast/?view=game)亲手复算。

这些链接仅作灵感说明，没有剪入相应作品的画面、配乐或录音。

## 画面与数字的边界

三条路线按已收录的门店编号求解，站序在 [routes](../../data/routes/) 中。片中里程约到整数公里，旁白约到万公里。差距上限按未取整里程和保守下界计算后向上取整至 0.01 个百分点，专指这一快照的自由端点球面模型。冰岛八站有[穷举解](../../report/iceland.md)，全球解尚无最优性证明。

[三岔路](../../report/roads.md)的分支位置按演示需要安排。实际三个地区的交通依据列在文中。地球上的大圆弧为看清跨海段而向外抬高，冰岛地形高差放大 5.8 倍。密集处光点会重叠。署名及地图授权见 [NOTICE.txt](../../NOTICE.txt)。

## 从发行包重建

[下载](https://github.com/Boulea7/one-way-feast/releases/latest) `feast-blender.zip` 和 `feast-soundtrack.zip`，把两包合并解压到同一新目录。两份同名的 `NOTICE.txt` 内容相同。复建在 macOS 上使用 Blender 5.3.1、Python 3.13、Node、FFmpeg 和 FFprobe，编码器为 libx264。中文标题使用本机宋体，旁白和说明使用苹方。英数使用项目 npm 依赖内的 Space Grotesk 和 IBM Plex Mono。字体、光栅器和 GPU 不同会影响图像字节。

在项目根目录执行。生成完整 PNG 序列需几十 GB 可用空间。中断后可重新渲染指定镜头。改了素材或台词要重新合成受影响的帧。

```sh
art="$HOME/FeastRender"
python3.13 -m venv .venv
.venv/bin/python -m pip install -r studio/requirements.txt
(cd web && npm ci)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
py=.venv/bin/python
"$py" studio/render.py "$art" --check
"$py" studio/render.py "$art"
"$py" studio/film/mix.py --art "$art"
"$py" studio/film/edit.py --art "$art"
"$py" studio/film/captions.py
"$py" studio/film/encode.py theatrical "$art/one-way-feast-4k.mp4" --art "$art"
"$py" studio/film/encode.py clean "$art/one-way-feast-4k-clean.mp4" --art "$art"
"$py" studio/film/encode.py web "$art/film.mp4" --art "$art"
```

`edit.py --start 1056 --end 1296` 只合成冰岛段，帧号从 0 起，终点不含。正式合成会逐帧检查 4K 底片，缺一张就停。`--layout` 只供排版试样，输出目录与成片分开。剪辑表里的章节写入 MP4。双音轨版保留中文信息图，可切换普通话与配乐拟音，另有中英文字幕。网页版可通过原生播放器切换字幕。

## 重新生成声音

[配乐与拟音](../score/)用固定参数的本地程序合成。[旁白脚本](speak.py)使用 [Qwen3-TTS-12Hz-1.7B-CustomVoice 8-bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit/tree/41d3337e8b7f2843a75841595fc14e4b9a7a4b96) 的 Serena 预设音色。没有使用用户录音或克隆特定人物。发行包中有选用的七段原始音频，常规复建无需模型。

若需重新生成，在 Apple Silicon 的独立 Python 3.12 环境安装 `mlx-audio==0.6.12`、`mlx==0.33.0`、`soundfile==0.14.0`，将模型放在本地目录。用 `python studio/film/speak.py 模型目录 "$art/voice/alternate"` 生成备选录音。即使固定种子，生成时长也可能因版本和平台变化。[台词表](lines.json)中的时间是粗排，实际剪点以 [takes.json](takes.json) 的录音编号、目标秒、原始入点秒、出点秒、速度为准。试听句尾并修订 [中英字幕](subtitles.json) 后，运行 `mix.py --art "$art" --voice alternate`。

普通话成片以 48 kHz 制作。两条母带目标响度均为 −15.6 LUFS。混音时为语音预留中频空间，压低说话段的音乐，再将对白、音乐、音效一起做真峰值检查。

## 海报与成片检查

使用与剪辑相同的 4K 镜头，运行 `python studio/film/poster.py --art "$art" --output "$art/edit"`，得到海报 PNG、JPG 与网页封面。运行 `python studio/film/check.py "$art/one-way-feast-4k.mp4" --sheet "$art/edit/contact.jpg"` 可核对章节、画幅、帧数和音轨，提取接触印样。字幕可选版及网页版也可按文件名分别检查。三个[路线长镜头](../journeys/)有单独的摄像机和验收程序。
