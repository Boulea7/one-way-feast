# OpenStreetMap 门店候选

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)

本次通过弗赖堡大学的 [QLever OSM Planet](https://qlever.dev/osm-planet) 全球索引查询。索引以 [2026-12-07 Planet PBF](https://planet.openstreetmap.org/pbf/planet-261207.osm.pbf) 为底，增量更新至 **2026-12-18 23:00 UTC**。查询时检查了 [索引状态](https://qlever.dev/api/osm-planet?cmd=stats)。门店的 `updated` 是地物在 OSM 的最后编辑日期，不能证明其当天仍在营业。

## 如何重跑

在仓库根目录执行。需要 Python 3.10+、Shapely 和 curl。本次使用 Python 3.13、Shapely 2.2.0。联网运行时请使用新目录，避免混用不同日期的数据。

```sh
python -m pip install 'shapely>=2,<3'
python sources/osm/collect.py .local/osm --fetch > osm-run.json
# Reuse the downloaded CSV files offline.
python sources/osm/collect.py .local/osm > osm-replay.json
cmp osm-run.json osm-replay.json
```

输出为 `.local/osm/candidates.csv`，一行对应一个 OSM 地物。读取旧缓存需要九份与查询同名的 CSV 和前后的 `stats.json`、`after.json`。脚本按顺序访问公共端点，不要并行批量刷新。[manifest.json](manifest.json) 记录本次各查询响应和候选 CSV 的 SHA-256。在线索引滚动更新且结果行序可变，未来重查可能产生不同散列。离线回放本次缓存所得 CSV 逐字节相同。

## 从 55,145 个地物到 54,573 个候选

1. [主查询](master.rq) 在全球检索带 `amenity` 且 `brand:wikidata` 为 [McDonald's Q38076](https://www.wikidata.org/wiki/Q38076) 或 [KFC Q524757](https://www.wikidata.org/wiki/Q524757) 的节点、线和关系。用[独立分组计数](count.rq)按品牌和设施类型核对地物数，53,052 个全部对上。一个地物的多个门店编号只记一次，有歧义的编号留空。
2. [联营店](joint.rq)、[本地名](name.rq)、[英文名](name_en.rq)、[品牌名](brand.rq)和[其他名称位置](supplemental.rq)补充 2,093 个去重后地物。支持简繁中文、日文、韩文、阿拉伯文、加拿大法文 PFK 和多种拼写，具体正则见查询文件与 [collect.py](collect.py)。优先看品牌 ID，兼容包含 KFC 的部分联营餐厅。
3. [品牌状态](status.rq)和[餐饮状态](checks.rq)剔除关停、建设、私有等 51 个地物。另剔除甜品或咖啡站 55 个、其他设施 44 个、明显改牌或无关名称 334 个、品牌 ID 冲突 85 个、名称有歧义 3 个。此为按脚本顺序互斥计数。保留有 `fast_food`、`restaurant` 或 `food_court` 标签的候选。组合餐厅名包含 McCafé 仍可保留。
4. 结果含麦当劳 **37,030** 个和肯德基 **17,543** 个，其中节点 29,227 个、线 25,262 个、关系 84 个。保留节点原坐标，面优先取质心，质心在外时改取内部代表点。WGS84 经纬度保留七位小数，没有定位到店门。将 `source_id` 追加到 `https://www.openstreetmap.org/` 可查原地物。

这里仅合并相同 OSM 地物 ID。数据仍可能包含同一店铺的点与面、过时标签、同名店、未标明的甜品站或停止运营的门店。缺少 48,889 条国家标签，保持空白交给后续空间匹配。无餐饮标签、非标准译名和未录入 OSM 的地点可能漏掉。候选数不能代替在营门店总数，后续需跨来源与退出市场核对。

共享基于这里数据的衍生数据库时需保留上述署名，按 ODbL 1.0 提供数据并遵循[署名指引](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)。代码的许可与门店数据分开。
