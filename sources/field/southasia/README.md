# 两个南亚市场的肯德基

2026 年 12 月 26 日 UTC，[影片底表](../../../data/stores.csv)以外共有 74 组[待核记录](../../../data/review.csv.gz)。[复核表](review.csv)保留了全部 74 组的决定、原坐标、到最近同品牌旧点的距离及已查到的证据。其中 21 组建议加入，53 组暂缓。

| 市场 | 影片点数 | 季末披露 | 待核组 | 距旧点超 1 km | 建议加入 | 暂缓 |
|---|---:|---:|---:|---:|---:|---:|
| 巴基斯坦 | 111 | 146 | 37 | 26 | 8 | 29 |
| 斯里兰卡 | 59 | 97 | 37 | 24 | 13 | 24 |

季末披露取自[百胜 2026 年三季度分市场表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)，日期为 9 月 30 日。不同来源的统计时间、营业状态和柜台口径不一致。不能用差额推断真实缺店数，也不能把订餐页面当作实时营业证明。

## 怎样选取

1. 从待核表取两个市场全部肯德基组，包括可能只是缩写相同的记录。按[归组台账](../../../data/lineage.csv.gz)追到[原始候选](../../../data/inputs/world.csv.gz)。只保留与待核点经纬度原字符串都相同的来源。同点多来源时按来源和原编号的字典序取第一条。建议加入的 21 处中，11 处取 Foursquare，10 处取 Overture。
2. 对照当地商户表、餐厅点餐页、商场租户页、分店名录等，查城市、店名、门牌或街道。要求坐标附近有相应道路、建筑或服务区，至少一处相关地物距原点不足 50 米。资料可能沿用共同上游。仅靠一个同名商铺、一个地图标记、一组评价或最近地物都不足以入选。
3. 本轮建议加入的点必须距同品牌影片点和其他建议点都超过一公里。球面短弧按半径 6,371.0088 公里计算。最近旧点距离最小 1.22035 公里，建议点间最近 2.24678 公里。门店实际入口、驾车路线、高速服务区的驶入方向未核实。
4. 一公里只用于筛查。卡拉奇 Korangi 有一组相距约 1.02 公里，旧点和待核记录都涉及第 28 号地块，待核点又落在资料所写街区之外，保留在 `hold`。科伦坡 Havelock City Mall 虽有订餐页，原点距商场面约 694 米，也暂缓。Kech Food Centre 和 Kahf Food Club 的字母缩写会命中 KFC，均未采用。

## 巴基斯坦

主线索来自 [Soneri Bank 商户表](https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/2026/12/18090004/Active-Merchants.pdf#page=4)。`soneri_row` 为文件中印刷的行号，页码在链接中。这里只引用商户事实和编号，没有复制原表。[银行优惠项目](https://soneribank.com/digital/soneri-debit-cards/paypak-loyalty-program)的参与范围有时效，表中也有重复商户。

- 奎达原点距最近同品牌影片点约 316.5 公里。商户表 [121 行](https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/2026/12/18090004/Active-Merchants.pdf#page=8)和原地址都指向 Gulistan Road 的公寓旁，[订餐页](https://www.foodpanda.pk/restaurant/s3up/kfc-quetta)另列这座城市的分店。点落在商场面内，未推断具体柜台。
- 两个高速服务区分别核对 M-1 和 M-3。前者银行第 46 行和[优惠页](https://www.golootlo.pk/kfc-35505)写 Hakla South，同组另一个来源也写 Hakla。后者第 53 行写 Tandlianwala，地图面名为 Jaranwala 北侧，[当地旅客记录](https://wanderlog.com/place/details/14111881/kfc)可见两种称呼。各取一个原点。
- 费萨拉巴德分别有 [Lyallpur Galleria 的餐厅页](https://www.foodpanda.pk/restaurant/n1jl/kfc-lyllpur-galleria)和 [Misaq ul Mall 的商场介绍](https://misaqulmall.com/about-us/)。两处商业中心的名字、银行表列地址和原记录相符。第二处的 OSM 地标也写作 Misakul Mall。

## 斯里兰卡

[Cargills](https://cargillsceylon.com/restaurants/)介绍其在当地的特许经营业务。逐店主要用 Uber Eats 公开分店页，辅助参考 [Branches.lk](https://branches.lk/listing/kfc-avissawella-restaurant-branch-details/) 等资料。各地点存在口径差异。

- [Badulla](https://www.ubereats.com/lk/store/kfc-badulla/VnabhshlVQiMHlmppby5Yw) 的两份资料都指向 Bandarawela Road，门牌却不同。[Kaduwela](https://www.ubereats.com/lk/store/kfc-kaduwela/dK12zzBER5-VeMaG30Pk4g) 也有类似情况。两处均只标到街段。Chilaw、Wennappuwa 的 Colombo 至 Chilaw 干道在 OSM 标作 A3 Colombo–Puttalam。
- [Nawala](https://www.ubereats.com/lk/store/kfc-nawala/wNtR7XqGRKat3Gsqlg5yqw) 和约 1.26 公里外的 [Nugegoda](https://www.ubereats.com/lk/store/kfc-nugegoda/Qmd8F2xbT8iSxFqaa_PWNg) 分列，分别对应 Nawala Road 和 High Level Road。
- [Canowin 餐饮目录](https://canowin.lk/service-providers/)的公开搜索索引列肯德基。复核时详情页返回 503，另有[斯里兰卡当地的日语报道](https://spiceup.lk/canowin-arcade/)列出该品牌。道路两侧都有设施，本次只采用唯一落在服务区内的餐厅候选。
- Tangalle 的[优惠目录](https://offercabin.com/business/kfc)列出该店，[本地促销记录](https://www.foodbevg.com/LK/Tangalle/395899730277219/KFC-Tangalle)也出现同一镇名。目录中的位置短码仅用于核对，未用它生成或移动餐厅坐标。门牌仍未知。Monaragala 和 Dambulla 的评价页另列在线索中，证据不足以采用。

## 离线复核

在仓库根目录安装 [Python 依赖](../../../requirements.txt) 后运行以下命令。

```sh
python3 sources/field/southasia/audit.py
```

脚本从[人工判读](cases.csv)、[地物](geometry.csv)、归组台账和原始点复建 `review.csv` 并逐字节比较。`--output 文件名` 可以另写复建结果。已有银行 PDF 时可另加 `--bank 文件路径` 验证所用版本的 SHA-256。离线脚本不重查外部网页的营业信息。

`osm_url` 与 `gap_m` 逐一对应，多值用 `|` 分隔。短距离以原点为中心进行局部等距圆柱投影，每纬度 111,195 米，经度乘纬度余弦。距离量至点、线或面，面内记零。距离小并不能保证商铺在同一栋楼里。`nearest_id` 和 `nearest_km` 是全球影片底表最近同品牌点及球面公里数。网址为空表示未用外部商户页作佐证，不能由此推断该店已关闭。

地物来自 [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。经 [Overpass](https://overpass-api.de/) 查找候选周边具名道路、地标与服务区，取 57 个相关对象，按行保留对象链接、地名、几何和数据时刻。仅用于空间核对。其他资料及变更说明见 [NOTICE.txt](../../../NOTICE.txt)。
