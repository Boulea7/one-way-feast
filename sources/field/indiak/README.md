# 印度肯德基门店复核

2026 年 12 月 26 日 UTC，从[待核组](../../../data/review.csv.gz)中筛出印度肯德基 704 组，优先核对离旧站较远且有地标或门牌的记录。[逐店表](review.csv)记录了 18 组的判定，其中 **9 组建议纳入，9 组暂缓**。本次抽查无法估计全国漏店数。

| 城市 | 建议 | 可辨认的地点 |
| --- | ---: | --- |
| Mangaluru | 5 | Chilimbi、Mary Hill、Fiza by Nexus、City Centre、Kadri 的 Times Square |
| Tiruppur | 2 | Avinashi Road 的 Gobald Square 和 Kangeyam Road 的 Global Trade Center |
| Ahmedabad | 1 | [机场分店](https://restaurants.kfc.co.in/kfc-kfc-ahmedabad-airport-restaurants-hansol-ahmedabad-482022/Home)，[机场运营方旧菜单](https://www.adani.com/-/media/Project/AhmedabadAirport/Boarding-Bites/Menu/SVPIA-Boarding-Bites-Menu-latest.pdf#page=3)列 T1，进入可能受限 |
| Guwahati | 1 | GS Road 的 [Adityam Building](https://restaurants.kfc.co.in/kfc-lalchit-nagar-restaurants-lalchit-nagar-guwahati-66079/Home)，最近的旧站在 Roodraksh Mall |

## 证据和限制

- [人工核查表](evidence.csv)列出官网分店链接、餐饮目录或运营方资料。建议点各有独立的官网编号，印度旧表中均未出现这些编号。所有建议点与最近的印度同品牌旧站相距 1.054 至 5.111 公里，彼此也相隔超过 1 公里。
- 原组与门店页的地标、道路或门牌相符。核查时以官网页面公开的参考点计算球面距离，逐条记录米数（`brand_gap_m`），只保留差值，建议点均小于 100 米。零表示按厘米四舍五入后为零。外部资料可能共享上游。官网可见的顾客评价日期记为 `review_date`，未见则留空。网页会变化，未实地确认实时营业、堂食或入口位置。[Kangeyam Road](https://indiarestros.com/r/kfc-bavani-nagar-3814495fpv) 另有外送厨房标注。
- [City Centre](https://www.openstreetmap.org/way/132060062) 有两组。建议点距官网参考点约 1.28 米，但在商场轮廓外约 15.22 米。另一组落在轮廓内，距官网参考点约 126 米，未找到第二家店的依据。仅计一处，坐标只代表商场附近。机场、Kadri 也各暂缓一处可能重复的点。
- [Agra 火车站](https://restaurant-guru.in/KFC-Agra-3)和[Calicut 机场](https://restaurant-guru.in/KFC-India-8)仍能查到品牌页，餐饮目录却标注已关闭，两处均暂缓。另有 Shahjahanpur 疑似关店、Lucknow 和 Guntur 编号重复、Noida 位置偏差过大。

## 离线复核

在仓库根目录执行 `python3 sources/field/indiak/audit.py`，仅用标准库。默认只读，支持 `--data` 指定同一快照的目录。加 `--write` 可根据人工核查表重建本目录的逐店表。

程序按来源和原编号联接[输入](../../../data/inputs/world.csv.gz)、[归组台账](../../../data/lineage.csv.gz)和待核组，核对品牌、国家、暂缓原因、零偏移以及经纬度原字符串，再查[旧站](../../../data/stores.csv)编号和最近距离，重算商场内外及距离，逐字节比较逐店表。球面半径取 6,371.0088 公里，商场采用以原点为中心的局部等距圆柱投影。网页事实和官网距离由人工核查，离线程序仅检查记录的数值范围。坐标七位小数沿用输入精度，不能据此推断测量精度。

建议点取自 Overture 8 条、OpenStreetMap 1 条。暂缓项还包含 Foursquare。[两处商场轮廓](malls.csv)节选自[印度麦当劳复核](../../india/README.md)同批 QLever OSM Planet 商场查询，保留原对象链接。© [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。© 2026 Foursquare Labs, Inc.，节选和标注见 [Apache 2.0](../../fsq/LICENSE-2.0.txt)、[Foursquare 声明](../../fsq/NOTICE.txt)、[Overture 声明](../../overture/NOTICE.txt)和[合并数据来源](../../../data/README.md)。
