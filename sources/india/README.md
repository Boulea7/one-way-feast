# 印度麦当劳缺口复核

2026 年 12 月 26 日（UTC），复核了影片快照中的印度麦当劳。[逐店表](review.csv)列出 **16 个建议恢复的餐厅点**（`propose`）和 11 个暂缓项（`hold`）。对应的经纬度全部来自原来的[全球输入](../../data/inputs/)，其中 9 个建议点取 Foursquare，7 个取 Overture。没有用商场中心、行政区中心或地图搜索结果替换餐厅坐标。

[年报分市场表第 2 页](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf#page=2)列出 2025 年末印度有 757 家麦当劳。2026 年 12 月 19 日[影片底表](../../data/markets.csv)有 648 个点，相差 109。即使全数接受这 16 个建议点，664 个编号与一年前的披露仍相差 93。开关店、去重和收录口径都会影响差额，不能据此断言漏掉了多少家实体店。

## 两个运营区，两个目录

按[麦当劳集团的授权说明](https://corporate.mcdonalds.com/corpmcd/franchising-overview/global-franchising/status-india.html)，印度分两个运营区。下表中的编号只在各自目录内比较。

| 运营区 | 页面 | 实际观察 |
|---|---|---|
| 北部和东部 · Connaught Plaza（CPRL） | [主页 Restaurant Locator](https://mcdindia.com/) | 319 个不同的网页条目编号。`post-3434` 标为 Test City 且地址为空。其余 318 条有三对地址字符串相同，得到 315 个非空地址。 |
| 西部和南部 · Hardcastle（HRPL） | [网站地图](https://mcdelivery.co.in/sitemap.xml) · [可读目录](https://mcdelivery.co.in/sitemap) | 461 个链接中有 441 个餐厅路径，路径中有 441 个不同的数字编号。`lastmod` 都是 2026-05-06，不能当作逐店核验日期。 |

例如北东区的 `post-514` 和 `post-2043` 都指向新德里康诺特广场 N-10。相同地址可能对应多个柜台。该运营方另一个[查询页](https://mcdindia.com/landing-page/)当日公开 297 项，少于主页。西南区则有些链接中的行政区、道路编号和店名彼此冲突。只凭餐厅链接数量无法证明覆盖了全部堂食店。还查询了印度食品安全标准局的[卫生检查列表](https://hygiene.fssai.gov.in/adminAuditListFbo.php)，未取得可验证的全国逐店坐标表，没有将卫生评级当作营业许可或新增点位。

## 如何判断一处缺口

1. 对照[原始输入和归组台账](../../data/README.md)。按来源国家或地理推定国家为 IN、品牌为 mcd 筛选，得到 2,011 条原始记录，含 Foursquare 835 条、Overture 792 条、OpenStreetMap 384 条。影片的 505 个待核组中，340 个距最近同品牌印度底表点超过 1 公里。一个组可能包含多个来源，Overture 也可能转载 Foursquare。
2. 按地名、原始地址、商场和公路筛查。人工选取 27 个案例，核对运营方餐厅链接、商场目录、招聘地点或刊载分店地址的资料。核查结果见[人工判定表](cases.csv)。未对所有待核组逐个定性，没有把每条目录记录强行匹配到店。
3. 用 [QLever OSM Planet](https://qlever.dev/osm-planet) 查询带名称的 `shop=mall` 轮廓，用 [Overpass](https://overpass-api.de/) 查对公路、车道、学校和站点。[地标表](landmarks.csv)仅保留用于核查的 24 个对象。QLever 索引基于 [12 月 14 日 Planet](https://planet.openstreetmap.org/pbf/planet-261214.osm.pbf)，更新至 12 月 25 日 23:00 UTC。其余对象按行记录 OSM 数据时间。可在 OSM 对象链接里查看编辑历史。
4. 建议点须有相符的公开门店证据，排除明显同址、误定位或同一商场多个点无法区分的情况。16 个建议点距离原路线最近的同品牌点为 1.354 至 133.122 公里，彼此至少相距 7.107 公里。8 个原点在对应商场面内，另 8 个原点离所核地标不足 50 米。靠近公路或学校只能帮助验证区域，不足以推断餐厅入口或实际步行距离。
5. 溯源时只从归组台账中选取偏移为零、经纬度字符串与待核组逐位相同的记录。若有多个候选按来源及原编号的字典序选择。原始数据的 `updated` 字段不能证明当前营业。招聘与商场页可能过期，部分分店只核到公开检索索引，抽查时部分招聘链接已返回 404。未实地核验。

**为什么没有把所有远点都算进去？**

- [蒂鲁帕蒂的 BNR SV Mall](https://www.openstreetmap.org/way/1124750654) 附近有两个相距约 271 米的候选。[店号 330](https://mcdelivery.co.in/restaurants/chittoor/330/order-food-online-in-mcdonalds-tirupati-bnr-sv-mall-stv-nagar)和[地址对照](https://drivethruindex.com/restaurants/in/ap/chittoor/mcdonalds-330?lang=en)都指向同一商场。一个原点在建筑轮廓外约 201 米，另一个在外约 16 米。只建议恢复后者。
- 科尔哈布尔的待核组 `m-688e7d5f8ceff` 离底表 `m-db10d20b1591d` 约 7.36 公里，商场名、门牌 2104/15、楼层及地块号却相同。保留原底表点。
- 塔那 [Korum Mall](https://www.openstreetmap.org/way/194579567) 的[低层铺位资料](https://drivethruindex.com/restaurants/in/mh/thane/mcdonalds-323?lang=en)与原点匹配，但离已收录的 Viviana Mall 点只有 916 米。这次保留为密集区待核项。距离阈值是本次筛选条件，并不意味着两者属于同一家。

## 复核

在仓库根目录，用[项目依赖](../../requirements.txt)执行。默认离线读取影片快照、人工判定表和地标几何，重算距离、来源和入选条件，再逐字节核对 `review.csv`。加 `--output 新文件路径` 可以另存结果。

```sh
python3 sources/india/audit.py
```

若有合法取得的对应版本本地文件，可以额外传 `--north 本地主页.html --south 本地网站地图.xml`。脚本会核对目录数量、条目标识集合的摘要及引用的店号。不会联网或输出联系方式。北东区地址比较只做 HTML 实体解码和去除首尾空白。网页会变化，编号摘要变化后需重新核对。

| 原页面 | 2026-12-26 取得的解压后字节 SHA-256 |
|---|---|
| CPRL 主页 | `d74252abc68265ad85da6a8b06bdd9f6388b188f432acb4ffbb1794c9e4d05ce` |
| HRPL 网站地图 | `7c1449c096dab0c733fbdccbe46fb5553fa83f436698516585c56dd281e4430d` |

`review_id` 对应待核组，`reason` 为原暂缓原因。`nearest_id` 和 `nearest_km` 使用半径 6,371.0088 公里的球面短弧。`landmark_gap_m` 是地标在以原点为中心的局部等距圆柱投影下到该点的最近距离。`inside` 仅对面要素填写，含边界。`url`、`brand_url`、`extra_url` 和 `jobs_url` 提供核实线索。`city`、`address` 和 `name` 是便于辨认的人工短名，不是邮寄地址。

地标及衍生表含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。地标经筛选并转为 WKT，按行附 OSM 链接。餐厅数据来源见[署名](../../NOTICE.txt)、[Foursquare](../fsq/NOTICE.txt)及 [Overture](../overture/NOTICE.txt)。地址对照部分参考 [Drive Thru Index](https://drivethruindex.com/)（Source: Drive Thru Index），逐店链接见表。外部网站仅作事实核查，未重发整份定位器、招聘信息或餐饮目录。
