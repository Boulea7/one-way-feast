# 只差三十九米 · 39 Metres

[看短片](https://boulea7.github.io/one-way-feast/?view=ice) · [在地图上试五种规则](https://boulea7.github.io/one-way-feast/?view=roads) · [原声](https://github.com/Boulea7/one-way-feast/blob/v1.3.0/studio/score/ICE.md) · [English guide](#english-guide)

完整解压 `feast-ice.zip`，用 Blender 5.3.1 打开根目录的 **`edit.blend`**，保留文件里的布局。左侧是导览，右侧是预览，下方是时间线。请让 `media/` 和 `aurora/` 两个目录始终与它同行。预览剪辑无需联网、插件或脚本。

时间线停在第 59 帧。鼠标移到时间线上，按 **Home** 看全片，**Shift + ←** 回到开头，**空格** 播放或暂停。全片共 2,496 帧，24 fps，104 秒，3840 × 2160。能否实时播放取决于本机的 4K 解码能力。导出默认写入 `renders/`。

## 先听两次环岛

1. 跳到第 **769** 帧。四颗路钉先后闪光。再跳到第 **1,009** 帧。车朝同一方向又开了一次。第二次，乐器停下来让路钉自己响。
2. 关掉 05，打开 01，戴上耳机慢慢听。每一声金属响旁边，都藏着前轮和后轮的声音。第 32 秒和第 42 秒开始的两串音，间隔都是半秒。
3. 关掉 01，打开 02，听第 20 秒和第 50 秒。弦乐和拨弦按各自的次序演奏八家店。到地图里选[公路最短](https://boulea7.github.io/one-way-feast/?view=roads&rule=baseline)和[路段不重](https://boulea7.github.io/one-way-feast/?view=roads&rule=strict)可以逐个音对照。
4. 关掉 02。打开 04 听原声与拟音，或打开 05 听普通话版。两条混音只选一条。听分轨前先关掉两条混音。

## 时间线

| 轨道 | 初始 | 用途 |
|---|---|---|
| 10 | 关 | 英文字幕，31 条可编辑文字 |
| 09 | 关 | 中文字幕，31 条可编辑文字 |
| 08 | 关 | 英文字幕，31 张透明原画 |
| 07 | 开 | 中文字幕，31 张透明原画 |
| 06 | 开 | 七段画面，共用一条无声 4K 视频 |
| 05 | 开 | 普通话合成旁白、音乐和拟音的完整混音 |
| 04 | 关 | 音乐和拟音的完整混音 |
| 03 | 关 | 16 条录音剪成 31 段旁白，保留句间停顿 |
| 02 | 关 | 原创配乐《晨星下的八个音》 |
| 01 | 关 | 路钉、车轮、风雪、转盘、海浪和鸥鸣等拟音 |

**改字幕**时只开一条字幕轨。关掉 07，打开 09，选中要改的句子，鼠标悬停时间线上按 **N**，在侧栏里改字。英文改字用 10。文字轨使用 Blender 的字形，排版会与透明原画略有不同。

**换配音**时，关掉 04 和 05，先调小音量再打开 01 至 03。选中 03 里的目标片段，按 **H** 静音，再将自己的录音放进空轨。原始分轨相加会比完成的混音更响。更换后请重新调平音量。若只想调整某段路钉的声音，建议在 01 的音量上打关键帧。保留整条连续音轨能避免切点附近的短暂叠音。

**调镜头**前先另存副本。按住 Shift 连选画面、声音和字幕，按 **G** 移动。若要改变配乐与混音的位置，可以先在合适的停顿处按 **K** 切分。时间线上有十四个章节标记，以下是七段画面的起点。

| 时间 | 剪辑首帧 | 画面 | 三维工程与镜内帧号 |
|---|---:|---|---|
| 00:00 | 1 | 极光下的追车 | `frostcar/shot.blend` 1–288 |
| 00:12 | 289 | 冰面上听八站 | `icefield/shot.blend` 1–384 |
| 00:28 | 673 | 同一个弯开两次 | `looproad/shot.blend` 1–480 |
| 00:48 | 1,153 | 换个起点，路段不再重复 | `icefield/shot.blend` 385–768 |
| 01:04 | 1,537 | 绕过两处重复路口 | `looproad/shot.blend` 481–768 |
| 01:16 | 1,825 | 三条尽头路，两个端点 | `lastmetres/shot.blend` 1–384 |
| 01:32 | 2,209 | 海岸破晓 | `frostcar/shot.blend` 289–576 |

各份 `shot.blend` 中的摄影机、灯光与模型可以分别修改。06 轨复用了双音轨母版的 H.264 画面流，地名、图表和数字已合成。要把修改带入成片，请先重渲染并[重新合成](README.md)，再换掉对应片段。改变机位或动画后还需更新场景的标注投影和声音时点。

## English guide

Extract the whole archive and open **`edit.blend`** with its saved layout in Blender 5.3.1. Keep `media/` and `aurora/` next to it. No plugins, script execution or network access are required for playback. The edit opens at frame 59 and runs for 104 seconds at 24 fps in 3840 × 2160.

- Hover over the timeline. Press **Home** to fit all strips, **Shift + Left** to return to frame one and **Space** to play or pause.
- For English captions, turn off 07 and enable 08 for the artwork or 10 for editable text. Select a text strip and press **N** to change its wording. Use one subtitle lane at a time.
- Mute 05 and enable 04 for the music and effects mix. To build a new mix, mute both full mixes and enable 01–03 at low volume. The voice track has 31 clips. To hear the wheels alone, solo 01 and compare frames **769** and **1,009**. The same four studs sound ten seconds apart.
- Channel 06 uses seven cuts from the original H.264 picture stream. The four separate 3D projects and their local frame numbers appear in the table above. Render and composite again to apply changes to models, lighting or cameras.
- The coastal road is an original miniature. The study uses a local road graph in southwest Iceland. Its results depend on the chosen access points and turn restrictions. Do not use it for navigation.
