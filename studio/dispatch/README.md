# 桌上的地球 · The desk atlas

[转动互动地球](https://boulea7.github.io/one-way-feast/) · [下载地球仪与三张 4K 图](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-tabletop.zip) · [English](#in-english)

手边这只地球仪装了 66,203 个停靠点。它由一根黄铜轴、每度一格的子午圈、两层地图和两色路径组成。把炸鸡桶藏起来，能看清澳大利亚东岸的线。把汉堡藏起来，可以看到印度洋。十个带玻璃头的图钉是沿途十家餐厅的位置。选中图钉的上层对象，就能在自定义属性里查到站号与编号。

| 压缩包文件 | 用途 |
|---|---|
| `tabletop.blend` | Blender 5.3 场景。打开后按 F12 重渲染。贴图已内嵌 |
| `tabletop.png` | 3840 × 2160 无字图，左侧留白供排版 |
| `zh.png`、`en.png` | 3840 × 2160 中英文封面 |
| `studio/` | 模型、地图、字版和复核脚本。重新生成时放回同一版本的仓库 |

### 细线代表什么

取 v1.2.0 的[联合站序](https://github.com/Boulea7/one-way-feast/blob/v1.2.0/data/records/both.csv)。每一段按下一家店着色。金色到达麦当劳，红色到达肯德基。跨海段按大圆方向抬起，方便看出弧线。抬升不代表航班或飞行高度。相邻坐标重合的那一段没有长度，因此没有独立线条。网页和图例另用虚实区分两色。纸飞机和散点是装饰。

公开使用无字底图时，请在图旁标注 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 和 ODbL 1.0，并保留衍生数据库下载链接。

地形来自 [Natural Earth](https://www.naturalearthdata.com/) 的 1:10m 陆地、湖泊及高分辨率晕渲底图。灰度压纹配合印刷色模拟地球仪表面，不代表测量高程。门店使用项目收录的开放数据，含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，详见发行包 `NOTICE.txt` 和[可下载数据库](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-data.zip)。这是独立作品，图案和餐点由本项目建模。

### 从仓库重建

在项目根目录运行。下方例子使用 Bash，Blender 5.3、安装了 `studio/requirements.txt` 的 Python 环境和在 `web/` 下安装的 npm 依赖。中文排版使用苹方。第一个命令下载并检查 Natural Earth 公开数据。这里复用仓库的餐点模型。也可按[参数建模指南](https://github.com/Boulea7/one-way-feast/tree/v1.3.0/studio/food)从零生成。

```sh
A="$HOME/.cache/one-way-feast/art"
python studio/globe/cartography.py "$A/globe"
python studio/dispatch/texture.py "$A"
mkdir -p "$A/food"
cp studio/food/miniatures.blend "$A/food/"
blender -b --factory-startup -t 2 --python-exit-code 1 -P studio/dispatch/build.py -- "$A" --width 3840 --samples 96 --name tabletop --save
blender -b --factory-startup --disable-autoexec -t 2 "$A/dispatch/tabletop.blend" --python-exit-code 1 -P studio/dispatch/verify.py
python studio/dispatch/cover.py "$A/dispatch/tabletop.png" "$A/dispatch/zh.png"
python studio/dispatch/cover.py "$A/dispatch/tabletop.png" "$A/dispatch/en.png" --en
python studio/dispatch/cover.py "$A/dispatch/tabletop.png" docs/tabletop.jpg --width 1920
python studio/dispatch/cover.py "$A/dispatch/tabletop.png" docs/tabletop-en.jpg --width 1920 --en
```

需要指定餐点文件时，用 `--meal`。在支持 Metal 的设备上，可在建模命令末尾追加 `--metal`。渲染使用 Cycles，设备和版本不同可能有细微差异。

## In English

Open `tabletop.blend` in Blender 5.3 and press F12. Both maps are packed. The serving tray, fries, sauce, burger, bucket, brass hardware, ten restaurant pins, paper plane and globe are separate objects. Select a pin’s parent for its station number and source ID. The combined v1.2.0 itinerary visits 66,203 distinct IDs. Each segment takes its destination’s colour. One consecutive pair shares a coordinate. The two arcs of colour can overlap in dense regions. The flight of the paper plane is decorative.

The pack includes a clean 4K render and two layouts. To rebuild from the versioned repository, use the commands above with Python, Blender and the web app’s fonts. The code samples work offline once the Natural Earth files, model and dependencies are present. See `NOTICE.txt` in the download for source credits.
