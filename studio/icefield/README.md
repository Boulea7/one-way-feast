# 冰岛西南的冰层沙盘

两个各 16 秒的镜头共用一座微缩地形。镜头从冰层和铜边上方俯冲，跟随球面弧线上的光点找到八盏灯。第二轮从西端 F 上路，回到 D 站旁的环岛。下一段先看金色箭头向东，再从 A 向西走，薄荷青线依次经过两处稍后亮红的路口。近景的白色光点按照行驶方向各穿过一个路口两次。

## 剪辑和声音

成片为 3840 × 2160、24 fps、方形像素。下表的帧号都从 1 开始。1–384 帧放在全片 12–28 秒，385–768 帧放在 48–64 秒。第 384 与 385 帧是两个相隔 20 秒的镜头，剪辑时中间插入环岛段。

| 全片时间 | 局部帧 | 画面节奏与拟音建议 |
|---|---|---|
| 12–13 秒 | 1–24 | 悬浮冰台，低声入风，冷光掠过铜边 |
| 13–18.5 秒 | 25、61、73、85、97、109、121、157 | 球面 A、D、B、H、G、E、C、F，各一声玻璃铃。按 6371.0088 km 半径算得 94.229921897 km |
| 18.5–20 秒 | 157–192 | 全图，弧线在最后十帧收细 |
| 20–26 秒 | 193、229、241、253、265、277、289、337 | 金橘公路 F、C、E、H、G、B、D、A。道路全长 122.012434 km |
| 26–28 秒 | 337–384 | 收向 D 的双环岛，留给下一镜头接车声 |
| 48–50 秒 | 385–432 | 原公路箭头向东，末十帧收细 |
| 50–59 秒 | 433、481、505、529、553、577、601、649 | 薄荷青路线 A、B、D、G、H、E、C、F。全长 122.051592 km，比金橘路线多 39.158 m |
| 59–61.5 秒 | 649–708 | 全图停留，673 开始推到首都圈 |
| 61.5–64 秒 | 709、733、757 | 右上 J1、左下 J2 依次亮红，757 同时再响。两次穿越各在亮红后的第 3 和第 13 帧到达中心 |

上方标题区取 x 140–1140、y 165–770。字幕取 x 420–3420、y 1820–2050。标题区内有暗色海面、刻纹或地形，可叠轻微渐变。追光不会进入这些区域。其他已访问的站点可能从字幕后经过。大范围总览时 H 与 G 很近，优先只标当前站或首尾两站。最后两处红环可分别从左侧和右侧引线。合成时需补上地图署名。

## 数据

输出目录的 `shot.blend` 内嵌两张 5200 × 2900 PNG，所有运动使用普通关键帧。渲染只需工程本身。默认 EEVEE、16 个采样、AgX、8 位 RGB PNG，输出到 `//frames/shot_####.png`。

`labels.json` 供合成。左上为像素原点，横向向右、纵向向下。所有逐帧数组按局部帧号减一索引。

- `names` 顺序固定为 A–H、J1、J2。A–H 依次对应 `data/iceland.json` 的 `nodes`，J1、J2 对应 `data/iceland-roads/routes.json` 的 `routes.strict.repeat_nodes`。
- `xy[f-1][i]` 是灯塔透镜中心或红圈中心的 `[x,y]`。屏外也保留投影值。`visible[f-1][i]` 检查亮起时刻、镜头前方、画内和地形遮挡。`label_ok` 另排除了边缘和标题、字幕区附近的点，合成时仍需避开其他文字。
- `tip[f-1]` 为该帧首轮描线的追光中心，停留和回放时为 `null`。`beats` 各项含 `order`、`frames` 和 `km`。`crossings` 是两处路口和共同脉冲的帧号。
- `clips` 每行给局部起帧、末帧及全片起始秒数。`safe` 每行给左、上、右、下像素边界。`size`、`fps`、`note` 给出画布、帧率和注释。

重建中间文件仅供复验。`camera.json` 按帧保存 `eye`、`rot`（XYZ 欧拉弧度）、`w`（焦点处宽度，km）、`d`（对焦距离，km）、`lens`（焦距，mm）。`survey.json` 的 `anchors` 为十个地面点，`ids` 为八站标识，`paths` 各项含访问次序、节拍、总长和分段 `legs`（`pair`、`km`、`xyz`），另保存网格参数、输入 SHA-256 和署名。三维坐标单位为 km，横纵轴为 EPSG:3057 东、北坐标减去 (365, 397)，高度放大 5.4 倍。

## 离线重建与复验

用项目 Python 环境和 Blender 5.3.1。从仓库根目录运行，下列命令只构建、复验和抽查单帧。地理底图沿用 [iceland 的缓存](../iceland/README.md)，输入目录只读。需要 `dem.npy` 和 `strandlina_flakar.png`、`vatnafar_flakar.png`、`samgongur_linur.png`。

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
D="$A/icefield"
function survey_python { nice -n 18 .venv/bin/python -B "$@"; }
function survey_blender {
  survey_python studio/render_queue.py blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 "$@"
}
survey_python studio/icefield/relief.py "$A/iceland" "$D"
survey_python studio/icefield/motion.py "$D"
survey_blender -P studio/icefield/build.py -- "$D"
survey_blender "$D/shot.blend" -P studio/icefield/verify.py
survey_blender "$D/shot.blend" -o "$D/uhd_####" -f 409
survey_python studio/icefield/check.py "$D" 409
```

## 地理依据和署名

底图为冰岛自然科学研究所 Náttúrufræðistofnun 的 [ÍslandsDEM v1.0](https://leidbeiningar.natt.is/instruction/3dprinting) 与 [IS 50V](https://www.natt.is/en/resources/geospatial-data/base-map-data)，许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。10 m 高程和矢量栅格裁切至 104 × 58 km，按 100 m 采样建模、20 m 生成明暗纹理。雪线、冰层断面、路灯、房屋和灯塔为微缩布景，水纹表示近岸距离。铜制方位玫瑰指向格网北。

道路来自 © OpenStreetMap contributors · [ODbL 1.0](https://www.openstreetmap.org/copyright)。球面弧线连接门店坐标，公路线使用路网吸附点，两者有米级至数十米差异。公路保留输入的全部折点，另在长段补采样，按地面距离平滑高度以贴合模型。弧高、线宽和灯塔大小是示意效果，里程直接采用各距离模型的原值。跨越但没有共享路网节点的线段不计作重复路口。门店数据许可见仓库根目录的 `NOTICE.txt`。

> ÍslandsDEM v1.0 and IS 50V Strandlína, Vatnafar, Samgöngur by Náttúrufræðistofnun, CC BY 4.0. Adapted for 3D relief and animation. Roads © OpenStreetMap contributors · ODbL 1.0.
