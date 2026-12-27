# 单程食旅 · 从零米到月亮

[看三分钟正片](https://boulea7.github.io/one-way-feast/?view=moon) · [4K 母版与工程](https://github.com/Boulea7/one-way-feast/releases/tag/v1.5.0) · [剪辑手册](EDIT.md) · [English](#postmarked-moon)

在波兰，刚从肯德基走到麦当劳，里程表怎么一点都没动？两个柜台在同一座商场、同一层，地图把它们标在了同一个点。要是把全世界能定位的两家店都串起来，能少走多远？

影片从一张盖章的餐券出发。穿过小岛和三座桥，纸飞机带我们试走三趟。最后，仪器把三趟路的差值沿着地月连线展开。按每天三餐、每餐一家店算，晚饭要吃到六十多年以后。

## 影片与工程

- `one-way-feast-moon-4k.mp4` 保留镜头内的地名、数字和署名。普通话、纯配乐与拟音两条音轨可切换，中文字幕和英文字幕可开关。
- `one-way-feast-moon-4k-zh.mp4` 已将中文字幕压入画面。适合直接播放。
- `one-way-feast-moon-web.mp4` 是 1080p 普通话版，字幕文件 `one-way-feast-moon-web.zh.vtt` 和 `one-way-feast-moon-web.en.vtt` 与它放在同一目录。若播放器没有自动识别，可从字幕菜单载入。三版都有 16 个章节。网页可从飞行中显示的站序跳到地图，再回原处续播。
- `feast-moon.zip` 内有十二个可独立打开的场景、一份可重剪的 Blender 工程和五份 48 kHz WAV。完整解压，打开顶层 `edit.blend`，按 [剪辑手册](EDIT.md) 切换声音、修改双语字幕。每个场景目录里的 `shot.blend` 都可单独复制，内嵌所需贴图。工程包不含 4,320 张中间渲染图。
- `one-way-feast-moon.json` 记录视频流、场景源文件摘要、时间码和路线证书。先用同一版的 `SHA256SUMS` 检查下载的文件。
- `feast-offline.zip` 单独打包了九部影片和可交互地图。浏览器里选「放映厅」，也可以在本地服务上打开 `?view=moon&t=70&lang=en` 直接看麦当劳段。

## 场景与时间线

时间范围右端不包含在内。工程帧号、场景源帧号均从 1 开始，右端包含在内。共 180 秒，24 fps，3840 × 2160。

| 时间 | 剪辑帧 | 场景 | 源帧 | 画面 |
|---|---:|---|---:|---|
| 0:00–0:10 | 1–240 | stamp | 1–240 | 钢印、两张餐券和一只不动的里程表 |
| 0:10–0:22 | 241–528 | poptown | 1–288 | 波兰弗罗茨瓦夫的立体书 |
| 0:22–0:34 | 529–816 | shore | 1–288 | 夏威夷考艾岛的公路 |
| 0:34–0:44 | 817–1,056 | bridges | 1–240 | 三个尽头和两个端点 |
| 0:44–0:56 | 1,057–1,344 | origami | 1–288 | 折出纸飞机 |
| 0:56–1:40 | 1,345–2,400 | passage | 1–1,056 | 0:56 肯德基、1:10 麦当劳、1:24 两家一起 |
| 1:40–1:48 | 2,401–2,592 | brazilmap | 97–288 | 巴西一处补站 |
| 1:48–1:56 | 2,593–2,784 | mall | 97–288 | 同一座商场，两种增量 |
| 1:56–2:22 | 2,785–3,408 | orrery | 1–624 | 里程尺与地月仪 |
| 2:22–2:30 | 3,409–3,600 | icefield | 1–192 | 冰岛八站 |
| 2:30–2:38 | 3,601–3,792 | gauges | 1–192 | 三份下界证书 |
| 2:38–3:00 | 3,793–4,320 | sundial | 1–528 | 餐盘钟、翻页日历与晚餐 |

八个新场景与四个旧场景片段共同构成这次剪辑。桥、巴西地图、商场与冰岛沿用早先的 Blender 动画，按上表选帧并重新合成。片中的巴西例子比较向**早期**固定顺序插入一家店的代价，不能拿这 9 米直接从复核版总长里扣去。片尾桌上的小地球保留 v1.2.0 路线和十枚图钉，作为早期地图的纪念品。

## 统计口径

主片采用 [复核版的三条路线](https://github.com/Boulea7/one-way-feast/tree/v1.5.0/data/revised)。一起吃比单独走两趟少 371,460.804 公里，约为地月平均中心距 384,400 公里的 96.63%。这是里程比较，不能用来估算实际飞行时间。地月仪只对照长度，行星半径和机构比例为示意。

门店资料来自公开数据，仍有缺漏、重合坐标和位置误差。每条路线对清单中的门店 ID 各访问一次，首尾自由，允许沿球面短弧跨海。三条路线相对各自最短长度的差距上界均小于 1%。没有证明全局最短，模型也不保证实际公路无折返或无路段重复。冰岛的路段限制另由[公路实验](https://boulea7.github.io/one-way-feast/?view=roads)处理。

## 原声

《月亮邮差》用 90 小节、每分钟 120 拍写成。钢印、折纸、海浪和机械声跟随镜头帧号，地球段还读取 `passage/journey.json`。合成器和演奏代码见 [courier.py](https://github.com/Boulea7/one-way-feast/blob/v1.5.0/studio/score/courier.py) 与 [courier_fx.py](https://github.com/Boulea7/one-way-feast/blob/v1.5.0/studio/score/courier_fx.py)。中文旁白由本地 Qwen3-TTS 12Hz 1.7B CustomVoice 的 Serena 声音合成，逐句选取、剪辑和调平。工程中提供处理后的干声，不含模型权重和未采用的录音。

## 从工程包重出成片

只看电影或改剪不需要下面的开发工具。重合成时使用 [v1.5.0 仓库](https://github.com/Boulea7/one-way-feast/tree/v1.5.0) 和另行解压的一份同版工程包。下例在仓库根目录运行。使用 Blender 5.3.1、Python 3.13、FFmpeg 含 libx264、ffprobe、zstd、cwebp 和 Node.js。字幕与图形依赖 macOS 的苹方、宋体、Baskerville，另从网页依赖读取 Space Grotesk 与 IBM Plex Mono。已有的 Blender 文件不需要安装这些字体。

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r studio/requirements.txt
(cd web && npm ci)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
A="$PWD/.local/moon"
OUT="$PWD/.local/v1.5.0"
EDIT="$PWD/.local/moon-edit"
mkdir -p "$A" "$OUT"
unzip feast-moon.zip -d "$A"
python studio/feature/render.py "$A" --threads 3 --batch 48
python studio/feature/render.py "$A" --check
python studio/feature/short.py segments --art "$A" --threads 2 --crf 16 --preset medium
python studio/feature/short.py assemble "$OUT/one-way-feast-moon-4k.mp4" --art "$A" --version clean
python studio/feature/short.py assemble "$OUT/one-way-feast-moon-4k-zh.mp4" --art "$A" --version theatrical
python studio/feature/short.py assemble "$OUT/one-way-feast-moon-web.mp4" --art "$A" --version web
python studio/feature/contact.py "$OUT"
python studio/feature/short.py extras docs --art "$A"
python studio/feature/screen.py "$A" --media "$OUT"
cp "$OUT/one-way-feast-moon-web.mp4" docs/moon.mp4
(cd web && npm run check && npm run build && npm test)
python studio/railvse/build.py --film moon --master "$OUT/one-way-feast-moon-4k.mp4" --art "$A" --output "$EDIT"
python tools/package_moon.py --art "$A" --edit "$EDIT" --output "$OUT"
python tools/package_moon.py --art "$A" --edit "$EDIT" --output "$OUT" --check
```

发布清单 `one-way-feast-moon.json` 列出每条路线的几何核验结果、各镜头的工程摘要，以及三版影片的音视频轨道。打包时会按显示顺序核对每版的 4,320 个时间戳，检查 16 章的第一帧是否都能独立解码，并逐字比对两种字幕。最后的 `--check` 会从工程 ZIP 里逐个取出 `shot.blend`，分别放进空目录，用关闭联网和自动脚本的 Blender 复查相机、镜头长度与内嵌贴图。

中断后原命令会复查已存在的图片与片段。只改一个镜头时，在新的工作副本中换入对应场景，使用空的帧目录和 `--shot` 选项。合成会检查画面来源、章节、字幕和音轨，整片解码查找长时间静止或异常黑帧。图形由 `studio/feature/artwork.py` 合成。重写音乐时，先复制一份工程，再对副本运行 `python studio/score/courier.py both --art "$COPY"` 生成两条分轨。已混好的 04、05 不随分轨更改而自动更新。

## Postmarked Moon

[Watch with English captions](https://boulea7.github.io/one-way-feast/?view=moon&lang=en) · [Edit in Blender](EDIT.md#english-guide)

A counter in Wrocław reads zero metres between two different restaurants. How much distance could we save by fitting both chains into one journey? In three minutes, a paper aeroplane, three trips around a globe and a mechanical ruler take the question from a single food court to the Moon.

The clean 4K master has selectable Chinese and English subtitles and two audio tracks. The second carries the original score and effects without narration. The separate 4K Chinese edition has open captions. The table above lists the twelve source scenes in edit order. Times are end-exclusive and both frame columns are one-based, inclusive. The commands above rebuild the graphic overlays and final masters from the extracted studio kit and the tagged repository.

The reviewed register has 66,415 IDs. These are incomplete public records. Each trip visits each selected ID once on an open spherical path. The bounds limit the possible improvement to less than 1% per trip. Global optimality and feasibility on real roads are separate questions. The Brazil insertion uses a historical fixed order. The small globe on the supper table is a keepsake of the v1.2.0 routes.

### Sources and credits

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. See [NOTICE.txt](https://github.com/Boulea7/one-way-feast/blob/v1.5.0/NOTICE.txt) for database sources, licences, modifications and access to the machine-readable records.
- Coastlines and relief include public-domain [Natural Earth](https://www.naturalearthdata.com/) data, cropped, coloured and shaded. Iceland relief uses ÍslandsDEM v1.0 and IS 50V by [Náttúrufræðistofnun](https://www.natt.is/en/resources/open-data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), cropped, resampled, shaded and recoloured with exaggerated elevations.
- The lunar surface is procedural. The mean Earth–Moon distance comes from [NASA Moon Facts](https://science.nasa.gov/moon/facts/).
- Original score and effects, with synthetic Mandarin narration using Qwen3-TTS CustomVoice (Serena). No model weights are distributed.
