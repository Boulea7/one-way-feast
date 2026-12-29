# 一座商场，几条门店记录？

2026 年 12 月 29 日，对照 [v1.7.1 的 66,640 站](https://github.com/Boulea7/one-way-feast/blob/v1.7.1/data/fieldcheck/stops.csv)，复查中国内地 26 组肯德基线索。**15 城补入 19 站，7 组暂缓。** 其中 12 站定位到建筑，5 站定位到地块，2 站沿用商场内的历史场所点。11 站保留 `check` 标记。营业、公众准入和柜台位置均未实地核实。

[逐组判断](review.csv) · [商户与分店索引](citations.csv) · [地图轮廓](places.geojson) · [邻店与距离](checks.csv) · [新增站点](extra.csv)

## 三种容易数错的情况

- **两家店的区域坐标一样。** 天津的[科贸街店](https://drivethruindex.com/restaurants/cn/tj/%E5%A4%A9%E6%B4%A5/kfc-TJN198)与[南开天开园店](https://drivethruindex.com/restaurants/cn/tj/%E5%A4%A9%E6%B4%A5/kfc-TJ2181)共用一个粗略坐标。前者在鞍山西道和南丰路交口的时代数码广场，后者在白堤路 246 号。第 14 组只新增前者。
- **一块地有多个铺号。** 福州第 11 组的商户表列出世欧广场 A3 的多个铺位，[分店页](https://drivethruindex.com/restaurants/cn/fj/%E7%A6%8F%E5%B7%9E/kfc-FZH078)写北区 3 号楼。只计一个编号，以[北区建筑](https://www.openstreetmap.org/way/577974174)为参考，楼层和具体铺位仍待核。
- **位置偏远也可能暂时不能加入。** 第 6 组距最近旧站约 12.9 公里。商户表写幸福东路 66–68 号，[分店页](https://drivethruindex.com/restaurants/cn/zj/%E6%B8%A9%E5%B7%9E/kfc-HZH177)写 86–88 号，地图一侧标[幸福西路](https://www.openstreetmap.org/way/56144596)。暂缓该组，也不据此判断同一商场其他品牌的门店。

## 证据与范围

先将[区域编号](../../regional/cn-kfc.csv)、[商户表](https://api.jifenfu.net/cmpay/web/common_kfc_address.html)、[历史待核点](../../../data/review.csv.gz)和地图中的商场、楼名及路口配对，再人工复查分店地址及同品牌邻店。样本偏向有商场或门牌线索的旧点，19/26 不能外推至全国。区域目录坐标只保留两位小数，用来筛查附近线索，不直接指向入口。名单和价格站可能共享来源。不同年份的记录可能关联迁址或闭店。

- `case` 连接判断、来源和距离表，新增表用 `review_id=galleryk-组号`。商户表中城市行和行内条目均从 1 开始。第 14 组的原表城市为天津，新增站统一写作天津市。商户行摘要取 [address.js](https://api.jifenfu.net/cmpay/web/js/address.js) 中解码后的整条字符串。33 条分店引用中，26 条用于核对主店，7 条用于排查邻店。分店摘要只取结构化数据中解码后的首个 `streetAddress`。两种摘要都按 UTF-8 编码计算 SHA-256，网页更新会使复验失败。
- `add` 和 `check` 使用地图轮廓的经纬度平面质心，保留七位小数。后者标明仍有地址、楼座、楼层或重记疑点。`poi` 的两处也带待核标记。武汉和杭州的商场半径分别为 216 和 201 米，改用落在轮廓内且有门牌或铺号的 Foursquare 旧点。没有把商场半径当作这两个旧点的误差上限。`hold` 只保留证据。
- 距离表的 `radius_m` 为轮廓中心到最远顶点的球面距离向上取整。`inside` 表示历史点是否落在轮廓上或内部。`road_gaps_m` 按道路列顺序，先在经纬度平面取最近点对，再算球面距离。零米可能只表示线与面接触。`nearest_m` 为参考点至上一版最近的内地肯德基站的球面距离，暂缓项用候选面中心。按地球平均半径 6,371.0088 公里计算。新增站离既有同品牌点最少 620.27 米，仍可能存在历史地址错配。

## 离线复验

在仓库根目录执行。默认从 26 组已选记录起算，核对历史组和区域编号，重建上版点表，验证几何、近邻和新增编号，逐字节比较 `checks.csv` 及 `extra.csv`。加 `--write` 只更新这两张表。脚本不访问外站，不重做候选筛选或替代人工地址判断。

```sh
.venv/bin/python -B sources/field/dec_gallery_k/audit.py
```

若保有同版资料，可再逐项核对原始记录。参数可独立使用。分店目录含以编号命名的 HTML，地图目录含 `CNk.json` 和 `CNk2.json`，分别对应 [第一组查询](CNk.ql)与[第二组查询](CNk2.ql)。查询覆盖周边地物，发布文件仅保留用于对照的 26 个面和 33 段道路。两次 Overpass 数据时间为 08:11:48 与 08:12:46 UTC，重新请求可能得到新版本。

```sh
.venv/bin/python -B sources/field/dec_gallery_k/audit.py \
  --merchant /path/to/address.js --branches /path/to/branch --archive /path/to/osm
```

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，地图数据依 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 摘取、简化属性和计算位置。区域编号来自 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 筛选并与其他来源交叉核对。场所旧点及调整见 [Foursquare](../../fsq/NOTICE.txt)、[Overture](../../overture/NOTICE.txt)与[项目署名](../../../NOTICE.txt)。外站保留各自条款，未转发商户表、价格页或联系方式。
