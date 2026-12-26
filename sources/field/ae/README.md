# 阿联酋的肯德基，哪些可以再核实？

**22 个建议点，另有 7 个暂缓例子。** [逐店核查表](review.csv)列出 19 个 Foursquare 原点和 3 个 Overture 原点作为建议。最远的是西部干道上的 [Qareen Al Aish](https://drivethruindex.com/restaurants/ae/az/abu-dhabi/kfc-1121)，距影片版最近的肯德基约 43.81 公里。距离远近仅用于寻找可能遗漏的区域。

2026 年 12 月 19 日的[影片底表](../../../data/stores.csv)在阿联酋有 173 个肯德基编号，另有 121 个[待核组](../../../data/review.csv.gz)。[百胜集团 2026 年第三季度附表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)列出 238 家。两边统计日期和计数规则不同，差额 65 不能解释为精确漏店数。建议点没有逐一实地走访，营业情况、开放时段和实际入口均待核实。

## 如何判断

1. 按球面距离找出每个待核组最近的旧肯德基，优先看距离超过 1 公里的 73 组。再从公开分店名称、门牌、商场和服务站资料中寻找能区分新旧地点的证据。表中保留有明确建议和有代表性的反例，未列出的 92 组仍留在待核清单。两个建议点之间的最小间距为 1.253 公里。
2. 用 [Drive Thru Index](https://drivethruindex.com/brands/kfc-ae) 的阿联酋分店页与城市目录核对店名、编号和周边信息。每个建议点都附对应链接。部分商场能另查到运营方列出的餐厅，如 [Reem Mall](https://www.reemmall.ae/shop/kfc/)、[Marina Mall](https://marinamall.ae/brands/kentucky-fried-chicken/)、[Circle Mall](https://www.circlemall.ae/directory/kfc)、[Marina Walk](https://www.emaarmalls.ae/malls-shop-details/marina/kfc-2/) 和 [Arabian Ranches](https://www.emaarmalls.ae/malls-shop-details/arabian-ranches/kfc-krispy-kreme/)。店铺有时与其他品牌合设，一个候选只计一次。多个资料源可能共用上游，不能简单按来源数累加可信度。
3. 用 [OpenStreetMap](https://www.openstreetmap.org/) 的地标判断原点是否落在同一商场、路段或站区。[31 个对象](geometry.csv)通过 [Overpass](https://overpass-api.de/) 按候选附近地物筛选。按对象记录原始快照时间和外部链接，保留节点及路径，闭合路径转成面。距离在以餐厅点为中心的 WGS84 方位等距投影中计算。`landmark_m` 指到地图对象的最短距离，`inside` 只适用于面。道路中线、服务站节点、区界都不代表具体铺位。
4. 位置只取[原始记录](../../../data/inputs/world.csv.gz)，通过[归组台账](../../../data/lineage.csv.gz)逐行核对品牌、原编号和位置来源。`shift_m` 是所选原点与当时待核组代表点的距离。唯一改选的是 [City Centre Fujairah](https://drivethruindex.com/restaurants/ae/fu/fujairah/kfc-1115)，原组两点相距 65.7 米，其中一个在[商场面](https://www.openstreetmap.org/way/211573873)外约 15 米，故选取面内的原始 Foursquare 点。另有 [Dibba](https://drivethruindex.com/restaurants/ae/fu/fujairah/kfc-223) 的原城市字段写 Dubai，与两条原始地址及[超市建筑](https://www.openstreetmap.org/way/176949991)不符，修改了城市标签。

## 哪些地方需要特别留意？

- **两个近邻例外**。沙迦 [University City Road 分店](https://drivethruindex.com/restaurants/ae/sh/sharjah/kfc-1349)距旧点约 718 米，旧点位于 [Al Zahia 商场](https://www.openstreetmap.org/way/988135117)内，对应[另一编号](https://drivethruindex.com/restaurants/ae/sh/sharjah/kfc-5265)。迪拜 [Al Rashidiya 市场店](https://drivethruindex.com/restaurants/ae/du/dubai/kfc-1123)在 33A 街一带，而相距约 658 米的[旧店](https://drivethruindex.com/restaurants/ae/du/dubai/kfc-90)在地图上距 [49C](https://www.openstreetmap.org/way/744403821) 和 [36B](https://www.openstreetmap.org/way/1088751960) 两条街均不到 12 米。两案的编号与场址均可区分。
- **公开出现与对外开放有区别**。7 个参考点核到了站区或站点，7 个核到了购物中心或超市，另有 5 个核到街道或步道，2 个核到街区或住宅区，1 个只核到干道一带。[Zayed Military City](https://drivethruindex.com/restaurants/ae/az/abu-dhabi/kfc-231) 的点虽在 ADNOC 站区内，公众准入仍需单独确认。[Al Yufra 2](https://drivethruindex.com/restaurants/ae/du/dubai/kfc-9355) 仅核到同一片区的原始餐厅点，[服务站评论](https://restaurantguru.com/ADNOC-Service-Station-Al-Yufra-2-226-Dubai)提及肯德基，未查到准确站区边界。
- **同格、同名都不足以判断同店**。[Al Mirfa](https://drivethruindex.com/restaurants/ae/az/abu-dhabi/kfc-228) 的原点与门店参考位置分处双向车道两侧，虽距旧点超 54 公里，仍暂缓。Dubai Outlet Mall 已有同名旧点，另一个同名候选只靠近通往该商场的公路，也暂缓。[Al Hamra Mall](https://www.alhamramall.com/ar/dine/kfc) 官网确认有店，但原点还在商场面外约 142 米。暂缓行的链接用于检查可能混淆的对象，不能作该点的确认凭据。

## 离线检查

从仓库根目录运行。需要根目录 `requirements.txt` 中的 Shapely 与 pyproj。

```sh
python3 sources/field/ae/audit.py
python3 sources/field/ae/audit.py --catalog
```

脚本从[人工判断](cases.csv)与几何档案重建表格，核查各候选的原点、最近旧站、近邻例外、几何距离和改选记录，逐字节比较结果。`--catalog` 另以既有的 [BizLocationDB 免费档案](../../regional/)做汇总对照。阿联酋的 241 条记录中，按价格页链接末尾数字对应同一 `AE:` 编号，将原始餐厅点四舍五入至两位小数，22 个建议点中有 21 个与该编号吻合且该格只有一条记录。City Centre Fujairah 未落在同一格。目录格点不参与路线定位，匹配也不能证明在营。离线程序不复查网页最新状态。

2026 年 12 月 26 日 UTC 查阅。分店信息对照来源为 [Drive Thru Index](https://drivethruindex.com/brands/kfc-ae)，链接见 `dti_url` 与 `nearby_url`。商业页面仅用于核对事实，不发布整份门店网页、商品或地图坐标。区域目录对照数据 © 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。几何和派生表含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。餐厅点另见 [Foursquare](../../fsq/NOTICE.txt)、[Overture](../../overture/NOTICE.txt)及[项目说明](../../../NOTICE.txt)。
