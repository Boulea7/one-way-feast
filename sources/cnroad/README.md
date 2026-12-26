# 逐店核对中国内地的商场和服务区

2026 年 12 月 26 日 UTC，我们复查了 75 个点。**48 个可以恢复原餐厅坐标，26 个只能用所在建筑或商场作参考点，1 个暂缓。** 前两组合计涉及 42 个城市，肯德基 22 点，麦当劳 52 点。[复核表](review.csv)记录每个判断所依据的页面、原始记录和几何对象。没有逐店现场确认营业、营业时间、访客资格或入口。

| `decision` | 肯德基 | 麦当劳 | 位置依据 |
|---|---:|---:|---|
| `propose` | 16 | 24 | 原地图候选里的餐厅点，距同品牌最近底表点超过 1 公里 |
| `neighbour` | 0 | 8 | 同为原候选，距离 265–991 米，另外核对了[最近邻身份](neighbours.csv) |
| `service_building` | 6 | 0 | 高速服务区内商用建筑面质心，不能由此判定柜台位置 |
| `mall_building` | 0 | 20 | 品牌两期资料对应到同一商场和街道，取商场面质心 |
| `hold` | 0 | 1 | 疑似与旧点重复，不建议计入 |

“底表”均指 [12 月 19 日的快照](../../data/stores.csv)。最近距离相对整个同品牌底表计算，**不是**这些新点之间的距离。不同来源可能沿用共同上游。此处不把资料数量当作独立证据数，也没有从样本外推全国覆盖率。

## 三个可复查的例子

**补回一个离旧点逾百公里的候选。** 阜阳百货大楼的麦当劳在[礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)数据第 22 行，和[阜阳公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E9%98%9C%E9%98%B3%E5%B8%82)第 4 行对应。Foursquare 记录 `4e329165b0fb3bf8109ad503` 因地址不足落选，但坐标在[百货大楼轮廓内](https://www.openstreetmap.org/way/438363159)。最近的原有麦当劳点离它约 115 公里。这个数字描述资料缺口，不代表当地居民要走这么远。

**同一条街上可以有三家店。** 大连西安路 107 号原表已有点 `m-7987952f4db81`。同路 99A 号与 139 号的公开历史地址分别对应[当前第 1 页第 8 行](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E5%A4%A7%E8%BF%9E%E5%B8%82)和[第 2 页第 4 行](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E5%A4%A7%E8%BF%9E%E5%B8%82&page=2)。两个待核候选的门牌、商场与 107 号不同，虽离原点各只有约 315 和 278 米，仍分别提出。

**分得远也可能是同一家。** 东莞原点 `m-4550455289105` 的地址写有華南 Mall。待核点 `m-f3a9076dcef22` 位于[华南 MALL](https://www.openstreetmap.org/way/821344218)内。两点相隔约 2.23 公里，但历史表、当前公示与两个旧坐标不能确认有两家在营门店，暂缓处理。

## 麦当劳怎样核对

1. 从[官方礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)查 2022 年 9 月 30 日的门牌与商场。把店名的“麦当劳”移到开头，必要时去掉旧名括注或将“分店”改作“餐厅”，与[官网公示](../cn/)中的完整名称逐字核对。保留表格行号、地区、公示页码及行号、原公示名称的 SHA-256。行号从 1 开始，不含表头。只作逐店查证，未转载官网名单或证照图片。
2. 对每个候选查原门店记录、门牌、城市和场所。餐厅点须在对应商场范围内，或者有明确门牌且与同名道路相距不超过 70 米。对明显相同的旧门牌不新增。南湖服务区仅依据[公示第 2 页第 8 行](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E5%98%89%E5%85%B4%E5%B8%82&page=2)和西侧服务区内的原餐厅点，未把下一行的快捷小站另算一家。
3. 另外检查没有可采餐厅坐标的商场。只提出礼品卡表店名或地址含完整商场名、能匹配当前公示、城市与附近道路吻合的记录。商场质心到该道路最多 180 米，到本次商场面最远顶点最多 210 米。面内可能有多个品牌柜台、楼层或入口。该尺度不能当作定位误差的保证。

## 肯德基怎样核对

[内地补查目录](../regional/)中的餐厅名称、地区、方向与独立编号可辅助判断身份。目录经纬度仅两位小数，坐标系也有疑问。这里仅要求用作证据的粗格点距拟用参考点小于 1.5 公里，并核对场所名称。**未将任何粗格点当作餐厅位置。** 在没有独立餐厅点时，还需要运营方或媒体的营业证据。

- [粤运交通 2025 年报 PDF 第 10 页](https://www.hkexnews.hk/listedco/listconews/sehk/2026/0429/2026042901039_c.pdf#page=10)明确记录瓦溪服务区两家肯德基在 2025 年 7 月 1 日开业。西侧有 Foursquare 餐厅点，东侧取[零售建筑](https://www.openstreetmap.org/way/1333480643)质心。两者相隔约 244 米。
- [粤运交通 2024 年报第 12 页](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0430/2025043001072_c.pdf#page=12)与[第 14 页](https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0430/2025043001072_c.pdf#page=14)分别证实雅瑶、沙田的肯德基项目开业。雅瑶有东西两个目录编号 ROB006、ROB005，沙田有南北两个编号 ROB011、ROB012。每组均对应两座相隔超过 250 米的独立建筑。按两点标注属于推断，年报没有逐侧列出口径，未独立核实两张营业执照。
- [中山西区开通报道](https://huacheng.gz-cmc.com/pages/2026/07/27/f2000ad6b1b5495da4895829a84789e3.html)列出肯德基。西区扩建后有多栋建筑，本次用 OSM 标作中山服务区的零售建筑质心，没有确认肯德基所在楼栋。[嵊州扩建报道](https://tidenews.com.cn/news.html?id=2663317)也提及肯德基，只提出东侧已有餐厅候选的一站。

## 用商场中心代替店门，里程可能差多少？

如果这 26 家店**每一家都在各自选定的面内**，只移动这些点，其余坐标和站点集合保持不变，那么任何固定站序的联合路线里程变化最多 **5.4 公里**。单品牌路线中，肯德基最多变 578 米，麦当劳最多变 4,822 米。对重新求出的理论最短值，上界仍成立。这个假设很强。店在另一栋楼、面绘制错误、点位迁移、漏店或重记时，这个数字不适用。它也不能限制实际步行距离。

证明很短。设起点是表中参考点，在经纬度平面向面内任一点连直线。球面最短弧不会比这条曲线长。这些面都在北半球，取面的最低纬度计算每度经度的米数，可得到沿整条线的上界。纬度按每度等长处理。在这种缩放后的平面上，最远距离可取凸包顶点。逐面向上取整到米，再各加 1 米，得到位移上限之和，肯德基 289 米，麦当劳 2,411 米。由三角不等式，每站最多影响两条边，故再乘二。该界对所有站序同时成立，所以两组坐标各自的最短值之差也受其约束。脚本从完整几何重算，不使用表中四舍五入的 `radius_m`。

## 读表与核验

- `grade` 是人工证据分层。A 表示品牌公示或运营方确认并有相符的场所内餐厅点，B 表示门牌配合同名道路、区域目录配合原商铺点，或服务区报道配合商铺点。C 代表场所替代点，D 代表暂缓。等级不表示概率。
- `review_id` 回指[被剔除记录](../../data/review.csv.gz)，`reason` 是当时原因。餐厅点保留上游的经纬度。餐厅点中 46 个来自 Foursquare，2 个来自 Overture。商场或建筑质心属于 OSM 派生数据，`source_id` 标识几何对象。
- `site`、`building`、`road` 对应[几何表](geometry.csv)。`road_m` 和 `radius_m` 以当地等距圆柱近似计算，后者是参考点到面最远顶点的距离。最近底表点间距用半径 6,371.0088 公里的球面距离。未核实实际步行距离或跨高速通行条件。
- `gift_row`、`notice_page`、`notice_row` 配合 `url` 复查麦当劳证据。`regional_id` 回指内地肯德基补查目录。`match` 是名称中用于定位的共同片段。最终的分店、方向和场所判读仍有人工判断。
- 用 [QLever OSM Planet](https://qlever.dev/osm-planet) 查询[服务区](rest.rq)及[商场](mall.rq)。所用索引以 2026-12-14 Planet 为底，更新至 12 月 25 日 23:00 UTC。道路和建筑通过 [Overpass](https://overpass-api.de/) 查询，数据时点为 12 月 26 日 07:11 至 07:30 UTC。105 个要素已按 ID 与 QLever 的名称和几何再次比对。

在仓库根目录执行以下命令。第一条离线核验原始记录、方向分组中的相邻点、门牌及道路、空间关系、质心和最近距离。第二条额外比对现行 OSM 几何与历史表，并读取[公示复查](../cn/)生成的既有目录。脚本不会自动更新记录。网页、公示顺序或地图几何有变化时，应重新判断。

```sh
.venv/bin/python sources/cnroad/audit.py
.venv/bin/python sources/cnroad/audit.py --osm --gift --notice-cache .local/notices
```

## 来源和限制

位置、几何和道路信息含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。© 2026 [Foursquare Labs, Inc.](../fsq/NOTICE.txt) 与 [Overture](../overture/NOTICE.txt) 的原记录经筛选、匹配，新增核验信息，许可和改动详见[项目署名](../../NOTICE.txt)。区域目录 © 2026 [BizLocationDB](https://bizlocationdb.com/)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，使用其免费版编号和名称线索，补充场所匹配。品牌与运营方的网页和报告仅作事实核对。

另查过温州[大众店铺](https://data.wenzhou.gov.cn/jdop_front/detail/data.do?iid=6632)和[美团店铺](https://data.wenzhou.gov.cn/jdop_front/detail/data.do?iid=6652)两份带经纬度的公开目录。考虑到[平台协议](https://data.wenzhou.gov.cn/jdop_front/footer_link/fwtk.html)列有应用备案、下游条款和数据下线等要求，未使用两表的商家明细。
