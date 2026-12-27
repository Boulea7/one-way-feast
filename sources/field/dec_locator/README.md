# 定位器第二轮复查

2026 年 12 月 27 日 UTC，复查 [All The Places 增量](../dec_atp/delta.csv)中首轮 [45 条](../dec_atp/review.csv)以外的全部 **65 条**。其中 **28 条**进入 [补漏版](../../../data/fieldcheck/stops.csv)，涉及 14 个国家和地区，麦当劳 17 站、肯德基 11 站。

| [逐条判断](decisions.csv) | 条数 | 处理 |
| --- | ---: | --- |
| `add` | 28 | 地址、分店或开业资料支持单独计站，见[补点表](extra.csv) |
| `match` | 23 | 可能对应已有门店，其中 21 条距最近同品牌旧点不足 130 米，另两条见下表 |
| `hold` | 14 | 位置、营业状态或独立铺位等仍有疑问，暂不新增 |

## 葡萄牙的三条复核结果

以下三条由 `hold` 改为 `match`，均不新增站点。距离以[邻近表](nearby.csv)中的旧点为准。脚本仅对第 103 和 105 行允许超过 130 米，同时核验 ATP 编号、旧点编号、距离和两条证据链接。

| 原始行号 | 旧点编号 | 距离 | 对应依据 |
| --- | --- | ---: | --- |
| 103 | `m-0335b37b3d6ad` | 418.520 米 | [Malveira 店页](https://www.mcdonalds.pt/restaurantes/malveira)与[地图记录](https://mapcarta.com/N9895422219)的分店名、道路 EN 8 和邮编 2665-243 一致。坐标差的原因待核。 |
| 105 | `m-4d395d809e62e` | 169.992 米 | [Maia Auchan 店页](https://www.mcdonalds.pt/restaurantes/maia)与[地图记录](https://mapcarta.com/W160345572)的电话均为 229417352。旧称 Jumbo 的地址和现址都在 EN 14 第 9 公里。 |
| 108 | `m-e0db58ada13d7` | 58.749 米 | 旧表地址为空。[地图节点](https://www.openstreetmap.org/node/10248159585)与[Estação Viana Shopping 店页](https://www.mcdonalds.pt/restaurantes/estacao-viana-shopping)均指向 2.044 铺。补漏版保留 `m-6e8382e1cb793`。 |

[旧点归并表](../dec_identity/decisions.csv)另行处理旧编号之间的重复。第 102 行 MAR Shopping 1.53 铺保留与定位器重合的 `m-4fb2c116074d9`。第 104 行 MaiaShopping 二层 238 铺由最近旧点 `m-6de73808fa038` 归入 `m-21715d6593da9`，与第 105 行分开计站。第 100 行只匹配 Palácio do Gelo 3.16 铺，另一旧点缺铺号，暂不归并。第 98 行 Setúbal Centro 在[更正表](../dec_identity/corrections.csv)中将门牌 2156 改为 214、216、218 号。邻近表保留复核版原始地址和编号，便于重算距离。脚本按品牌店页关联[地图铺号](../dec_identity/units.csv)、归并判断与更正表，核对定位器的铺号或门牌，并检查最近旧点是被保留还是被归并的一方。

## 三个新增例子

- **第 15 行，柏林肯德基 840。** [德国肯德基名单](https://www.kfc.de/gutscheine/teilnehmende-restaurants)列出 Frankfurter Tor 7。定位器点偏南，距 [OSM 门牌](https://www.openstreetmap.org/node/1425084316)约 639 米。采用门牌坐标（北纬 52.5151267°，东经 13.4544355°），标为 `block`，未确认入口。其余 27 个新增点沿用定位器坐标，标为 `poi`。
- **第 75 行，法国 Saint-Romain-de-Colbosc。** [OSM 初查](../dec_osm/review.csv)仅见招聘线索，暂缓收录。[当地消息转载](https://www.medioq.com/FR/Le-Havre/1044370485421050/Informations-Le-Havre)称 12 月 22 日开店。[餐厅节点](https://www.openstreetmap.org/node/14513137211)列出同街 4 号和店号 1858，距定位器点约 32 米。采用定位器坐标，只计一站。
- **第 78 行，布宜诺斯艾利斯 Abasto 商场。** AB3 与旧点 AB1 只差 52.5 米。[商场目录](https://www.abasto-shopping.com.ar/)列出[三个不同铺号](../dec_address/#布宜诺斯艾利斯-abasto)，其中 AB3 为美食广场的犹太洁食餐厅，单独计站。

## 如何复验

在仓库根目录安装[项目依赖](../../../requirements.txt)后运行。默认只读，无需联网。

```sh
python3 -B sources/field/dec_atp/audit.py
python3 -B sources/field/dec_locator/audit.py
```

`line` 是增量表的原始行号，表头算第 1 行。脚本按 ATP 编号排除首轮记录，检查余下每条恰好复核一次。[邻近表](nearby.csv)以固定的 [66,415 站复核版](../../../data/revised/stops.csv)为基准，列出最近同品牌点及球面距离，柏林按修正后的坐标计算。[27 条地物几何](landmarks.csv)按行号关联，WKT 坐标顺序为经度、纬度。`offset_m` 以定位器原点为中心，在局部平面估算到地物的最短距离，单位为米。第二条命令加 `--write` 只重建本目录的 `extra.csv` 和 `nearby.csv`。

距离用于筛查。脚本不核验网页内容，店页、活动名单、外送页及开业消息也不能保证今天营业、可堂食或公众可进入。未收录不代表停业。

定位器摘录来自 [All The Places](https://www.alltheplaces.xyz/) 的 [12 月 12 日周包](../dec_atp/)，适用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。地物及门牌坐标 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。合并数据见[项目声明](../../../NOTICE.txt)。引用网站保留各自条款。
