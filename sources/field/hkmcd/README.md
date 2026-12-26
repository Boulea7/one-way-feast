# 香港麦当劳逐店核对

2026 年 12 月 26 日 UTC，[香港麦当劳英文目录](https://www.mcdonalds.com.hk/en/find-a-restaurant/)列 270 个不同店号。[v1.2.0](../../../data/records/) 的 269 个香港麦当劳编号全部在列。按店号比对，忽略 HTML 转义、空白与英文逗号后，269 条英文地址均与原表吻合。唯一余下的 [387 启德零售馆](https://www.mcdonalds.com.hk/en/find-a-restaurant/387/) 已列入[港澳增补表](../harbour/review.csv)，本目录不重复申报。[复核表](review.csv)建议移动四个参考点，另有一个候选点暂缓。没有新增或删站。目录不能证明实时营业、公众准入或每个柜台的位置。

## 四处改用原始输入里的 OSM 店铺节点

| 官网店号 | 旧点距对应建筑面 | 两点相距 | 核对依据 |
|---|---:|---:|---|
| [145 跑马地马场](https://www.mcdonalds.com.hk/en/find-a-restaurant/145/) | 84.5 米 | 145.1 米 | 旧点落在[二号会员看台](https://www.openstreetmap.org/way/1356276118)内。[节点](https://www.openstreetmap.org/node/5431401719)与官网均指二号公众看台地下。 |
| [198 何文田广场](https://www.mcdonalds.com.hk/en/find-a-restaurant/198/) | 118.8 米 | 208.4 米 | 牌照 2252260456 和 Foursquare 均列 319 铺。[节点](https://www.openstreetmap.org/node/4860217304)在[广场](https://www.openstreetmap.org/way/197733645)内。 |
| [275 奥海城二期](https://www.mcdonalds.com.hk/en/find-a-restaurant/275/) | 74.3 米 | 181.7 米 | [商场](https://www.olympiancity.com.hk/en/Shop/156)、牌照 2262808035 和[节点](https://www.openstreetmap.org/node/4862257565)指地下 G40 至 G42。整理了原英文地址中重复的楼层文字。 |
| [303 晴朗商场](https://www.mcdonalds.com.hk/en/find-a-restaurant/303/) | 19.8 米 | 131.2 米 | 牌照 2252804331 和 Foursquare 均列地下 B001。[节点](https://www.openstreetmap.org/node/2668679573)在[商场](https://www.openstreetmap.org/relation/12268635)的 [B 区](https://www.openstreetmap.org/way/182967005)内。 |

[95 九龙公园](https://www.mcdonalds.com.hk/en/find-a-restaurant/95/)原点在[体育馆](https://www.openstreetmap.org/way/99149401)内，另有一个相距 200.7 米的[建筑](https://www.openstreetmap.org/way/520728661)。食肆牌照 2261188477 指拱廊，冰冻甜点牌照 3261198194 指中央小食亭。未确认该建筑对应哪处，暂缓移动。

## 牌照和店号如何对应

[逐店表](directory.csv)只列标识。原店号为 ATP 的 `ref` 减 900000。用香港特区政府[空间数据共享平台](https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-restaurant-licences/resource/94a62bb7-93f7-45af-a399-5936a0e44c33)的 265 张餐厅相关牌照做初筛。先按三维球面弦长分配原 269 站与牌照，一对一求总成本最小，距离封顶 430 米，达到上限的配对舍弃。`spatial_licence` 记录初配 258 对，同坐标时可能有多个等价解。再与[食环署中英文食肆牌照](https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-restaurant-licences)和商场、铺位对照，`licence` 记录 264 个候选对应。每张牌照最多使用一次。部分只能对应到同一商场。

- 初筛余下的七张牌照中，[黄金海岸 75](https://www.mcdonalds.com.hk/en/find-a-restaurant/75/)、[元朗贸易中心 42](https://www.mcdonalds.com.hk/en/find-a-restaurant/42/)、[宝达 226](https://www.mcdonalds.com.hk/en/find-a-restaurant/226/)、[秀茂坪 231](https://www.mcdonalds.com.hk/en/find-a-restaurant/231/) 的牌照点距相应原站约 1924、667、1612、1428 米。宝达和秀茂坪两牌照甚至共用同一坐标。以商场和地址对应，保留原站位置。另三张分别对应长沙湾广场、又一城和启德。
- [长沙湾广场 278](https://www.mcdonalds.com.hk/en/find-a-restaurant/278/) 对应 2263802742。初配给它的 2263268229 是[美孚广场 218](https://www.mcdonalds.com.hk/en/find-a-restaurant/218/) 的 G03 及 119，区别于[美孚新邨 49](https://www.mcdonalds.com.hk/en/find-a-restaurant/49/) 的 N60A。[洪福 317](https://www.mcdonalds.com.hk/en/find-a-restaurant/317/) 与[滙都 381](https://www.mcdonalds.com.hk/en/find-a-restaurant/381/) 也按商场和铺号互换初配牌照。
- [又一城 351](https://www.mcdonalds.com.hk/en/find-a-restaurant/351/) 和[商场餐厅页](https://www.festivalwalk.com.hk/en/shop/mcdonalds)指 LG1-01A，对应 2263807765。另张 3163802582 坐标相同，铺号为 LG1-K64A。[商场名单第 2 页](https://resources.festivalwalk.com.hk/file/2026_Alipay/AlipayHK%20%26%20Alipay%20Spending%20Rewards%20-%20Participating%20Merchant%20List_20250123.pdf#page=2) 的 LG1-64A 列 McCafé，少一个 K。未见第二个独立餐厅店号，沿用 [ATP 筛选口径](../../atp/) 暂不增站。
- [蝴蝶邨 71](https://www.mcdonalds.com.hk/find-a-restaurant/71/) 中英文官网分别列 R131–136 和 L145–150，牌照用前者。[长亨邨 316](https://www.mcdonalds.com.hk/find-a-restaurant/316/) 官网列 LG1 115–117，牌照列三楼 321–323。[山顶广场 347](https://www.mcdonalds.com.hk/find-a-restaurant/347/) 官网列二楼 11–12，牌照列 209–210。未据此判定迁址或增店。

初筛余下的 11 个原站中，除前述 75、42、226、231、218，其余六个在这批食肆牌照中没有唯一对应，官网仍列出以下位置。

| 官网店号 | 旁证或限制 |
|---|---|
| [98 海洋公园](https://www.mcdonalds.com.hk/en/find-a-restaurant/98/) | [园方餐饮页](https://www.oceanpark.com.hk/en/a-day-at-the-park/dining-shopping/food-kiosks)和[其他食物业牌照](https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-food-licences) 2915094839、3215125049 支持园内 16 号亭。 |
| [129 亚洲货柜物流中心](https://www.mcdonalds.com.hk/en/find-a-restaurant/129/) | 官网列三号码头 B 座 12 楼，未核实入场权限。 |
| [144 沙田马场](https://www.mcdonalds.com.hk/en/find-a-restaurant/144/) 及 [145 跑马地马场](https://www.mcdonalds.com.hk/en/find-a-restaurant/145/) | [马会历史资料](https://corporate.hkjc.com/corporate/common/english/pdf/operation/2006/Creating_new_experience.pdf#page=1)亦提两场。沙田原点已在[第二座看台](https://www.openstreetmap.org/way/775258661)内。 |
| [188 科技大学](https://www.mcdonalds.com.hk/en/find-a-restaurant/188/) | [校方餐饮说明](https://cso.hkust.edu.hk/cat/bad_wea)列 LG5。 |
| [365 机场一号客运大楼禁区](https://www.mcdonalds.com.hk/en/find-a-restaurant/365/) | 离港层 L6 近 11 号闸口，区别于 [336 非禁区](https://www.mcdonalds.com.hk/en/find-a-restaurant/336/) 与 [385 二号客运大楼](https://www.mcdonalds.com.hk/en/find-a-restaurant/385/)。其他食物业牌照 2917804252 及 3217800386 列抵港层 L5 的 5Z508G，未把这两张牌照分给 365 或另设新站。 |

## 复算与来源

在仓库根目录安装[项目依赖](../../../requirements.txt)后，执行 `python -B sources/field/hkmcd/audit.py`。默认只读，可用 `--data` 指向同版本数据目录，`--write` 重建复核表。脚本比对店号和牌照集合，联接[原始输入](../../../data/inputs/world.csv.gz)、[归组](../../../data/lineage.csv.gz)、[待核点](../../../data/review.csv.gz)、[依据](evidence.csv)和[建筑轮廓](geometry.csv)，验证位置与距离后逐字节比较结果。`move` 保留旧 `review_id`，`origin_review_id` 为提供坐标的待核组。`nearest_km` 对全体 41,828 个原麦当劳站取最小球面距离，半径 6371.0088 千米。`old_gap_m` 取原点到目标面的局部等距圆柱近似距离。`fsq_gap_m` 是同组 Foursquare 点与 OSM 点的距离。

外部网页和牌照会更新。另备 2026-12-26 快照时，可加 `--index` 英文目录 HTML、`--fehd` [中文食肆 XML](https://www.fehd.gov.hk/tc_chi/licensing/license/text/LP_Restaurants_TC.XML)、`--other` [其他食物业 XML](https://www.fehd.gov.hk/tc_chi/licensing/license/text/LP_OtherFood_TC.XML)、`--csdi` 含 [FEHD_RL](https://portal.csdi.gov.hk/server/services/common/fehd_rcd_1630036390312_58893/MapServer/WFSServer?service=WFS&version=2.0.0&request=GetCapabilities) 全部分页的目录（GeoJSON，EPSG:4326，`public_*.json`），另验官网地址、牌照集合、同坐标情况和初配总成本。未随库分发这些快照。地址对应和现场状况仍需人工复核。

政府数据来自香港特别行政区政府食物环境卫生署、DATA.GOV.HK 及空间数据共享平台 CSDI Portal。政府及相关机构保有源数据及其副本的知识产权，适用 [DATA.GOV.HK 条款](https://data.gov.hk/en/terms-and-conditions)及 [CSDI 条款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)。对应、距离和建议由本项目计算或判读。品牌官网仅作核对。节点来自既有 OSM 输入，建筑轮廓按 [OSM API](https://api.openstreetmap.org/api/0.6/capabilities) 的对象版本提取。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。其他输入参见 [Foursquare](../../fsq/NOTICE.txt)、[ATP](../../atp/) 和[项目声明](../../../NOTICE.txt)。
