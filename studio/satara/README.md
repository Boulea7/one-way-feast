# 45 米外的下一站 · Satara

[看短片](https://boulea7.github.io/one-way-feast/?view=satara&clip=1) · [量一量](https://boulea7.github.io/one-way-feast/?view=satara) · [下载 4K](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-4k.mp4) · [下载工程与音乐](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-studio.zip) · [查地址](https://github.com/Boulea7/one-way-feast/tree/v1.8.0/sources/field/dec_satara)

一辆彩绘货车沿印度 48 号国道驶入萨塔拉。路旁两家店的地址里，村名不同，地号却都是 313/4。镜头从炸鸡桶切到汉堡，再升到两座屋顶上空。卷尺伸开，停在 **45.05 米**。

这是 v1.8.0 联合路线上的两站。用半径 6,371,008.8 米的球体计算两条公开记录的短弧，得到 45.048158 米。两家店入口的位置和可行走距离仍待核实。地号相同不能确认共用建筑。场景按一单位一米放置参考点，卷尺平移至前景，方便在同一视角读数。两段国道中心线取自 OSM。道路宽度、建筑外观、停车区、支路和植被均为美术设计。没有使用街景或商标贴图。

## 四个镜头

| 时间 | 帧，含首尾 | 画面与声音 |
|---|---|---|
| 0–4 秒 | 1–96 | 跟车。货车以 9 米每秒行驶，车轮按实际行程转动，近处发动机声逐渐退去。 |
| 4–7 秒 | 97–168 | 肯德基。左边滑入红色站牌，近景看炸鸡桶和 02 号铺。 |
| 7–10 秒 | 169–240 | 麦当劳。以同一构图切到另一座屋顶，右侧金色站牌给出相同地号。 |
| 10–20 秒 | 241–480 | 升高。卷尺从第 277 帧拉至第 381 帧，计数器与刻度声跟随尺头。最后四秒可对照两站。 |

## 直接看模型

解压工程包，使用 Blender 5.3.1 打开 `NH48.blend`。进入相机视图，沿时间轴标记拖动。文件已将食物、场景、材质和动画全部存入本地，无需安装插件或启用自动执行。可以单独移动这个文件。画面标注和混音在后期添加。工程的 `audio/measure.wav` 是使用 Sound 制作的原创配乐，`audio/satara.wav` 是含拟音的 48 kHz 双声道混音。全片没有旁白。网页和 4K 文件均提供可选的中文字幕和英文字幕，含关键音效说明。工程内的 `docs/` 目录保留两份 WebVTT 文件。

工程包只截取两条所需记录，保留全线站序。完整[点表与路线](https://github.com/Boulea7/one-way-feast/tree/v1.8.0/data/fieldcheck)及[源代码](https://github.com/Boulea7/one-way-feast/tree/v1.8.0/studio/satara)另附在 GitHub。使用原始工程时，可在解压目录中执行 `shasum -a 256 -c SHA256SUMS` 核对文件。

## 改镜头或重建

以下命令在解压目录运行。需要 Blender 5.3 系列、Python 3.13、FFmpeg 和 ffprobe。网页缩略图另外使用 cwebp。Blender 脚本只依赖内置模块和包内文件。用空目录保存新一轮结果，修改模型、相机、采样或分辨率后另选目录。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r studio/satara/requirements.txt
.venv/bin/python studio/satara/measure.py
blender -b --factory-startup --disable-autoexec -t 1 NH48.blend \
  --python-exit-code 1 -P studio/satara/inspect_scene.py
mkdir -p work
blender -b --factory-startup --disable-autoexec -t 1 \
  --python-exit-code 1 -P studio/satara/build.py -- work/rebuilt.blend
blender -b --factory-startup --disable-autoexec -t 1 work/rebuilt.blend \
  --python-exit-code 1 -P studio/satara/inspect_scene.py
```

`build.py` 从 `studio/food/miniatures.blend` 复制两套餐点实体，生成环境、楼体、量尺和镜头。`vehicles.py` 提供车辆网格。检验脚本独立计算两站距离，检查全部 480 帧的相机、行车方向、尺头、刻度和外部引用。想快速看构图可先出四帧。

```sh
blender -b --factory-startup --disable-autoexec -t 2 NH48.blend \
  --python-exit-code 1 -P studio/satara/render.py -- work/look 1280 8 19,145,218,478 CPU
.venv/bin/python studio/satara/finish.py work --probe 720
```

## 输出 20 秒正片

在 Apple Silicon 上使用 Metal。其他机器可以把 `METAL` 改为 `CPU`。程序逐帧写入临时文件，完成后改名。中断可以按原命令续渲。若手动替换某一帧，请保证尺寸、色彩和帧号相同。Cycles 采用 AgX，成片 3840 × 2160、24 帧每秒、H.264、BT.709。1080p 版本直接从合成画面输出。

```sh
blender -b --factory-startup --disable-autoexec -t 2 NH48.blend \
  --python-exit-code 1 -P studio/satara/render.py -- work/uhd 3840 18 1-480 METAL
.venv/bin/python studio/satara/mix.py audio/measure.wav work/mix.wav
.venv/bin/python studio/satara/finish.py work --mix work/mix.wav \
  --output work/satara-4k.mp4 --web work/satara.mp4
.venv/bin/python studio/satara/verify.py work/satara-4k.mp4 --proof work/sheet.png
.venv/bin/python studio/satara/verify.py work/satara.mp4 --web
.venv/bin/python studio/satara/web.py work/uhd --docs work/web --master work/satara-4k.mp4
```

字号与字宽使用包内的 Noto Sans SC、DM Sans、Barlow Condensed 和 IBM Plex Mono。中文字体按散列校验。站牌序号从实际点表读取，脚本会检查两站是否相邻。验片包括逐帧解码、时间戳、切镜、音轨、综合响度和四倍过采样真峰值。更换设备及渲染器版本可能产生微小差异。

## Credits

An independent short about two mapped references in Satara, India. The distance is a spherical calculation. The buildings and road widths are illustrations. No walking route, accessible entrance or current trading status has been confirmed.

[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Foursquare OS Places. See `NOTICE.txt`, the font notices under `fonts/` and the [reviewed sources](https://github.com/Boulea7/one-way-feast/tree/v1.8.0/sources/field/dec_satara). Brand names identify the restaurants. The project is independent of both companies.
