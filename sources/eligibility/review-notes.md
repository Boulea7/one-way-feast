# 哪些点位要再核对？

2026 年 12 月 19 日复核时，有 26 个点的品牌、业态、地址或营业状态存疑，暂不计入路线。[复核表](uncertain.csv) 列出初次合并时关联的全部 37 条来源记录，防止同一个点换一个来源又被计入。用 `source` 和 `source_id` 查[原始候选](../../data/inputs/world.csv.gz)，用 `evidence` 查下文。这里保留初次合并的点位 ID，便于对照。新证据可以改变结论。

## 地址和业态

| 索引 | 初次合并的点位 | 复核依据 |
| --- | --- | --- |
| CN-SZX | `m-649746f43ebce` | 地址明确写着深圳宝安机场 B 号候机楼一层。[深圳机场年报第 53 页](https://www.szairport.com/app-editor/ewebeditor/uploadfile/20200316/2B286FCC1D7E3683A37C5AEFEF4E5230.pdf#page=53)记载原 A、B 楼于 2013 年 11 月关闭。[Overture 的上游记录](../overture/upstream.csv.gz)指向同一条 Foursquare 数据，只有一份独立证据。 |
| ID-PKU | `k-00efa3926782a` | 名称、地址都写着雅加达的苏加诺－哈达机场。按印尼交通部公布的机场基准点计算，坐标距[该机场](https://hubud.kemenhub.go.id/bandara/222)约 934 公里，却距[北干巴鲁机场](https://hubud.kemenhub.go.id/bandara/42)仅约 375 米。仅有一条 Foursquare 记录，无法确定应改店名还是改坐标。 |
| ID-ICE | `m-ac7ba3529f76c` | 唯一来源 Overture 的名称写明 McDonald’s Ice Cream、Mayasari Plaza，地址却是 Plaza Asia。原始品牌字段为空，缺少可佐证正餐门店的其他记录，按疑似甜品档待核。 |

## 营业状态

美国两店均未在本次 [All The Places 快照](../atp/README.md)中找到对应的 KFC 目录记录。外卖页列出的七天均关闭，单凭这一项无法判断堂食或永久停业情况。

- **US-SI**　`k-18dde198ffbfe` 位于 2471 Hylan Blvd。[地图名称](https://www.openstreetmap.org/node/10995003906)为 Taco Bell。[KFC 当地目录](https://locations.kfc.com/ny/staten-island)仅列另两个地址，[旧址外卖页](https://locations.kfc.com/ny/staten-island/2471-hylan-blvd/delivery)没有营业时段。
- **US-HIX**　`k-29a77c9ff7c43` 位于 5323 Highway 153。[地图](https://www.openstreetmap.org/way/130663596)同时标注两个品牌，店名为 Long John Silver’s。[KFC 外卖页](https://locations.kfc.com/tn/hixson/5323-highway-153/delivery)没有营业时段，暂不能确认仍有 KFC 柜台。
- **UA-MCD**　[乌克兰麦当劳 2025 年管理报告第 4 页](https://www.mcdonalds.com/content/dam/sites/ua/nfl/pdf/reporting/2025/%D0%A1onsolidated_Management_Report_2025.pdf#page=4)披露，截至 2025 年底，哈尔科夫 10 店、扎波罗热 3 店未营业。下列 6 个点均无本次 ATP 门店记录，也没有 Overture 在营标记。待[品牌门店目录](https://restaurants.mcdonalds.ua/)确认恢复后再计入。报告另记尼古拉耶夫门店已于 2026 年 3 月恢复，本项保留该店。
  - 哈尔科夫　`m-07797a7a7fad4`、`m-34c011c3ce31d`、`m-6025c9d75f605`、`m-6d2138e200884`、`m-bb834eebe1620`
  - 扎波罗热　`m-bc33a117bad20`

## 伊拉克的品牌归属

当地其他餐饮品牌也用“كنتاكي”描述菜品，参见 [Super Star 自述](https://www.ra.iq/ar/super-star)。以下 15 个点各只有一条名称匹配记录，原始来源均缺少明确的品牌标记。[KFC 伊拉克公开门店页](https://linktr.ee/kfc.iq)可用于对照商场和街区名称，部分地址重复或跨国，未将它当成完整坐标清单。存疑不代表认定仿冒。

- **IQ-EARLY**　巴格达 5 条地图记录最后更新于 2018 至 2022 年，早于[当地运营商公布的 2023 年 4 月开业时间](https://www.americanarestaurants.com/wp-content/uploads/2023/05/Q1-2023-Results-Presentation-%E2%80%93-May-4-2023.pdf#page=6)。涉及 `k-073ca90b579b5`、`k-85d46ea706937`、`k-9fae3ed68fb65`、`k-d95e0c30274fb`、`k-fcc7796e84173`。
- **IQ-NAME**　9 条记录包含其他商号，如 Kentucky Home Najaf、Mr Kentucky、Kentucky King、Kentucky BOX，未能和公开门店页对应。涉及 `k-1a815e8995af7`、`k-20bcfac9c5c66`、`k-225efded87132`、`k-2e838debfae99`、`k-8334aaba60b17`、`k-9693823a8c5ea`、`k-adfc9e806ecef`、`k-c626d83862102`、`k-ed8bcc6b2b703`。
- **IQ-SOUTH**　`k-a1a22533f1fa4` 仅有[伊拉克南部 2018 年地图记录](https://www.openstreetmap.org/node/5509694421)。[运营商 2022 年发行文件第 95 页](https://www.americanarestaurants.com/wp-content/uploads/2022/11/International-Offering-Memorandum_.pdf#page=95)仍将伊拉克南部列为拟进入市场。
