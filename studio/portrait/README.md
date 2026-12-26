# 单程食旅 · 36 秒竖屏版

[下载影片](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-vertical.mp4) · 1080 × 1920 · 24 fps · 48 kHz 立体声 · 无旁白

三个餐点转台共用一把里程尺。圆周代表 70 万公里，小格代表 1 万公里。第二、三张表盘外缘的彩色短线标出上一条路线的总长，便于比较。圆弧从正上方顺时针点亮，停在各自的样本行程总长处。数值取自[计算摘要](../../data/summary.json)，公里数四舍五入，最优差距上限向上取整到百分数的两位小数。

| 时间 | 镜头 | 声音 |
| --- | --- | --- |
| 0–4 秒 | 从芝麻微距拉远，汉堡落下 | 食材落点与拨弦 |
| 4–7 秒 | 先拉远看三个尽头，红车折返时显示结论 | 车轮、桥缝与玻璃音 |
| 7–10 秒 | 北美上空，门店点位和弧线 | 弦乐渐强 |
| 10–22 秒 | 三个转台各四秒 | 钢琴、玻璃音、双声部对位 |
| 22–26 秒 | 从夏威夷到塔希提岛 | 气流穿过立体声场 |
| 26–32 秒 | 地球落在餐盘上 | 钢琴收束 |
| 32–36 秒 | 片尾与地图出处 | 旋律余音 |

[路网示意](../../report/roads.md)用于说明无法靠公路走遍。球面方案允许跨海，计算的对象是公开数据里的门店样本。它不能证明所有营业门店已收齐，也不保证实际交通可行。末尾按每天三站、全年无休估计年数。地图来源与再使用条款见 [NOTICE](../../NOTICE.txt)。

## 重建

在仓库根目录运行。需要与[横版正片](../film/)相同的 Python 环境、本机宋体与苹方、已安装的 web 字体包、FFmpeg（libx264）和 ffprobe。验片额外使用 Pillow。脚本直接读原始底片和独立音轨，每次重建覆盖输出目录下的同名文件。

用下列子项目生成的素材作为同一目录下的输入。4K 底片帧号从 1 开始，透明转台从 0 开始。

| 输入 | 取用范围 |
| --- | --- |
| [prologue](../prologue/)、[bridges](../bridges/) | 各自 frames 下的 shot_0025–0120、shot_0111–0182，另需 bridges/labels.json |
| [orbit](../globe/) | 双品牌 frames 下的 atlas_0025–0096 |
| [food](../food/) | frames/burger 和 frames/bucket 下的 0000–0071，900 像素透明 PNG |
| [pacific](../pacific/)、[finale](../finale/) | 各自 frames 下的 shot_0001–0096、shot_0001–0144，另需 pacific/labels.json |
| [music](../score/) | 原创《子午线》score.wav 和拟音 foley.wav |

```sh
art="$HOME/.cache/one-way-feast/art"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
nice -n 19 .venv/bin/python -B studio/portrait/vertical.py --art "$art"
nice -n 19 .venv/bin/python -B studio/portrait/check.py "$art/portrait/one-way-feast-vertical.mp4"
```

输出在素材目录的 portrait 子目录中。除影片外还有独立混音 portrait.wav。验片脚本解码全部 864 帧和音轨，检查规格、异常暗帧和相邻重复帧，生成九宫格 preview.jpg，并打印影片校验值。

推荐从第 81 帧（从 0 计，3.375 秒）抽取竖屏封面。此时汉堡已合拢，标题和两行说明均未淡出。

```sh
ffmpeg -threads 1 -filter_threads 1 -ss 3.375 -i "$art/portrait/one-way-feast-vertical.mp4" \
  -frames:v 1 -vf scale=720:1280:flags=lanczos -q:v 2 -threads 1 "$art/portrait/vertical.jpg"
```
