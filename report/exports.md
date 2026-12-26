# 随身行程与地图

**v1.4.0 每份行程包都含五版，默认查看复核版。** 解压后先打开 `revised/overview.kmz` 看全程，再用 `revised/itinerary.csv` 对照新旧站次。每条路线都单独求解，同一家店的站次可能不同。跨版本或跨路线查找时请用 `id`。

| 路线 | 打开复核版 | 下载五个版本 |
| --- | --- | --- |
| 只吃肯德基 | [互动地球](https://boulea7.github.io/one-way-feast/?edition=revised&route=kfc) | [feast-kfc.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-kfc.zip) |
| 只吃麦当劳 | [互动地球](https://boulea7.github.io/one-way-feast/?edition=revised&route=mcd) | [feast-mcd.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-mcd.zip) |
| 两家一起吃 | [互动地球](https://boulea7.github.io/one-way-feast/?edition=revised&route=both) | [feast-both.zip](https://github.com/Boulea7/one-way-feast/releases/download/v1.4.0/feast-both.zip) |

## 选对目录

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

## 前四版中的四个疑点

玉树的旧点是否对应后来开业的门店仍待确认。山罗和达哈布的英文原名让人无法确认品牌身份。另有一条麦当劳记录的地址写着 `3/F Macau Ferry Terminal`，坐标却落在青海。**旧版保留原站序供复算，复核版暂时移出了这四个点。这些记录无法证明门店已停业。** 出发前请再核实品牌、地址和营业状态。

扩展版混合行程的[玉树第 23,135 站](https://boulea7.github.io/one-way-feast/?edition=record&route=both&view=stop&stop=k-7ef466bb2deac)与[青海第 23,136 站](https://boulea7.github.io/one-way-feast/?edition=record&route=both&view=stop&stop=m-54ddd7cce300b)相邻。试算同时略过两站的影响时，需要重新连接前后保留的站点，不能把两次单站节省的里程直接相加。

三条行程的四个版本都可筛选 `itinerary.csv` 的 `flags` 列中含 `question` 的行，或打开同目录的 `questions.csv`。表中按本版站次列出品牌、分卷、原始英文名或地址、复核意见与资料链接。`history` 列仅用于 OSM 节点历史，麦当劳地址冲突的证据见 `url`。总览和分卷中的橙点也能查看这些信息。详见[复核依据与跳站试算](../sources/questions/)。

## 打卡与复查

- **查某一站。** 在 `revised/itinerary.csv` 找到门店。点 `atlas_url` 联网打开这一站，或在分卷地图中点门店查看链接。`film_seq`、`supplement_seq`、`control_seq`、`record_seq` 分别对应影片版、补站版、同点重排和扩展版的站次，留空表示该版未收录。另存副本后可填写 `visited_on` 和 `notes` 记录到访日期和备注。
- **查某一卷。** `revised/chapters.csv` 按卷列出首尾站、各品牌站数、涉及的国家和地区代码、卷内里程与累计里程。每卷里程包含从上卷接入的路段，首站链接可在地球上定位本卷。
- **查某个新增点。** `revised/extra.csv` 列出仍在行程中的增补与修订记录，`basis` 和 `url` 指向核查依据，本轮变动可查 `review_file`。沿用的增补记录可按 `id` 查 `data/updates/extra.csv` 或 `data/records/review.csv`。`revised/remove.csv` 记录撤下及替换情况。`precision` 中的 `poi` 表示餐厅参考点，`block` 表示街区参考点，`building` 表示楼宇参考点。未核实入口。
- **看地图上的青色轮廓。** 打开复核版分卷中的“楼宇与街区轮廓 · 非入口”文件夹，对照[建筑或商场外缘](../sources/cnroad/)。`radius_m` 给出参考点到所选轮廓最远顶点的近似米数。真实门店可能位于其他楼栋，该数字不能保证定位精度。

CSV 使用带 BOM 的 UTF-8。建议把 `ref` 列作为文本导入以保留前导零。可能被表格应用当作公式的文字加了前置单引号。CSV 坐标按纬度、经度排列，KML 按经度、纬度排列。地图在球面短弧上按不超过 0.25° 的圆心角加点，并在 ±180° 经线处拆开。绘图点和楼宇轮廓不计入站数。

门店可能遗漏、重记、迁址或停业。全球最短性尚未证明，跨海和跨境线段仅作示意，请勿用于导航。数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，合并数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。来源与许可详见随包的 [NOTICE.txt](../NOTICE.txt)。

## 本地构建

请先按[项目说明](../README.md)创建虚拟环境，安装 [requirements.txt](../requirements.txt) 中的依赖。从仓库根目录执行。轮廓核验需要 Shapely 2，测试使用 pytest。

```sh
.venv/bin/python tools/export_trips.py --revised --output .local/trips
.venv/bin/python tools/check_trips.py --revised --output .local/trips
.venv/bin/python -m pytest -q tests/test_export_trips.py tests/test_record_trips.py tests/test_revised_trips.py
```

导出脚本读取 `data/stores.csv`、`data/routes/`、`data/updates/`、`data/records/`、`data/revised/`、`sources/cnroad/geometry.csv` 和 `sources/questions/points.json`。检查脚本重新打开十五张行程表，复算逐段与累计球面里程，并核对品牌、五版站次、存疑点标注、分卷索引、证据、网页链接、楼宇轮廓、总图与所有分卷。若只需要构建和检查前两版，将前两条命令中的 `--revised` 换成 `--legacy`。
