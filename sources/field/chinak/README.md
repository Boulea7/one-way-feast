# 另查 53 组内地肯德基旧坐标

2026 年 12 月 26 日复核。[逐点结论与来源](review.csv)列出 43 个建议参考点和 10 个暂缓点。建议点分布在 14 个省级地区、30 个城市。**42 个建议点保留 Foursquare OS Places 原坐标，另 1 个保留 Overture 原坐标。** 所有建议点都与影片和此前两批补站的同品牌点相距 1 公里以上。新点之间最近的一对相距 1.64 公里。距离较远仍可能是错位、旧址或重记。

| 入选依据 | 数量 | 位置证据 |
|---|---:|---|
| 面内 | 24 | 店点落入对应的建筑、商业用地或服务区 |
| 道路 | 9 | 原地址和目录可对应到同一地段，店点距参照道路不超过 59 米 |
| 近场 | 10 | 店点在对应地标范围外，至其边界约 8–61 米，需警惕偏移 |

这里的距离用于核对场所。范围内也可能有多个柜台、楼层或商家。位置误差没有统一上限，站内和高速服务区有额外准入限制。旧数据的更新时间、价格资料和当前营业状态各自不同。未核实店门位置、菜单、营业时间或独立营业执照，未下载点餐记录。

## 为什么两个地址相同的点只取一个

在长沙，两个原始条目都指向麓谷小镇 17 栋。[价目页 CHS293](https://drivethruindex.com/restaurants/cn/hn/%E9%95%BF%E6%B2%99/kfc-CHS293)提供门牌线索。`k-57ae954c835b3` 在[小镇](https://www.openstreetmap.org/way/1489133184)和 [17 栋](https://www.openstreetmap.org/way/1489133185)的两个轮廓内。`k-6eff4736cbd7b` 则落在两者之外。这两条只取前一条。星沙的同一目录编号也曾对应两个候选，只保留原地址已注明通程的点。

在汉中，原餐厅条目仅写天汉大道。附近的[价格页](https://drivethruindex.com/prices/shaanxi/%E6%B1%89%E4%B8%AD)有同一条路上的多家餐厅。候选在[万邦时代广场](https://www.openstreetmap.org/way/659491538)内，与 [XIA138](https://drivethruindex.com/restaurants/cn/sn/%E6%B1%89%E4%B8%AD/kfc-XIA138) 场所吻合。原点离上一版最近的肯德基参考点约 139.04 公里，这反映旧样本的稀疏程度，不能理解成当地仅有一家。

在吉安，[价目页](https://drivethruindex.com/prices/jiangxi/%E5%90%89%E5%AE%89)所列新世界广场与区域目录提示的人民广场距离很近。餐厅候选距两个轮廓约 34 和 39 米。此项只达到附近参考点的标准，仍有错配可能。厦门嘉禾路的两个门牌不符，潮州奎元广场的原点落在幼儿园范围内，均留待后续复查。

## 对照方法

1. 从[待复查组](../../../data/review.csv.gz)读取 2,724 组内地肯德基，剔除 [cnroad](../../cnroad/) 已提议的 16 个餐厅组。比较地址片段、店名与邻近商场名，优先查距同牌旧点超过 1 公里的候选。另在筛选阶段把部分原点转换到 GCJ-02，观察[区域目录](../../regional/)的粗格点是否与之相符。坐标系假设只用于寻找线索，未用于导出坐标、确定门牌或认定同店。
2. 筛出 53 组，按可辨识的地标、门牌、道路和附近同牌候选复查。52 组另查 [Drive Thru Index](https://drivethruindex.com/brands/kfc-cn) 的公开分店页。各条网址附在 [review.csv](review.csv)。玉环店以原始地址字段和区域目录同名、玉兴路邻近为依据。不同服务可能有相同上游，不能把来源个数等同于独立证据数量。餐厅编号只作查询键，未假定为永久店号。
3. 用 [84 个 OpenStreetMap 几何对象](features.csv)核查位置。对面内组检查包含关系，其余组以原餐厅点为中心做 WGS84 方位等距投影，在投影后的折线或多边形上求最近距离。`gap_m` 与 `second_m` 分别对应第一和第二个地标，保留一位小数。距离到面或道路不代表步行路程。第二地标常为道路、路口或附近另一建筑，仅辅助判读。
4. 由[原始归组表](../../../data/lineage.csv.gz)回查[来源记录](../../../data/inputs/world.csv.gz)，要求来源中的品牌、国家、经纬度字符串与候选逐项相同。多条同点来源按来源和编号字典序选一条。以 6,371.0088 公里为半径重算球面距离。`nearest_id` 对应 65,843 站影片版，`prior_id` 同时包含此前 35 站和中、印、哥、越的 140 站增补。苏州两处最近点在两版间有变化。还检查了原影片肯德基组内所有来源坐标，不只看每组的代表点。

在仓库根目录执行 `python3 sources/field/chinak/audit.py`。脚本用已安装的项目依赖离线重建并逐字节核对复核表，传入 `--output 新文件.csv` 可另存。逐项判读及证据引用在 [cases.csv](cases.csv) 中，脚本检查提案的候选归属、粗格距离、目录名片段、几何关系、同品牌最近距离和编号冲突。网页中的店址和相关判断单独复核，程序不重抓网页，也不能自动验证门店仍在营业。

## 来源和修改

- [区域目录](../../regional/cn-kfc.csv)据位置数据 © 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。这里仅作编号、名称片段、地区与粗格范围对照，选取少量编号及名称片段作为参考，未将其格点写入行程。修改与筛选由本项目完成，来源方未为本研究背书。
- 分店页线索来自 [Drive Thru Index](https://drivethruindex.com/brands/kfc-cn)，查阅于 2026 年 12 月 26 日。不同页面的采价日期有差异。仅引用公开链接和比对结论，未转载价格表或使用网页坐标。
- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。通过 [QLever OSM Planet](https://qlever.dev/osm-planet) 和 [Overpass](https://overpass-api.de/) 查询，逐项保留对象编号、类型和来源。Overpass 的 UTC 时间指数据快照。所选几何转为经度在前的 WKT，最多八位小数。[按编号查询现状](features.ql)可供复查，地图更新和关系面拼合方式可能使结果不同。
- 底表含 Foursquare OS Places、Overture Maps、OpenStreetMap 等。详情见[署名和许可](../../../NOTICE.txt)。
