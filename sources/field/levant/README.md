# 约旦、摩洛哥与埃及的门店复核

2026 年 12 月 26 日 UTC，对[影片待核表](../../../data/review.csv.gz)中五组市场与品牌的 192 个候选做距离筛查，优先检查距原路线同品牌点超过 1 公里的候选。[逐店结果](review.csv)记录其中 46 个案例，**建议恢复 33 个参考点，暂缓 13 个**。其余 146 组未逐一查实。

| 市场与品牌 | [影片底表](../../../data/stores.csv) | [披露数](../../../data/markets.csv) | 待核组 | 组中心距旧点 >1 km | 建议 | 暂缓 |
|---|---:|---:|---:|---:|---:|---:|
| 埃及肯德基 | 129 | 173 | 93 | 67 | 18 | 8 |
| 约旦肯德基 | 25 | 23 | 26 | 14 | 2 | 0 |
| 约旦麦当劳 | 30 | 45 | 29 | 18 | 7 | 1 |
| 摩洛哥肯德基 | 30 | 50 | 15 | 5 | 3 | 1 |
| 摩洛哥麦当劳 | 68 | 80 | 29 | 17 | 3 | 3 |

麦当劳披露日为 2025 年 12 月 31 日，肯德基为 2026 年 9 月 30 日。披露数无法反推缺失门店数。例如约旦肯德基的旧点已多于披露数，[当地媒体还报道过关店](https://en.royanews.tv/news/70198)。两个建议点都有独立的地点线索，营业状态仍需核查。没有按差额凑数，也未从旧表删除任何站点。

## 门店和地址怎么核对

- **埃及**用 [Waffarha 商户表](https://waffarha.com/ar/offer/partner/Addresses/7657)、[分店目录](https://hotlines.tel/en/sps/1511)、商场餐饮页及订餐页比对。亚历山大 Carrefour 商场内两点相距约 170 米，只取较新记录。Banha 同街两点相距约 579 米，缺少可区分的门牌，均暂缓。开罗 Ain Shams 街 161 号和 Selim I 街 115 号相距约 926 米，商户表分列两个地址，原点分别靠近对应街道，两者均保留。
- **约旦**查[品牌分店页](https://www.mcdonalds.com.jo/En/CustomPages/Location/1087)、[餐饮协会](https://www.jra.jo/mcdonalds-2-2)和订餐资料。[Taj Mall](https://tajlifestyle.com/node/244) 内麦当劳距旧点约 976 米。旧点的组内地址指向 Abdoun 环岛，协会另列商场分店，这是唯一距离旧同品牌点不足 1 公里的建议。自由街肯德基是另一种例外。开业报道和原 FSQ 名称都指向 Total 加油站，组内 FSQ 原坐标离加油站用地约 11 米，离街道约 9 米，优于待核组中心，故选它并标明相对中心偏移 108.2 米。
- **摩洛哥**用[品牌餐厅表](https://www.mcdonalds.ma/nos-restaurants)、[商场目录](https://marinashopping.ma/restaurants/)与开业报道等核对。对品牌页四个短位置码按候选附近整度网格解码，计算最近可能码格中心到原坐标的距离。Petrom Bouskoura 和 Marrakech Route de Fès 分别相差 19.2 和 28.9 米，原点还贴近对应加油站。Massira 与 Ville Verte 分别相差 156.2 和 1,928.6 米，均暂缓。Marrakech Marjane 原点在卖场内，旧点组中有 Road of Casablanca，对应品牌另列的 Marrakech Drive。

[案例表](cases.csv)逐行给出公开链接和判断。部分页面只核到公开搜索索引。商户表、开业新闻、黄页、订餐平台等可能滞后或共享来源，无法仅凭这些网页判断今天是否营业、能否堂食或进场。未转载网页段落、电话或商业地图坐标。空间证据只能检查地点是否合理，不能单独确认门店存在。门牌一致指文字相符，没有测量店门。

## 离线复核

在仓库根目录使用项目的 Python 环境执行以下命令。也可用 `--data` 指定同一快照的数据目录。默认只读，`--write` 可按人工案例表重建逐店表。

```sh
python sources/field/levant/audit.py
```

- [脚本](audit.py)将原始来源键与 [world](../../../data/inputs/world.csv.gz)、[归组台账](../../../data/lineage.csv.gz)和待核表逐条联接。建议点取原始 Foursquare 19 条、Overture 14 条，坐标字符串原样保留。除上述自由街外均与待核组坐标逐位相同。来源更新日只表示数据字段。Overture 也可能转录 Foursquare。
- `nearest_id` 和 `nearest_km` 对全球影片底表按同品牌求最近点，球半径 6,371.0088 公里。建议点与原点相隔约 0.976 至 52.767 公里。脚本单独核对同品牌间距不足一公里的例外。球面距离不代表路程。
- [地标表](geometry.csv)只含本批用到的 OSM 点、线和面。街段 15 处距所核道路不超过 36 米，设施面内 10 处含商场与加油站，邻近地标 6 处距对应特征不超过 55 米，另 2 处核对品牌位置码和加油站。阈值用于检查本次人工判断。按 `osm_refs` 顺序列出 `distances_m`，以餐厅纬度局部等距圆柱投影估算米数，面内记零。Almaza 商场面保留内环。脚本可重算几何和距离、核对筛选与输出，无法离线证明网页内容或营业情况。
- 地标几何与标签 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。通过 [Overpass](https://overpass-api.de/) 查询，逐行记录对象链接和数据时间。餐厅来源及许可见[数据说明](../../../data/README.md)。
