# 从零米到月亮 · 剪辑台

[English guide](#english-guide)

解压整个 [feast-moon.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/feast-moon.zip)，用 Blender 5.3.1 打开顶层的 `edit.blend`。保留同级的 `media/` 和 `feature/` 目录。项目使用相对路径，不需要联网或启用脚本。把鼠标移到下方的时间线，按 **Home** 看全片，**Shift + ←** 回片头，**空格** 播放或暂停。项目停在第 286 帧的波兰商场。

## 先听，后剪

- 在时间线跳到第 **1,345** 帧，听肯德基段的开头。接着试试 **1,681** 和 **2,017** 帧，分别进入麦当劳和两家混合的路线。三个段落都能在[在线版](https://boulea7.github.io/one-way-feast/?view=moon&t=56)跳到画面上那家店。
- 关掉 05，只开 01。跳到第 **3,896** 帧，听早餐卡入托盘。午餐和晚餐分别在 **3,928** 与 **3,960** 帧升起。再试试只开 02，听三次卡榫之间的配乐。
- 打开 05 前，先关闭 01–04。切换成英文时先关 07，再开 08。导出默认为 3840 × 2160、24 fps、4,320 帧。输出路径是工程旁边的 `renders/`。

| 轨道 | 初始 | 内容 |
|---|---|---|
| 10 · 09 | 关 | 英文、中文原生文字条，各 43 条，可独立修改 |
| 08 · 07 | 只开 07 | 英文、中文透明字幕原画，各 43 张 |
| 06 | 开 | 十二段无声 4K 画面，含地图标记、数字和片尾 |
| 05 | 开 | 普通话全混音 |
| 04 | 关 | 配乐与拟音全混音 |
| 03 | 关 | 33 个可单独移动的普通话旁白片段，含句间停顿 |
| 02 | 关 | 原创配乐《月亮邮差》 |
| 01 | 关 | 纸张、车轮、海浪、齿轮与钟声等拟音 |

改字时，只打开 09 或 10。选中字幕，按 **N** 在侧栏改文本。原生文字使用 Blender 字体，行宽和字形会与 07、08 不同。声音选 05、04，或用 01–03 重新混音。分轨相加前先降低音量，两条全混音各有单独的动态处理。

## 更换一个镜头

06 的底片是从双音轨母版直接复制的视频流，十二段共享 `media/picture.mp4`。要改折纸飞机，可在 `origami/shot.blend` 中改模型，另存一个副本，渲染该场景第 1–288 帧，放到总片第 1,057–1,344 帧。这样能在时间线上先看运动。需要恢复数字、署名等图层时，按 [README](README.md) 的步骤重新合成。画面切点和章节标记不同，飞越地球的一段里有三章。

## English guide

Unzip the whole archive, then open `edit.blend` in Blender 5.3.1. Keep `media/` and `feature/` beside the edit. Place the cursor over the timeline and press **Home** to frame the edit, **Shift + Left** to return to frame 1 and **Space** to play. It opens on frame 286. Playback speed depends on local 4K decoding. Renders go to `//renders/`.

- Mute channel 07 and enable 08 for English. For editable text use 09 (Chinese) or 10 (English), select a strip and press **N**. Enable just one caption channel.
- Choose 05 for the Mandarin mix or 04 for music and effects. Mute both before remixing effects, score and narration on 01, 02 and 03. Start with low levels.
- The twelve cuts on 06 share a video-only 4K stream copied from the clean master. Route graphics and credits are baked in. The [scene table](README.md) lists the original frame ranges.
- Try frames 1,345, 1,681 and 2,017 for the KFC, McDonald’s and combined journeys. At 3,896, 3,928 and 3,960, listen to the three meals locking into the clock.
