# 麦当劳远距离候选复核

2026 年 12 月 26 日 UTC，从[待核表](../../../data/review.csv.gz)筛选远离原有麦当劳的候选，另查年报数量高于底表的毛里求斯。下表列出 **5 个建议点**，另有 3 个暂缓点。详情见[逐店结果](review.csv)。这是抽查，无法推断任何一个市场已收全。

| 地点 | 距最近旧点 km | 插入增量 km | 核对依据与位置精度 |
| --- | ---: | ---: | --- |
| 巴西 Rio Verde | 211.51 | 332.83 | [当地报道](https://jornalfolhadenoticias.com.br/mcdonalds-esta-de-volta-a-rio-verde-e-atende-ao-publico-a-partir-de-hoje-no-buriti-shopping/)称 12 月 16 日重开。旧坐标在 Buriti Shopping 美食区内，早于本次开业，仅代表美食区，未确认新铺位。 |
| 挪威 Bodø | 179.84 | 301.08 | [品牌开业公告](https://kommunikasjon.ntb.no/pressemelding/18559948/na-apner-mcdonalds-i-bodo-gir-sjefsstolen-til-cecilie-21-og-ansetter-over-50-lokalt?lang=no&publisherId=13387265)给出门牌，[City Nord](https://www.citynord.no/butikker/mcdonalds)列该店。原点在商场内。 |
| 沙特阿拉伯 Umluj | 134.29 | 217.05 | [订餐目录](https://hungerstation.com/sa-ar/restaurants/regions/املج/املج/ماكدونالدز-42139)列该市分店。[餐厅目录](https://ar.restaurantguru.com/McDonalds-Umluj)所列短位置码的最近码格中心距原点 9.01 米，两者可能有共同上游。 |
| 加拿大 Dryden | 118.84 | 178.14 | [品牌 7027](https://www.mcdonalds.com/ca/en-ca/location/dryden/dryden/520-government-street/7027.html)门牌与原组相同，原点在同名建筑内。另两条 Dryden 待核记录没有独立门牌，仅取一条。 |
| 毛里求斯 La Vigie | 5.25 | 10.46 | [品牌](https://www.mcdonalds.mu/our-location/)和[运营方](https://www.vivoenergy.com/fr/medias/communiques-de-presse/un-nouveau-visage-pour-la-station-service-shell-pineview-a-la-vigie)确认分店和得来速。原点距 [Shell Pineview](https://find.shell.com/mu/fuel/10123629-pineview-service-station/en_MU) 的 OSM 标记 8.94 米。 |

墨西哥 [促销名单](https://cupones.mcdonalds.com.mx/restaurantes-participantes-mx-super-app)中 Campeche 的同址店有[关店报道](https://www.lajornadamaya.mx/campeche/110788/mcdonalds-cierra-definitivamente-sus-puertas-en-campeche)，Ciudad del Carmen 的旧点在 Plaza Real 面外约 37 米。毛里求斯 Floréal 只能核到同名地区和道路。三处均暂缓。网页列名不能证明实时营业或入口位置。

## 离线复核

在仓库根目录运行 `python sources/field/remote/audit.py`。默认只读，可用 `--data` 指向同快照数据目录，`--write` 从[人工依据](evidence.csv)和[地标表](geometry.csv)重建逐店结果。

- 按来源和编号联接[归组台账](../../../data/lineage.csv.gz)与[原始输入](../../../data/inputs/world.csv.gz)，要求品牌、国家或推定国家、待核原因与归组一致，坐标原字符串相同且偏移为零。建议点取 Foursquare 4 条、OSM 1 条。保留原点，未将地址、商场中心或短位置码转成新坐标。
- 以候选点为中心作 WGS84 方位等距投影，按地标链接顺序记录米数。建议点涉及的面均须严格包含原点，所有所核地标在 80 米以内。Umluj 的短码按邻近整度网格还原，仅作距离校验。网页事实仍需人工复查。
- 以 6,371.0088 公里为球半径，对[原影片路线](../../../data/routes/mcd.csv)固定两端及旧点顺序，逐边比较经过候选点的两段短弧之和减原边长度。`after_seq` 标记最小增量的前一站。五处分别插到五条不同的边上，合计增加 **1,039.55 公里**。这是指定插法的长度变化，不能推断重新优化后的差额。原路线未改。

[地标表](geometry.csv)来自 [OSM 公开地图接口](https://api.openstreetmap.org/api/0.6/capabilities)，当日按小范围读取，保留相关地物的对象链接、名称与几何。© [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。© 2026 Foursquare Labs, Inc.，节选与整理按 [Apache 2.0](../../fsq/LICENSE-2.0.txt) 和[原声明](../../fsq/NOTICE.txt)分发。合并数据见[许可及来源](../../../data/README.md)。
