# 毛里求斯 · 49 个官网标记，13 家补入路线

2026 年 12 月 27 日 UTC 核对[麦当劳毛里求斯门店页](https://www.mcdonalds.mu/our-location/)和[肯德基毛里求斯定位器](https://order.kfc.mu/en/store-locator)。前者列出 20 个地图标记，后者的公开页面含 29 个状态为 `Active` 的分店编号。按品牌和分店分别核对，两站的目录都可能更新。页面状态不能证明当天营业或允许公众入内。

| 品牌 | 核查前编号 | 官网标记 | 对应旧点 | 新增 | 官网标记待定 | 补漏版编号 |
|---|---:|---:|---:|---:|---:|---:|
| 麦当劳 | 16 | 20 | 15 | 5 | 0 | 21 |
| 肯德基 | 22 | 29 | 20 | 8 | 1 | 30 |
| 合计 | 38 | 49 | 35 | 13 | 1 | 51 |

**为什么地图比官网多两站？** 一条肯德基标记无法在两个旧点中唯一选定，另有一处麦当劳旧点缺少对应标记。本轮暂留这三个旧点，因此地图有 35 个已对应旧点、13 个新增点和 3 个待核旧点。51 个编号不代表确认在营 51 家。

核查前以[复核版](../../../data/revised/stops.csv)为底表，先执行[同源记录判重](../dec_pairs/review.csv)中 Grand Baie 的一项归并。两条 [Super U](https://order.kfc.mu/en/store-locator/kfc_grand_bay_super_u) 记录中，`k-34df3a43c0025` 并入 `k-ba83f7ebbfad2`。[La Croisette](https://order.kfc.mu/en/store-locator/kfc_grand_bay_la_croisette) 有自己的分店页，独立保留。本批不再扣减。

## 从官网标记追到路线站号

1. [官网摘录](markers.csv)保留品牌、名称、定位键及七位小数经纬度。肯德基 `locator` 为官网 UUID。麦当劳的 `mu-mcd-*` 是项目根据分店名生成的检索键，不是品牌店号。精度位数不表示测量精度。
2. [逐项对照](review.csv)列出同品牌最近和次近的旧编号。`gap_m` 与 `next_m` 均从**官网原始标记**起算，使用半径 6,371.0088 公里的球面距离，单位米。`match` 关联旧编号，`add` 关联新增编号，`unresolved` 留空。先按分店、门牌、商场和建筑证据判断，再检查距离。脚本中的距离条件用于复验本批判断，不用于自动归并其他地区。
3. [增补依据](additions.csv)逐项列出店址、理由和外部核对链接。[入选点表](extra.csv)的 11 条记录采用品牌标记，另外两条采用商场建筑参考点，后者的 `source_id` 为 OSM way。用 `id` 连接逐项对照表可找回其官网 UUID，再到[补漏版总表](../../../data/fieldcheck/stops.csv)查单品牌与联合站序。[网页绘图数据](atlas.json)提供 10 组轮廓示例及 35 个匹配点的地名参考。

## 哪些应分开，哪些仍有疑问

- **Tribeca。** 麦当劳官网分别列出独栋餐厅与美食广场，营业时间不同。旧点 `m-e0f1c1b6cd180` 和独栋标记都在独栋轮廓内。美食广场标记位于另一栋商场主体内，距旧点 231.741 米。两个轮廓不相交，故加一站。[查看两栋建筑](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-6832341395909)
- **Goodlands。** [肯德基官网](https://order.kfc.mu/en/store-locator/kfc_goodlands)只有一个标记，距 `k-5e4b044c7cb19` 和 `k-0cf4fc1ec51b5` 分别约 328 米和 499 米。[另一目录](https://wanderlog.com/place/details/12080051/kfc-goodlands)列出同一电话，地点码指向较远点附近。保留两处旧记录，不另增第三站。当地[商场的麦当劳](https://coeurdeville.mu/coeur-de-ville-goodlands/stores/mcdonalds)是另一品牌，单独新增。
- **Highlands。** [旧点](https://www.openstreetmap.org/node/13123008676) `m-4f7fe58172703` 靠近 [Shell 加油站](https://find.shell.com/mu/fuel/10123615-highlands-service-station/fr_CI)。加油站提供快餐不能证明经营麦当劳。官网 Floréal 分店标记距此约 2.68 公里，另列为新增点。
- **Rose Hill。** 肯德基标记距三来源旧点 `k-e8b8f2ea179ba` 约 790 米。旧址写明 Royal Road Rose Hill，暂按同一家关联，沿用原坐标，具体位置仍需核实。

## 官网点偏出商场时怎样处理

[肯德基八处地物](kfc-sites.csv)记录 OSM 对象、版本、更新时间和 WKT。下列两家经商场资料交叉核对，以 Shapely 的 `representative_point()` 选取建筑内部一点。官网标记到外轮廓的最短距离按标记纬度作局部平面近似。官网标记到采用点的距离按球面计算。参考半径取采用点至最远外环顶点的球面距离，向上取整至米，只供位置误差试算，不能据此断定柜台或入口位置。

| 肯德基分店 | 官网点距轮廓 | 官网点距采用点 | 参考半径 |
|---|---:|---:|---:|
| [Bo’Valon Mall](https://www.ascenciamalls.com/bo-valon-mall) | 433 米 | 522 米 | 135 米 |
| [Montebello Mall](https://montebello.mu/mall/) | 285 米 | 347 米 | 94 米 |

例如 Beau Vallon 官网标记距 Mahébourg 旧站约 2.14 公里，改用建筑参考点后约 2.16 公里。Victoria Urban Terminal 的品牌标记距综合体边界约 5 米，保留品牌坐标。Roche Bois 附近的 Shell 节点仅用于方位核对。地物距离本身无法证明分店身份。

## 离线复验与原始缓存

在仓库或研究包根目录按 [requirements.txt](../../../requirements.txt) 准备 Python 环境。下列命令不联网、不改文件。第一条检查冻结的标记与地物文件、重算匹配和轮廓、逐字节核对三份输出。第二条核对各批合并后的增补和移出表。

```sh
.venv/bin/python -B sources/field/dec_mu/audit.py
.venv/bin/python -B tools/field_sources.py
```

若另有当日原始缓存，将麦当劳、肯德基 HTML 分别置于 `cache/mufinal.html`、`cache/muk/locator`。可选参数 `--html` 提取门店事实，`--osm` 重建[六处麦当劳相关轮廓](sites.geojson)。两项可分开使用。完整网页和整片区域原始 XML 不随包发布，在线新版可能与冻结文件不同。

```sh
.venv/bin/python -B sources/field/dec_mu/audit.py \
  --html cache/mufinal.html cache/muk/locator --osm cache/mum-check
```

`cache/mum-check/` 内的 OSM XML 须包含对应 way 和引用的全部节点。下表为快照版本，`--osm` 不重建肯德基的 WKT 表。

| 文件 | 对象 | OSM way 和版本 |
|---|---|---|
| `tri.xml` | Tribeca 商场、独栋餐厅 | [1000761079 v11](https://www.openstreetmap.org/way/1000761079/history/11)、[1186517385 v1](https://www.openstreetmap.org/way/1186517385/history/1) |
| `pt4.xml` | Goodlands 商场 | [1331378991 v4](https://www.openstreetmap.org/way/1331378991/history/4) |
| `pt18.xml` | Rose Belle 商业地块 | [1149973598 v2](https://www.openstreetmap.org/way/1149973598/history/2) |
| `pt20.xml` | Bagatelle 商业地块 | [468494273 v6](https://www.openstreetmap.org/way/468494273/history/6) |
| `pt7.xml` | Moka 独栋餐厅 | [1008796609 v3](https://www.openstreetmap.org/way/1008796609/history/3) |

地物和地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，含经 [QLever](https://qlever.dev/osm-planet) 查询的记录。衍生数据库按 ODbL 1.0 发布，详见[来源与署名](../../../NOTICE.txt)。品牌、商场和其他佐证网页各自保留权利及使用条款。本站独立整理，未获品牌背书。
