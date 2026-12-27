# 一线光 / A little light remains

《从零米到月亮》150–158 秒，24 fps，镜头帧号 1–192。相机从肯德基红方戳斜侧面后退，经过三只带发条冠的黄铜仪表，绕回正面。表内两只开孔齿轮各带一根齿条。象牙色下爪向上走，带路线印记的上爪向下走。标牌翻过四分之一圈时，乳白玻璃后仍透出一道暖光。

## 这道缝代表什么

只比较同一批已收录点位和同一模型。记已找到路线长度的上界为 U、经证明的下界为 L，则 **L ≤ 最短长度 ≤ U**。项目 `gap_ceiling_pct` 按 `100 × (U − L) / L` 向上取整到 0.01 个百分点。以现有行程为分母的可节省比例也受此值约束。即使三项均小于 1%，仍可能有更短的路线。

只有停稳的间距按数据绘制，1 个百分点在局部放大尺上为 0.178 场景单位。运动曲线示意上下界收紧。它没有记录求解器历程。圆周刻线为装饰，表顶 01–03 是路线编号。品牌从左至右为肯德基、麦当劳、两家都吃。

## 剪辑与拟音

| 局部帧 | 全片时间 | 动作和声音 |
| --- | --- | --- |
| 1–34 | 150.00 秒起 | 红方戳特写拉至三只表，轻微齿轮声 |
| 55、67、79 | 152.25、152.75、153.25 秒 | 三根下齿条先后抵住止挡，三次轻响 |
| 97、109、121 | 154.00、154.50、155.00 秒 | 上爪停住，铭牌完成翻转，金属卡扣声，依次上字 |
| 121–192 | 155.00–158.00 秒前 | 三条光缝和百分数同框，向餐盘钟过渡 |

原始工程的黑色读数面留空。剪辑用同目录 `labels.json` 的 `frames[f-1].plates[key]`。key 为 `kfc`、`mcd`、`both`。自各自的 `read_from` 起在 `xy` 居中叠加白色或象牙色百分数，可用 `quad` 做透视校正，四角顺序为左上、右上、右下、左下。`jaws` 是上、下触面的投影。3840×2160 左上原点，建议实际字形高 88–94 px，宽不超过 380 px。底部 x420–3420、y1820–2070 留给字幕。声音与中文说明由剪辑加入。

## 重建与复核

从仓库根目录运行。需要 Blender 5.3.1、zstd 和开场工作目录内的 `stamp/plex.ttf`、`stamp/grotesk.ttf`。两款开放字体 IBM Plex Mono 和 Space Grotesk 只留下本片字形的几何体。模型、动画、程序化材质都随工程保存。无外部媒体、外链库或启动脚本。成片工程使用 EEVEE 18 采样，3840×2160，PNG RGB 8 bit，输出 `//frames/shot_`。

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
D=studio/gauges
B=data/revised/bounds.json
run_gauge_blender() {
    nice -n 19 .venv/bin/python -B studio/render_queue.py blender -b --factory-startup \
        --offline-mode --disable-autoexec -t 2 --python-exit-code 1 "$@"
}
nice -n 19 .venv/bin/python -B "$D/motion.py"
run_gauge_blender -P "$D/build.py" -- "$A" --preview 1 96 192 --scale 25 --samples 6
run_gauge_blender -P "$D/build.py" -- "$A" --bounds "$B"
run_gauge_blender "$A/gauges/shot.blend" -P "$D/verify.py" -- --bounds "$B"
```

预览输出 `gauges/preview_NNNN.png`。预览未指定数据时以 0.87、0.96、0.84 作为试拍值。正式构建默认检查 `data/revised/bounds.json` 内三组上下界和向上舍入值。旧证书若仍有 ≥1% 的项目会停止。可用 `--bounds 文件` 指向新版证书，或在构建和复核时都用 `--gaps K M BOTH` 指定主控已核准的三个百分数，输入 0.87 表示 0.87%。本工具不复算证书的路线与证明。正式构建拒绝覆盖已有的 `gauges/shot.blend`。

冷开检查比较逐帧实体行程、齿轮相位、标牌翻转、读数面投影和字幕余量，在各自停稳帧、第 149 和 192 帧投射视线，检查读数面和中央光缝。还会检查压缩工程中的绝对路径和外部依赖。默认只读。可追加 `--labels 路径` 另存坐标，或 `--test 121 192` 输出两张计时 UHD 终检图。

## In English

The moving camera first finds a red square, then reveals three brass comparators. Their lower racks stop on frames 55, 67 and 79. The upper racks stop on 97, 109 and 121. Each name drum rolls to a dark face for editorial percentages. Leave the bottom 14% clear for captions.

Only the settled separations encode data. Each slit represents an upper bound on the route's excess over the unknown optimum, expressed as the outward-rounded percentage of the certified lower bound. A visible slit remains. The animation makes no claim of global optimality.

Run the commands above from the repository root. Preview values are placeholders. Use a verified certificate or pass all three percentages in KFC, McDonald's, combined order to both build and verification. The saved scene plays offline with auto-execution disabled. Readout positions in `labels.json` use top-left UHD coordinates. The editor supplies the percentages, captions and sound.
