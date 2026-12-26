# 巴西篇剪辑台 · One Mall, Two Answers

[看 44 秒短片](https://boulea7.github.io/one-way-feast/?view=brazil) · [下载 Blender 工程](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip) · [English guide](#english-guide)

完整解压 `feast-brazil.zip`，在 Blender 5.3.1 中打开根目录的 **`edit.blend`**。加载文件自带的界面布局，左侧能看到导览，右侧是预览，下方是时间线。无需联网、插件或运行脚本。请整包移动，保持 `media/` 和 `riopreto/` 的相对位置。

**先看第 640 帧。** 这时两座柜台都在画面里，左侧的 8.62 米是加入这家肯德基后，联合路线多出的球面距离。把时间线左侧的 07 轨关掉，解说字幕就消失了。再打开 08 轨，看英文字幕怎样解释这个数字。商场的外轮廓取自地图，室内场景为艺术示意，不能据此判断步行距离。

项目打开时停在第 114 帧。鼠标移到时间线上，按 **Home** 展开全部片段，**Shift + ←** 回到片头，**空格** 播放或暂停。主画面是 3840 × 2160、24 fps，共 1,056 帧。默认输出到同目录的 `renders/`。预览速度取决于本机 4K 解码能力。

| 轨道 | 初始状态 | 素材 |
|---|---|---|
| 08 | 关 | 16 条英文字幕 |
| 07 | 开 | 16 条中文字幕 |
| 06 | 开 | 5 段画面，共用一个无声 4K 文件 |
| 05 | 开 | 普通话合成旁白、配乐与拟音的完整混音 |
| 04 | 关 | 仅配乐与拟音 |
| 03 | 关 | 普通话旁白干声 |
| 02 | 关 | 原创配乐《小票背面》 |
| 01 | 关 | 吐票声、玻璃珠与罗盘等拟音 |

只听音乐和音效时，关掉 05，再打开 04。想自己混音，先关闭 04 和 05，从小音量开始打开 01 至 03。旁白避让、均衡和限幅已在 05 中处理，直接相加分轨会产生不同的声音。

## 三维镜头与切点

| 片中时间 | 起始帧 | 镜头 | 三维工程 |
|---|---:|---|---|
| 00:00 | 1 | 结账机吐出一张小票 | `receipt/shot.blend` |
| 00:06 | 145 | 巴西的 23 家新增肯德基 | `brazilmap/shot.blend` |
| 00:11 | 265 | 从米纳斯吉拉斯州进入圣保罗州，比较绕行 | 同一地图工程的第 121 帧 |
| 00:18 | 433 | 穿过天窗，进入商场 | `mall/shot.blend` |
| 00:30 | 721 | 玻璃珠与两条路线 | `ledger/shot.blend` |
| 00:38 | 913 | 在罗盘上模拟西移 60 米 | `compass/shot.blend` |

可单独打开三维工程调整摄影机、灯光与材质。修改后需要重新渲染并替换剪辑中的画面。地名、品牌、路线和里程已合成在视频中，解说字幕则是带透明通道的 PNG，可以逐条移动、裁短、替换或关闭。改字可从 `brazil.vtt`、`brazil.en.vtt` 取文本，淡入淡出由 Blender 关键帧控制。时间线引用 4K 双音轨成片的原始 H.264 画面流，封装时没有重新编码。

## English guide

Extract **all of `feast-brazil.zip`** and open `edit.blend` in Blender 5.3.1 with the saved layout. Keep the folder together if you move it. Playback needs no plugins, scripts or network connection. The edit opens at frame 114. Hover over the timeline and press **Home** to fit all strips, **Shift + Left** to return to the beginning and **Space** to play or pause.

- **English subtitles** — mute channel 07, then enable 08. Both caption tracks have 16 transparent overlays. The original Chinese data labels remain in the picture.
- **Sound** — 05 carries the finished Mandarin mix with synthetic narration. Mute it and enable 04 for music and effects alone. To remix the separate effects, score and voice tracks on 01–03, mute both full mixes first and start with low levels.
- **Picture** — channel 06 has five editable strips sharing a single losslessly remuxed H.264 picture stream. The 11-second marker falls inside the map strip. The timeline runs for 1,056 frames at 24 fps in 3840 × 2160. Exports default to `renders/`.
- **3D** — the five `shot.blend` files listed above open independently. Render and replace the corresponding footage to bring changes into the edit. The mall footprint follows map data. Its interior is illustrative. The 8.62 m at frame 640 measures the extra spherical route length. The walking distance between counters is unknown.

## 复建与检查 · Rebuild and check

制作环境需 Blender 5.3.1、FFmpeg、ffprobe、zstd 和[影片的 Python 环境及中文字体](https://github.com/Boulea7/one-way-feast/tree/main/studio/film)。从仓库根目录运行，`--art` 指向包含 `riopreto/audio` 和 `riopreto/edit` 的文件夹，`--output` 指向新目录。

Run from the repository root with the final dual-audio master, the directory containing `riopreto/audio` and `riopreto/edit`, and a fresh output directory.

```sh
nice -n 18 .venv/bin/python -B studio/riovse/build.py \
  --master .local/deliverables/one-way-feast-brazil-4k.mp4 \
  --art "$HOME/.cache/one-way-feast/art" \
  --output "$HOME/.cache/one-way-feast/riovse"
```

程序比较两份视频的画面数据指纹，移动后重开剪辑，核对 42 个片段、38 个相对路径、6 个章节标记。另取 14 帧与 FFmpeg 的解码画面比对，包含切点两侧，再切换两种字幕和五条声音轨道独立核查。添加 `--check` 可以检查已经解压的工程，测试文件保存在输出目录的隐藏子目录中。

The builder checks video packet hashes, moves and reopens the edit, verifies 42 strips, 38 linked files and six markers, compares 14 UHD frames with FFmpeg, and tests both subtitle tracks and all five sound channels. Add `--check` to verify an unpacked kit. Test files remain in a hidden subdirectory of the output folder.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [Natural Earth](https://www.naturalearthdata.com/) · 详细署名与许可见 `NOTICE.txt`。Please retain the map credits.
