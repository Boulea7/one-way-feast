# 一家店为什么会在路线里出现两次

2026-12-27 以 [66,415 站修订版](../../../data/revised/stops.csv)为基线，建议把 31 个重复编号并回相应门店。菲律宾肯德基 30 个，美国麦当劳 1 个。[review.csv](review.csv) 中 `id` 是待撤下的地图编号，`same_as` 是保留点，`omit` 只用于路线去重，不表示餐厅关门。此次抽核不代表其他点已全部查清。

## 两种容易漏掉的情形

- **同一个铺位被标在别处。** 菲律宾肯德基 30 个待撤编号中有 24 个仅来自 Overture。两条 Ayala Malls Circuit 记录都写明下层 C1020 铺位，两点却相距约 18.5 公里。仅搜索近邻会错过这类冲突。反过来，两点只有相同的道路或商场名，也不足以认定重记。
- **门店号藏在网址里。** 美国得克萨斯州 Manvel 的 [品牌门店页](https://www.mcdonalds.com/us/en-us/location/tx/manvel/17213-hwy-6/39337.html)和[楼宇记录](https://www.openstreetmap.org/way/1366382935)的网址都指向 39337，门牌为 17213。品牌定位器点偏离楼约 300 米，保留楼内有 OSM、Overture、Foursquare 共同支持的点。原始分店号留在此核查记录中。

## 核查方法

1. 先看同品牌的近邻、共同门牌和分店编号，再把菲律宾单列出来，忽略距离比较地址中的楼层、楼名、铺号和交叉口。人工逐对挑出有辨识度的字段，记录在 [matches.csv](matches.csv)。表中的 `keys` 经过大小写、标点、楼层缩写等处理，属于人工选择的对照线索。脚本只复核这些线索，不自动判断所有同址分店。
2. 菲律宾 29 对在基线中各有且只有一条带 All The Places 定位器来源的肯德基与所列线索全部相符。还检查了待撤点 175 米范围内有无另一家定位器分店。这些检查有助于识别冲突，无法证明全部门店都已列入定位器。品牌网址来自[公开的定位器存档](../../atp/README.md)中 kfc_ph 的 website 字段，部分网址可能变更或暂不可用。
3. 另有一对同为 SM City Naga 首层 113 和 114 铺，两个完整地址只差空格。保留点在[该商场轮廓](https://www.openstreetmap.org/way/901008556)内，另一点在商场外超过 450 米。Manvel 和 Naga 的轮廓来自 Overpass，按 way 编号查取，保留底图时间和 WKT，见 [geometry.csv](geometry.csv)。
4. [hold.csv](hold.csv) 列出五组易混淆的对照。机场可能有多个柜台，边境两侧的点可能各属不同国家，地图上的网址也可能指向另一个门牌。均不据此撤点。不能用[季度总数之差](../../brand/quarter/README.md)推定重复记录数量。

## 离线复验

在仓库根目录执行以下命令。

```sh
.venv/bin/python sources/field/dec_duplicates/audit.py
```

核查脚本比对原始来源、坐标、地址字段、定位器候选唯一性和两个场地的几何，最后逐字节比较 review.csv。加 `--write` 仅重建本目录的 review.csv。点间距离采用半径 6,371.0088 公里的球面，轮廓距离采用 WGS84 局部方位等距投影。离线复核无法确认实时营业和实际入口。

定位器档案由 [All The Places](https://www.alltheplaces.xyz/) 按 CC0 1.0 提供。几何和衍生数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 ODbL 1.0 提供。原始来源见[项目署名](../../../NOTICE.txt)。
