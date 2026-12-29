# 珠海两条城市标签更正

[复核版站表](../../../data/revised/stops.csv)中有两家麦当劳同时写着 `CN / Guangdong / Macau`。两组原始记录的门店地址、经纬度均相同，城市标签不同。两个点都严格位于[珠海市陆地边界](https://www.openstreetmap.org/relation/3464829)内。将城市改为 **珠海市**，保留各自的编号、品牌、地址、坐标和两条数据来源，站数、站序和里程均不变。

| 原编号 | 地址与原参考点 | Overture 城市 | Foursquare 城市 |
|---|---|---|---|
| `m-b4a3080c99578` | [拱北迎宾广场](https://www.openstreetmap.org/?mlat=22.2260706&mlon=113.5480655#map=17/22.2260706/113.5480655) | Macau | Zhuhai |
| `m-bfbf6d288a40b` | [中国广东省珠海市香州区明珠南路1389号](https://www.openstreetmap.org/?mlat=22.2337972&mlon=113.5288214#map=17/22.2337972/113.5288214) | Macau | zhuhai |

[核对表](review.csv)列出四个来源编号。可在[来源对应表](../../../data/lineage.csv.gz)和[原始记录](../../../data/inputs/world.csv.gz)中按来源、编号核对。两份记录可能共用上游，市界判断单独使用边界数据。保留 `check` 标记。这里只核实城市归属，实际入口和是否仍营业待核。

[移出旧标签](remove.csv)与[写入新标签](extra.csv)按同一个 ID 成对出现，动作均为 `edit`。更新后的记录用 `poi` 表示沿用原餐厅参考点，来源编号采用原 Overture 锚点。拱北迎宾广场与珠海站旁的来魅力口岸城分开核对。

## 复验

在仓库根目录执行。第一行离线检查四条来源和市界裁片。第二行可选，使用已有的 [dec_city 边界缓存](../dec_city/)从完整数据重新裁切并检查几何一致性。仅重新生成三张 CSV 时加 `--write`。

```sh
.venv/bin/python sources/field/dec_zhuhai/audit.py
.venv/bin/python sources/field/dec_zhuhai/audit.py --boundaries "$HOME/.cache/one-way-feast/qa/proof16/city"
```

[边界裁片](area.geojson)取自 Overture Maps 2026-12-16.0 的 `division_area`，地物 `c1e83043-e591-4d28-bf58-d5212d497373`，上游为 OSM relation 3464829 第 103 版。按东经 113.515° 至 113.56°、北纬 22.20° 至 22.25° 裁切，矩形边缘仅用于裁切，不代表实际市界。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
