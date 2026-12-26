# 伊基托斯 · 河上的清晨

《单程食旅 · 两处换线》片尾的 16 秒。底片从南美地图落到亚马孙河，最后把太阳留在画面右上方，接清晨列车。Blender 5.3.1，EEVEE，3840 × 2160，24 fps。片内没有文字或品牌标志，地名、署名和字幕由剪辑添加。

## 镜头与标注

本地第 `f` 帧对应正片 `64 + (f - 1) / 24` 秒。镜头在第 145 和 265 帧切换。相机、景深、飞机、船和鸟翼都有原生关键帧。

| 帧 | 正片 | 画面 |
| --- | --- | --- |
| 1–144 | 64–70 秒 | 青绿与黄铜的南美浮雕。第 23 帧亮起普卡尔帕旧点，第 38 帧亮起伊基托斯候选点。第 49–103 帧逐段显示大圆测距虚线，第 103 帧伊基托斯再闪一次。 |
| 145–264 | 70–75 秒 | 镜头沿河下降，右岸小城逐渐展开。八只金刚鹦鹉向左掠过，鸟群锚点第 181–210 帧在画内，第 200 帧过中央。 |
| 265–384 | 75–80 秒 | 低机位跟随客船。水上飞机从左飞往右，机身锚点第 295–348 帧在画内，第 317 帧过中央，第 336 帧附近掠过太阳。末帧日心在 (3168, 422)。 |

`labels.json` 共 384 条记录，第 `f` 帧取数组下标 `f - 1`。各锚点为 4K 左上角原点的像素 `[x, y]`，保留两位小数。离开画面或转到相机后的锚点不要叠字。

* 地图的 `Pucallpa`、`Iquitos` 指向标钉轴心，亮起之前也有坐标。`measure` 是抬高后的测距弧中点。建议第 103–144 帧在左侧 30% 放「球面相距 533.136 公里」。
* 河景的 `boat` 在客船水线，`town` 是伊基托斯候选坐标在微缩场景中的投影，只用作城市级锚点。`sun` 指向日心。第 145–264 帧另有 `birds`，第 265–384 帧另有 `plane`。河景可在左侧叠暗渐变，避开鸟群和飞机入画时段，底部 15% 留给字幕。

## 地理与叙事边界

| 参考点 | 记录 | 纬度 | 经度 |
| --- | --- | ---: | ---: |
| 普卡尔帕地区，Yarinacocha，Plaza Vea | [旧表](../../data/stores.csv) `k-b326764310be4` | -8.3847092 | -74.5562675 |
| 伊基托斯，Mall Aventura，FC-10 | [复核表](../../sources/field/andes/review.csv) `k-5be4f7b9443a0`，建议补入 | -3.7645042 | -73.2673200 |

[安第斯核查记录](../../sources/field/andes/README.md)保留了[Entel 2025 年 7 月名录第 3 页](https://entel.cdn.modyo.com/uploads/518276f9-a030-4f49-a81a-28c5e4a9759c/original/locales-kfc-31-07-2025.pdf#page=3)和其他历史证据。伊基托斯沿用商场内的 Foursquare 参考点，不能据此定位柜台、入口或判断当前营业状态。

原表 24,126 个肯德基点中，最近点与候选点的大圆距离为 533.135517 公里，按半径 6,371.0088 公里计算。这个数字只描述两点间距，不可用作公路里程、航程或插入新站后的路线增量。[洛雷托地区资料第 18 页](https://sinia.minam.gob.pe/sites/default/files/siar-loreto/archivos/public/docs/680.pdf#page=18)介绍了当地与全国公路网隔离的情况。影片用河船和飞机表现交通条件，具体班次和行程须另查。

* 大地图以西经 73.91°、南纬 6.08° 为中心，球半径 63.710088，1 场景单位对应 100 公里。地表由 1344 × 1024 个顶点组成，叠加 5376 × 4096 彩色底图，河流和海岸均来自 Natural Earth。由西北向晕渲图做带限反演得到雕塑起伏，归一化后振幅系数为 0.26，秘鲁底座高 0.27，其他陆地高 0.12，海面为零。高度与近岸色带均作艺术处理。地球上的两支标钉来自真实经纬度。按大圆取 401 个样点，虚线抬高以便读图。
* 河景采用 WGS84 方位等距投影，中心为西经 73.248°、南纬 3.75°，横轴向西，纵轴向南。主河道以 Natural Earth 的 Amazonas 中心线为依据，取附近 14 个控制点做三次样条插值，平面每单位约 100 米。支流、岛屿、岸线、河宽和城镇建筑为微缩示意。树木、交通工具和动物均放大，位置、速度与日照不适合测量或导航。
* 倒影由水下镜像几何、程序水纹、动态光斑和尾流共同构成。晨雾用随距离变化的材质着色表现。造型辅助函数沿用本项目 [nighttrain](../nighttrain/) 的网格构造方法。所有几何、材质、动画及地图图像随工程保存，另附 JSON 供后期使用。

## 重建与抽检

在项目根目录执行。预处理使用项目 Python 环境中的 NumPy、SciPy、Pillow、OpenCV、pyogrio、GeoPandas、Shapely、pyproj。Blender 脚本使用其内置 Python。以下命令沿用共享工作站的 GPU 排队器。

```sh
export OPENBLAS_NUM_THREADS=1
a="$HOME/.cache/one-way-feast/art"
d="$a/iquitos-rebuild"
s=studio/iquitos
nice -n 18 .venv/bin/python -B "$s/terrain.py" "$d"
nice -n 18 .venv/bin/python -B "$a/blender_queued.py" blender -b --factory-startup --disable-autoexec -t 3 \
  --python-exit-code 1 -P "$s/build.py" -- "$d"
nice -n 18 .venv/bin/python -B "$a/blender_queued.py" blender -b --factory-startup --disable-autoexec -t 3 \
  --python-exit-code 1 "$d/shot.blend" -P "$s/verify.py" -o "$d/proof_####" -f 1,126,199,320,384
```

使用空输出目录。重建会改写同名文件。`terrain.py` 按 SHA-256 验证 Natural Earth 压缩包，先查输出目录及项目的 globe、brazilmap、geo 缓存，缺失时从 Natural Earth 的 S3 下载。重建结果包括 `Peru.png`、`Peru.npy`、`river.npy` 和 `plan.json`。`build.py` 生成 `shot.blend` 和 `labels.json`。最后一条命令重新载入工程核验并输出五张 4K 样张，去掉 `-o` 和 `-f` 及其参数可单独核验。工程保存为 12 采样 RGB PNG，相对输出路径为 `//frames/shot_`。

`verify.py` 复算全表最近点及距离，核对坐标、内嵌图像和外部库，逐帧重投影全部锚点并检查三个镜头内跟踪点的速度和加速度。另查 18,351 条地图视线是否被地形挡住。每帧检查两艘行驶船只的水线采样点，保留 `river.npy` 才会执行该项。飞机锚点进入画面前 6 帧到离开后 6 帧之间，以三角网格 BVH 对机身、螺旋桨、机翼和浮筒与岸边高树及建筑做相交检测。该项只查整数帧和指定物体。

## 署名

地貌及水系使用公共领域的 [Natural Earth](https://www.naturalearthdata.com/) 1∶1000 万比例尺的 Shaded Relief、Map Units、Lakes、Rivers + Lake Centerlines、Admin 1 Lines。门店数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)（ODbL 1.0）、Overture Maps Foundation、Foursquare OS Places。公开展示和再分发时按[项目署名及许可](../../NOTICE.txt)保留完整说明和数据获取途径。
