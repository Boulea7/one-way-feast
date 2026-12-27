# 飞越地平线 · Over the rim

《从零米到月亮》56–100 秒，局部帧 1–1,056，24 fps。纸飞机从夏威夷起飞。先看一条红线，再看一条金线，第三次出发时两色沿同一条路线交替出现。[English](#in-english)

| 全片时间 | 站序 | 首站 → 末站 | 站数 | 球面距离（千米） |
| --- | --- | --- | ---: | ---: |
| 56–70 秒 | [只吃肯德基](../../data/revised/kfc.csv) | Līhuʻe → Kaitaia | 24,548 | 490,082.513 |
| 70–84 秒 | [只吃麦当劳](../../data/revised/mcd.csv) | ʻEleʻele → Beau Vallon 附近 | 41,867 | 545,771.677 |
| 84–100 秒 | [两家一起吃](../../data/revised/both.csv) | ʻEleʻele → Rose Belle | 66,415 | 664,393.386 |

## 一张地图，十三个视角

一台透视相机配合地球转轴、焦距和景深切换机位。下表用本场帧号，首尾都计入。全片对应秒数为 `56 + (帧号 − 1) / 24`。每次切镜前后都关闭运动快门，纸飞机只在四次跨洋跟拍中入画。

| 站序 | 出发 · depart | 太平洋 · pacific | 环看地球 · spin | 大西洋 · atlantic | 抵达 · arrive |
| --- | --- | --- | --- | --- | --- |
| 肯德基 | 1–44 | 45–120 | 121–258 | — | 259–336 |
| 麦当劳 | 337–368 | 369–424 | 425–552 | 553–612 | 613–672 |
| 两家一起 | 673–732 | 733–803 | 804–973 | — | 974–1,056 |

每次跨太平洋都取该路线第一段超过 1,000 千米的行程。肯德基从 Hilo 到加州 Eureka（第 15 → 16 站）。麦当劳和联合路线都从 Pāhoa 飞向大溪地 Arue，分别是第 72 → 73 站和第 87 → 88 站。麦当劳还跟拍全线最长一段，从巴西 Porto Seguro 到南非 Vredenburg（第 41,404 → 41,405 站）。三条线在第 301、647、1,014 帧走完全程，留出时间看终点。

## 怎样读线和站号

[course.py](course.py) 合并 [底表](../../data/stores.csv)、[第一批增补](../../data/updates/extra.csv) 和 [第二批增补](../../data/records/extra.csv)，剔除 [撤回记录](../../data/revised/remove.csv)，加入 [复核记录](../../data/revised/extra.csv)。按门店 ID 关联上表三份 CSV，并与 [bounds.json](../../data/revised/bounds.json) 的 SHA-256 和站数核对。联合路线单独排序。

- 每段按**到达的店**着色。红色到肯德基，金色到麦当劳。联合路线相邻两站品牌不同就计一次，全程 29,975 次。
- 弗罗茨瓦夫 Wroclavia 商场的第 30,477 站与第 30,478 站分别是肯德基和麦当劳。两店共用坐标，保留两次访问和一次换牌，零米这一段不画线。联合路线共 66,414 个不同坐标。
- 线条按累计距离展开。长弧每隔至多约 0.44° 分段，抬高以便从侧面看清。时间经过压缩，一帧可能经过许多站。每帧的已到站号、当前路段、累计里程和换牌次数记在 `journey.json`，供[后期合成](../feature/artwork.py)对时。画面中的「全程换招牌」显示整条路线的总数。

[复核版](../../data/revised/README.md)以半径 6,371.0088 千米的球面短弧计距。首尾可选，每个编号访问一次，终点不接回起点。现有下界仍留有差距，尚未证明全局最短。弧高和播放速度只用于展示。模型未约束实际公路是否重走，也未核实航班、通行条件或所有门店的实时营业状态。

## 素材与署名

- [纸飞机](../origami/craft.py)沿用折纸镜头的网格。[布景](setpiece.py)使用[桌上地球仪](../dispatch/texture.py)的制图方法，路线全部取自复核版。
- [Natural Earth](https://www.naturalearthdata.com/) 的 1:10m 陆地、湖泊和高分辨率晕渲生成两张 8,192 × 4,096 的地图。[islets.py](islets.py)另为夏威夷、大溪地与莫雷阿、留尼汪与毛里求斯、新西兰奥普里半岛一带生成纸层和金边。
- 门店与路线含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，ODbL 1.0。公开展示请保留署名和[衍生数据库下载地址](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-data.zip)，分发数据时附上 [NOTICE.txt](../../NOTICE.txt)。

## 从仓库重建

在仓库根目录运行以下 Bash 命令。使用 Blender 5.3.1、zstd 和装有[项目依赖](../../requirements.txt)的 Python 3.13 环境。将**素材根目录**传给构建与验证脚本，它们会自行进入 `passage/`。示例新建独立目录，避免覆盖已有工程和帧。首次运行制图脚本会下载并核对 Natural Earth 压缩包，已有缓存时可将 `SR_HR.zip`、`ne_10m_land.zip` 和 `ne_10m_lakes.zip` 放进 `$A/globe/` 离线重建。

```bash
set -e
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p "$HOME/.cache/one-way-feast"
A=$(mktemp -d "$HOME/.cache/one-way-feast/passage-art.XXXXXX")
echo "$A"
D=studio/passage
P=.venv/bin/python
"$P" -B studio/globe/cartography.py "$A/globe"
"$P" -B studio/dispatch/texture.py "$A"
"$P" -B "$D/islets.py" "$A"

passage_blender() {
    blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1 "$@"
}
passage_blender -P "$D/build.py" -- "$A"
"$P" -B "$D/course.py" --verify "$A/passage/journey.json"
passage_blender "$A/passage/shot.blend" -P "$D/verify.py" -- "$A"
```

构建会读取 `dispatch/lacquer.png`、`dispatch/emboss.png` 和 `passage/islets.npz`。生成的 `shot.blend` 已内嵌地图和岛屿网格，可单独离线渲染。保留同批生成的 `journey.json` 供验收和剪辑。

[verify.py](verify.py) 重新打开工程，独立检查路径与打包、CSV 访问集合、逐段球面距离、线条几何和颜色、每帧的累计进度、机位与纸飞机净空。当前三线应分别有 30,135、46,527、72,181 段细分线条。最后应打印 `Verified 44 seconds • three CSV itineraries • four ocean flights • 1056 frames`。这一步检查场景与数据，成片还需另行渲染和审画。

```bash
"$P" -B studio/feature/render.py "$A" --shot passage --threads 2 --batch 24
"$P" -B studio/feature/render.py "$A" --shot passage --check
```

输出为 `$A/passage/frames/shot_0001.png` 至 `shot_1056.png`，3840 × 2160，RGB，EEVEE 默认 18 采样。

## In English

This 44-second chapter runs from 56 to 100 seconds. One animated camera and a turning globe give thirteen views. The three rows of the shot table use inclusive frame numbers. Each Pacific flight follows the first leg over 1,000 km. The McDonald’s route also follows its longest leg from Brazil to South Africa.

The [revised itineraries](../../data/revised/README.md) visit each ID once with free endpoints. Red leads to KFC and gold to McDonald’s. The combined order changes brands 29,975 times, including one change at identical coordinates in Wrocław. Both stops count, with no ribbon for that zero-length leg. Distance follows short arcs on a sphere of radius 6,371.0088 km. The raised paths and time-lapse illustrate a model with no proof of global optimality or guarantee of road access, road uniqueness or current store coverage.

Run the Bash blocks above from the repository root with Python 3.13, the project requirements, Blender 5.3.1 and zstd. Supply the parent of `passage/` as the art directory. Keep `journey.json` alongside the packed scene. The independent cold-open audit checks all 1,056 frames against the CSVs before rendering. Retain the Natural Earth and OpenStreetMap credits, ODbL notice and database link above.
