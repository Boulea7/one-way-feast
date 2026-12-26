# 两处换线 · The Switches

[在线看短片](https://boulea7.github.io/one-way-feast/?view=rail) · [配乐《灯阵》](https://github.com/Boulea7/one-way-feast/blob/main/studio/score/SIGNAL.md) · [English guide](#english-guide)

完整解压工程，打开根目录的 **`edit.blend`**。在 Blender 5.3.1 中保留文件自带布局，左侧是导览，右侧是预览，下方是时间线。无需安装插件、运行脚本或联网。移动项目时请保留整套目录，尤其是 `media/` 和 `signal/`。

鼠标移到时间线上，**Home** 展开全部片段，**Shift + ←** 回片头，**空格** 播放或暂停。剪辑打开时停在第 109 帧。影片共 88 秒、2,112 帧，画幅 3840 × 2160，帧率 24 fps。预览速度取决于本机的 4K 解码能力。导出目录默认为 `renders/`。

## 先试试两次换线

1. 把时间线拖到第 28 秒。关掉第 05 轨，单独打开第 02 轨。戴上耳机听，左边的单簧管和右边的钢片琴各走一条线。再听第 44 秒，两个声部重新同行。
2. 关掉 02，打开 04。画面上的道岔和声音里的机械动作重新对上了。换回 05 即可听到普通话合成旁白。每次先关掉原来的混音，避免叠加。
3. 关掉 07，打开 09。点选任一句字幕，鼠标停在时间线上，按 **N** 打开侧栏，在片段属性里直接改字。英文改字用 10，英文原画用 08。每次只开一条字幕轨。原画字幕使用透明图层保留成片字形，可编辑字幕使用 Blender 自带字形，排版略有差别。

## 时间线

| 轨道 | 初始 | 用途 |
|---|---|---|
| 10 | 关 | 可改字的英文字幕，24 条 |
| 09 | 关 | 可改字的中文字幕，24 条 |
| 08 | 关 | 英文原画，24 张透明 PNG |
| 07 | 开 | 中文原画，24 张透明 PNG |
| 06 | 开 | 7 段画面，共用一条无声 4K 视频 |
| 05 | 开 | 普通话旁白、配乐和拟音的完整混音 |
| 04 | 关 | 配乐与拟音，已混音 |
| 03 | 关 | 17 段旁白，在录音间的静音处切开 |
| 02 | 关 | 《灯阵》，完整立体声轨 |
| 01 | 关 | 列车、磁片、道岔、计数器与河流等拟音，完整立体声轨 |

**换一句旁白**时，关闭 04 和 05，从小音量开始开启 01 至 03。选中 03 中需要替换的片段，用 **H** 静音，再在空闲轨道放入自己的录音。直接相加的分轨不含完整混音中的动态避让和限幅，建议先降低配乐电平。

**移动镜头**时，按住 Shift 连选需要一起移动的画面、声音和字幕片段，再按 **G**。05 和 04 都是连续的整片混音，若需跟随剪辑，可先在合适位置用 **K** 切分。动手前建议另存副本。

**只想让某段拟音轻一点**，在 01 轨的音量上打关键帧。实测 Blender 5.3.1 在部分无缝音频切点会重复叠加约 10 毫秒的声音。配乐和拟音都保留了整轨，避免这些切点。若自行切分，建议先试听接缝。

## 灯光、模型与机位

| 片中时间 | 首帧 | 画面 | 三维工程及镜内帧 |
|---|---:|---|---|
| 00:00 | 1 | 夜车驶近道岔 | `nighttrain/shot.blend` 1–192 |
| 00:08 | 193 | 美国南部与五大湖 | `switchmap/shot.blend` 1–192 |
| 00:16 | 385 | 八块磁片，四种开关组合 | `signalbox/shot.blend` 1–768 |
| 00:48 | 1,153 | 两组门店换九段连线 | `switchmap/shot.blend` 193–336 |
| 00:54 | 1,297 | 全球重排与里程计 | `mileage/shot.blend` 1–240 |
| 01:04 | 1,537 | 伊基托斯，清晨的河流 | `iquitos/shot.blend` 1–384 |
| 01:20 | 1,921 | 列车与晨光 | `nighttrain/shot.blend` 193–384 |

第 24、32、40 秒是调度台的三次操作，第 70 秒从地图转入河面。加上七段画面的起点，时间线上共标记十一章。

请单独打开各个 `shot.blend` 调整摄影机、灯光或模型。渲染后需要替换剪辑中的相应画面。主画面保留了 4K 双音轨版本的原始 H.264 画面流，封装时没有重新编码。图表、里程和地名已合成，解说字幕可独立开关。片中铁路是访问顺序的比喻，距离按球面计算，不能据此安排实际交通。

## English guide

Extract the entire kit. Open **`edit.blend`** in Blender 5.3.1 with its saved layout. Keep `media/` and `signal/` beside it when moving the project. No plugins, scripts or network access are needed to play the edit.

- Hover over the timeline. Press **Home** to fit all strips, **Shift + Left** to return to the beginning and **Space** to play or pause. The edit opens at frame 109. It runs for 88 seconds at 24 fps in 3840 × 2160.
- **English captions** — turn off channel 07 and enable 08 for the designed artwork or 10 for editable text. Select a text strip and press **N** to change the wording in the sidebar. Channel 09 is the editable Chinese counterpart. Choose one subtitle lane at a time.
- **Audio** — 05 is the finished Mandarin mix with synthetic narration. Mute 05 and enable 04 for music and effects alone. For a custom mix, mute both full mixes and enable 01–03 at low volume. The stereo effects and score each run continuously to avoid clicks at chapter boundaries. The voice track has 17 clips separated at silent gaps.
- **Picture** — channel 06 has seven movable cuts sharing a single H.264 stream copied from the 4K master. The five separate `shot.blend` projects are listed above. Render and replace the corresponding footage to incorporate changes to the models. The map labels remain part of the picture.
- The train illustrates visit order. The spherical distances do not describe travel by rail. Please retain the map attribution in public presentations.

## 从源码制作 · Rebuild

从仓库根目录运行。需要 [影片制作环境](https://github.com/Boulea7/one-way-feast/tree/main/studio/railway)、Blender 5.3.1、FFmpeg、ffprobe、zstd 和已完成的 4K 双音轨成片。`--art` 指向含 `signal/audio` 和 `signal/edit` 的目录，`--output` 选择新目录。

Run from the repository root with the complete dual-audio master, the original five WAV files and a fresh destination.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
nice -n 18 .venv/bin/python -B studio/railvse/build.py \
  --master .local/deliverables/one-way-feast-rail-4k.mp4 \
  --art "$HOME/.cache/one-way-feast/art" \
  --output "$HOME/.cache/one-way-feast/railvse"
```

制作脚本只生成剪辑工程和它引用的媒体。另行附上三维工程、说明和署名文件。使用共享渲染机时可通过 `--queue` 指定为 Blender 排队的 Python 包装脚本。若 `~/.cache/one-way-feast/art/blender_queued.py` 已存在，默认使用它。

程序会比对画面流指纹，移动工程后重开，核对片段、章节和相对路径。另在所有章节边界两侧及片头片尾等处抽查 24 帧，对比四条字幕轨，并分别导出五条声音轨逐样本核查。追加 `--check` 可重验现有工程，测试素材保存在输出目录的隐藏子目录中。`--proof` 只用小尺寸测试图检查界面、字幕和实际声音，不能用作成片。

Use `--check` to revalidate an existing kit against the finished master. Test media stay in a hidden subdirectory of the output folder. The optional `--proof` mode uses a small test pattern and the actual audio. Only a full build verifies the film.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [Natural Earth](https://www.naturalearthdata.com/) · 详见 `NOTICE.txt`。
