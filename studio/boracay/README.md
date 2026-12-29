# 长滩岛 · 447 米　White Beach

[看 16 秒短片](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay&clip=1) · [核对三站地图](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay) · [4K 影片](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/one-way-feast-boracay-4k.mp4) · [4K 无字画面](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/one-way-feast-boracay-4k.png) · [Blender 工程](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/feast-boracay.zip)

**解压工程包后，直接用 Blender 5.3 打开 `White Beach.blend`。** 场景内有四段摄影机动画和两组可编辑的餐点模型。工程停在全景，按 Shift + ← 回到首帧。声音与字幕另行合成，方便更换语言或重剪。长片《从零米到月亮》使用拍摄时的复核版，这支短片使用 v1.7.0 的双品牌站序。

Open `White Beach.blend` in Blender 5.3. All geometry, shaders and camera moves are local. The file opens on a wide shot. Frame 1 is the start. The stereo mix and titles are separate, with the first audio sample aligned to frame 1. There is no spoken dialogue.

## 三站与四个镜头

菲律宾白沙滩旁，两家麦当劳的店号分别是 535 和 1031。再往南，肯德基在半岛酒店一层。粗略的海岸线曾把三枚门店标记都划到水里。[逐店证据](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/sources/field/dec_ph)和[路线原表](https://github.com/Boulea7/one-way-feast/blob/v1.7.0/data/fieldcheck/both.csv)可复核第 3,679 至第 3,681 站。两段按参考坐标计算的球面距离为 346.916 米和 99.834 米，合计约 447 米。

| 帧 | 机位 | 画面 |
|---|---|---|
| 1–78 | Outrigger | 从双舷帆船贴近水面出发，露出海滩和分层海水 |
| 79–192 | Double sesame | 先找到主路店，再沿金色轨迹穿过街区，到达海滨店 |
| 193–288 | The last hundred | 绕到两家店之间，红色轨迹指向半岛酒店 |
| 289–384 | White Beach | 拉高俯瞰白沙滩模型，核对两段里程 |

摄影机采用有景深的透视投影。底板约 590 × 514 米，场景内一个单位代表 100 米，南向右、东向后。201 块建筑轮廓、道路、海滩和水域来自[网页地图所用底图](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/sources/field/dec_stores/map)。建筑高度、143 处树木、船只、食物和门店标记的体量均为艺术示意。立体曲线只表达先后顺序，不能用作步行导航。按比例看距离请打开北向上的交互地图。

## 复现画面和声音

以下命令从解压目录运行，使用 Blender 5.3.1、Python 3.13、FFmpeg（含 libx264 和 ffprobe）。生成网页缩图另需 cwebp。工程包包含所需的字体文件、音频、底图与站序。重新出片大约需要 5 GB 空间。先用单帧检查构图，正式输出时请用新的帧目录，已有帧会被保留。

```sh
shasum -a 256 -c SHA256SUMS
python3.13 -m venv .venv
.venv/bin/python -m pip install -r studio/boracay/requirements.txt
blender -b --factory-startup --disable-autoexec "White Beach.blend" --python-exit-code 1 -P studio/boracay/inspect_scene.py
blender -b --factory-startup --disable-autoexec "White Beach.blend" --python-exit-code 1 -P studio/boracay/render.py -- work/test 960 6 359 CPU
blender -b --factory-startup --disable-autoexec "White Beach.blend" --python-exit-code 1 -P studio/boracay/render.py -- work/uhd 3840 14 1-384 METAL
.venv/bin/python studio/boracay/finish.py work --mix audio/island.wav --output work/white-beach.mp4 --web work/web/boracay.mp4
.venv/bin/python studio/boracay/verify.py work/white-beach.mp4 --proof work/contact.png
.venv/bin/python studio/boracay/web.py work/uhd --docs work/web
.venv/bin/python studio/boracay/verify.py work/web/boracay.mp4 --web
```

没有 Metal 的工作站可将 `METAL` 替换为 `CPU` 或本机支持的 Cycles 后端。384 帧按 24 fps 排列，4K 与 1080p 都是 16 秒。两版均从相同的未压缩 RGB 合成帧独立编码，画面采用 BT.709。不同设备、采样与编码器版本的像素可能略有差异。解码核对会检查逐帧时间戳、画幅、重复或黑帧、音量和真峰值。

音乐取自本项目原创配乐[《子午线》](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/studio/score)，为这段镜头重新剪辑，叠加生成的浪声、敲击与提示音。工程包内 `audio/score.wav` 是原曲，`audio/island.wav` 是 48 kHz、24 位立体声成品混音。片中无旁白。以下命令分别重建混音、底板数据和场景。模型脚本只从原工程中读取汉堡和炸鸡桶两个集合。

```sh
.venv/bin/python studio/boracay/sound.py audio/score.wav work/remix.wav
.venv/bin/python studio/boracay/prepare.py work/tile.json
cmp tile.json work/tile.json
blender -b --factory-startup --python-exit-code 1 -P studio/boracay/model.py -- work/tile.json "White Beach.blend" work/remake.blend
blender -b --factory-startup --disable-autoexec work/remake.blend --python-exit-code 1 -P studio/boracay/inspect_scene.py
```

若从仓库开始，可用 [studio/food](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/studio/food) 的 `miniatures.blend` 作两个食物集合的输入。图形合成所用的三种西文字体来自网站依赖，另按[路线票说明](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/studio/tickets)准备 Noto Sans SC，或以 `--noto` 指定原字体。

## 来源

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · 2026-12-29 04:59:20 UTC. 海岸、建筑、道路经裁切、简化、旋转、挤出与着色。公开展示地图或单帧时保留署名及[底图下载地址](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/sources/field/dec_stores/map)。门店点表来源见 [NOTICE.txt](https://github.com/Boulea7/one-way-feast/blob/v1.7.0/NOTICE.txt)。字体为 Noto Sans SC、DM Sans、Barlow Condensed 和 IBM Plex Mono，许可随工程包附在 `fonts/`。独立研究项目，与两家品牌没有隶属关系。
