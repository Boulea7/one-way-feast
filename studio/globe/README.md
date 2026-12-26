# 一条会转动的路线

这个镜头从北美拉远，越过大西洋，在东亚一侧停下。播放头移动的是镜头，整条路径从第一帧就已可见。金黄点是麦当劳，朱红点是肯德基。浅琥珀色曲线按 `data/routes/both.csv` 的顺序穿过两类点，末端不闭合。近邻和同坐标门店在画面上可能重叠。

弧线在球面上的投影沿大圆短弧。为展示跨海段，曲线向外抬高，抬升量与真实飞行高度、可用航班及路网均无关。陆地相对海洋的隆起仅用于显示海岸，山脉明暗来自晕渲图。背景星点是装饰。

## 重建

从项目根目录运行。使用 Blender 5.3 的 EEVEE、FFmpeg（含 libx264 和 ffprobe）、zstd 命令行和带有 NumPy、Pillow、GeoPandas、Pyogrio 的 Python 3 环境。请指定新的输出目录，脚本会拒绝覆盖已有成片。

```bash
PYTHON=.venv/bin/python nice -n 15 bash studio/globe/render.sh /tmp/feast-orbit all 4k
```

第二个参数 `all` 按顺序生成双品牌和两个单品牌的场景及静帧。双品牌成品在输出目录，单品牌成品在其下的 `mcd/` 和 `kfc/`。主镜头采用双品牌路线。如果换成 `both`、`mcd` 或 `kfc`，则只构建指定场景并为其导出主镜头。第三个参数 `4k` 选择原生 3840 × 2160。省略或填写 `1080p` 时主镜头为 1920 × 1080。静帧始终为 4K。

`all 4k` 另外输出三组各 4 秒的透视镜头。每组都从对应场景读取完整路径。镜头按地理坐标跟踪目标，保留左侧 38% 供后期叠字。每组的 `shot_0001.png` 至 `shot_0096.png` 为 3840 × 2160、24 fps 的原始序列。

| 目录 | 片中位置 | 画面 |
| --- | --- | --- |
| `cuts/kfc/` | 54–58 秒 | 从印度越过孟加拉湾，向东南亚推进 |
| `cuts/mcd/` | 58–62 秒 | 沿美国东海岸向东北移动 |
| `cuts/both/` | 62–66 秒 | 从地中海和欧洲上空拉远至整颗地球 |

脚本仅读取对应的 `data/routes/*.csv` 和 `data/stores.csv`，不重新求解。首次构建会下载三份地图数据并校验 SHA-256。已有与发行版指纹一致的 `atlas.png` 和 `shelf.raw` 时，可将环境变量 `MAPS` 指向二者所在目录，离线复用底图。构建脚本仅在全新的后台 Blender 实例中工作。

- `one-way-feast.blend` 内嵌贴图，场景自定义属性保留两份输入文件的 SHA-256。门店点和路线是分离的可编辑对象。
- `hero0174.png` 是 3840 × 2160 静帧。
- `frames/atlas_0001.png` 至 `frames/atlas_0288.png` 是主镜头原始序列。无声的 `orbit.mp4` 与原始序列同分辨率，24 fps、12 秒。
- `verify.py` 重新打开已保存的场景，检查文件指纹、每家店的点位、曲线顺序与插值、起终点、贴图和帧率。
- `check_render.py` 解压场景检查本机路径，读取所有 PNG 校验帧号及像素去重，检查透视镜头字幕区的暖色路线侵入，解码视频核对分辨率、帧率、时长与帧数，生成 `SHA256SUMS`。进入输出目录后可用 `shasum -a 256 -c SHA256SUMS` 复验。

原始静帧和无声动画供后期叠字。公开使用时请在地图画面保留清晰的 © OpenStreetMap contributors · ODbL 1.0，并在片尾或说明附上 [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright) 及项目数据来源。

## 地图

Made with Natural Earth. [晕渲图](https://www.naturalearthdata.com/downloads/10m-raster-data/10m-shaded-relief/)和[陆地与湖泊矢量数据](https://www.naturalearthdata.com/downloads/10m-physical-vectors/)采用 1:10m 比例尺，按[官方声明](https://www.naturalearthdata.com/about/terms-of-use/)属于公有领域。门店和路线数据的来源与许可见项目根目录说明。
