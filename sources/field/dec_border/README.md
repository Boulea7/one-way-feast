# 国界附近的 9 组国别修订

2026-12-27 UTC 复核，针对 `data/revised/stops.csv`。这批修订更正地理归属并补全店名和地址。原 ID、品牌与经纬度字符串逐字段保留。每个 ID 在 [remove.csv](remove.csv) 与 [extra.csv](extra.csv) 各出现一次，均为 edit，same_as 留空。共 5 家肯德基、4 家麦当劳，无增减或移位。品牌报告的市场划分仍应单独处理。

## 巴拉圭原点

[巴拉圭肯德基分店目录](https://kfc.com.py/)列出 Shopping China PJC，城市为 Pedro Juan Caballero，和另一家 Shopping China CDE 分列。原记录 `k-4c3d139cfe13f` 取自 [OSM node/13267424885](https://www.openstreetmap.org/node/13267424885)。原始数据未填国家，初筛推断 BR。复核沿用快照坐标 **−22.5605045, −55.7100283**。

- 原点在 [Pedro Juan Caballero 市界](https://www.openstreetmap.org/relation/6614169)内，也在[美食广场](https://www.openstreetmap.org/way/737433041)内，距相邻 [Shopping China 主楼](https://www.openstreetmap.org/way/737433042)约 6 米。
- [巴西](https://www.openstreetmap.org/relation/59470)和[巴拉圭](https://www.openstreetmap.org/relation/287077)共用 [680794244](https://www.openstreetmap.org/way/680794244) 与 [690063639](https://www.openstreetmap.org/way/690063639) 两段边界。用原点为中心的 WGS84 等距方位投影复算，原点到这两段的最近距离为 177.37 米，与所在市界对应。
- 原始 Overture 的 KFC PJC 记录距原点约 67 米。其国家标为 PY，被初筛记作 country_conflict。仅用来佐证，不新增第二家店。

## 扩展核查

用 200 条 country_conflict 记录对照前一版 12,212 条带 inferred 标记的点，检索 200 米内同品牌且国家标注不同的组合，得到 32 对、15 个既有 ID。此法仅能发现有异源近点的部分误标。对照行政区轮廓、[逐店名录与地址](review.csv)，选取 9 个 ID。每组两点都落入同一修订地的市镇或区县内，相距不足 75 米。门店目录的可信度不同，这里仅判断位置归属，不能证明当日营业或可进入。

| 原代码 → 修订代码 | 核查对象 |
| --- | --- |
| BR → PY | Shopping China PJC |
| KH → TH | Star Plaza Aranyaprathet |
| BE → FR | Mont-Saint-Martin |
| LU → FR、BE | Audun-le-Tiche、Arlon |
| OM → AE | Al Ain Mall、Wahat Hili Mall、Kuwaitat |
| CR → PA | Paso Canoas。Foursquare 的 CR 与 Overture 的 PA 冲突，但两点和原始 OSM 点都在 Progreso 边界内。沿用旧表时勿保留旧省名 Puntarenas。 |

另外 6 个 ID 暂留原记录。两家安道尔店、卢森堡 Belval 店和阿曼 Buraimi 店的异常来源仍注明原地点，Laâyoune 涉及地区编码口径。Eilat 的 `k-90a1876da2016` 原标 JO，几何落入以色列 Eilat，但对应的 Foursquare 记录更新于 2017 年，未取得近期门店证据，建议独立核对是否仍存在。

## 复算与来源

仓库根目录运行 `python -B sources/field/dec_border/audit.py`。追加 `--write` 仅重建本目录两张交付表。脚本离线检查原始锚点与异源 ID、区内包含、边界距离和既有修订冲突，并调用项目的 fieldcheck.merge 验证成对替换。网站文字结论需人工复查。

[areas.csv](areas.csv) 来自 [QLever OSM Planet](https://qlever.dev/osm-planet)，只保留相应点经纬度各 ±0.015° 的窗口与行政区交集。窗口的裁剪边不可当作实际国界。国家字段为人工核查后的区属。在线重查时可将 [areas.rq](areas.rq) 的 CSV 结果经标准输入交给 [extract.py](extract.py) 重新生成此文件，滚动更新可能改变几何。[pjc.csv](pjc.csv) 摘取自 [OSM API 局部数据](https://api.openstreetmap.org/api/0.6/map.json?bbox=-55.714646,-22.562814,-55.709646,-22.557814)，保留建筑及边界折线和三条相关关系中的 outer 成员标记。

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。其余坐标仅引用项目冻结的 [ATP](../../atp/)、[Overture](../../overture/) 和 [Foursquare](../../fsq/) 输入做互证。再分发请保留[项目署名与许可](../../../NOTICE.txt)。
