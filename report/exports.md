# 随身行程与地图

| 下载 | 影片版 | 补站版 | 每版分卷数 |
| --- | ---: | ---: | ---: |
| [肯德基](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-kfc.zip) | 24,126 | 24,159 | 49 |
| [麦当劳](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-mcd.zip) | 41,717 | 41,719 | 84 |
| [两个品牌](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-both.zip) | 65,843 | 65,878 | 132 |

三条路线分别计算。同一家店在不同路线中的站次可能不同，请用 `id` 对照。

每包的根目录为 12 月 19 日的影片版，`supplement/` 目录是 12 月 26 日[补站版](../data/updates/)的**完整**路线，另有一份 `extra.csv` 单列新增店和核查链接。两个版本独立使用，打开同一目录下的表格、总图与分卷即可。

1. 解压 ZIP，在 Google Earth Pro 打开 `overview.kmz`。绿点为起点，紫点为终点。总览仅标出首尾两站。
2. 打开 `itinerary.csv`，按城市、国家或地区代码筛选。保留原始站次 `seq`，按 `chapter` 列找到对应的 KMZ 文件。例如第 501 站在 `chapters/00501-01000.kmz`。
3. 打开选中的分卷，展开每百站一个的文件夹，点击红点看肯德基、黄点看麦当劳。每卷最多 500 站，包含从上卷末站接来的线。图标、路线和站点均内嵌，底图影像需另行加载。

CSV 使用带 BOM 的 UTF-8。坐标列按纬度、经度排列，KML 按经度、纬度排列。里程单位为公里。分段距离与累计距离沿用原始路线计算结果，地图在球面短弧上按不超过 0.25° 的圆心角加点，并在 ±180° 经线处拆开。新增的绘图点不计站次。

本次快照可能遗漏门店，部分位置、营业状态及进入条件待核实。路线未证明全局最短，跨海和跨境线段仅作示意，请勿用于导航。数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，合并数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。来源及许可详见随包的 [NOTICE.txt](../NOTICE.txt)。

## 本地构建

从仓库根目录执行。导出仅需 Python 标准库，测试另需 pytest。

```sh
python tools/export_trips.py --output .local/trips
python tools/check_trips.py --output .local/trips
python -m pytest -q tests/test_export_trips.py
```

导出脚本读取 `data/stores.csv`、`data/routes/` 和 `data/updates/`。检查脚本打开六张行程表与 530 个分卷，核对地图标记、里程、跨日界线拆分和总图。每包的 `README.txt` 列出字段、提示标记与数据来源。
