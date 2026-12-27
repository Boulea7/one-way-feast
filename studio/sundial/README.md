# 最后一餐 / The perpetual supper

《从零米到月亮》158–180 秒。纸飞机从打开的咖啡馆窗户滑进来，落到三餐钟的黄铜时针上。餐盘依次升起，翻页日历转过一轮，外圈的六十颗玻璃珠逐颗亮起。相机沿同一条轨道后退，窗外升起月亮。

这是时间压缩的意象。表上三个数字表示示意用餐时刻，三个位置是分餐机构的止挡位。日历从一月翻到下一年一月，周格未指定年份。灯珠让观众感知大约六十年的长度。准确的年数、站数、片名和署名留给后期。

| 镜头帧号 | 全片时间 | 画面与拟音 |
| --- | --- | --- |
| 1–82 | 158.000 秒起 | 清晨窗台，纸翼掠过遮阳篷，风声渐轻 |
| 83–90 | 161.417–161.708 秒 | 折脊触及轴心，纸与金属短促摩擦 |
| 104、136、168 | 162.292、163.625、164.958 秒 | 三次卡榫声，咖啡与煎蛋松饼、汉堡、炸鸡先后升起 |
| 191–276 | 165.917–169.458 秒 | 日历每七帧翻起一页，日影扫过表面 |
| 287 | 169.917 秒 | 最后一颗灯珠亮起，适合一个轻的铜铃声 |
| 311–384 | 170.917–173.958 秒 | 从餐盘钟退到餐桌全貌，地球仪减速 |
| 385–528 | 174.000–180.000 秒 | 左侧片名、下缘署名，结尾保持缓慢的摄影机运动 |

画幅为 3840 × 2160，24 fps，首帧 1。字幕建议放在 x420–3420、y1820–2070。片尾大字可用 x140–1730、y150–1180。坐标以左上角为原点。片内未嵌声音或成片字幕。

## 素材

- [纸飞机](../origami/craft.py)与折纸镜头共用一张展开纸。飞行结束后，沿折脊贴在直径 0.318 的金属座上。
- 托盘和地球仪使用 [桌上地球仪](../dispatch/README.md) 的摄影片场版，保留原封面的地图、路径和十枚图钉，作桌上纪念品。路径使用该版本的 [v1.2.0 联合记录](https://github.com/Boulea7/one-way-feast/blob/v1.2.0/data/records/both.csv)。成片中的统计以主片统一数据为准。
- [餐点](../food/README.md)直接读仓库内的 miniatures.blend。钟上的小汉堡和炸鸡桶与托盘上的食物共用网格。
- 地形来自 [Natural Earth](https://www.naturalearthdata.com/)。门店数据包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。发布时请保留项目 [NOTICE](../../NOTICE.txt)、署名和[衍生数据库下载地址](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-data.zip)。
- 其余场景为程序化三维模型。表盘和日历使用 Blender 内置字体，其余纹理均为随场景内嵌的材质节点或地图。场景冷开不需要脚本、网络连接或外部素材。

## 从仓库重建

在项目根目录运行。需要 Blender 5.3.1、Python、zstd、上述脚本与两个模型。先将 [桌上地球仪](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-tabletop.zip) 中的 tabletop.blend 放入工作缓存的 dispatch 目录，也可通过 --desk 直接指定它。使用新的输出目录，构建脚本会保护已有工程。

```bash
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
D="$A/sundial-rebuild"
render_supper() {
  nice -n 19 .venv/bin/python -B studio/render_queue.py blender -b --factory-startup \
    --offline-mode --disable-autoexec -t 2 --python-exit-code 1 "$@"
}
render_supper -P studio/sundial/build.py -- "$D" --preview 1 136 225 528
render_supper -P studio/sundial/build.py -- "$D"
render_supper "$D/shot.blend" -P studio/sundial/verify.py -- --labels "$D/labels.json"
```

预览默认 33%、6 采样。成片工程使用 EEVEE、16 采样、接触阴影、景深和运动模糊，输出到相对路径 `//frames/shot_`。复核脚本重新打开压缩工程，检查 528 帧的运动、纸张着陆、三次升盘、十二次翻页、六十盏灯、相机取景和资源打包。可选 labels.json 包含逐帧的关注点和关键区间的包围框。

## In English

A single crane shot closes *From Zero Metres to the Moon*. The paper dart enters through a café window and lands on a fork-shaped brass hand. Three detents raise breakfast, lunch and supper. A perpetual calendar turns from January to January, and sixty amber lights suggest the passing decades. The film editor supplies precise counts, titles, subtitles and sound.

Local frames 1–528 cover 158–180 seconds at 24 fps. The dart touches down on 83, the meals rise on 104, 136 and 168, and the twelve page turns start on 191 at seven-frame intervals. The last light comes on at 287. The camera pulls back for the closing composition. Titles have the left side of frames 385–528 and credits can use the lower margin.

Run the commands above from the repository root with Blender 5.3.1. The build appends the globe and tray from the packed desk atlas and both food models from the repository. It uses the original v1.2.0 itinerary as a keepsake. The final scene packs both 8K maps, has no external libraries and plays with auto-execution disabled. Map and station credits and the database link are listed above.
