# 内地与港澳台的错位和重复门店

2026 年 12 月 26 日 UTC 复核 [66,203 站记录版](../../../data/records/)。内地 6,189 站、香港 375 站、澳门 49 站、台湾 662 站，共 7,275 站。筛出 33 个站点，建议下一版略过 2 站，保留 9 站，另 22 站待核。这批记录未改动原路线，也没有逐店确认营业状态。

[判定表](review.csv)用 `id` 对应[证据表](evidence.csv)。**仅 `decision=omit` 表示建议从路线中略过**。`same_as` 给出应保留的对应站，不能再把错位坐标平移成新站。`retain` 表示有依据保留，`hold` 表示证据不足以删站，原站暂留。判定针对当前坐标能否作为独立一站，不断言历史实体始终相同或已经停业。

## 两处建议略过的点

| 略过 | 保留 | 两点相距 | 核查结果 |
| --- | --- | ---: | --- |
| `m-54ddd7cce300b` | `m-d6609748ed33e` | 1,860.305 公里 | 青海坐标的地址写澳门码头三楼，澳门已有同址记录。 |
| `m-24f52d663997e` | `m-fdb0dcf73a801` | 2.292 公里 | 同一金沙铺号和上游编号出现在两个位置，只有后者另有同点的 Foursquare 佐证。 |

**澳门外港客运码头。** [澳门政府 2025 年 3 月 21 日名单第 9 页第 45 项](https://www.gcs.gov.mo/news/f/F25CUdNbjs/zh-hant/?refAK=N25CU0wwkb#page=9)列明外港客运码头店在三楼 3006 号。[澳门地图节点](https://www.openstreetmap.org/node/6852443142)距同址的 Overture 记录约 53 米，后者英文名为 McDonald's at Macau Ferry Terminal，上游为 Meta 546512939195557。青海点只写了城市 Macau 和 3/F Macau Ferry Terminal。Foursquare 与 Overture 的两行输入坐标相同，都来自 Foursquare 50dda339e4b02a7deec9bb28。

[麦当劳公告](https://www.mcdonalds.com.cn/news/20251222-Shuangsheng-Shoudian)确认青海首店于 2025 年 12 月 21 日在西宁海湖广场亮相。记录版另有[西宁同盛路节点](https://www.openstreetmap.org/node/13403557101)，距争议点约 130 公里。这里只排除地址明确冲突的记录。该点也在[存疑站点](../../questions/)中，合并筛查结果时按编号去重。玉树旧点属于品牌身份核查，另见该目录。

**澳门金沙。** 三条 Overture 记录的地址都是孫逸仙大馬路金沙賭場1樓飲食中心1號舖，上游都是 Meta 2174183866131828。南侧点仅一条输入。北侧点另有 Foursquare 55a913f5498ec4f8a5130618 写明 The Sands，且与站点坐标一致。保留北侧点只解决这组重复，附近其他餐厅仍可能误标。

## 怎样筛查

[脚本](check.py)合并[底表](../../../data/stores.csv)、[第一次补充](../../../data/updates/extra.csv)和[记录版增补](../../../data/records/extra.csv)，保留 CN、HK、MO、TW。对全部站点检查以下线索。括号内按站计，条件会重叠。

- `city`（2）将城市名按 Unicode NFKC、大小写折叠并只保留字母和数字。每个至少 5 站的同名组分别取经纬度中位数。超过 1,000 公里且超过组内距离中位数三倍的站进入复核。广东的 Changzhou 可能是同名地名，另有中山记录支持其位置。
- `address`（24）同品牌地址按相同方式规范化，至少 8 字符且含数字，完全一致的一组中有两站相距超过 300 米就检查整组。株洲 10 个 OSM 节点均在 2026 年 12 月 15 日更新，都写 400 Xinhua West Road，最远相隔 15.51 公里。中山两个节点也有相同的详细门牌，距离超过 11 公里。这可能源于复制地址，无法据此排除所有位置。
- `upstream`（16）按同品牌、提供方和主记录编号找跨站复用，直接 Foursquare 输入与 Overture 引用的 Foursquare 编号一起比较。仅用 [Overture 上游表](../../overture/upstream.csv.gz)中 `property` 为空且有编号的主记录。上海云锦路与龙腾大道、杭州涌金广场与新华路均有不同门牌混在一起，不能仅凭一个共用编号并站。
- `terminal`（2）将离群的英文码头地址人工对应到中文铺号，加入澳门参照站。其余城市离群不自动匹配最近门店。

`peers` 列同组其他站，`max_gap_km` 为本站到这些站的最大球面距离，地球半径取 6,371.0088 公里。只有城市离群且无对应站时两栏留空。`inputs` 来自[逐条关联](../../../data/lineage.csv.gz)和[原始输入](../../../data/inputs/world.csv.gz)。`origins` 仅列本次用于比较的上游编号，OSM 节点见 `inputs`。无门牌、门牌异写、城市样本少或仅有一条资料的错误可能漏检。

## 离线复核

在仓库根目录用 Python 3 标准库运行。第一条重建证据并逐字节对照，检查判定覆盖、两处略过站的原始输入、上游编号及对应保留站。第二条可选，另存重建表。网页及人工判断不会随脚本自动更新。

```sh
python3 -B sources/conflicts/china/check.py
python3 -B sources/conflicts/china/check.py --output /tmp/china-evidence.csv
```

衍生表按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。[项目署名与许可](../../../NOTICE.txt)、[Foursquare](../../fsq/NOTICE.txt)、[Overture](../../overture/NOTICE.txt)。政府与品牌网页只作事实核对。
