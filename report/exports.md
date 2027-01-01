# 随身行程与地图

## v1.9.2 补漏版

[三条路线](../data/fieldcheck/)共收录 **67,666 个编号、67,594 个坐标**。路线票和离线网页同步更新，当前补漏版在相应下界证明下的差距上限为 0.46%、0.96% 和 0.63%。

[《零米，要走多久？》](https://boulea7.github.io/one-way-feast/?view=zero)从秦皇岛的三个铺号拍到曼谷的两层商场。片中一只按键代表两家共用坐标的店。打开[第 12 秒的曼谷场景](https://boulea7.github.io/one-way-feast/?view=zero&pair=TH261&t=12&lang=th)，对照首层和五楼的店号，或在影片旁按城市、商场和铺号查找全部 72 组。当前版本的 72 组可单独筛选。

只想看地图和影片，下载离线网页即可。需要逐站表和轨迹，下载三线行程包。要独立复核门店来源和距离下界，下载研究数据包。**每个 ZIP 解压到单独的目录**，避免说明和许可文件互相覆盖。

| 下载 | 解压后从这里开始 |
| --- | --- |
| [feast-offline.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-offline.zip) | 用桌面浏览器打开 `index.html`，查看六版行程和包括零米、墨西哥、萨塔拉、长滩岛短片在内的 13 部影片。浏览器限制本地脚本时，按包内 `README.txt` 运行 `python3 preview.py`。 |
| [feast-routes.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-routes.zip) | 只含补漏版。选一个路线目录，用 Google Earth 或 GIS 打开 `overview.kml` 看全程和起终点。 |
| [feast-data.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-data.zip) | 从 `README.md` 开始。内含点表、历次变更、核查依据、路线、下界证书和复算代码。 |
| [三张双面路线票](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/one-way-feast-tickets.pdf) | A4 横向，按实际大小双面打印，短边翻转。正面扫码打开路线，背面查看最长一段。 |
| [零米篇 4K 影片](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-4k.mp4) | 3840 × 2160，24 fps，32 秒。立体声，可切换中文、英文、泰文字幕。 |
| [零米篇 Blender 工程](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-studio.zip) | 打开 `Zero-metres.blend`。附脚本、字体、原创配乐、混音、字幕及 49 组门店引证。[重建与复验](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/studio/zero) |
| [SHA256SUMS](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/SHA256SUMS) | 列出 v1.9.2 的四个下载包和 Blender 预览的 SHA-256 校验值。 |

把本版三份 ZIP、PDF 和校验清单放在同一目录，执行 `shasum -a 256 -c SHA256SUMS`。如只下载了行程包，可用 `shasum -a 256 feast-routes.zip` 比对对应行。行程包内部另有一份同名清单，解压后在包内根目录执行同一校验命令可逐个核对文件。零米篇 4K 影片和工程沿用 [v1.9.0 的校验清单](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/SHA256SUMS)，请与本期清单分开保存。工程解压后还可在其根目录运行 `python3 studio/zero/package.py --verify`。

### 三线行程包怎么用

| 路线 | 目录 | 站数 | KML 分册 |
| --- | --- | ---: | ---: |
| [只吃肯德基](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=kfc) | `kfc/` | 25,185 | 51 |
| [只吃麦当劳](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=mcd) | `mcd/` | 42,481 | 85 |
| [两家一起吃](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=both) | `both/` | 67,666 | 135 |

1. 在所选目录打开 `itinerary.csv`，按 `seq` 排序。用 `leg_km` 看上一站到本站的距离，用 `total_km` 看累计里程。跨路线按 `id` 查找。导入电子表格时将 `id`、`ref` 和 `review_id` 设为文本。个人打卡请另存副本，填写 `visited_on` 和 `notes`。
2. 按 `chapter` 打开每册最多 500 站的 KML。例如联合路线第 501 站在 `both/chapters/00501-01000.kml`。分册保留从上一册末站接来的线。请保留两个层级的 `dot.png`。底图、`atlas_url` 和外部资料链接可能需要联网。
3. 在支持 GPX 的软件中打开 `route.gpx`，可看到逐站航点和一条分段轨迹。请按航点计站。轨迹沿球面短弧加密，在 ±180° 经线拆分，绘图顶点数与站数不同。联合路线有 67,594 个不同坐标，两个编号在同一坐标时仍会保留两个航点。跨海连线仅作示意，不能用于导航。

**与三分钟正片对照**时，查 `revised_seq` 和 `revised_action`。它们对应影片采用的 v1.4.0 复核版。相对复核版新增的站，其旧站次留空。包内根目录的 `extra.csv` 和 `remove.csv` 可追查新增、变更和移出。表中的 `review_file` 路径从同版 `feast-data.zip` 解压后的根目录或仓库根目录开始。`precision` 和 `radius_m` 说明定位依据，无法据此确定入口或柜台。

三线里程、下界和差距上限见包内 `summary.json`，与仓库 [data/fieldcheck/summary.json](../data/fieldcheck/summary.json) 对应。摘要中的路线指纹针对原始路线 CSV。导出的 `itinerary.csv` 多了地址、证据和其他列，校验时请使用包内清单。

### 本地复算与导出

研究数据包的[复算说明](DATA.md)可独立使用。只需重建并核对行程包时，在装好 Python 依赖的研究数据包或仓库根目录运行以下命令。

```sh
.venv/bin/python tools/export_fieldcheck.py --output .local/trips
.venv/bin/python tools/export_fieldcheck.py --output .local/trips --check
```

同时构建数据包、行程包和离线网页，需要 v1.9.2 的 Git 工作树、Python 3.13、C++17 编译器、Node.js 和 npm。先按[项目说明](../README.md)安装依赖。在仓库根目录执行以下命令。打包程序按 Git 跟踪清单收集研究文件，若有未跟踪的研究文件会停止。最后一步会输出三个 ZIP、独立的 PDF 和外部校验清单，再按源文件逐项核对。

```sh
make fieldcheck PYTHON=.venv/bin/python
make web PYTHON=.venv/bin/python
make field-export PYTHON=.venv/bin/python OUT=.local/v1.9.2
```

以上 `make field-export` 的清单覆盖三份 ZIP 和 PDF。请在对应版本的目录中核验。影片的重建需要[单独的工程包](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-studio.zip)。

## 早期短片与工程

[v1.8.1 墨西哥版](https://github.com/Boulea7/one-way-feast/releases/tag/v1.8.1)当时新增 16 站、移出 19 站、校正 2 处位置。[《两家，还是一家？》](https://boulea7.github.io/one-way-feast/?view=mexico)讲的是梅里达与韦拉克鲁斯的三站。[萨塔拉篇](https://github.com/Boulea7/one-way-feast/releases/tag/v1.8.0)提供[测距图](https://boulea7.github.io/one-way-feast/?view=satara)、[20 秒短片](https://boulea7.github.io/one-way-feast/?view=satara&clip=1)和可编辑的 Blender 场景。长滩岛篇的 4K 原片、静帧、工程和专用校验表保留在 [v1.7.0](https://github.com/Boulea7/one-way-feast/releases/tag/v1.7.0)。

| 下载 | 内容与复验 |
| --- | --- |
| [墨西哥 4K 影片](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-4k.mp4) | 3840 × 2160，24 fps，24 秒。立体声，可切换中文、英文、西班牙文字幕。 |
| [墨西哥 Blender 工程](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-studio.zip) | 独立场景、街道记录、三条字幕、字体、原创配乐、混音和源码。[制作与复验](https://github.com/Boulea7/one-way-feast/tree/v1.8.1/studio/mx) |
| [墨西哥版 SHA256SUMS](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/SHA256SUMS) | 核对 v1.8.1 的四个 ZIP、4K MP4 和独立 PDF 的 SHA-256 校验值。 |
| [萨塔拉 4K 影片](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-4k.mp4) | 3840 × 2160，24 fps，20 秒。立体声，可切换中英文字幕。 |
| [萨塔拉 Blender 工程](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-studio.zip) | 独立场景、测距数据、两条字幕、字体、原创配乐、混音和源码。[制作与复验](https://github.com/Boulea7/one-way-feast/tree/v1.8.0/studio/satara) |
| [长滩岛 4K 影片](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/one-way-feast-boracay-4k.mp4) | 3840 × 2160，24 fps，16 秒。双声道配乐和环境音，无对白。 |
| [长滩岛 4K 无字画面](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/one-way-feast-boracay-4k.png) | 全景末帧。公开展示请标注 © OpenStreetMap contributors · ODbL 1.0 并附[底图链接](../sources/field/dec_stores/map/)。 |
| [feast-boracay.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/feast-boracay.zip) | 独立 Blender 场景、地图、站序、字体、原曲、混音和合成代码。[制作与复验](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/studio/boracay) |
| [BORACAY_SHA256SUMS](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/BORACAY_SHA256SUMS) | 在包含短片、无字图与工程包的目录执行 `shasum -a 256 -c BORACAY_SHA256SUMS`。 |

## v1.4.0 历史行程包与 KMZ 地图

**v1.4.0 每份行程包都含五版，默认查看复核版。** 解压后先打开 `revised/overview.kmz` 看全程，再用 `revised/itinerary.csv` 对照新旧站次。每条路线都单独求解，同一家店的站次可能不同。跨版本或跨路线查找时请用 `id`。

| 路线 | 打开复核版 | 下载五个版本 |
| --- | --- | --- |
| 只吃肯德基 | [互动地球](https://boulea7.github.io/one-way-feast/?edition=revised&route=kfc) | [feast-kfc.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-kfc.zip) |
| 只吃麦当劳 | [互动地球](https://boulea7.github.io/one-way-feast/?edition=revised&route=mcd) | [feast-mcd.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-mcd.zip) |
| 两家一起吃 | [互动地球](https://boulea7.github.io/one-way-feast/?edition=revised&route=both) | [feast-both.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-both.zip) |

### 选对目录

| 包内位置 | 适合用来做什么 |
| --- | --- |
| 根目录 | 对照 12 月 19 日[影片快照](../data/routes/)和路线长镜头。 |
| `supplement/` | 查看[补入 35 站](../data/updates/)后的路线。旧站相对顺序保持不变，适合复现巴西篇。 |
| `control/` | 查看[同点重排](../data/records/control/)。点位与补站版相同，允许自由换序，可单独比较换序带来的里程变化。 |
| `record/` | 扩展版。查看[扩充点集并重新求解](../data/records/)后的路线。起终点也允许改变。 |
| `revised/` | 默认的[复核版](../data/revised/)。查更正后的位置、撤下的记录和新站次。 |

各版都是完整路线。根目录的 `README.txt` 列出各版站数与里程，以及扩展版起点、终点、分卷数和楼宇参考点数。旧版 [1.0 行程包](https://github.com/Boulea7/one-way-feast/releases/tag/v1.0.0)只含前两个版本。

1. 解压 ZIP，选定目录，用 Google Earth Pro 打开 `overview.kmz`。绿点为起点，紫点为终点。前四版的橙点表示待复核站，肯德基三处、麦当劳一处、混合行程四处。
2. 打开同一目录里的 `itinerary.csv`，按城市、国家或地区代码筛选。保留站次 `seq`，按 `chapter` 找到对应的 KMZ。例如第 501 站在 `chapters/00501-01000.kmz`。
3. 打开分卷，展开每百站一个的文件夹。红点为肯德基，黄点为麦当劳。每卷最多 500 站，包含从上卷末站接来的线。图标、路线和站点均已内嵌，底图影像需另行加载。

### 前四版中的四个疑点

玉树的旧点是否对应后来开业的门店仍待确认。山罗和达哈布的英文原名让人无法确认品牌身份。另有一条麦当劳记录的地址写着 `3/F Macau Ferry Terminal`，坐标却落在青海。**旧版保留原站序供复算，复核版暂时移出了这四个点。这些记录无法证明门店已停业。** 出发前请再核实品牌、地址和营业状态。

扩展版混合行程的[玉树第 23,135 站](https://boulea7.github.io/one-way-feast/?edition=record&route=both&view=stop&stop=k-7ef466bb2deac)与[青海第 23,136 站](https://boulea7.github.io/one-way-feast/?edition=record&route=both&view=stop&stop=m-54ddd7cce300b)相邻。试算同时略过两站的影响时，需要重新连接前后保留的站点，不能把两次单站节省的里程直接相加。

三条行程的前四个版本都可筛选 `itinerary.csv` 的 `flags` 列中含 `question` 的行，或打开同目录的 `questions.csv`。表中按本版站次列出品牌、分卷、原始英文名或地址、复核意见与资料链接。`history` 列仅用于 OSM 节点历史，麦当劳地址冲突的证据见 `url`。总览和分卷中的橙点也能查看这些信息。详见[复核依据与跳站试算](../sources/questions/)。

### 打卡与复查

- **查某一站。** 在 `revised/itinerary.csv` 找到门店。点 `atlas_url` 联网打开这一站，或在分卷地图中点门店查看链接。`film_seq`、`supplement_seq`、`control_seq`、`record_seq` 分别对应影片版、补站版、同点重排和扩展版的站次，留空表示该版未收录。另存副本后可填写 `visited_on` 和 `notes` 记录到访日期和备注。
- **查某一卷。** `revised/chapters.csv` 按卷列出首尾站、各品牌站数、涉及的国家和地区代码、卷内里程与累计里程。每卷里程包含从上卷接入的路段，首站链接可在地球上定位本卷。
- **查某个新增点。** `revised/extra.csv` 列出仍在行程中的增补与修订记录，`basis` 和 `url` 指向核查依据，本轮变动可查 `review_file`。沿用的增补记录可按 `id` 查 `data/updates/extra.csv` 或 `data/records/review.csv`。`revised/remove.csv` 记录撤下及替换情况。`precision` 中的 `poi` 表示餐厅参考点，`block` 表示街区参考点，`building` 表示楼宇参考点。未核实入口。
- **看地图上的青色轮廓。** 打开复核版分卷中的“楼宇与街区轮廓 · 非入口”文件夹，对照[建筑或商场外缘](../sources/cnroad/)。`radius_m` 给出参考点到所选轮廓最远顶点的近似米数。真实门店可能位于其他楼栋，该数字不能保证定位精度。

CSV 使用带 BOM 的 UTF-8。建议把 `ref` 列作为文本导入以保留前导零。可能被表格应用当作公式的文字加了前置单引号。CSV 坐标按纬度、经度排列，KML 按经度、纬度排列。地图在球面短弧上按不超过 0.25° 的圆心角加点，并在 ±180° 经线处拆开。绘图点和楼宇轮廓不计入站数。

门店可能遗漏、重记、迁址或停业。全球最短性尚未证明，跨海和跨境线段仅作示意，请勿用于导航。数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，合并数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。来源与许可详见随包的 [NOTICE.txt](../NOTICE.txt)。

### 本地构建 v1.4.0 的五版 KMZ

请先按[项目说明](../README.md)创建虚拟环境，安装 [requirements.txt](../requirements.txt) 中的依赖。从仓库根目录执行。轮廓核验需要 Shapely 2，测试使用 pytest。

```sh
.venv/bin/python tools/export_trips.py --revised --output .local/trips
.venv/bin/python tools/check_trips.py --revised --output .local/trips
.venv/bin/python -m pytest -q tests/test_export_trips.py tests/test_record_trips.py tests/test_revised_trips.py
```

导出脚本读取 `data/stores.csv`、`data/routes/`、`data/updates/`、`data/records/`、`data/revised/`、`sources/cnroad/geometry.csv` 和 `sources/questions/points.json`。检查脚本重新打开十五张行程表，复算逐段与累计球面里程，并核对品牌、五版站次、存疑点标注、分卷索引、证据、网页链接、楼宇轮廓、总图与所有分卷。若只需要构建和检查前两版，将前两条命令中的 `--revised` 换成 `--legacy`。
