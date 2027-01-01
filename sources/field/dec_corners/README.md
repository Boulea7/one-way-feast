# 街区对照与迁址样本

本目录为 v1.9.2 的「街区对照」视图提供五组真实地理样本。每组都把门店点、建筑或地块、道路和下一站放到同一局部坐标系，帮助读者区分同一参考点、同一商场不同楼层和真正迁址。

| 样本 | 地点 | 重点 |
| --- | --- | --- |
| L256 | Bareilly, India | Phoenix United 内上下两层的两家 KFC，共用商场参考点 |
| L243 | Genova, Italy | Via Fiume 旧址迁到 Piazza della Vittoria 12，旧点贴近外墙 |
| L4029 | Montevideo, Uruguay | Punta Carretas 同一商场的独栋店与美食广场 |
| L225 | Tokyo, Japan | Hikawadai 旧址与 Sakuradai 新址，保留约 6 米地图偏移 |
| R004 | Lannilis, France | 由许可与地籍线索推定的候选点，入口仍待现场核验 |

`blocks.json` 固定了五组样本的道路、建筑和地块几何。`streets.ql` 是 Overpass 查询。`audit.py` 复核对象编号、外环、针点距离、R004 地块和迁址偏移，并输出固定摘要指纹。

```sh
python3 -B sources/field/dec_corners/audit.py
```

局部图形来自 [OpenStreetMap](https://www.openstreetmap.org/copyright) 的 Overpass 快照，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。几何用于可视化和证据对照，不表示建筑入口、室内动线或可通行道路。R004 的入口状态仍是 `check`。
