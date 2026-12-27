# 月前一格 · The missing span

《从零米到月亮》116–142 秒，局部帧 1–624，24 fps。金色汉堡纸带和红白条纹纸带经过压辊并拢。镜头从钟表齿轮的蓝宝石轴承切到同样大小的地球，随后绕过子午环，跟着双色纸带走到月球之前。

## 怎么读这把尺

地球和月球的球心在同一水平线上。两根铅垂标针把球心投到下方的标尺上。第 385–528 帧正交拍摄，刻度之间没有近大远小的偏差。白瓷月球和珐琅地球都经过放大，**只比较两条标针之间的长度**。纸带右端的金边到第 493 帧停下，剩余深色空槽表示还差的路程。

`--fraction` 由剪辑台传入。它等于两趟单独路线的长度之和减去合并路线长度，再除以平均地月距离。距离和百分数留到字幕合成时再填。地月距离的参考见 [NASA Moon Facts](https://science.nasa.gov/moon/facts/)。

| 局部帧 | 全片开始时间 | 动作与拟音 |
| --- | --- | --- |
| 1–96 | 116 秒 | 纸层掠过两只卷轴，分开的纸带在压辊处碰合 |
| 97–144 | 120 秒 | 齿轮啮合，镜头对焦蓝色轴承 |
| 145–240 | 122 秒 | 蓝宝石切到地球，镜头从下往上越过黄铜环 |
| 241–336 | 126 秒 | 延续同一次运镜，拉开到整台仪器，尺带开始送出 |
| 337–384 | 130 秒 | 贴着尺槽追拍滑块，轻密的走纸声 |
| 385–528 | 132 秒 | 正交全景，纸带逐渐减速，第 493 帧制动 |
| 529–624 | 138 秒 | 白瓷月面近景，下摇至空槽，最后只留一点机械余响 |

第 385–528 帧可在两球之间偏上方排字。后期可选导出 `labels.json`，以局部帧号为键，给出 `earth`、`moon`、`start`、`stop` 和 `index` 在 3840 × 2160 成片中的坐标。左上角为原点。镜头后方的点写作 `null`，画面外的点保留投影坐标。启用 `--labels` 时从第 145 帧起计算。

## 从仓库重建

需要 Blender 5.3、Python、NumPy、Pillow 和 zstd。地形沿用 [桌上地球仪](../dispatch/README.md) 的 `dispatch/emboss.png`，来自 [Natural Earth](https://www.naturalearthdata.com/) 的陆地、湖泊与晕渲数据。月面是程序雕刻的陶瓷花纹。两种餐点纸章为本片绘制。已生成的 `shot.blend` 包含全部图像，可在离线状态下打开并渲染。

在仓库根目录执行。准备纹理时可用 `--relief` 指定已生成的地形压纹文件。重建时建议使用空的输出目录。

```bash
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
O="$A/orrery"
D=studio/orrery
F=$(.venv/bin/python -B -c 'import json; print(json.load(open("data/revised/summary.json"))["saving_km"] / 384400)')
nice -n 19 .venv/bin/python -B "$D/plates.py" "$O" --relief "$A/dispatch/emboss.png"

orrery_blender() {
    .venv/bin/python -B studio/render_queue.py blender -b --factory-startup \
        --offline-mode --disable-autoexec -t 2 --python-exit-code 1 "$@"
}
orrery_blender -P "$D/build.py" -- "$O" --fraction "$F"
orrery_blender "$O/shot.blend" -P "$D/verify.py" -- --fraction "$F" --labels
orrery_blender "$O/shot.blend" -P "$D/verify.py" -- --preview 45 113 212 493 624 --scale 33 --samples 6
```

冷启动核对帧范围、相机切换、刻度投影、齿轮相位、滑块位置、空槽的可见性和内嵌纹理。正式图像输出至相对目录 `//frames/shot_`。预览单独保存到场景所在目录。

## In English

Two printed paper feeds meet at the pressure rolls. A blue watch jewel cuts to the globe. The camera climbs past the armillary, follows the sliding index and settles on a straight-on reading of the instrument.

The two plumb lines give the centre-to-centre span. Both spheres are enlarged. Only the span and ribbon length share a scale. Frames 385–528 use an orthographic camera. The leading edge stops at frame 493, leaving a dark gap to the Moon's datum. Set `--fraction` to the difference between the sum of the two individual itineraries and the combined itinerary, divided by the mean Earth–Moon distance.

The commands above regenerate the six image plates, build the packed scene and test it in a fresh process with automatic script execution disabled. The project’s Natural Earth relief supplies the globe. The lunar craters and ticket illustrations are original procedural artwork. The optional labels file records projected positions in 4K pixels from the upper left. No external script, font, image or footage is needed during playback or rendering.
