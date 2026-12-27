# 纸路到海边 · A road on the island

《从零米到月亮》22–34 秒。3840 × 2160，24 fps，288 帧连续镜头。
受考艾岛海岸启发的微缩布景。山谷、弯道、礁石和沙滩均为原创造型，无实测地形或实际门店定位含义。

One continuous move for *From Sea Level to the Moon*, 22–34 seconds.
The road, headlands, sea stacks and beach form an imagined miniature coastline inspired
by Kauaʻi. This set makes no claim about topography or restaurant locations.

| 本段帧号 | 全片时间 | 画面与声音建议 · Picture and sound |
|---|---|---|
| 1–36 | 22.00–23.50 s | 35 mm，接上一镜纸带。走纸声融入轮胎声。 Perforated paper rolls under the car. |
| 37–96 | 23.50–26.00 s | 追拍车身、冲浪板和棕榈叶影。过接缝时两下轮胎轻响。 Move alongside the rear door, two taps over the brass joint. |
| 97–128 | 26.00–27.33 s | 海鸥由左入画。车沿弯道行驶，相机独自越过车顶和护栏。 A gull enters from the left. Follow it past the bend. |
| 129–168 | 27.33–29.00 s | 海湾和沙滩。发动机声向左后方衰减，风声和浪声渐起。 The rail drops away. Fade the engine behind camera left. |
| 169–239 | 29.00–31.96 s | 俯冲、滑翔、浪花拍礁。第 190、211、233 帧附近可分左右声道处理。 Dive into the channel. Spread the breakers across the stereo field. |
| 240–288 | 31.96–34.00 s | 贴水，近处海鸥向左上方抬升，海平线展开。 Wind, a few wingbeats and an open ocean. |

## 摄影与动画 · Camera and animation

- 首帧消失点约为画宽的 50%、画高的 43%。8 米宽的纸带两侧穿孔，左红右金，中央金色虚线。银色护栏沿右肩延续。
- 车辆复用同仓库 `studio/frostcar/vehicle.py` 的原创铸造玩具模型。新增冲浪板、绑带、备胎罩和轮下接触阴影。前轮按阿克曼几何独立转向，四轮按各轮累计位移旋转。
- 水面使用四组沿不同方向传播的重力波。正交的形态键驱动顶点，海床距离和浪高控制泡沫。飞溅水滴按重力抛物线运动，叶尖有独立形变。海鸥分段驱动内翼和翼尖。
- The incoming paper road has a vanishing point at (0.50, 0.43) in normalized image coordinates. The cast-toy car comes from this repository. Each wheel travels its own distance and each front wheel steers independently. A separate camera path leaves the road over the roof.
- Four travelling swells, a depth-sensitive foam shader and ballistic spray animate the water. Palms, body roll, wings and the gull's flight are baked as native transforms or shape keys. Opening the blend requires no scripts, downloads, fonts, plug-ins or caches.
- 字幕由主控统一添加，底部 x420–3420、y1820–2070。文字叠在亮天空和水面时建议加暗色渐变。冷开验证后生成的 `labels.json` 提供 4K 画面车身和近处海鸥的投影中心，原点为左上角。 Titles, captions and audio are added in the edit. The verification step writes 4K subject centres with a top-left origin.

## 构建与复核 · Rebuild and verify

在仓库根目录运行，预览和静帧放在本段目录。动画输出为 `//frames/shot_`，RGB PNG 8 bit。预览不会写入成片帧目录。

Run from the repository root. Keep all previews beside the blend. Every Blender command below acquires the shared GPU lock.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
D=studio/shore
W="$A/shore"
shore_blender() {
    .venv/bin/python -B "$A/blender_queued.py" blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 "$@"
}
nice -n19 .venv/bin/python -B "$D/test_path.py"
shore_blender -P "$D/build.py" -- "$W" --preview 1 66 158 233 --scale 33 --samples 5
shore_blender -P "$D/build.py" -- "$W"
shore_blender "$W/shot.blend" -P "$D/verify.py"
# Optional cold-open stills
shore_blender "$W/shot.blend" -P "$D/verify.py" -- 66 233
```

`test_path.py` checks the paper match, the complete move, framing and tyre clearance without Blender.
`verify.py` checks the packed file with auto-execution off, including frame bounds, 4K settings, absolute paths via `zstd`, wheel travel, camera motion, sight lines, clearances and optional still timing.
For the public render workflow the queue wrapper can be replaced with `studio/render_queue.py` using the same lock.
