# 第九个弯 · 1 号公路上的两次右行

这个镜头把首都圈东北侧的两座环岛做成冬夜里的微缩模型。先沿实际道路演示同向重走，再沿完全相同的坐标从街景升到地形图。图中铜制天球仪、灯塔、树、房屋、路牌、路灯、路面宽度与积雪属于舞台设计。灯塔是大环岛的视觉参照。D 的圆钮设在街道接入点，西北侧的紫色分流钮又在另一座小环岛上。两者在地图上相距约 72 米。

## 画面与剪辑

按本地编号渲染 768 帧。两段之间插入另一个镜头。画幅为 3840 × 2160，24 fps，RGB 8 位 PNG。片头、对白、音乐、文字和地图署名由合成阶段加入。

| 本地帧 | 正片时间 | 画面与声音锚点 |
| --- | --- | --- |
| 1–96 | 28–32 秒 | 西南来车驶向大环岛，街灯从镜头两边掠过 |
| 97、109、121、133 | 32、32.5、33、33.5 秒 | B → D，沿环岛南弧依次点亮四个金色路钉 |
| 134–204 | 33.54–36.5 秒 | 抬升俯瞰大环岛，金线向西北延伸 |
| 205 | 36.5 秒 | 车到 D 的街道接入点 |
| 206–336 | 36.54–42 秒 | 经过小环岛，沿另一幅车道回到大环岛 |
| 337、349、361、373 | 42、42.5、43、43.5 秒 | D → A，同向再次经过四点，逐段变红 |
| 382–400 | 43.875–44.625 秒 | 三组朝右的双箭头依次升起 |
| 401–480 | 44.67–48 秒 | 定睛看三段重叠，画面左上可标里程 |
| 481–504 | 64–65 秒 | 从小环岛驶向分流点，车头面向镜头 |
| 505 | 65 秒 | 金橘旧线与紫藤绕行线分开 |
| 506–564 | 65.04–67.5 秒 | 跟随绕行车拉远，微缩城材质渐变成地图 |
| 565–720 | 67.5–74 秒 | 保持相同的投影原点与镜头朝向，两路逐步铺满起伏地形 |
| 721–768 | 74–76 秒 | 两路重合，薄荷青色的共用尾段亮起 |

正片秒数与本地帧分别按 `28+(f-1)/24` 和 `64+(f-481)/24` 换算。说明文字宜置于左上，留出 x=420–3420、y=1820–2050 的字幕区。开场追车建议让出蓝色路牌和车体，中途飞越小环岛时避免长标注。两条线按各自的长度比例同时推进，方便视觉比较，画面速度不代表道路限速或实际通行时间。

`labels.json` 的 `keys` 列出各列名称，`frames[f-1][列号]` 给出 `[x,y,visible]`。xy 为以画面左上角为原点的 4K 像素坐标。visible 用于筛掉未点亮、已切出和画幅外的锚点，近距离被车压住的路钉也会暂时隐藏。它不检查所有布景的逐像素遮挡。car 为车顶，D 为街道接入点，r0 到 r3 按行车顺序标出弧段四点。split、join、old、via 依次为分流点、汇合点、旧线路前端和绕行线路前端。clips 为两段的首帧、末帧与正片起始秒数，cues 是关键动作所在的本地帧。

## 几何与距离

数据来自 [八站路网实验](../../solver/iceland/README.md) 和 [导出的道路几何](../../data/iceland-roads/)。底图和俯视模型都使用 EPSG:3057，原点在经度 −21.69326°、纬度 64.1655°。主车模型由 [frostcar](../frostcar/vehicle.py) 提供。模型保留所有 OSM 路线顶点，高程图的路线还在顶点之间插入采样点以顺应地形。大环岛是 way 178722655。绕行西南侧的小圈来自互通道路的原始几何，平面投影相交不等于两条道路共享节点。

里程采用项目的球面短弧逐段取整到毫米，制图投影的平面长度会略有差异。重走三段依次为 5892、5891、5893 毫米，共 17.676 米。保持 FCEHGBDA，只有从 D 到 A 的最后一段发生变化。两条分支的长度为 12.994024 和 13.100059 公里，相差 106.035 米。计算限于这份截取的道路快照，不用于实际导航。

## 复建和检查

在仓库根目录运行，需 Blender 5.3、NumPy、SciPy、pyproj、Shapely 2.1 以上和 Pillow。复用 [冰岛地形构建](../iceland/README.md) 的 dem.npy、strandlina_flakar.png、vatnafar_flakar.png 和 samgongur_linur.png。下面的 A 指向存有 iceland 子目录和 GPU 串行队列的工作目录。输出目录专用于此镜头，重新生成会覆盖同名文件。

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
O="$A/looproad"
pyloop() { nice -n 18 .venv/bin/python -B "$@"; }
renderloop() {
  pyloop studio/render_queue.py blender -b --factory-startup --disable-autoexec \
    -t 3 --python-exit-code 1 "$@"
}
pyloop studio/looproad/plan.py "$O"
pyloop studio/looproad/relief.py "$O" "$A/iceland"
pyloop studio/looproad/frames.py "$O"
pyloop studio/looproad/framing.py "$O"
renderloop -P studio/looproad/build.py -- "$O" --preview 45 161 430 518 734
renderloop -P studio/looproad/build.py -- "$O"
renderloop "$O/shot.blend" -P studio/looproad/verify.py -- 45 430 734
```

最后一条命令在新进程中检查内嵌贴图、输入指纹、路线顶点、距离、关键帧、768 帧相机和合成锚点，再输出所选原尺寸 PNG。略去末尾的双横线和帧号可只验不渲。中间 NPZ 与 PNG 用于复建和核验。直接渲染打包后的 shot.blend 不需要外部贴图、脚本、驱动或帧回调。

## 来源与许可

公开画面保留 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)，并提供 [路网输入和衍生轨迹](../../data/iceland-roads/) 的获取途径。

地形、海岸、水体和道路背景来自冰岛自然科学研究所 Náttúrufræðistofnun 的 ÍslandsDEM v1.0 与 IS 50V Strandlína、Vatnafar、Samgöngur，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。镜头截取了首都圈局部，重新采样、着色、晕渲，高差放大 2.36 倍。详见 [地形数据说明](../iceland/README.md)。

原始 PNG 序列仅用于中间合成，Blender 默认会在 File 元数据记录打开的工程路径。如需单独分发图片，可在打开工程后关闭 `scene.render.use_stamp_filename` 再渲染，或者导出清除元数据的副本。
