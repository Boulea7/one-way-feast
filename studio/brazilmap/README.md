# 一座商场，两个答案 · 巴西地图镜头

12 秒无字底片，3840 × 2160、24 fps，共 288 帧。前 5 秒看巴西的 23 个新增肯德基点位，后 7 秒看圣若泽杜里奥普雷图 Shopping Iguatemi 这一站怎样改变相邻两站的连线。画面左侧约 34% 压暗，底部 10% 留给字幕。

| 帧 | 画面与剪辑 |
|---|---|
| 1–120 | 从全国向东南推进。按纬度自北向南，第 4 帧点亮第一盏红灯，此后每 3 帧一站，第 70 帧全部点亮。同城近邻会重叠，镜头推近后部分点位移出画面。 |
| 121–155 | 硬切至局部浮雕。银白色虚线连接 Uberlândia 和 Ribeirão Preto。 |
| 156–201 | 第一段橙红弧线从 Uberlândia 向新站延伸，第 201 帧红灯亮起。 |
| 204–239 | 新站向 Ribeirão Preto 延伸第二段弧线，第 239 帧终点再次泛起金环。 |
| 240–288 | 三站同框，保留旧线和新线供对比，相机缓慢移近。 |

## 标注与距离

`labels.json` 是长度为 288 的数组。第 `f` 帧读取 `labels[f-1]`，字段 `start`、`extra`、`end` 各为一对 4K 像素坐标 `[x,y]`，以左上角为原点。标注锚在站灯中心。全国镜头也保留三处投影，只有新增站点才亮灯。局部镜头建议两端从第 121 帧起在灯上方标注，新站从第 201 帧起在灯下方标注。落点金环约持续 22 帧，端点留出约 155 像素，新站留出约 190 像素。

| 字段 | 城市 | 门店 ID |
|---|---|---|
| start | Uberlândia | `k-3cf4c011b23d6` |
| extra | São José do Rio Preto | `add-4c420435bb36e` |
| end | Ribeirão Preto | `k-65bbf5965f8db` |

门店坐标取自 [原始门店](../../data/stores.csv) 和 [补站表](../../data/updates/extra.csv)。沿用项目的 6371.0088 千米球半径，在球面上取大圆短弧。旧线长 257.98300 千米，新线两段长 248.87159 和 170.79198 千米，合计 419.66357 千米，增加 **161.68 千米**。弧线向上抬高以展示经过顺序，里程按球面计算，不代表驾车距离。地图不供导航。

## 地形与摄影

两套模型都使用 WGS 84 椭球上的 Lambert 方位等积投影。全国投影中心为西经 54°、南纬 14°，局部为西经 48.61°、南纬 20.05°。相机焦距 62 毫米。全国镜头相对水平面的俯角从 56° 变到 63°，局部从 44° 变到 55°。局部地图旋转取景，画面上方随镜头从北偏东 53° 转至北偏东 67°。

全国浮雕沿巴西大陆轮廓挤出，单独制作黄铜侧壁和两道镶边，邻国与大西洋位于下层。海面明暗及细线按离岸距离生成。大陆内部网格间距约 6 千米，局部采用 1024 × 1024 顶点，间距约 1.54 千米。水系、州界、经纬网和局部道路随地形起伏。站灯、刻度、光环、弧线和追光均为独立三维对象。

Natural Earth 的 SR_HR 提供地形晕渲。脚本按西北光照方向从明暗梯度估算相对起伏，再雕刻浅河谷与细部纹理。**高度仅为造型示意**，没有实测海拔，也没有统一的真实高程放大倍数。按水平比例，全国每 Blender 单位对应 100 千米，巴西浮雕基面抬升 0.83 单位，归一化起伏乘以 0.31 单位。局部每单位对应 10 千米，归一化起伏乘以 0.8 单位。局部细刻线随造型高度变化，不可作为测量等高线。海色也不代表水深。

## 重建与复验

从仓库根目录运行，使用 [studio Python 依赖](../requirements.txt)、Blender 5.3.1 和 EEVEE。输出目录应专用于本镜头，重建会覆盖同名文件。

```bash
export OPENBLAS_NUM_THREADS=1
art="${HOME}/.cache/one-way-feast/art"
d="$art/brazilmap"
s=studio/brazilmap
nice -n 18 .venv/bin/python "$s/terrain.py" "$d"
nice -n 18 blender -b --factory-startup --disable-autoexec -t 3 \
    --python-exit-code 1 -P "$s/build.py" -- "$d" --preview 35 81 190 256 --scale 32 --samples 8
nice -n 18 blender -b --factory-startup --disable-autoexec "$d/shot.blend" \
    -t 3 --python-exit-code 1 -P "$s/verify.py"
```

- `terrain.py` 优先使用输出目录、相邻 `globe/` 与上一级缓存的 `geo/` 下已有的 ZIP。缺少的文件从 Natural Earth 下载，逐个校验 SHA-256。脚本生成高度网格、边界网格、三张着色图和 `plan.json`。
- `build.py` 在全新后台实例内生成 `shot.blend` 和 `labels.json`。省略 `--preview` 及其后参数可跳过预览。保存的工程始终为原生 4K、16 采样，包含完整模型和三张内嵌贴图。帧序列输出位置为 `//frames/shot_0001.png` 至 `//frames/shot_0288.png`。
- `verify.py` 重开工程后核对 23 个 ID、三站锚点、两段弧线的端点与时刻、贴图内嵌、分辨率和逐帧投影。保留 `plan.json` 可同时复核前 120 帧投影。命令末尾追加 `-o "$d/proof_####" -f 35,81,190,256` 可抽查四张原生 4K 图。

## 来源

地理底图使用 [Natural Earth](https://www.naturalearthdata.com/) 公共领域资料。包括 SR_HR、1:10m Map Units、Lakes、Rivers + Lake Centerlines、Admin 1 States and Provinces Lines、Roads。脚本保留文件名、来源网址及指纹。

门店数据含 © OpenStreetMap contributors · ODbL 1.0。公开使用时请在地图画面保留署名，并在片尾或说明附上 [OpenStreetMap 版权说明](https://www.openstreetmap.org/copyright)。完整数据来源和许可见 [NOTICE.txt](../../NOTICE.txt)。
