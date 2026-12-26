# 三个尽头

一辆红色旅行车从左岛出发，过吊桥，在中央路口转向上方小岛。它绕过小岛的回车坪后沿同一座桥返回，接着驶向右岛。金线表示首次通过，橘红线覆盖重走的路段。左岛和右岛分别占用了起点与终点，第三个尽头就必须折返。三个岛用于示意[支路证明](../../report/roads.md)，位置、尺度和桥型都经过设计。

## 镜头

十秒单镜头，3840 × 2160，24 fps。下表按第一帧在全片第 14 秒计算。画面不含声音、题字和字幕。全景上方约 18% 和下方约 15% 留给后期。

| 帧 | 全片秒数 | 动作 |
| --- | --- | --- |
| 1 | 14.00 | 低机位，左岛起点 |
| 13 | 14.50 | 小车起步 |
| 49 | 16.00 | 经过吊桥桥塔，镜头升高 |
| 73 | 17.00 | 三个尽头同框 |
| 85 | 17.50 | 从中央路口转上中桥 |
| 118–148 | 18.88–20.13 | 在上方小岛掉头 |
| 150–178 | 20.21–21.38 | 回程逐段覆盖金线 |
| 181 | 21.50 | 转向右岛 |
| 230–240 | 23.54–23.96 | 到达，终点环亮起 |

## 重建

使用 Blender 5.3.1 的 EEVEE、zstd 命令行及带有 Pillow 的 Python 3 环境。从仓库根目录执行，指定一个没有旧场景和序列的目录。全程使用本地程序和脚本生成的几何体，无需外部贴图。

```bash
PYTHON=.venv/bin/python bash studio/bridges/render.sh /tmp/feast-bridges
```

共享渲染机上可将环境变量 `BLENDER_QUEUE` 指向接收完整命令的 Python 排队脚本。每批 40 帧，渲染完会释放队列。只看构图时可以直接调用构建脚本，输出少量低分辨率预览。

```bash
blender -b --factory-startup -t 2 --python-exit-code 1 -P studio/bridges/build.py -- \
  /tmp/feast-bridges-preview --preview 1 41 130 165 240 --scale 33 --samples 8
```

- `shot.blend` 是完整的可编辑场景，使用相对输出路径。车辆、前轮转向、金线和橘红线的进度都由同一条路径的行驶距离生成。打开后停在第 196 帧，时间轴带有动作标记。
- `frames/shot_0001.png` 到 `frames/shot_0240.png` 是 RGB 序列。渲染脚本会重新打开场景，核对路径、端点、重走方向和车辆在每一帧的位置，再解码全部 PNG，检查文件名、分辨率、帧号、空帧、重复帧和相邻帧亮度突变。
- `labels.json` 的 `xy` 数组记录 240 帧的三组 `[x,y]` 坐标，顺序为左岛、上岛、右岛。坐标按 4K 像素计算，原点位于左上角，画面外的投影值也保留。左右两岛取黄铜环圆心，上岛取回车弯道中心绿色圆台的顶面圆心。
- 复验已有序列可运行 `.venv/bin/python studio/bridges/check.py /tmp/feast-bridges`。仅核对场景的路径信息可追加 `--scene-only`。

单独从保存好的场景重算标注坐标时，用同一个 Blender 版本执行以下命令。

```bash
blender -b --factory-startup /tmp/feast-bridges/shot.blend -t 2 --python-exit-code 1 \
  -P studio/bridges/verify.py -- --labels /tmp/feast-bridges/labels.json
```
