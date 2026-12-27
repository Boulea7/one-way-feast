# 美国麦当劳 · 2026-12-27

对照[修订版](../../../data/revised/stops.csv)中 14,064 条美国麦当劳记录，建议撤下 13 个路线点。其中 3 个有对应保留点，10 个为有证据表明已经停用的旧址。详情见 [remove.csv](remove.csv)。未修改路线，也未重计[前一批](../dec_duplicates/review.csv)的 Manvel。季度数字只用于检查总量，不能推断哪些店重复、停业或仍可到店。

## 保留哪一个点

先比对分店号、地图网址尾号和原始地址。对缺少定位器来源的点，跨距离查找同州、同门牌和街名相符的记录，再核对官网门牌、楼宇或机场图。编号匹配也需要独立的地址或位置证据。

| 分店 | 判定 |
| --- | --- |
| [Odessa 39681](https://www.mcdonalds.com/us/en-us/location/tx/odessa/8000-e-56th/39681.html) | 两组原始地址都有 8000 E 56th。相距 7.06 公里，保留在[带官网编号的楼宇](https://www.openstreetmap.org/way/1268226560)内的一组。 |
| [Arlington 31969](https://www.mcdonalds.com/us/en-us/location/va/arlington/2026-concessions-pentagon/31969.html) | 两个点都写 2026 Concessions Pentagon。保留处于[建筑外轮廓](https://www.openstreetmap.org/relation/89605)内的麦当劳节点，移出相距 2.79 公里的定位器点。未核验通行资格。 |
| [BWI 31398](https://www.mcdonalds.com/us/en-us/location/md/linthicum/southwest-terminal/31398.html) | [上一批存疑](../dec_duplicates/hold.csv)的三个机场点有了新证据。[机场楼层图](https://bwiairport.com/wp-content/uploads/wayfinding/maps/70Upper%20Level%20Terminal%20Map.pdf)第 3 页 A/B 区商户 14 和第 4 页 D/E 区商户 8 分别标为麦当劳。西南航空区的地图节点与定位器都是 31398，保留靠近 A3 的节点，移出偏向 C 区的同号定位器点。D20 附近节点指向另一个店号 [31413](https://www.mcdonalds.com/us/en-us/location/md/baltimore/7050-friendship-rd/31413.html)，保留。 |

## 旧址与待核线索

交叉比对品牌公布的[2025 年 1 月物业清单](https://www.mcdonalds.com/content/dam/sites/usa/nfl/pdfs/Excess-website-list-own-lease_1-31-25.pdf)和[2022 年 12 月物业清单](https://www.mcdonalds.com/content/dam/sites/usa/nfl/pdfs/EXCESS-WEBSITE-LIST-OWN-LEASE_12-31-2022.pdf)。仅凭挂牌或品牌定位器缺失不判停业。[逐条证据](evidence.csv)中每个旧址还需地方停业报道、原址转让说明或新经营者等佐证。例如，Marion 的 100 6th Ave 已由[儿童牙科诊所](https://iowakidsdds.com/contact-us/)使用。Broken Bow 与 Fairbury 按州、市内唯一基线记录和具体门牌核对。旧址均不填 `same_as`，相邻新店没有推定为同一门店。

- Willow Springs 两条主地址都写 1310 E Main St，但其一底层来源写 602 S Harris St。未确认旧店状态，暂留。Panama City 的 1921 Cove Blvd 在物业表标成 Panama City Beach，另一个底层来源写 2263 Martin Luther King Jr Blvd，也暂留。
- Winter Garden 地图记录的 ref 为 32035，链接却指向 32025，门牌也不同于盐湖城的 32035。Balch Springs 的 12300 Lake June Rd 节点链接到 Dallas 的 10320 号。同号冲突均不据此合并。
- 未从本次比对找到可明确判为纯外送厨房的美国点。本表不保证实时营业或公众无条件通行。

## 离线复验

在仓库根目录执行 `.venv/bin/python sources/field/dec_us/audit.py`。加 `--write` 仅重建本目录的 remove.csv。脚本核对原始输入、来源映射、主地址、空间关系、机场两组编号及与 Manvel 批次无交叉，逐字节复核输出。在线网页、物业表和报道由人工判读，脚本不会重读。距离用半径 6,371,008.8 米的球面计算。

[地图证据](map.csv) 通过 Overpass 按对象获取，附底图时间、官网字段或地标、WGS84 几何。Pentagon 只用外环，诊所只用楼宇外包框中心，登机口用于区分区域。地图衍生数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 ODbL 1.0 提供。其余来源见[项目署名](../../../NOTICE.txt)。
