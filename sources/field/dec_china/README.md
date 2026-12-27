# 旧地图上的六家店，哪些证据对得上？

2026 年 12 月 27 日复查。[判定表](review.csv)建议恢复 **3 个麦当劳点和 3 个肯德基点**，杭州两个案例暂缓。只取 `decision=add`。所有坐标均取自已有的 Foursquare OS Places 原始记录。表中的 `poi` 表示使用餐厅记录上的点，精度未经实地测量。

| 分店线索 | 与复核版同品牌最近点距离 | 支持恢复原点的证据 |
|---|---:|---|
| 佛山大良盈建 | 1.807 km | 原始地址及两份历史资料指向清晖路 1–3 号盈建酒店。地图上[盈建大厦](https://www.openstreetmap.org/way/675743908)的楼边距点 9.6 米，名称略有差异。约 150 米外另有无门牌旧点，这两个点只取一处。 |
| 天津双街 | 3.605 km | 三条地址都有双街新家园 55 号楼。原点距[小区边界](https://www.openstreetmap.org/way/475596065)约 29 米，距历史记录上的双新大道约 56 米。未核定楼栋。 |
| 南京龙华路地铁站 | 2.988 km | 两份历史资料及原始点均写 02 商铺。点距[龙华路站 2 号口](https://www.openstreetmap.org/node/8044345398)约 21 米。出口只用来核定车站，商铺编号与出口编号相同可能是巧合。 |
| 重庆南坪上海城 | 0.775 km | [CHQ370](https://drivethruindex.com/restaurants/cn/cq/%E9%87%8D%E5%BA%86/kfc-CHQ370) 与原点均写南坪西路 58 号上海城。点在[商场面](https://www.openstreetmap.org/way/412488888)内，最近旧点在江南大道。价格页另有嘉发天地铺号，未核实是否在同一铺位。 |
| 上海仲盛世界商城 | 0.586 km | [SHA282](https://drivethruindex.com/restaurants/cn/sh/%E4%B8%8A%E6%B5%B7/kfc-SHA282) 与原点均写都市路 5001 号仲盛地下一层。点距[商场](https://www.openstreetmap.org/way/163702018)约 12 米，最近旧点的地址线索为莘东路。 |
| 沈阳星摩尔 | 0.946 km | [SHY053](https://drivethruindex.com/restaurants/cn/ln/%E6%B2%88%E9%98%B3/kfc-SHY053) 与原始记录均写北二中路 6 号，点落在[星摩尔](https://www.openstreetmap.org/way/368465535)内。最近旧点距该商场面约 782 米。 |

## 为什么保留两个反例？

杭州四季青麦当劳的门牌对得上，但地图只能核对道路，附近还有未能定位到楼宇的同品牌记录。西溪印象城肯德基的 [HZ1013 页面](https://drivethruindex.com/restaurants/cn/zj/%E6%9D%AD%E5%B7%9E/kfc-HZ1013)列了商场，区域目录却提到夹层超市。商场内还有另一条同品牌候选，无法分辨餐厅形式和同店关系。另一个相似名称 [HZH282](https://drivethruindex.com/restaurants/cn/zj/%E6%9D%AD%E5%B7%9E/kfc-HZH282) 指向留下大街，不能用作这家店的补证。

## 判断和复核

- 从[待核组](../../../data/review.csv.gz)按 `review_id`、[归组台账](../../../data/lineage.csv.gz)和[输入记录](../../../data/inputs/world.csv.gz)查回餐厅坐标。佛山和杭州西溪原因为疑似重复，其他六点为过旧或未标日期。旧址可能已搬迁，公示或菜单也不能保证当天营业。未验证实际入口、访客资格或过闸要求。
- 对照[2022 礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和[2023 活动页](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)，按[既有规则](../../cnroad/audit.py)比对[品牌公示](../../cn/disclosures.csv)。两个历史名称都要对应同一份唯一公示摘要，且各自只命中一行。三份资料同属一个品牌，不能算三次独立核实。表中只给行号、公示链接、名称摘要与核对结果，地址片段来自原有餐厅记录。
- `nearest_id` 对照影片版，`prior_id` 对照[66,415 站复核版](../../../data/revised/stops.csv)的内地同品牌点。两组最近站在这八例中一致。六个建议点与各自最近旧点相距超过 550 米，最近旧点距对应地标也都超过 500 米。球面半径为 6,371.0088 公里。地标间距按局部平面近似计算，米数小数位只供重算。`gap_m` 对应 `secondary_url`，街道和小区用线距，商场用面距，车站用点距。
- [商场轮廓](malls.csv)摘自已有 QLever OSM 查询的四个 `shop=mall` 对象。[街道与车站](osm.json)是 2026-12-27 按名称和局部范围复查的 Overpass 结果。两份地物数据 © OpenStreetMap contributors，按 [ODbL 1.0](https://www.openstreetmap.org/copyright) 提供。餐厅原点 © 2026 Foursquare Labs, Inc.，见 [Apache 2.0 与声明](../../fsq/README.md)及[本项目来源](../../../NOTICE.txt)。
- [区域目录](../../regional/cn-kfc.csv)来自 © 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供。这里仅抽取编号供核对，粗坐标不参与路线。肯德基 `ref` 是查阅价目页的编号，未确认是否为正式门店编号。2026-12-27 人工核对 Drive Thru Index 页面标题中的地址，未重发价格表或使用其坐标。

在仓库根目录运行。默认重建复核表、与已发布内容逐字节比较，检查原坐标、地物、近邻及归组关系。第二条命令另需原始快照，验证两份历史地址、标题、公示唯一性和全部公示摘要。两条都不联网，不能自动核对实时菜单或判断营业状态。

```sh
python3 -B sources/field/dec_china/audit.py
python3 -B sources/field/dec_china/audit.py --gift card.html --campaign campaign.html --notices cn-public
```
