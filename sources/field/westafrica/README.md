# 西非 KFC 分店复核

2026-12-26 对照三表 66,203 个停靠点、各组现场复核及尼日利亚、加纳、塞内加尔、科特迪瓦 45 个暂缓候选。复核建议新增 11 店，合并 1 个重复点。此处未改动任何路线。

|市场|三表原数|建议新增|重复|复核后|2026 年 9 月 Yum! 数|
|---|---:|---:|---:|---:|---:|
|尼日利亚|19|8|0|27|38|
|加纳|33|1|1|33|45|
|塞内加尔|4|2|0|6|8|
|科特迪瓦|6|0|0|6|7|

季度统计仅用于比较，开关店时间不同。逐店来源和判断见 [review.csv](review.csv)。商户名录、营业时间和点餐页只佐证门店身份，未下单或到店核实。Mbour 距原表最近一家约 59.6 公里，开业报道较早，近期仅能确认同名目录条目，营业状态仍需实地复核。

## 坐标与重复

- 7 店保留 [暂缓表](../../../data/review.csv.gz) 原始点，按来源编号回查 [开放地点](../../../data/inputs/world.csv.gz) 和 [对应关系](../../../data/lineage.csv.gz)。许可见 [FSQ](../../fsq/README.md) 和 [Overture](../../overture/README.md)。
- 其余 4 店只定位到场所。Circle Mall 主楼包含 ShopRite 节点，Novare Lekki、Auchan Mbour 有具名楼体，三者均用建筑质心。半径向上取整以覆盖建筑。Ibadan 采用具名商场节点，无铺位精度或建筑边界保证。目录、商户网页均未提供路线坐标。
- [osm.json](osm.json) 是 12 月 26 日经 Overpass 读取的精简几何，键为 OSM 类型和编号，xy 依次为经度、纬度。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。可将键接在 https://www.openstreetmap.org/ 后核查。
- [conflicts.csv](conflicts.csv) 单独处理 Tamale。两个节点各距同一个 Shell 站不到 25 米，标签一致，均为 2020 年 1 月更新，目录只显示一家 Tamale Shell。保留另有 FSQ 支持的节点。此为推断，无法仅凭地图排除同站双柜台。

## 未收录的线索

- 尼日利亚的 Apapa、Allen、Ogba 旧点缺可靠的铺位定位，Apo 缺现营依据。Ilorin 的 Palms Mall 已有同名 FSQ 记录关联原表位置，未增设另一个偏远点。两处标为 Palms Shopping Centre 的拉各斯候选偏离已收录的商场。另有[哈科特港 Vineyard](https://punchng.com/kfc-opens-new-restaurant-in-port-harcourt/) 和 [Jara Mall](https://chowdeck.com/store/ikeja/restaurants/kfc-city-mall-onikanikejawh8xyy) 线索，暂缺匹配的开放坐标。
- 加纳 [Ho 已有停业报道](https://voltaonlinegh.com/kfc-stops-operations-in-ho-three-years-after-launching/)。[加盟商](https://gh.linkedin.com/showcase/masco-foods-ltd-kfc-ghana/) 公布 Bolgatanga 开业，未找到可复核的开放门店坐标。Marina Mall 候选偏离商场，Spintex、Community 18 已有对应记录，未凭单一旧点补店。
- 科特迪瓦 C2、Angré、Pierre et Marie Curie 与原表分店重合或疑似偏移，Boulevard des Martyrs 缺独立分店依据。地名指向印尼 Klaten、土耳其 Bakırköy、加纳 Osu 而坐标落在他国的记录均未采用。

## 离线复查

仓库根目录运行 `nice -n19 .venv/bin/python -B sources/field/westafrica/audit.py`。检查三表、暂缓点、来源链、几何、重复点和近邻，默认无网络。合并使用 `--reviews sources/field/westafrica/review.csv --conflicts sources/field/westafrica/conflicts.csv`，若已在默认清单中则不要重复传入。
