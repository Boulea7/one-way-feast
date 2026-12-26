# 太平洋上的日出

第 66 至 74 秒，24 fps，共 192 帧。双品牌路线的第 87 站位于夏威夷岛帕霍阿，第 88 站位于塔希提岛阿吕。两家都是麦当劳，球面短弧长 4,159.87558 公里。这是本版双品牌顺序中最长的一段。

镜头沿曲线轨道横移，向后拉开，逐渐露出天际线。太阳从地平线上升起的效果来自视点变化。天空和海洋用光线方向、掠射角与程序噪声着色。地表采用 [Natural Earth](https://www.naturalearthdata.com/) 地图，经 [studio/globe](../globe) 制作，嵌入工程。云、海面闪光和日出是艺术设计，未模拟实际日期、天气或潮汐。

金线在球面上的投影是两点间的大圆短弧。为了看清曲率，画面抬高了线条，放大了端点，弧顶高度没有交通含义。动画用球面线性插值取样，光点在第 85 帧抵达。亮线不代表存在直达航班或公路。门店数据来源及许可见 [NOTICE](../../NOTICE.txt)，发布地图画面时保留 © OpenStreetMap contributors · ODbL 1.0 和 [署名链接](https://www.openstreetmap.org/copyright)。

## 复现

使用 Blender 5.3、EEVEE、Python 3、Pillow、NumPy、zstd。先生成 [地球镜头的 atlas.png](../globe/README.md)，再从项目根目录运行，输出目录请选新路径。

```bash
PYTHON=.venv/bin/python bash studio/pacific/render.sh /tmp/pacific /tmp/feast-orbit/atlas.png
```

构建脚本保存自含式场景 `shot.blend`，重新打开并核对贴图、路线序号、大圆距离、513 个采样点和逐帧视口坐标。渲染脚本按 32 帧分组输出 `frames/shot_0001.png` 至 `frames/shot_0192.png`，检查尺寸、帧号、重复画面、亮度跳变、排字区域及工程路径。单独预览时，将地图文件复制到另一个新目录，并指定需查看的帧号。

```bash
mkdir /tmp/pacific-preview
cp /tmp/feast-orbit/atlas.png /tmp/pacific-preview/
blender -b --factory-startup -t 2 --python-exit-code 1 \
    -P studio/pacific/build.py -- /tmp/pacific-preview 1 28 49 85 116 192
```

`labels.json` 中的 `xy[帧号 - 1]` 依次为帕霍阿、阿吕和动态光点的投影。每个位置为一对像素坐标，原点在 3840 × 2160 画面左上角，横轴向右，纵轴向下。预览图为四分之一边长，排字时需按目标分辨率缩放。
