# 香港和澳门门店核对

2026 年 12 月 26 日 UTC，按 [v1.2.0 的 66,203 站](../../../data/records/)核对香港 375 站、澳门 49 站及部分待核点。[增补表](review.csv)建议两地各增加一家麦当劳，另有两条澳门肯德基记录暂缓。[冲突表](conflicts.csv)建议香港肯德基略过 24 个编号，保留 9 个对应编号。原底表与路线未改。抽查未覆盖所有铺位，也未验证实时营业状态。

## 两处楼栋参考点

| 分店 | 证据 | 距最近同品牌旧站 | 参考半径 |
|---|---|---:|---:|
| 香港启德零售馆 3 | [品牌分店 387](https://www.mcdonalds.com.hk/en/find-a-restaurant/387/) 与[食环署](https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-restaurant-licences)牌照 3852815783 对应第三馆地下 M3-003 及相邻 A、B 区。启德另有 AIRSIDE B117，原编号为 `m-b27a8f2ba39ce`。 | 534.2 米 | 62.1 米 |
| 澳门建兴龙广场 | [澳门政府 2025 年 3 月名单第 11 页第 51 项](https://www.gcs.gov.mo/news/f/F25CUdNbjs/zh-hant/?refAK=N25CU0wwkb#page=11)和[澳门黄页](https://en.yp.mo/business/Mcdonalds_Macau.html)列建兴龙店。布鲁塞尔街店与第 41 项海景店及第 50 项金融中心店地址不同。 | 400.7 米 | 67.5 米 |

两店均用 OSM 建筑面的经纬度平面质心，见[第三馆](https://www.openstreetmap.org/way/1138054764)与[建兴龙广场](https://www.openstreetmap.org/way/328757027)。`radius_m` 为四舍五入到七位小数后距最远轮廓顶点的球面距离，不能据此确定店门或推算定位精度。增补表的 `review_id` 为本目录编号，`origin_review_id` 指向[原待核表](../../../data/review.csv.gz)。建兴龙附近的 Foursquare 点没有地址，且在建筑外，距参考点 45.3 米，仅作旁证。启德原地图中有标注随机摆放的室内节点，没有借用旧租户的位置。

[澳门肯德基目录](https://linktr.ee/kfc_macau)所列激成和信达城对应 `k-da4e0eacee451` 和 `k-c7c348b7a7f63`。另两条待核记录均来自 2023 年，一条无门牌，另一条城市写珠海，口岸侧别不明。两条均留在 `hold`。澳门码头和金沙已有[单独处理](../../conflicts/china/)，未重复计入。

## 香港肯德基

- **9 对同址记录。** [配对依据](pairs.csv)对照 ATP 的原店号与地址、另一站关联的 Foursquare 或 Overture 地址，并查食环署牌照或[又一城目录](https://www.festivalwalk.com.hk/en/shop/kfc)。9 对均以 ATP 编号为东南侧，间隔 525.6 至 651.9 米。东南侧坐标在对应建筑外 422.0 至 618.2 米。保留侧 8 站落在建筑内，太安楼一站距建筑约 3 米。只按本批证据处理，没有批量平移其他点。
- 红磡 `k-4fa47b00f4478` 所附惩教署训练机构地址不可信。点在马头围道 46 号家廉楼内，关联记录写马头围道 44 至 47 号，牌照 2252806656 列马头围道 44 至 46 号家维商场 LG4、LG5。保留该站坐标，建议展示时用牌照地址。启德肯德基的[地图节点](https://www.openstreetmap.org/node/12430969926)写 M3-104 及 Random pos，只作楼栋级判断。
- **15 条测试或特殊记录。** 均只有一条 ATP 输入。店号 6486 至 6491 是三对 prepro，594 和 258 有测试字样且地址与坐标冲突。6492 至 6497 和 7753 的地址只重复代号，七点均落在[度假区](https://www.openstreetmap.org/relation/11806660)主面内。[园区餐饮页](https://www.hongkongdisneyland.com/en-hk/dining/)未检出 KFC 或 Kentucky。未找到足以支持这些编号分别代表对客门店的证据，建议略过，不据此判断其他地区同名实体的存续。

冲突表的 `same_as` 指应保留的同店编号，测试或特殊记录无对应编号。`ref` 始终为 ATP 原参考号，`gap_m` 为距对应建筑面或度假区主面的近似米数，面内记零。`peer_m` 是同店两点间球面距离。`witness_source` 和 `witness_id` 指保留站的地址佐证。

## 离线复核

在仓库根目录安装[项目依赖](../../../requirements.txt)，运行 `python -B sources/field/harbour/audit.py`。默认只读，`--data` 可指定同版本数据目录，`--write` 从[增补依据](evidence.csv)、[配对依据](pairs.csv)和[几何](geometry.csv)重建两表。脚本联接[原始输入](../../../data/inputs/world.csv.gz)与[归组台账](../../../data/lineage.csv.gz)，校验来源编号、候选点和原站坐标、配对、距离及建筑包含关系。球半径取 6,371.0088 千米，面间距用以测点为中心的等距圆柱局部近似。网页原文及人工判读需另查，牌照 XML 每天更新。

几何取自 [OSM 公开接口](https://api.openstreetmap.org/api/0.6/capabilities)，表内含对象号与版本。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。其他来源见[项目声明](../../../NOTICE.txt)、[ATP](../../atp/)、[Foursquare](../../fsq/NOTICE.txt)及[Overture](../../overture/NOTICE.txt)。政府与商户网页仅用于事实核对，未采用站外商业地图坐标。
