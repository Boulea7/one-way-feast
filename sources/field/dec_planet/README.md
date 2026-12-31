# 12 月 29 日全球地图增量与奥斯陆补查

本批相对 v1.8.1 的 66,718 站，新增 6 家肯德基和 5 家麦当劳，德国 1 家麦当劳迁址，另有 7 条待核。新增表示此前路线未收录，不代表近期才开业。逐条来源、分歧和处置见 [review.csv](review.csv)。

## 筛查过程

[QLever OSM Planet](https://qlever.dev/osm-planet) 查询前后均显示索引更新至 2026-12-29 13:00 UTC。取 2026-12-26 23:00 UTC 之后至该时刻的最新可见对象，涵盖 fast_food 和 restaurant。按品牌 Wikidata ID 找到 131 条，按无品牌 ID 的多语言店名或品牌补得 11 条。排除 1 条品牌不符，余下 141 条的停用、限制与开业等标签另查，只有石门候选命中开业日期。

- 87 条 OSM 编号已在原始输入，最大位移约 108 米。另有 38 条距基准路线同品牌站不超过 350 米（取整）。仅将剩余 16 条送审，近邻跳过不能证明重复。
- 另按挪威南部附近矩形补查肯德基，4 条中 2 条已入本轮送审，Kirkeveien 与 Storo 在旧输入中均因市场未匹配而未入路线。结合[挪威语门店目录](https://kfc.no/restauranter/)补核这两家及 Carl Berner，共审 19 条。
- 挪威语目录列 5 家，[英文版](https://kfc.no/en/restaurants/)当时只列 4 家。Carl Berner 采用品牌挪威语目录与企业登记一致的门牌点，精度标为 building。Storo 采用 OSM 餐厅点，与门牌和商场面都有偏差。旧品牌同址点不另计。
- Bad Saulgau 旧址的 OSM 面已标记停用，新地址与[德国品牌店页](https://www.mcdonalds.com/de/de-de/restaurant-suche.html/l/bad-saulgau/mackstrasse-1-3/2044)一致。先应用 remove.csv 再应用 extra.csv，保留原站 ID。巴西 Campinas 商场候选与中国两家麦当劳另核对仓库中的活动名单和公示摘要。

本轮不含已删除对象的完整历史、全部语言或所有缺少餐饮标签的点。更新时间反映地图编辑。门店营业、柜台位置及实际可通行性仍可能变化。

## 离线复核

在仓库根目录运行 `python sources/field/dec_planet/audit.py`。脚本校验查询和结果摘要、重算同品牌最近距离及局部几何距离、比对历史来源和人工处置，逐字节复验 checks.csv、extra.csv 和 remove.csv。`--write` 仅重建这三张表。外部证据链接供人工复查，默认不联网。持有原页面缓存时，可追加 `--norway-html FILE` 比对页面摘要及 5 家餐厅名称与地址，或 `--campaign FILE` 复核泰州活动名单的铺号。

[checks.csv](checks.csv) 的 nearest 和 input 分别对应旧路线和原始 265,246 行输入，以球面距离取整到米。site_m 依照 review.csv 中 sites 的对象顺序，用局部等距近似计算至点、线或面的距离，单位米，面内取零。无关联几何时留空。来源点为面时沿用 sources.osm.collect 的取点规则。

## 查询与快照

[snapshot.json](snapshot.json) 保存索引描述、原始响应和归档文件的 SHA-256。recent.rq 与 other.rq 结果合并按 place 排序，缺 qid 留空，按 delta.csv.gz 表头选列，不保留 web。norway.csv 同样选列。flags、changed 和 sites 保存相应查询的 CSV 响应。未存储地图编辑者身份或品牌页面全文。

重查时先读取 [索引状态](https://qlever.dev/api/osm-planet?cmd=stats)，在本目录逐一请求查询，间隔至少 3 秒，遵守服务端退避提示。例如

```sh
curl -fsSL -H 'Accept: text/csv' --data-urlencode query@recent.rq https://qlever.dev/api/osm-planet
```

在线索引滚动更新，重查无法还原后续被修改的旧版本。精确复验使用归档表。[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，地图数据适用 ODbL 1.0。

[公示定位](evidence.csv)把泰州天虹购物中心和北京王佐路得来速两家店的站号，与城市、页码、行号及店名的 SHA-256 配对。公示和地图链接分别用于查店与查看位置。
