# 片头 · 芝麻与炸鸡

一条 7 秒的连续镜头。相机从顶包上的芝麻沿弧线后退，焦点从面包表面移到逐层合拢的汉堡，最后横移至双餐全景。第 61 帧起画面左侧 42% 留给合片时的标题。推荐将文字放在距左边 5%–40%、距顶部 15%–77% 的区域，避开台面反光。

镜头以 24 fps 对齐 120 BPM 的《子午线》，片头第 1 帧对应原声第 0 秒。PNG 不含字幕、水印和音轨。

| 时间 | 帧号 | 落位 |
| --- | --- | --- |
| 2.00 秒 | 49 | 底包触台 |
| 2.25 秒 | 55 | 下层生菜 |
| 2.50 秒 | 61 | 第一层肉饼和芝士 |
| 3.00 秒 | 73 | 洋葱、第二层肉饼和芝士 |
| 3.25 秒 | 79 | 番茄 |
| 3.50 秒 | 85 | 上层生菜和酸黄瓜 |
| 4.00 秒 | 97 | 顶包和酱汁 |

## 工程与修改

`build.py` 从 `../food/miniatures.blend` 拷贝两个食物集合，保留每个食材的网格和程序材质，在副本里细化芝麻和表皮。相机、光源、七组食材的位移和着地回弹均已烘焙到可编辑的关键帧。输出的 `shot.blend` 可以独立打开、改灯光、调整关键帧和渲染。它不依赖外部贴图、脚本、插件或原模型文件。需要重算运动时，编辑 `motion.py` 中的 `DROPS` 和 `lens()` 后重建。

## 重建

项目根目录运行，使用 Blender 5.3.1、EEVEE、Python、NumPy、Pillow 和 zstd。以下命令会重写目标目录下的同名产物。多组镜头共享显卡时可在下方函数里加入自己的 GPU 队列。

```sh
ART="$HOME/.cache/one-way-feast/art"
OUT="$ART/prologue"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
prologue_blender() {
  nice -n 15 blender -b "$@"
}

prologue_blender -t 2 --factory-startup --python-exit-code 1 \
  -P studio/prologue/build.py -- "$OUT" --preview 1 31 39 44 49 61 121 168 \
  --width 960 --samples 32

prologue_blender -t 2 --factory-startup --python-exit-code 1 \
  -P studio/prologue/build.py -- "$OUT"
prologue_blender "$OUT/shot.blend" -t 2 --python-exit-code 1 \
  -P studio/prologue/check_scene.py
```

预览在 `preview/`。场景检查会重新打开工程，核对外部依赖、落位次序、食物与台面的接触及投影边界。位移检查以原模型组装状态为基准。完整渲染分成 7 批，任意一批中断后可以单独重跑。

```sh
for start in 1 25 49 73 97 121 145; do
  prologue_blender "$OUT/shot.blend" -t 2 --python-exit-code 1 \
    -s "$start" -e "$((start+23))" -a || break
done
nice -n 15 .venv/bin/python -B studio/prologue/check_frames.py "$OUT"
```

正式输出为 `frames/shot_0001.png` 至 `frames/shot_0168.png`，3840 × 2160，8 位 RGB。检查脚本会解码全部图像，核对帧号、尺寸和本机路径，检测重复帧、空帧、标题区亮度及结尾横移时的亮度突变。
