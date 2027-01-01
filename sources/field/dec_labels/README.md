# 用地名找店，怎样避免搜错城市

在[广州南站](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=m-9cb00632c895a)搜索「南站店」会找到两个同名麦当劳地图点。它们相距约 221 米，站房内还有一个地址提到配送站的麦当劳点。仅凭名字或距离，无法把这些点逐一分给检票口。

这组附录改进补漏版的搜索和说明。它保留原始站号、名称、地址、城市、坐标和站序。任何地图标签都不能单独证明门店仍在营业。

## 先看广州南站

站房轮廓来自 [OSM way 189677396](https://www.openstreetmap.org/way/189677396/history/9)。[南站图](south.json)在站房中心的东西、南北局部平面上以厘米记数，楼高只作示意。图号只供图内对照，旋转视角和改变路线起点不会重新编号。

| 图号 | 路线编号 | 地图依据 |
| --- | --- | --- |
| M1 | m-899f6af2d94b3 | [南站店](https://www.openstreetmap.org/node/5873558885)，地图楼层标签 2.5 |
| M2 | m-9cb00632c895a | Overture 和 Foursquare 汇合的条目，地址同时提到餐饮店和配送站，可能重复 |
| M3 | m-a033168d010d0 | [南站店](https://www.openstreetmap.org/node/7847943901)，地图楼层标签 2.5 |
| K1 | k-c20a128cc2bca | [肯德基](https://www.openstreetmap.org/node/7847943898) |
| K2 | k-a7f8a9e400eaf | [肯德基](https://www.openstreetmap.org/node/7847943902) |
| K3 | k-9f6b2dd1caeb0 | [肯德基](https://www.openstreetmap.org/node/9485051365) |

麦当劳中国在广州的[公示索引](../../cn/notice-lookup.csv)中，六行明确写到南站站内餐厅或快捷小站。[六行定位](notices.json)记录原页、行号及检票口或位置，[复算程序](rail.py)用完整名称逐行核对。三楼的四个标记是 A9、A23、B11 和 B26 检票口上方。另两行写一层和地铁 D 出口的快捷小站。南站喜街、站外道路或其他火车站未合入。没有共同的门店编号或铺号，六行都不与地图点强行绑定。

[2023 年活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store/)给出三楼 A 区和 B 区的两个地址。活动表有日期和参与范围限制。不能靠两期名单推断净开店数，也不能按“六行减三个点”补三个点。检票区、站内换乘和营业情况请出发前另查。

## 地区如何进入搜索

[边界快照](../dec_city/segments.json)取自 Overture Maps Divisions 2026-12-16.0，同一批已校验的行组用于两个问题。

- [地区公示对照](../dec_city/)固定公示中的 314 个地区。其中 288 个地区能唯一归入至少一个门店编号。[对照索引](../dec_city/fieldcheck-areas.csv)包含 7,116 条唯一归区记录。
- [地图检索](areas.py)按多个层级单独判断。只使用已选行组中有中文名、有效几何和明确 OSM 署名的陆地边界。只有一个面严格包含点且没有压线时才收下该层。乡镇一层只取中文名以街道、镇、乡、办事处或苏木结尾的对象，避免把社区或开发区误作乡镇。
- [边界字典](areas.csv)保留 2,870 个关系的版本、英文名及 Overture 编号。191 个乡镇对象没有英文名。[检索索引](membership.csv)包含内地 7,184 个编号，省级标签 7,178 个，地级标签 5,734 个，区县标签 7,012 个，乡镇或街道标签 4,048 个。英文和中文用于检索，地图在有依据时优先显示市和区县。
- 1 个点落入重叠的地级范围，3 个点处在重叠的乡镇范围内，相应层级均留空。例如平潭的一站在原公示的 314 地对照中归入福州，但更宽的检索遇到两个重叠范围，网页只采用可确定的平潭县。没有搜索标签不能证明所属地区不存在。
- 3,982 条原始城市为空的记录中，3,981 条有市或区县标签。余下一条只有省级标签，保留原有参考地名。北京原有 25 个点的附近地名写成“常平镇”。按边界看，21 个在昌平区，3 个在海淀区，1 个在延庆区。延吉市的 9 个点则同时可按延边和延吉检索。

[分店名](branches.csv)选取原名只有品牌、同一 OpenStreetMap 节点仍是原始代表点、点位相差不超过 0.1 米、中文 branch 标签长 3 至 36 个字符且以店或餐厅结尾的 253 个样本。肯德基 172 个，麦当劳 81 个。地图分店名与公示名分别保留。未用最近距离移植相邻门店的名称。

## 复核

在仓库根目录、安装依赖后执行。首条只读仓库，检查站号、地区、分店名、广州南站的公示摘要和站房投影。

```sh
python sources/field/dec_labels/audit.py
```

从同一份[行政区缓存](../dec_city/README.md)重算所有已选点。地图原件可按 [Geofabrik 中国快照](../dec_sites/README.md)的校验值另备，后两条需要 osmium 4.4.0，分别验证分店节点和[站房八个对象](south.geojson)的版本、标签和坐标。

```sh
python sources/field/dec_labels/areas.py --cache "$FIELD_AREAS_CACHE"
python sources/field/dec_labels/audit.py --pbf "$CHINA_PBF"
python sources/field/dec_labels/rail.py --pbf "$CHINA_PBF"
```

地图与边界数据来自 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。行政区经 [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) 分发。门店和站房地图来自 Geofabrik 2026-12-29 摘录。公示来自麦当劳中国，索引日期为 2026-12-26，页码会变动。[完整署名与使用条件](../../../NOTICE.txt)。
