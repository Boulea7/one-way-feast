# 阿联酋的 9 个商场，哪些肯德基可能漏了？

2026 年 12 月 31 日核对。以 [v1.9.0 的 67,197 个编号](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck)为基准，阿联酋收录肯德基 196 站。[百胜集团 2026 年第三季度附表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)列出 238 家。两边日期和计数规则不同，无法把 42 的差额直接解释为漏店数。

[逐条核查表](review.csv)列出 **5 处建议补入、2 处待核、2 处不另计的肯德基**，另列 3 个 Dalma Mall 麦当劳编号。这里的判断独立于路线，采用全部五项建议可使阿联酋肯德基增至 201 站。公开目录可能滞后，未验证当天营业、公众准入或具体入口。

## 建议补入

| 商场及一手来源 | 分店页 | 距已收录的最近肯德基 | 支持证据和保留意见 |
|---|---|---:|---|
| [Al Hamra Mall](https://www.alhamramall.com/ar/dine/kfc) | [8553](https://drivethruindex.com/restaurants/ae/rk/ras-al-khaimah/kfc-8553) | 6,906.0 米 | 商场列地面层，分店页列 6 Paris Street。原待核点在公路边，只采用商场面。 |
| [Nad Al Sheba Mall](https://www.nadalshebamall.ae/directory/kfc) | [8876](https://drivethruindex.com/restaurants/ae/du/dubai/kfc-8876) | 3,132.8 米 | 商场明确列 Level 3。分店地址 Nad Al Sheba 3 指片区。 |
| [Silicon Central](https://siliconcentral.ae/stores/kfc/) | [9195](https://drivethruindex.com/restaurants/ae/du/dubai/kfc-9195) | 2,299.7 米 | 商场列 1st Floor。已收录的周边门店地址是 Souq Extra。 |
| [Al Ain Mall](https://alainmall.net/shop-listing/kentucky-fried-chicken-kfc/) | [1090](https://drivethruindex.com/restaurants/ae/az/al-ain/kfc-1090) | 1,477.9 米 | 美食广场。已收录的 [LuLu Hypermarket](https://drivethruindex.com/restaurants/ae/az/al-ain/kfc-1114) 有不同的商场名和目录键。 |
| [Hili Mall](https://hilimall.ae/shop-KFC/99) | [1126](https://drivethruindex.com/restaurants/ae/az/al-ain/kfc-1126) | 2,279.8 米 | 二层美食广场。地图的旧轮廓仍写 u/c，定位精度仅到地块，需再核。 |

分店页来自 Drive Thru Index，号码仅作目录键。Al Ain 和 Hili 两处 Overture 记录的国家字段是 AE，粗边界把它们判至 OM。两处点均在对应的商场面内。另用项目保存的 [Al Ain 行政区轮廓](https://www.openstreetmap.org/relation/13249272)复核，两个商场的全部顶点和两条原始记录均落在该区域内。

## 两处需再核

- **Matajer Al Juraina**。[分店 76](https://drivethruindex.com/restaurants/ae/sh/sharjah/kfc-76) 列 University City Road，吻合商场地图上的街道。[Deliveroo 菜单](https://deliveroo.ae/en/menu/Sharjah/al-fhehel/kfc-matajer-al-juraina)标题列 Al Juraina，网址指向 Matajer。[Dubai Local](https://dubailocal.ae/business/kfc-matajer-al-juraina) 写 Aljurainah 2，分店页写 Al Juraina 1，先不指定街区或铺号。旧候选在东边，不另计。
- **My City Centre Masdar**。[分店 1291](https://drivethruindex.com/restaurants/ae/az/abu-dhabi/kfc-1291) 与 [Menu Arabia](https://www.menu-arabia.com/ae/abu-dhabi/al-falah/fast-food/kfc-masdar-city-center) 同列 Al Ibda Street。[Deliveroo](https://deliveroo.ae/en/menu/Abu%20Dhabi/masdar-city/kfc-masdar-city-center) 列 Masdar City Center。地图只标 My City Centre，同楼麦当劳的地址补足 Masdar。

两个商场都有公开菜单旁证，尚缺商场或品牌的租户记录。外送页无法独立证明现场可用餐。现表中的麦当劳仅帮助辨认商场，不借用其坐标。

## 不增站与错位点

[Dubai Outlet Mall](https://dubaioutletmall.com/kfc/) 的既有肯德基点已落在建筑内，保留。另一条公路旁记录有相同的商场名称，不新增。[Dalma Mall 肯德基](https://www.dalmamall.ae/stores/kfc/) 附近已有一个肯德基编号，该点离商场轮廓约 94 米。现有资料不足以判定两店并存。

Dalma 的商场官网分别列出[一楼](https://www.dalmamall.ae/stores/mcdonalds-ff/)和[二楼](https://www.dalmamall.ae/stores/mcdonalds/)的麦当劳，支持保留商场内两个编号。品牌页 [1840116](https://www.mcdonalds.com/ae/en-ae/location/1840116.html) 写 FC-04 美食广场，现表 [1840117](https://www.mcdonalds.com/ae/en-ae/location/1840117.html) 写 CS12A 和一楼。后者品牌页本次未读到具体铺号，两层与两个编号的对应关系仍可再核。

第三条记录 `m-a6ed83b6d1f6f` 也只写 Dalma Mall，离商场轮廓约 **12,561 米**。Foursquare 和 Overture 两条原始记录坐标完全相同，难以互相佐证。该点缺品牌号，建议隔离复查，暂不归并到任何一个编号。

## 怎样复验

下载并解压 [v1.9.0 仓库](https://github.com/Boulea7/one-way-feast/archive/refs/tags/v1.9.0.zip)，在本文件夹执行以下命令。将路径替换为解压的项目根目录。仅需 Python 3 标准库，程序不联网、不写入文件，也不需要 Git。

```sh
python3 -B verify.py --root /path/to/one-way-feast-1.9.0
```

程序校验两个本地证据文件和 v1.9.0 站表的 SHA-256，另读取 `data/inputs/world.csv.gz`、`sources/field/ae/review.csv` 及 `sources/field/dec_border/areas.csv`。它可复算位置、最近站、旧记录、错位距离和边界检查。外部网页仅供人工追溯，内容可能变化。

- [商场轮廓](places.geojson)记录地图对象版本、时间和选用的标签。按 `site` 连接。所有经纬度均为商场参考点，两种品牌在同一商场复用相同的面，表中麦当劳的经纬度也只表示商场。没有从商业地图复制坐标。
- `building` 用有建筑标签的商场面，`block` 用地块。先在经纬度平面按面积计算质心，四舍五入到小数点后七位，确认在面内。`radius_m` 取质心到最远顶点的球面距离，向上取整。该数表示场地尺度，不保证具体柜台位置。
- 肯德基的 `nearest` 从全球 24,898 个已收录肯德基编号中选出。`center_m` 用半径 6,371,008.8 米的球面测距。`edge_m` 为该最近站或该行麦当劳旧编号至商场面的距离。面内计零，面外先在经纬度平面投影到最近边，再算球面米数。`same_site_mcd` 为一个可佐证商场位置的既有麦当劳编号。
- `old_case` 对应过去待核的肯德基或本次审查的麦当劳编号。`operator` 为商场页，`directory` 为分店或品牌页，`other` 与 `more` 为补充链接。`add` 建议补入，`check` 待补一手证据，`hold` 暂缓新增，`keep` 保留已有记录，`suspect` 建议隔离复核。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。其他输入归属见 [v1.9.0 来源说明](https://github.com/Boulea7/one-way-feast/blob/v1.9.0/NOTICE.txt)。
