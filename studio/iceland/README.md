# 冰岛八站

这个 10 秒镜头从塞尔福斯的低空开始，沿第一段弧线越过山脊，靠近雷克雅未克的港湾，再向西飞过海面。第八声玻璃音落在雷克雅内斯拜尔。镜头随后抬升，让观众看清首都圈的六个近邻和两端的长距离。

`data/stores.csv` 提供门店坐标，`data/iceland.json` 提供访问次序。镜头沿用项目的球面半径 6371.0088 千米，把相邻门店间的大圆短弧投影到 ISN93 / Lambert 1993（EPSG:3057），全长约 94.22992 千米。淡色细线是路网，金色弧线展示球面距离模型。弧线高度是制图效果，没有对应的航线或行车里程。

地形以官方 10 米高程数据为基础。20 米纹理保留细部，160 米间隔的网格生成立体起伏。垂直方向放大 5.8 倍。海岸渐变表示距岸远近，颜色不表示水深。镜头内每个地标的位置固定，标记大小随取景范围略作调整。

## 剪辑

- 3840 × 2160，24 fps，240 帧。序列名为 `frames/shot_0001.png` 到 `frames/shot_0240.png`，配乐和字幕另行合成。
- 在正片第 44 秒切入，第 54 秒切出。第 1、25、49、73、97、121、145、169 帧各点亮一站，对应第 44 至 51 秒。第 204 帧起八站全部落在左右各留 5% 的画面内。
- 标题建议放在宽度 5%–32%、高度 6%–17% 的左上角。下方 82%–94% 适合字幕。
- `labels.json` 按访问顺序保存八站，`xy[帧号-1][站号-1]` 是标记中心在 4K 画面的像素坐标，原点在左上角。仅在帧号达到该站的 `frame` 且坐标位于画面内时绘制文字。门店相距较近时，建议只显示当前站。
- `shot.blend` 内嵌底图，各站、弧线和相机可分别编辑。时间轴标记对应八次到达。若只需重新渲染，打开这个文件即可，无需重取数据。

## 重建与复验

从项目根目录运行。需要 Blender 5.3 的 EEVEE、curl、zstd 命令行，以及安装 NumPy、SciPy、Pillow 和 pyproj 的 Python 3 环境。首次重建请用新输出目录。缓存、帧序列和工程都保存在该目录内。

```bash
PYTHON=.venv/bin/python nice -n 15 bash studio/iceland/render.sh /tmp/feast-island all
```

如多组镜头共用一块 GPU，可将环境变量 `BLENDER_QUEUE` 指向接收 Blender 命令并负责排队的 Python 脚本。每次 Blender 运行限制为两条渲染线程，每批 48 帧。阶段参数可将工作拆开。

- `map` 用 HTTP Range 读取官方 GeoTIFF 的西南部分，下载 IS 50V 矢量资料，并生成 `surface.npy` 和 `atlas.png`。校验高程与各图层栅格指纹，官方更新后可能需要复用上一次构建保留的 `tiles/` 和三个 GeoJSON 文件。
- `scene` 仅依赖已有的 `surface.npy`、`atlas.png` 及项目点位和次序。生成相机轨迹、场景、字幕坐标，再从磁盘重新打开场景检查贴图、输入指纹、弧线端点、点亮时刻及 240 帧投影。
- `frames` 从已有 `shot.blend` 渲染序列，需要同目录的 `labels.json` 供检查。
- `check` 重做场景与原始帧检查，校验工程和 PNG 元数据中是否存在私人路径，解码每帧核对分辨率、帧号、像素去重、标记位置，并输出 `SHA256SUMS`。

## 来源与署名

[ÍslandsDEM v1.0](https://leidbeiningar.natt.is/instruction/3dprinting) 与 [IS 50V](https://www.natt.is/en/resources/geospatial-data/base-map-data) 来自冰岛自然科学研究所 Náttúrufræðistofnun。依据[研究所开放数据说明](https://www.natt.is/en/resources/open-data)，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。镜头裁切了范围，重新采样、着色、晕渲并夸大高差。

> ÍslandsDEM v1.0 and IS 50V Strandlína, Vatnafar, Samgöngur by Náttúrufræðistofnun, CC BY 4.0. Adapted for 3D relief and animation.

2026-12-19 UTC 读取 [10 米 GeoTIFF](https://ftp.natt.is/gisdata/raster/IslandsDEMv1.0_10x10m_isn93_zmasl.tif) 和 [IS 50V WFS](https://gis.natt.is/geoserver/IS_50V/ows?service=WFS&version=2.0.0&request=GetCapabilities)。海岸线版本为 2026-11-23，水系为 2025-01-29，交通路网为 2026-08-25。

门店数据的其他来源和许可见项目根目录 `NOTICE.txt`。公开使用时请在地图画面保留 © OpenStreetMap contributors · ODbL 1.0，并在片尾或说明附上 [OpenStreetMap 版权说明](https://www.openstreetmap.org/copyright) 及上述地形数据署名。
