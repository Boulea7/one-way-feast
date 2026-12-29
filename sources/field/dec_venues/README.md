# 从一条商户记录到地图上的一站

v1.7.0 在[品牌目录复核](../dec_stores/)后的 66,602 个编号上，再加 **17 家肯德基和 5 家麦当劳**，移出天津 1 个疑似已关的旧点，得到 **66,623 个编号**。这批新增涉及内地 17 个城市，21 处定位到建筑，1 处定位到地块。资料来自不同日期，只能支持这些位置和店名的关联，无法确认查阅当天仍在营业。

[新增表](extra.csv)逐条列出门牌、判定理由和原始链接。[撤点表](remove.csv)保留旧编号与推断依据。[距离表](checks.csv)按 `id` 连回新增表，按 `review_id` 连回以下证据。

随后 v1.7.1 从[历史门牌复核](../dec_recheck/)补入 17 个编号，合计 66,640 个。v1.8.0 又新增 81 个，合计 66,721 个。v1.8.1 经[墨西哥核查](../dec_mexico/)净减 3 个，现版共 66,718 个。本页距离和防重检验仍按本批采纳前的基线计算。

## 17 家肯德基

[核对表](kfc.csv)的 `code` 来自[区域目录](../../regional/cn-kfc.csv)，只取名称指向餐厅的行。区域目录坐标只有两位小数，仅用于检查大致方位。

| 证据链 | 采纳数 | 怎样核对 |
|---|---:|---|
| `cmpay` | 15 | 用区域编号查 Drive Thru Index 分店页，再对照[商户兑换名单](https://api.jifenfu.net/cmpay/web/common_kfc_address.html)的城市、店名和地址。逐条旁证见 `support`，有些仅能确认商场与道路。 |
| `shops` | 2 | [浦发上海活动表](../dec_bank/screen.csv)第 170、298 项均按同城唯一分店词匹配，活动表没有给出店号。分别核对商户表和报道。 |

- `SZH063` 的[如皋许可表第 2 页第 15 项](https://www.rugao.gov.cn/rgszxzspj/upload/f4800394-3593-47ef-8bbc-eab7054149f5.pdf#page=2)列中山路 398 号西欧国际广场一、二层。兑换名单只提一层，保留一个编号。
- `SH1179` 的[上海市商务委商户表第 340 页第 15579 项](https://sww.sh.gov.cn/cmsres/ae/ae6658e3f1e646d5b6b5ac8c248309cc/6c5492862a5bd2d562a54410489fd0f2.pdf#page=340)与浦发名单均指广灵二路 259 号一层 1001、1003 室，定位在万泰广场主楼。两间铺室只计一站。
- `SH1311` 位于上海图书馆东馆，浦发列出地下楼层，[报道](https://cbgc.scol.com.cn/news/6605942)提到馆内肯德基。最近旧站在科技馆地下商业区，两座场馆分开计。
- `CDU277` 成都龙泉万达的楼层资料有分歧，`GZ1053` 佛山信基广场另有同名异址记录。两者保留 `check` 标记。溧阳 `NJ1179` 与麦当劳 `add-13b52385e09ac` 共用商场质心，联合路线计两个编号、一个坐标。

## 5 家麦当劳与天津撤点

活动名单第 10、15、32、39、43 项对应 `shake-10`、`shake-15`、`shake-32`、`shake-39`、`shake-43`，分别采用天津吉利大厦、上海华旭国际大厦、成都万象城 C 馆、杭州星耀中心、南京水游城。[筛查表与旁证](../dec_shakes/)记录了品牌活动名单、公示页行和场所轮廓。杭州两份资料分别写滨河路和滨和路，门牌与楼号一致，暂用地块并标 `check`。天津的公示链接包含多个候选号，公示按一行处理。

[麦当劳公告](https://www.mcdonalds.com.cn/news/20251124-TianJin-CUBE-Restaurant)确认滨江一店于 2025 年 11 月 21 日关闭，[区通报](https://news.enorth.com.cn/system/2022/11/19/053350232.shtml)提供滨江道 167 号。**关店有公告，旧点身份靠位置推断。** 旧点 `m-787d61bae5838` 缺门牌，与[地图节点](https://www.openstreetmap.org/node/7862223529)重合，距滨江道和新华路交口约 18 米，是旧路线中交口 200 米内唯一的麦当劳。移出该点，保留滨江道 270 号二店及 127 号四店，吉利大厦另列新站。可对照[品牌地址名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)。

## 位置与防重

- `source_id` 指向 [OSM 场所轮廓](sites.geojson)或[奶昔名单对应轮廓](../dec_shakes/footprints.geojson)。按 WGS84 经纬度平面求质心，取七位小数，验证仍在轮廓内。质心至最远顶点的球面距离向上取整为 `radius_m`，本批为 42 至 172 米。它描述建筑或地块大小，不能保证入口定位误差。
- `grid_m` 是肯德基质心与区域目录格点的距离，均小于 1,250 米。`road_m` 按建筑轮廓和邻路几何最近点计算，16 处小于 140 米，上图东馆未用道路。相邻道路只帮助核对位置，不一定是门牌所在街道。
- 对每个新增点，在 66,602 个编号中找最近同品牌旧点 `nearest_id`。`distance_m` 均超过 200 米且超过该点的场所半径。新增点之间同品牌相距至少 500 米。这些是本批复查条件，仍可能存在旧点偏移或门店迁址。
- 按[编号规则](../../../tools/revised_points.py)对 `brand/source/source_id` 的 UTF-8 文本取 SHA-256，前 13 个十六进制字符加前缀 `add-`。例如 `kfc/osm/way/444352525` 对应 `add-fe9018419210a`。在[路线总表](../../../data/fieldcheck/stops.csv)中查此编号，`ref` 就是该地图对象。

## 离线复查

在仓库根目录运行。第一条仅用仓库文件，重新检查历史基线、编号对应、质心、距离和撤点，并逐字节比对三个结果表。其余命令需要自行保留的源快照，均不联网。

```sh
.venv/bin/python -B sources/field/dec_venues/audit.py
.venv/bin/python -B sources/field/dec_bank/audit.py --cache /path/to/bank
.venv/bin/python -B sources/field/dec_shakes/audit.py --cache /path/to/shakes --boundaries /path/to/city
.venv/bin/python -B sources/field/dec_venues/audit.py --cache /path/to/bank --boundaries /path/to/city
```

- `bank` 含[银行原表](../dec_bank/#复算)及商户页引用的 [address.js](https://api.jifenfu.net/cmpay/web/js/address.js)。本次脚本文件 SHA-256 为 `fc21640f6323619cf4774a3d6c4c54ba7cc807bb6a721b0d179ede61798eec00`，共有 311 个城市数组、5,415 个条目。整文件摘要供人工比对，程序只校验选定条目。`cmpay` 的 `line` 为源文件行号，`item` 为该行城市数组内序号，均从 1 起。把字面量 `\B` 修正为 `B` 后解析 JSON，对单条字符串取 UTF-8 SHA-256 得 `fingerprint`。`shops` 的两项沿用银行表的行号、序号和规范化分店词摘要前 24 位。
- 同一 `bank` 目录还需三份 Overpass JSON。按 [sites.geojson](sites.geojson) 的 `collection` 分组，以每组 `timestamp` 和对象 ID 核对 `out meta geom` 响应。2026 年 12 月 29 日 UTC 的 `halls.json` 为 05:32:49，`sh-malls.json` 为 05:29:42，`tj-central.json` 为 05:31:51。程序比对响应的底图时间、对象版本、名称、建筑标签和坐标。事后重查的底图时间可能改变，不能当作相同快照。
- `shakes` 文件见[奶昔名单复算](../dec_shakes/#离线复算)。`city` 指[市界缓存](../dec_city/)，用于验证 22 个质心均落在预期城市。程序不自动判断商户网页、报道和许可表是否描述同一家分店。

地图摘录及衍生库 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。区域编号和分店词来自 © 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 筛选与对照。各网页、名单和报道原文归各权利人。本目录仅提供复核所需的事实摘录、链接、摘要和判断，不分发原网页及联系方式。详见[来源声明](../../../NOTICE.txt)。
