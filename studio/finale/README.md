# 把地球端上餐桌

第 74 至 80 秒，24 fps，3840 × 2160，144 帧。前两秒从地平线拉到餐桌，随后视野缓缓西移，掠过亚洲、印度洋和东非。镜头在同一个三维场景内连续移动。左侧约四成留给后期排字。

- 地表使用项目 `studio/globe` 制作的 8192 × 4096 Natural Earth 晕渲图，直接打包进 `shot.blend`。按原始经纬度将 41,717 家麦当劳标为金色灯点，将 24,126 家肯德基标为红色灯点。灯点大小为展示效果，密集或同位置门店会重叠。天空星点仅作装饰。
- 瓷盘沿剖面旋转成形，圈足和盘心一体，盘沿另有金线和刻度。盘心用反射向量与球体求交，再按地球同一转角读取底图，表现下半球的柔和倒影。倒影仅含地表底图。灯点、金线及餐具可分别编辑。
- `motion.py` 控制相机、焦点和自转。修改自转时请重新运行 `build.py`，同步更新釉面倒影。片头微距以镜头光轴与球面的交点为焦点，拉开后将焦点移入餐桌景深范围。

## 复现

在项目根目录运行。使用 Blender 5.3、EEVEE、Python 3、NumPy、Pillow 和 zstd。本例复用相邻的 `globe/atlas.png`，也可向构建脚本传 `--atlas` 指定路径。本机共享 GPU 时经队列脚本依次执行。下列命令复现原始设置，输出到新目录，避免覆盖已有成果。

```bash
work="$HOME/.cache/one-way-feast/art/finale-rebuild"
runner=(nice -n 15 blender -b --factory-startup)
"${runner[@]}" -t 2 --python-exit-code 1 -P studio/finale/build.py -- "$work" --preview 1 19 31 43 49 121 144
```

预览写入 `preview/`，不生成交付序列。加入 `--proof` 可同步保存并重新打开工程，自动执行 `verify.py`。确认镜头后再构建工程、核验坐标及构图、分批渲染和逐帧检查。

```bash
"${runner[@]}" -t 2 --python-exit-code 1 -P studio/finale/build.py -- "$work"
"${runner[@]}" "$work/shot.blend" -t 2 --python-exit-code 1 -P studio/finale/verify.py
for first in 1 37 73 109; do
    "${runner[@]}" "$work/shot.blend" -t 2 --python-exit-code 1 -s "$first" -e "$((first + 35))" -a || break
done
.venv/bin/python -B studio/finale/check_frames.py "$work"
```

`verify.py` 逐店核验位置和来源指纹，检查贴图、相机、球底高度、画幅和后四秒构图。`check_frames.py` 解压工程查找机器路径，解码 `frames/shot_0001.png` 至 `frames/shot_0144.png`，检查帧号、分辨率、重复帧、亮度突变和字幕区亮度。

底图和门店来源沿用[地图镜头说明](../globe/README.md)及项目声明。Made with Natural Earth. © OpenStreetMap contributors · [ODbL 1.0](https://www.openstreetmap.org/copyright)。
