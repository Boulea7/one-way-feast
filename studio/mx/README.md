# 两家，还是一家？ · ¿Una o dos?

[播放 24 秒短片](https://boulea7.github.io/one-way-feast/?view=mexico) · [Ver con subtítulos en español](https://boulea7.github.io/one-way-feast/?view=mexico&lang=es) · [4K 影片](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-4k.mp4) · [独立 Blender 工程包](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-studio.zip) · [两组证据](https://github.com/Boulea7/one-way-feast/tree/v1.8.1/sources/field/dec_mexico)

**两点相隔 316 米，计两家。相隔 99 米，为什么只计一家？** 决定站数的是门店身份。影片用两个城市的肯德基对照，最后在两张小票上盖章。

- **梅里达**的红线连着 v1.8.1 联合路线的第 61,300 站和 61,301 站。67 街的 1129 店和 65 街的 1397 店分别出现在订餐目录里。两站的路线参考点相距 316.341949 米。影片先看 65 街，再看 67 街。地图上的行进方向从 67 街到 65 街。
- **韦拉克鲁斯**的虚线只比较原始 DENUE 记录 `11786131` 和 `12296890`。两个点相距 99.038103 米。同街区，同经营者，只有后者列出 A15 和 A16。州政府公开票据的索引文本写作 L15A-L16A，票号以 1439 开头。两家订餐平台只查到一个独立店号 1439，本轮暂计一站。地图上的问号保留了这个疑点。

两次测量都使用半径 6,371,008.8 米的球体，保留小数便于复算。名录坐标可能落在临街面，公开资料未确认柜台位置、入口和今日营业情况。模型中一单位等于一米，两组地图各自以短弧中点附近为原点，东西和南北轴按同一比例缩放，使点距等于球面短弧长度。道路中心线与部分建筑轮廓取自 OpenStreetMap。路宽、街边房屋、摊位、树木、车辆、商场、菜单和小票均为创作。片中店号帮助辨认案例，不能据模型还原实店外观。

En Mérida se cuentan dos sucursales con números distintos. La línea roja une dos paradas consecutivas del itinerario. En Veracruz, la línea discontinua une dos ubicaciones del DENUE. Por ahora solo se cuenta una sucursal. Las distancias se calculan sobre una esfera. Las fachadas y el mostrador son recreaciones. Los horarios, las entradas y el acceso siguen pendientes de verificación.

## 七个镜头

| 帧，含首尾 | 动作 | 核查依据 |
| --- | --- | --- |
| 1–72 | 秤针摆动，镜头上升到纸星 | 梅里达街景引子 |
| 73–144 | 拉远，露出 65 街的红白雨篷 | 门牌 476，店号 1397 |
| 145–204 | 沿街切到深色雨篷 | 67 街，店号 1129 |
| 205–288 | 俯瞰街区，红线缝合两站 | 34 帧读数跟随线长 |
| 289–384 | 第二座城市，问号与虚线 | 两条名录记录 |
| 385–480 | 从炸鸡桶拉到柜台全貌 | 一个店号，两个铺位 |
| 481–576 | 两张小票入画，印章依次落下 | 结果为 2 和暂定的 1 |

## 重建与审片

下载并解压独立工程包。`Una-o-dos.blend` 可以单独移动，在 Blender 5.3.1 中从相机视图查看动画，场景没有外部路径。字卡、字幕和原声在后期加入。使用 Sound 制作的原创器乐见 `audio/original.wav`。`mix.py` 取用其中一个乐句，把最后的和弦对准第 529 帧，并用固定随机种子合成秤针、纸张、地图钉和印章声。混音见 `audio/mezcla.wav`。

在解压目录运行下列命令。需 Python 3.13、Blender 5.3 系列、带 libx264 的 FFmpeg、ffprobe。网页缩略图另用 cwebp。选一个新的输出目录，已有同名 PNG 会被跳过。Windows 可将 `.venv/bin/python` 替换为虚拟环境中的 Python 路径。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r studio/mx/requirements.txt
.venv/bin/python studio/mx/survey.py --current --archive sources/field/dec_mexico/map/0.json
.venv/bin/python studio/mx/prepare.py work/input
blender -b --factory-startup --disable-autoexec -t 2 Una-o-dos.blend \
  --python-exit-code 1 -P studio/mx/inspect_scene.py
blender -b --factory-startup --disable-autoexec -t 2 \
  --python-exit-code 1 -P studio/mx/build.py -- work/input work/rebuilt.blend master
blender -b --factory-startup --disable-autoexec -t 2 work/rebuilt.blend \
  --python-exit-code 1 -P studio/mx/inspect_scene.py
```

快速检查构图和字卡，渲染器最后一个参数可选 `CPU` 或可用的 Cycles 后端。影片使用 Apple Metal 和每像素最多 24 个样本。不同设备的降噪及编码结果可能有细微差别。

```sh
blender -b --factory-startup --disable-autoexec -t 2 Una-o-dos.blend \
  --python-exit-code 1 -P studio/mx/render.py -- work/look 1280 8 24,68,118,153,274,354,385,460,532,565 CPU
.venv/bin/python studio/mx/finish.py work --probe 1280
```

下列流程生成 576 帧、24 fps 的 4K 母版。网页影片直接读取同一组 RGB 合成帧。母版含中英西三条可选字幕，网页版读取对应的 WebVTT。

```sh
blender -b --factory-startup --disable-autoexec -t 2 Una-o-dos.blend \
  --python-exit-code 1 -P studio/mx/render.py -- work/uhd 3840 24 1-576 METAL
.venv/bin/python studio/mx/mix.py audio/original.wav work/mix.wav
.venv/bin/python studio/mx/finish.py work --mix work/mix.wav \
  --output work/mexico-4k.mp4 --web work/mx.mp4
.venv/bin/python studio/mx/verify.py work/mexico-4k.mp4 --proof work/frames.png
.venv/bin/python studio/mx/verify.py work/mx.mp4 --web
.venv/bin/python studio/mx/web.py work/uhd --docs work/web --master work/mexico-4k.mp4
```

## 来源

Fuente: INEGI. Directorio Estadístico Nacional de Unidades Económicas (DENUE), mayo de 2026. Se seleccionaron y transformaron registros para esta investigación independiente. [Condiciones de uso](https://www.inegi.org.mx/inegi/terminos.html).

街道和建筑数据为 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 ODbL 1.0。工程包含 2026-12-29 15:26:19 UTC 的 Overpass 响应及对应查询。`data/fieldcheck/stops.csv` 在工程中只收录三站，完整数据库和归属说明见[发行版](https://github.com/Boulea7/one-way-feast/releases/tag/v1.8.1)和根目录 `NOTICE.txt`。随包四套字体及许可在 `fonts/`。本作独立制作，不代表肯德基或麦当劳。
