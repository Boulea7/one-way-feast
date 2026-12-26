# 同一坐标下的不同店号

2026-12-19 UTC，逐组核对了[冻结表](../../data/inputs/world.csv.gz)中同品牌、坐标完全相同且有多个非空店号的 All The Places（ATP）记录。共 **48 组、100 条**。其中 14 组可以定位到不同地点，采用冻结表中另外 16 条记录的坐标，并排除 4 条同样指错地点的记录。其余 34 组沿用常规合并规则。组数、改动行数与最终增减的站数各有不同，部分正确位置原本就有收录。

例如，印度的 [Mokokchung 店](https://restaurants.kfc.co.in/kfc-kfc-mokokchung-nagaland-restaurants-sangtemla-ward-mokokchung-472099/Home)与 [Rangareddy 店](https://restaurants.kfc.co.in/kfc-kfc-gandi-maisamma-hyderabad-restaurants-maisamma-gandi-rangareddy-538536/Home)在 ATP 共用一个坐标。前者在 Overture 的较早记录沿用同一上游编号，地址相符，且与 Foursquare 的同街门店重合。采用该坐标后，两店相隔约 1,921 公里。这个数字衡量坐标错位，路线还取决于周围其他店和访问顺序。

## 复核依据

[corrections.csv](corrections.csv) 用 `source` 与 `source_id` 找到原记录。对 `relocate`，从同一份冻结表读取 `target_source` 与 `target_id` 指向的同品牌、同地区记录，取其位置，保留原门店身份。对 `exclude`，目标两列留空。第三方页面仅核实名称、地址或所在建筑。所有替代坐标都能在冻结表中查到。证据栏里的 `来源:编号` 可回查该表，多项用竖线分开。重跑时先应用清单，再做距离匹配和筛选。

以下距离按原坐标与替代坐标之间的大圆弧计算，取近似值。商场、机场内的点可能代表整座建筑。多份数据可能共享上游。

| 地区与门店 | 移动距离 | 如何区分 |
| --- | ---: | --- |
| 澳大利亚 KFC 1197 | 241 米 | 品牌目录分列 [509 号外场店](https://www.kfc.com.au/restaurants/kfc-knox-city-%28outside%29/3152)和 [425 号美食广场店](https://www.kfc.com.au/restaurants/kfc-knox-city-food-court/3152)。后者留在原点。外场店采用 OSM 建筑，距 Foursquare 的 Knox O Zone 点约 6 米。 |
| 印度 KFC 35072 | 174.7 公里 | [Coimbatore 的 Prozone Mall 店](https://restaurants.kfc.co.in/kfc-kfc-prozone-mall-restaurants-saravanampatty-coimbatore-35072/Home)误用 [Madurai 的 SS Colony 店](https://restaurants.kfc.co.in/kfc-kfc-madurai-bypass-road-restaurants-ss-colony-madurai-35092/Home)坐标。目的地对应 G24，Foursquare 的同商场点相距约 18 米。 |
| 印度 KFC 35099 | 17.3 公里 | [Velachery 目录](https://restaurants.kfc.co.in/location/tamil-nadu/chennai/velachery)列出 11 F 三楼店和另一家 142 号店。用有 11/F 和三楼信息的 Overture 记录，附近 60 米内还有 OSM 和 Foursquare 点。原点留给 [Egattur 的 Marina 店](https://restaurants.kfc.co.in/kfc-egattur-restaurants-egattur-kanchipuram-74224/Home)。 |
| 印度 KFC 472099 | 1,921.4 公里 | 见上例。Foursquare 记录为 `69c0d4e4ae634b7dc28379aa`。 |
| 印度 KFC 576305 | 30.0 公里 | [Pimpalas 店](https://restaurants.kfc.co.in/kfc-kfc-bhiwandi-dt-restaurants-pimpalas-thane-576305/Home)误用 [Kalina 店](https://restaurants.kfc.co.in/kfc-kfc-kalina-restaurants-kalina-mumbai-558948/Home)位置。采用 Overture 中同一 ATP 编号的历史点，地址吻合 Bhiwandi 的 C 栋 1 号。该点没有独立的第二份精确定位。 |
| 意大利 KFC 812 | 5.1 公里 | [品牌目录](https://www.kfc.it/ristoranti?hl=it-IT)区分 Piazza Spirito Santo 与 Via Gelso Bianco 的 Porte di Catania 店。前者用 OSM 点，Foursquare 的广场地址距此约 20 米。 |
| 马来西亚 KFC 43 | 5.3 公里 | Overture 明列 Kompleks Pusat Bandar 的 3-27B 单位，OSM 与 Foursquare 两点均在 90 米内。原点旁的另一条 Overture 记录标注 Lot 72090，对应 725 号店。 |
| 阿曼麦当劳 1810014、1810018 | 各约 31.4 公里 | 原点同时对应两座商场。分别采用 Foursquare 明确标注 Muscat Grand Mall 与 [Oman Avenues Mall](https://www.omanavenuesmall.om/shops/mcdonalds-oman) 的麦当劳点。两点相隔约 375 米，前者附近还有同商场的 KFC 记录可辅助辨认建筑。 |
| 卡塔尔麦当劳 1820025、1820027 | 9.6、9.3 公里 | 原点是另一家 Al Gharrafa 店附近。Al Jazeera 加油站的名称与 Salwa 路址在 Overture、Foursquare 一致。[Lagoona Mall 目录](https://lagoonamall.com/mall_management/the-mcdonalds-restaurant/)与 [OSM 商场轮廓](https://www.openstreetmap.org/way/154527349)可核对另一处，附近还有 Overture 记录。 |
| 泰国麦当劳 The Mall Bangkapi | 8.1 公里 | [分店](https://www.mcdonalds.co.th/storeLocations/5bd50965acc28a03b7532db5)街号 3522 与 Overture 一致，另有 OSM 和 Foursquare 支持。原点留给 Seacon Square 的两条记录。 |
| 泰国麦当劳 SAT-1 | 895 米 | [机场目录](https://suvarnabhumi.airportthai.co.th/service/shop-and-dine/detail/695?lang=th)列出卫星厅三层 S113 登机口附近的店。它与[主楼国内出发店](https://www.mcdonalds.co.th/storeLocations/660cf21b584079221c2ba442)隔开，乘客需[搭乘捷运](https://suvarnabhumi.airportthai.co.th/service/airport-guide/detail/SAT1Transfer)。采用位于卫星厅的 [OSM 麦当劳节点](https://www.openstreetmap.org/node/12255751282)。 |
| 泰国麦当劳 Bangchak Rayong | 85.4 公里 | [Bangchak](https://www.mcdonalds.co.th/storeLocations/6ab37ea91d1300009a002113) 与 [Esso](https://www.mcdonalds.co.th/storeLocations/5bd88d50acc28a46600999c8) 两代名录地址相同，539 Moo 6 附近另有 Overture 与 Foursquare 记录。原点旁的 88/6 Moo 3 对应 Banpho。 |
| 泰国麦当劳 Krabi Beachfront | 655.6 公里 | [海滩店](https://www.mcdonalds.co.th/storeLocations/6ab37eaa1d1300009a002117)误用 Bangna-Trad 一带的点。奥南海滩的 OSM、Overture、Foursquare 三点在约 10 米内，另有一家 [328 号门店](https://www.mcdonalds.co.th/storeLocations/5bd64be0acc28a61ab194ef6)相隔约 467 米。 |
| 台中麦当劳 1030550 | 5.5 公里 | 北屯区崇德路三段 800 号与北区三民路三段 70 号对应不同门店。前者的 Foursquare 地址与门牌吻合，采用相距约 80 米的 OSM 建筑。 |

四条排除记录的完整编号见 CSV。Overture 编号以 `c29701e5`、`cf9b033c`、`d4e78b38` 开头的三行仍把 Phoenix Market City、Mokokchung、Muscat Grand Mall 标在错误位置。Foursquare 的 `50d93ea2e4b0e013b416c6ae` 标注 Lagoona Mall，却位于另一条同名商场记录以南约 406 米，远离该商场建筑。仅在本快照中排除这些错位记录。

## 仍有疑问的 34 组

逐组检查了店号、名称、地址和附近候选。更名、编号格式变化或同一建筑内的多个柜台都可能造成坐标相同。以下组缺少足够依据改动位置，常规合并可能低估独立柜台数。

| 地区 | 组数 | 涉及门店 |
| --- | ---: | --- |
| 保加利亚 | 2 | Burgas 机场与 Sunny Beach 的多语言名称。 |
| 巴林 | 1 | 1470017 的名称是 [Ramli Mall](https://www.ramlimall.com/stores/mcdonalds/)，地址却与 1470018 同指 BDF 区。移动坐标仍会留下矛盾的地址，需再核店号。 |
| 巴西 | 2 | Center Shopping 的 UB2、UB3 分属不同楼层，Recife Shopping 的 RSH、RSE 分属本馆与扩建区。 |
| 加拿大 | 1 | Whistler 的 177-001 与 279-001 同为 Main Street 4368 号 110 单位。 |
| 埃及 | 9 | City Stars 两期，Emarat Misr、Marina 1、Marina 2、Porto Marina、Zahraan、Dunes、Eino、San Stefano 的店号拼写或地址完整度有差异。 |
| 印度 | 1 | Sarath City Capital Mall 的 64227 和 [82054](https://restaurants.kfc.co.in/kfc-kondapur-restaurants-kondapur-hyderabad-82054/Home) 分属底层与四楼。不能靠楼层差推算平面坐标。 |
| 墨西哥 | 2 | Perinorte 的 062 与 62、Tecnológico 的 0104 与 104。 |
| 瑞典 | 1 | Scandinavium 的 5003 与 5010 同一场馆，后者标有 Express。 |
| 泰国 | 12 | 普吉机场，廊曼机场国内与国际各一组，Wangmanao、Bangna Km.6.5、Whizdom、Bangkae、Siam Paragon、Palladium、Kaosan Road、Market Place Dusit、Vibhavadi Rangsit。 |
| 土耳其 | 3 | Antalya T2 与 Sabiha Gökçen 的不同区域，İzmir Selway Doğu 的 McCafé 与主店。 |

## 复算原始分组

在仓库根目录执行以下标准库脚本。它只读冻结表与清单，按原始坐标分组。清单中另有三条 Overture 和一条 Foursquare 排除项，不计入原始 ATP 组数。

```python
import csv
import gzip
from collections import defaultdict

groups = defaultdict(list)
with gzip.open("data/inputs/world.csv.gz", "rt", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["source"] == "atp" and row["ref"]:
            groups[row["brand"], row["lat"], row["lon"]].append(row)
pairs = [g for g in groups.values() if len({r["ref"] for r in g}) > 1]
with open("sources/corrections/corrections.csv", encoding="utf-8", newline="") as f:
    moved = {r["source_id"] for r in csv.DictReader(f) if r["action"] == "relocate"}
affected = [g for g in pairs if any(r["source_id"] in moved for r in g)]
assert (len(pairs), sum(map(len, pairs)), len(affected), len(moved)) == (48, 100, 14, 16)
for g in pairs:
    if g not in affected:
        print(g[0]["geo_country"], [r["ref"] for r in g])
```
