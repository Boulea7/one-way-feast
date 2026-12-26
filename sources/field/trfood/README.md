# 土耳其肯德基重启后复核

2026 年 12 月 26 日 UTC，按 v1.2.0 三表 66,203 站比对，土耳其已有 11 个肯德基点，另有 393 个待核组。[逐店表](review.csv)建议增加 **42 站**，伊斯坦布尔 23、安卡拉 9、伊兹密尔 3、布尔萨和加济安泰普各 2、阿达纳、马纳夫加特和伊兹密特各 1。未改动原站。若全部采纳且不另作删减，土耳其将有 53 个肯德基路线点，仍有旧点可能停业。

## 如何确认重启

[2025 年初大规模停业](../../eligibility/README.md)后，[肯德基区域运营团队](https://www.linkedin.com/posts/kfc-menapakt-cis_we-are-excited-to-announce-the-opening-of-activity-7406651474929270784-pWpE)公布 HD Holding 运营的首批 10 店。其中 Tuzla Evora 已在底表，其余 9 店均有独立坐标依据。

本次逐店核对[土耳其官网目录](https://www.kfcturkiye.com/restoranlar)。直接访问遇到验证页，采用搜索引擎上周抓取的公开索引，在该版本中读到 51 个附时段的分店条目。网页会变化，条目数不能当作实时营业数。表中 `address` 是供核对的简短地标或道路标识，`note` 记录匹配和歧义，`second_url` 补充区域公告、商场或伊斯坦布尔商会的登记记录。登记本身不能证明开门营业。未实访，未确认室内柜台、入口、营业时段或堂食条件。

- 从[待核表](../../../data/review.csv.gz)恢复 38 组，逐一采用[原始输入](../../../data/inputs/world.csv.gz)的原坐标，包括 Foursquare 17 条、Overture 21 条。旧点只用于定位。旧店铺号变更时只认同一商场或楼栋，Skypark 仅定位到同名街区。没有凭旧目录整批恢复。
- 另取 4 处 OSM 地标的平面质心。Karanfil 取 41 号楼，旧组门牌是 43。Kaşmir 取商场楼栋。Trendist 和 Koru Florya 使用 OSM 标为住宅用地的综合体范围，精度为街区。商会记录和商场餐饮页分别佐证两处的门店名称。参考半径是质心至最远轮廓顶点的球面距离，依次为 14.2、120.8、160.2、150.0 米，不能视作门店位置误差上限。
- 官网其余 9 条暂不增加。Evora、Torium、Firuzköy、Mavibahçe 与原表的 `k-6d4bb39dee5da`、`k-74e35ca8a9ad0`、`k-e3cd402c62cbf`、`k-08c9403871846` 同址或疑似同址。Agora、Katip Çelebi 与原表 `k-299861bdaf0ea`、`k-99bb6c28c1eb0` 在同一片区且门牌有差异，无法证明各有两家。Beşiktaş 的旧门牌不同，Bahçeşehir Gölet 未分清 D 座，Şişli 同号的 OSM 节点为图书馆。未借用相邻商户坐标。
- 同品牌一公里内有两对。Cepa 与 Kentpark 相距 171.14 米，分别落在不同商场轮廓内。Karşıyaka 的 Hilltown 与原表 Mavibahçe 相距 671.02 米。官网分别列店。另有 11 对与原表麦当劳相距百米内，多为同商场不同品牌，最近 Westpark 两店相距 16.89 米。

## 离线复查

在仓库根目录安装[依赖](../../../requirements.txt)后运行 `python -B sources/field/trfood/audit.py`。脚本只读，检查归组、来源编号、原坐标、最近同品牌旧站、同品牌近邻、7 个商场的点面关系和 4 个地标的质心及半径。人工网页比对需另查。合并工具接受 `--reviews sources/field/trfood/review.csv`。

[地标几何](geometry.csv)取自 [QLever OSM Planet](https://qlever.dev/osm-planet) 的具名地物或道路门牌检索，`polygon` 对应可在 https://www.openstreetmap.org/ 后拼接的对象号。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。其他数据见[项目声明](../../../NOTICE.txt)、[Foursquare](../../fsq/NOTICE.txt) 和 [Overture](../../overture/NOTICE.txt)。外部网页仅作事实参考，未采用商业地图坐标。

[旧站后续复查](status.md)建议暂隔离 5 站。若与新增建议一同采纳，合计 48 站，含 1 站待核。
