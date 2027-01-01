# 定位器第六轮复查

本目录保存 v1.9.2 的定位器增量复查。输入是 2026-12-31 UTC 固定快照，先按 All The Places 增量筛选，再对品牌目录、地图对象、地址和同品牌近邻做逐条比对。`review.csv` 记录 266 条最新决策，包含 227 条新增、12 条迁址、8 条编辑和 19 条移出。

## 输出

- `extra.csv` 是进入本版数据库的新增或迁址记录。
- `remove.csv` 是本版移出的记录。
- `checks.csv` 收录仍需人工复核的入口、营业状态或地图偏移。
- `trace.csv` 将每个决定连接到来源、地图对象和最终站点编号。
- `map.geojson`、`parcels.geojson` 与对应的 `.ql` 文件是本轮地图取样和地籍辅助证据。

决定表只表达这一个公开快照的证据强度。目录页面、招聘页、外送页和 OSM 节点都可能晚于或早于实际营业状态。没有把无法建立独立身份的点强行塞进路线。

## 复验

在仓库根目录运行

```sh
python3 -B sources/field/dec_locator26/audit.py
```

脚本检查记录是否恰好一次、决定与输出是否一致、品牌和坐标是否能追溯到引用。距离采用球面距离，适合筛查，不代表驾车或步行距离。

定位器摘录来自 [All The Places](https://www.alltheplaces.xyz/)，适用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。门店目录、网页和地图各自保留原许可。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/)。
