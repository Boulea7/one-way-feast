# 三条路线，三次不切镜头的飞行

| 影片 | 原创配乐 | 影片快照 | 超高清 |
|---|---|---:|---|
| [只吃肯德基](https://boulea7.github.io/one-way-feast/?view=flight&cut=kfc) | 赤潮 | 24,126 站 | [4K](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-kfc-4k.mp4) |
| [只吃麦当劳](https://boulea7.github.io/one-way-feast/?view=flight&cut=mcd) | 琥珀 | 41,717 站 | [4K](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-mcd-4k.mp4) |
| [两家一起吃](https://boulea7.github.io/one-way-feast/?view=flight&cut=both) | 万家灯火 | 65,843 站 | [4K](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-both-4k.mp4) |

每部 84 秒、2,016 帧。前 4 秒在起点定向，随后 72 秒沿球面路线连续追踪，终点拉远。镜头变速经过密集市区和远洋路段，折线保留每个门店顶点。每秒经过的站数和每站停留时间没有实际交通含义。密集地区一帧会跨过多站，也会有从这个角度看不见的点。

**地标站**是精心选择的固定坐标，**当前站**随播放进度改变。播放器按视觉轨迹使用同一份帧索引。选中地标可以看它在全程中的位置、两侧门店和来源。暂停时可从地球切回原来的时间。影片用 12 月 19 日原始行程，地图补站不会改变影片计时。

## 成像

[course.py](course.py) 对球面路径按行程重新采样。[lenses.py](lenses.py) 与 [tracking.py](tracking.py) 平滑轨道相机、距离和视向。[flight.metal](flight.metal) 计算地表光照、大气和立体轨迹。[instruments.py](instruments.py) 与 [stations.py](stations.py) 按同一相机投影计算指示线、进度和地名。地图来自 Natural Earth，路线含 © OpenStreetMap contributors。完整 [NOTICE](../../NOTICE.txt)。

## 重建

在 Apple Silicon Mac 上准备 Metal、Xcode 命令行工具、FFmpeg、[制作环境](../film/README.md)及 `web/` 的 npm 依赖。从 [Blender 场景包](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-blender.zip) 解出 `globe/atlas.png`、`globe/shelf.raw` 到 `$art` 下，从[原声包](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-soundtrack.zip) 解出 `music/` 到同一目录。可用 [variations.py](../score/variations.py) 重做音乐。在仓库根目录执行。

```sh
art="$HOME/.cache/one-way-feast/art"
py=.venv/bin/python
"$py" studio/journeys/stations.py
"$py" studio/journeys/cinema.py index --out web/src/flights.json --check
for b in kfc mcd both
do
  dest="$art/one-way-feast-$b-4k.mp4"
  "$py" studio/journeys/cinema.py "$b" --art "$art" --out "$dest" --preset slow --crf 16
  "$py" studio/journeys/cinema.py "$b" --art "$art" --out "$dest" --check --sheet "$art/$b.jpg"
  "$py" studio/journeys/cinema.py "$b" --web "$dest" --out "$art/$b.mp4" --preset slow --crf 19.5
done
```

`stations.py` 核对地标站号、编号、城市距离和画面范围。`index` 命令去掉 `--check` 即可重写播放器索引，之后重新构建网页。`--check` 检查成片的流、时长、章节、重复帧和声音。地图核对不要求在别的平台重现同一个视频哈希。
