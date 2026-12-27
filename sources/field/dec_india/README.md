# 印度麦当劳复核补遗

2026-12-27（UTC）对照了[旧审查记录](../../india/README.md)、[复核版 666 个印度麦当劳点](../../../data/revised/stops.csv)与两个运营区。[集团说明](https://corporate.mcdonalds.com/corpmcd/franchising-overview/global-franchising/status-india.html)区分北东区和西南区。北东区保留上次核验结果。本轮[建议恢复 7 处](review.csv)，均来自西南区既有待核组，仍需与同期其他增补去重。没有按集团总数分摊门店，也未现场确认营业或入口。

## 证据如何读

1. 从[待核组](../../../data/review.csv.gz)沿[来源台账](../../../data/lineage.csv.gz)取坐标完全一致的[原始输入](../../../data/inputs/world.csv.gz)。沿用原组编号，2 个点取 Foursquare，5 个取 Overture。见[署名](../../../NOTICE.txt)、[Foursquare](../../fsq/NOTICE.txt)及 [Overture](../../overture/NOTICE.txt)。
2. 人工核对[分州门店页](https://www.mcdonaldsindia.com/googlemap.php?state=Maharashtra)的店名和道路、商场或门牌，要求与原点相差小于 1 米。页面可能较旧，多个来源也可能共享上游。另查 [McDelivery 网站地图](https://mcdelivery.co.in/sitemap.xml)和 [Drive Thru Index](https://drivethruindex.com/) 的同编号地址（Source: Drive Thru Index）。[证据表](evidence.csv)逐条列出依据和坐标差值，单位米。复核表的 url 是网站地图中列出的订餐链接，ref 是其中的编号，secondary_url 是品牌页。外站仅供事实核查，未重发整份定位器、菜单或第三方坐标。
3. 这批点离最近的印度同品牌复核版旧站约 0.729 至 3.450 公里，彼此超过 1 公里。最近的一对分别在 Himalaya Mall 和 Alpha One Mall。品牌页的点位精度不代表实际测量精度，reference 表示餐厅参考点，building 只确认到建筑。
4. 网站地图这次列出 442 个餐厅编号，较上次多出 [608 号](https://mcdelivery.co.in/restaurants/ernakulam/608/order-food-online-in-mcdonalds-cochin-fort-kochi-thoppumpady-ernakulam)。未凭该链接增站。页面中的 lastmod 仍统一为 2026-05-06，review_date 只代表复核日期。

## 关键取舍

- [Panvel 242 号](https://mcdelivery.co.in/restaurants/raigad/242/order-food-online-in-mcdonalds-panvel-balaji-aangan-mumbai-goa-road)与 Balaji Aangan Orion Mall 对应。旧点落在商场内，与 Khanda Colony 的 605 号有别。
- [R City 商场目录](https://rcity.in/brands-inner.php?id=123)列有地面层庭院的餐厅。[575 号的地址](https://drivethruindex.com/restaurants/in/mh/mumbai/mcdonalds-575)也在地面层，铺号与旧点不同。只计商场内一处，保留地面层旧坐标并标注 building。未再计三楼美食广场。
- [41 号的地址](https://drivethruindex.com/restaurants/in/ts/hyderabad/mcdonalds-41)指向已收录的 City Centre Mall，不能据 Banjara Hills 地名把另一家 RK Cineplex 算入。Himayat Nagar 附近也已有同名点，未加。

## 复核命令

仓库根目录执行 `python3 sources/field/dec_india/audit.py`。只用标准库，核验来源、球面距离与复核表字节。若本地保存了下表当日的 HTML 和 XML，可加 `--pages 目录` 核对州页面标记和网站地图中的七个链接。脚本不会联网。外部页面可能变化。

| 文件 | SHA-256 |
|---|---|
| [mh.html](https://www.mcdonaldsindia.com/googlemap.php?state=Maharashtra) | 7ff9c967b196c81c86d81d435024cf2a63fe3a985f482bcba8b94c31e8f81be4 |
| [ts.html](https://www.mcdonaldsindia.com/googlemap.php?state=telangana) | 1f6268c72b85ee5f107708ca86977394cdf3adc8d28b66b84f101730d1dd1c97 |
| [gujarat.html](https://www.mcdonaldsindia.com/googlemap.php?state=gujarat) | 3fef1dbca236ed94495ff64ac1b0f5a23840b8a1ca42694adb970c7f8c957145 |
| [sw.xml](https://mcdelivery.co.in/sitemap.xml) | 32c9da09fad63a9f153062f57d2555478ed20ce7f0771a749213ab43b744028d |
