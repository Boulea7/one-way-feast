# 离得近的，是不是同一家？

从 v1.8.1 的 66,718 站出发，先应用本期的七批修订，得到 **67,166** 站。用全球坐标查同品牌、球面距离不超过 60 米的所有点对，不按国家、门牌或商场分组。215 个编号组成 108 对，涉及 41 个市场。肯德基 66 对，麦当劳 42 对。一个编号可以出现在不止一对中。

| 复核对象 | 两站分列 | 留待核实 | 校位 | 归并 | 补入 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 108 个近邻点对 | 44 | 42 | 13 | 9 | 0 |
| 10 条延伸核查 | 0 | 2 | 7 | 0 | 1 |

按编号计，**校位 20 个，归并 9 个，新增 1 个**。原来的疑点仍保留编号。复查后近邻有 87 对，其中新增的一对在海得拉巴。60 米只是复核范围，不能当作合并半径。机场隔离区、相邻楼层与不同营业时间还可能限制实际通行。

## 三种容易误判的情形

- **两条店号，两个楼层**。第 1 对是曼谷暹罗百丽宫的 [TH231 首层店](https://www.mcdonalds.co.th/storeLocations/6ab37ea91d1300009a0020fb?lang=en)和 [TH261 五楼店](https://www.mcdonalds.co.th/storeLocations/6ab37eab1d1300009a002173?lang=en)。两站使用同一参考点，路线从一店到另一店计零米。[片中对照](https://boulea7.github.io/one-way-feast/?view=zero&pair=TH261&t=12)
- **一个取餐点，一个餐厅**。第 38 对在安徽枞阳。取餐点和餐厅同名，取餐点的地图备注也指向餐厅。保留湖滨路财富广场正店，不单计停车场旁的取餐位置。
- **原来合在一起的两家肯德基**。I8 追到 [Sarath City Capital Mall](https://sarathcitycapitalmall.com/kfc/) 的 GF-FC-11 和 4F-FC-11。[四楼店 82054](https://restaurants.kfc.co.in/kfc-kondapur-restaurants-kondapur-hyderabad-82054/Home) 单独补入。两点隔约 24.63 米，仍需现场核对店门。

另看第 3 对。品牌页的店名和地址互相冲突，订餐资料都写 Gudivada 的 11-238 号。采用该门牌点，保留 `check|inferred`。在机场，桃园第二航厦的第 84 对和新德里第三航站楼的第 91 对分属不同楼层或通行区域，继续分列。

## 如何复验

[review.csv](review.csv) 按原距离列出 1–108，`7b`、`18b` 补查另一端，`I1` 到 `I8` 追查印度店号。第 2 行起行号为原始快照的表记录号，不是地图编号。`point` 为更正点的来源行号，`gudivada` 为上文推断例外。`first` 与 `second` 保留筛查时的编号，变动才写 `id`，归并去向写在 `same_as`。

[inputs.csv](inputs.csv) 保留 579 条对应的输入和去向，[alternatives.csv](alternatives.csv) 保留 21 个曾被排除的候选。[地图几何](places.geojson)共 162 个对象，对应 [Overpass 查询](places.ql)。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。店号、门牌与营业资料的出处在每行的 `url` 和 `second_url`，同一来源的不同页面不算独立佐证。

从仓库根目录运行。默认重新筛查全部点对，重算距离、楼体包含关系及变动表。`--archive` 还要原始输入、去向和候选存档。

```sh
python sources/field/dec_near/audit.py
python sources/field/dec_near/audit.py --archive
```
