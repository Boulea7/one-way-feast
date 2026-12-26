# 只差三十九米 · 39 Metres

[看短片](https://boulea7.github.io/one-way-feast/?view=ice) · [换规则，听八站](https://boulea7.github.io/one-way-feast/?view=roads) · [下载母版和工程](https://github.com/Boulea7/one-way-feast/releases/tag/v1.3.0) · [道路实验](https://github.com/Boulea7/one-way-feast/tree/main/solver/iceland)

从一家肯德基出发，把冰岛西南的八站连起来。车开到一家店时要转一个环岛。离开时没有掉头，怎么还是走了重复路？

全片 104 秒，14 章，每秒 24 帧，3840 × 2160。普通话合成旁白，原创配乐《晨星下的八个音》。首尾的灯塔、村庄和车辆为艺术创作。地形、重走的弧线和单出口支路有可复算的地理依据。路钉、小店和取餐过程用于说明路线，不代表当地实际设施。

## 七段画面

| 时间 | Blender 场景与源帧 | 画面里能验证什么 |
|---|---|---|
| 00:00–00:12 | [frostcar](https://github.com/Boulea7/one-way-feast/tree/main/studio/frostcar) 1–288 | 极光下跟车，把问题带到副驾驶座上的炸鸡桶 |
| 00:12–00:28 | [icefield](https://github.com/Boulea7/one-way-feast/tree/main/studio/icefield) 1–384 | 沙盘上依次点亮 ADBHGECF 和 FCEHGBDA。每站有固定音高 |
| 00:28–00:48 | [looproad](https://github.com/Boulea7/one-way-feast/tree/main/studio/looproad) 1–480 | B → D 和 D → A 在环岛上同向重叠 17.676 米。听第 32 和 42 秒的四声 |
| 00:48–01:04 | icefield 385–768 | 从 A 出发，ABDGHECF 用了 2,744 段互不重复的路。仍有两个路口各过两次 |
| 01:04–01:16 | looproad 481–768 | 换回 FCEHGBDA。只改 D → A 的中段，就能避开所有重复节点 |
| 01:16–01:32 | [lastmetres](https://github.com/Boulea7/one-way-feast/tree/main/studio/lastmetres) 1–384 | 三只转盘同时展开。B、D、G 都只有一条必经支路，一条线却只有两个端点 |
| 01:32–01:44 | frostcar 289–576 | 黎明开上公路。最后几十米要不要改走路？ |

## 三次换规则

先在每家店附近固定一个街道接入点，暂时允许重走，最短是 **122.012434 公里**。接入点与店相距约 24–58 米，未计步行。

- [同一路段只通过一次](https://boulea7.github.io/one-way-feast/?view=roads&rule=strict)。122.051592 公里，多 **39.158 米**。反方向也算重走。
- [同一节点也只通过一次](https://boulea7.github.io/one-way-feast/?view=roads&rule=detour)。122.118469 公里，多 **106.035 米**。原来的 12.994024 公里被 13.100059 公里替换。
- [把服务道路算进来](https://boulea7.github.io/one-way-feast/?view=roads&rule=near)，重新选择离店较近的接入点，禁止重走便无解。允许重走时是 **122.132889 公里**。

开头的 94.229922 公里来自店点之间的球面短弧。公路数字来自另一张图。上述最优性和无解结论只适用于选定路网、节点和转向规则。分开绘制的双向车道分别计边。毫米来自计算取整，不反映实地测量精度。路网、停车、通行和营业情况未经实地核实。不能用作导航。

## 如何看和改

`one-way-feast-ice-4k-zh.mp4` 已压入简体中文字幕，可直接放映。`one-way-feast-ice-4k.mp4` 可在兼容播放器里选择普通话或音乐与拟音，切换中文或英文字幕。`feast-ice.zip` 包含四份独立的三维工程和一份可移动的 Blender 剪辑。完整解压后从 [EDIT.md](EDIT.md) 开始。各场景内的灯光、摄影机和模型可另行调整，无需启动 Python 自动执行。

## 按发行版重建

从 [v1.3.0](https://github.com/Boulea7/one-way-feast/tree/v1.3.0) 仓库根目录运行。`A` 指向解压 `feast-ice.zip` 的绝对路径。需要 Blender 5.3.1、FFmpeg、Python 及[画面合成依赖](https://github.com/Boulea7/one-way-feast/tree/v1.3.0/studio/film)。以下命令会更新本地成片，请先保留原版。

```bash
A="$HOME/Movies/feast-ice"
PY=.venv/bin/python
"$PY" -B studio/score/ice_score.py --check --motion "$A"
"$PY" -B studio/aurora/render.py "$A" --batch 24
"$PY" -B studio/aurora/render.py "$A" --check
"$PY" -B studio/aurora/short.py extras docs --art "$A"
mkdir -p .local/deliverables
"$PY" -B studio/aurora/short.py clean .local/deliverables/one-way-feast-ice-4k.mp4 --art "$A"
"$PY" -B studio/aurora/short.py theatrical .local/deliverables/one-way-feast-ice-4k-zh.mp4 --art "$A"
"$PY" -B studio/aurora/short.py web docs/ice.mp4 --art "$A"
"$PY" -B studio/aurora/showcase.py "$A"
"$PY" -B studio/railvse/build.py --film ice --art "$A" --output "$A/new"
```

最后一条命令在新目录 `new/` 中生成可独立播放的剪辑。若要核对原剪辑，把最后一条命令中的 `--output "$A/new"` 换成 `--output "$A" --check --master /path/to/one-way-feast-ice-4k.mp4`，指定与压缩包同版的双音轨母版。

`--shot frostcar` 可只渲染开场和结尾。`--queue studio/render_queue.py` 可在同一用户下为 POSIX 后台任务共用一把 GPU 锁。每个场景的首批渲染会记录工程指纹，续跑时检查已有帧尺寸与 PNG 校验和。改动了三维工程，应另设新目录。完整解压后，`icefield/` 内有重建网页地形所需的 `height.npy`、`snow.png` 和 `night.png`。在仓库根目录执行 `python tools/roadview.py "$A"`。网页包已包含压缩后的地形与玻璃音。

## 声音和依据

[原声的制作和听法](https://github.com/Boulea7/one-way-feast/blob/v1.3.0/studio/score/ICE.md) · [合成旁白用词](https://github.com/Boulea7/one-way-feast/blob/v1.3.0/studio/aurora/lines.json) · [中英文字幕](https://github.com/Boulea7/one-way-feast/blob/v1.3.0/studio/aurora/subtitles.json) · [独立最短性核验](https://github.com/Boulea7/one-way-feast/blob/v1.3.0/solver/iceland/INDEPENDENT.md)

- `aurora/audio/score.wav`、`foley.wav` 为本片原创乐曲和拟音。场景亮灯时刻直接进入乐谱。`aurora/voice/selected` 收录 16 条选用录音。普通话旁白由 Qwen3-TTS CustomVoice 的 Serena 合成。`takes.json` 记录裁切和时长。压缩包内 `studio/score/ICE.md` 附有乐谱和听法。安装依赖后，在解压目录或仓库根目录用 `python studio/aurora/audio.py mix "$A/aurora"` 可以从素材重新生成旁白干声及两份混音。
- 地形由 Náttúrufræðistofnun 的 [ÍslandsDEM v1.0 和 IS 50V](https://www.natt.is/en/resources/open-data) 裁剪、夸大高程并重新着色，适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
- 道路及其派生路网 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。`data/iceland-roads` 提供输入图、受限转向和输出轨迹。[完整来源与许可](https://github.com/Boulea7/one-way-feast/blob/v1.3.0/NOTICE.txt)。
