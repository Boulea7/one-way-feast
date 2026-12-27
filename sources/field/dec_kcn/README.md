# 六座商场内的肯德基 · 2026-12-27

[建议新增六站](extra.csv)，全部使用商场楼宇参考点。六个建筑面都落在[对应行政区](../dec_city/)内，且与其他核验地区没有交叠。按[修订版](../../../data/revised/stops.csv)统计，遂宁和鞍山原先没有肯德基路线点。以下距离反映旧数据的空白，不能据此推断实际门店密度。

| 价目页与店号 | [对应商场](geometry.csv) | 距旧路线最近内地肯德基 | 建筑半径 | 对照道路及距离 |
| --- | --- | ---: | ---: | --- |
| [CD1054](https://drivethruindex.com/restaurants/cn/sc/%E9%81%82%E5%AE%81/kfc-CD1054) | 射洪万达 | 83.84 km | 178.6 m | 涪江大道 51.5 m |
| [CHS212](https://drivethruindex.com/restaurants/cn/hn/%E9%95%BF%E6%B2%99/kfc-CHS212) | 浏阳天虹购物中心 | 40.04 km | 130.8 m | 庆泰路 20.1 m |
| [HZ2219](https://drivethruindex.com/restaurants/cn/zj/%E4%B8%BD%E6%B0%B4/kfc-HZ2219) | 缙云万地广场 | 26.43 km | 140.8 m | 以完整商场名和楼层核对 |
| [CHQ235](https://drivethruindex.com/restaurants/cn/cq/%E9%87%8D%E5%BA%86/kfc-CHQ235) | 重庆北碚万达广场 | 21.27 km | 142.4 m | 冯时行路 35.3 m |
| [SY1157](https://drivethruindex.com/restaurants/cn/ln/%E9%9E%8D%E5%B1%B1/kfc-SY1157) | 鞍山华润万象汇购物中心 | 14.34 km | 114.1 m | 建国大道 24.3 m |
| [ZBL003](https://drivethruindex.com/restaurants/cn/sd/%E6%B7%84%E5%8D%9A/kfc-ZBL003) | 淄博淄川 SM 城市广场 | 14.23 km | 170.2 m | 般阳路 24.1 m |

## 怎样选点

只从[区域目录](../../regional/cn-kfc.csv)的餐厅类名称找线索。用同一编号核对 Drive Thru Index 的 2026 年 12 月 6 日采价页，逐个检查地址片段、商场名及附近街道。两份目录可能共享上游，均不能证明当下营业。[判读记录](cases.csv)只留手工归纳、网页链接与标题摘要值。

以两位小数的目录格点为中心，在 1.6 公里内的 OSM 商业楼宇及商场面摘录中查找同名关键词，按对象去重后仅留一个候选的案例。这个唯一性仅限所用摘录。比如淄川同时核了区名、SM 城市广场与般阳路。六个入选点使用单一有效建筑面的经纬度质心，质心在面内，至最远顶点的球面距离作为建筑半径。点位距格点 0.37 至 0.92 公里，未采用格点作为路线坐标，未核实入口和铺位。道路距离由建筑边缘至最近的已查同名路段估算。

[逐点复查](evidence.csv)还列出最近的[原始候选](../../../data/inputs/)，均相距超过 1 公里。已检查 [dec_china](../dec_china/) 与 [dec_osm](../dec_osm/) 的同品牌提案。未收 [贵港吾悦](https://www.openstreetmap.org/relation/21083512)，其多面对象分四块，无法单凭 1 号门确定所属楼宇。新登富春港对应的价目页写正和新天地，六安万达只确认到球拍东路，均暂留线索。

## 离线复验

在仓库根目录运行 `.venv/bin/python -B sources/field/dec_kcn/audit.py`，校验格点、楼宇、道路、原始候选与路线距离，逐字节核对输出。加 `--write` 仅重建本目录的 extra.csv 和 evidence.csv。初次验收还执行了下列可选缓存校验，无需联网。

- `--boundaries 目录` 读取 dec_city 已校验的行政边界分片，检验整个商场面。
- `--catalogue merged.csv mall.csv retail.csv` 读取 QLever 的 OSM 命名商业建筑、商场与百货等 WKT 摘录，复核关键词匹配的唯一性。
- `--pages 目录` 按店号读取本地 HTML 文件，复核标题的 SHA-256。

区域目录及由其整理的编号、名称 © 2026 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用，筛选餐厅并关联独立楼宇。地图几何来自 QLever 和 Overpass，商场属性及道路标注的时间见 geometry.csv。含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 ODbL 1.0 提供。边界由 Overture 分发，详见[来源声明](../../../NOTICE.txt)。
