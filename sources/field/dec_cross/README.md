# 珠海、深圳的 8 条跨境标注复核

按 v1.8.1 的 66,718 站单独回放，本批净增两站，麦当劳和肯德基各一站。四个原标澳门的站点改归珠海，编号、经纬度原样保留。原标香港、此前未进入路线的两条地图记录补入深圳。两条旧 Foursquare 记录暂缓。**口岸通行条件、现时营业和店铺入口均未实查。**

## 逐项判断

|案号|处置|依据及限制|
|---|---|---|
|1、2|改归珠海|两处麦当劳点相距约 240 米，分别在口岸天地 B 区、A 区内。[公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E7%8F%A0%E6%B5%B7%E5%B8%82&page=4)第 10 行明列 B 区**快捷小站**。第 9 行中心街餐厅与 A 区的对应为推定，公示未写 A 区。|
|3|改归珠海|肯德基点在十字门华发商都二期与四季广场 17 栋的重叠范围内。区域表 FAE001 为华发十字门餐厅，FAE801 为肯悦咖啡，后者不另计。|
|4|改归珠海|麦当劳点在横琴口岸和琴鸣广场内。两期地址均写横琴口岸 AB105-106，现铺号待核。|
|5|补入深圳|[名骏豪庭](https://drivethruindex.com/restaurants/cn/gd/%E6%B7%B1%E5%9C%B3/kfc-SZ1298)与[新莲塘](https://drivethruindex.com/restaurants/cn/gd/%E6%B7%B1%E5%9C%B3/kfc-SZ1075)共用粗坐标。前者在罗沙路南名骏豪庭，后者地址写聚福路金色年华家园。补入名骏豪庭地块内的肯德基点。最近旧站约 312 米，在盒马里·岁宝楼内，距金色年华家园轮廓约 57 米，未据此认定该旧站就是新莲塘。|
|6|补入深圳|[深圳初筛第 8 项](../dec_szm/review.csv)因裙楼轮廓不明暂缓。本次核到瀚海东岸地块内的麦当劳餐饮节点，距沙盐路约 46 米，距最近同牌旧站约 955 米。两期名单的 122、201 铺合计一家，使用地图节点。|
|7|暂缓|口岸天地 A 区的旧肯德基记录离麦当劳点仅约 7 米，记录陈旧或缺日期。缺少该店近期独立佐证，不能凭距离认定两者冲突或已换牌。|
|8|暂缓|旧麦当劳记录在横琴中央汇内，原地址缺失。公示及两期名单可查宝兴路餐厅，尚无法将宝兴路 67 号与旧点对应。|

## 证据和复验

- [review.csv](review.csv) 保留原编号。案 1–4 从 `sources.field.base181.stops()` 复原，案 5–8 对照 [原暂缓记录](../../../data/review.csv.gz)。[checks.csv](checks.csv) 列出旧市场、入选编号、原点距市界和地图节点的距离，以及同品牌最近旧站（编辑排除自身），单位米。市界距离按经纬度平面求最近点后取球面距离，仅供辨址。
- [places.geojson](places.geojson) 含 7 个节点、13 条 way 及两个裁剪市界。地物来自 [OpenStreetMap France 中国提取](https://download.openstreetmap.fr/extracts/asia/china.osm.pbf) 2026-12-29 版，文件 SHA-256 为 `59f9b8c4e4456f830a64fc8a02ef7ba8afed4a5c218f1b66c001aee384dc4924`。市界来自 [Overture Maps 2026-12-16.0](../dec_city/segments.json) 的 OSM 陆地面，同市各原点经纬方向各向外扩 0.01° 的窗口合并后裁剪。© OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)。市界用于地图分组，不判断通关区域。
- [公示索引](../../cn/notice-lookup.csv) 按 2026-12-26 快照定位，页和行从 1 起算，店名原文做 UTF-8 SHA-256。只为入选的 4 个麦当劳点导出 [evidence.csv](evidence.csv)。[documents.csv](documents.csv) 中 2022、2023 分别对应[礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和[活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)，跳过表头从 1 起算，摘要取店名、换行、地址。branch 行摘要取分店页的 streetAddress。肯德基[区域表](../../regional/cn-kfc.csv)源自 [BizLocationDB](https://bizlocationdb.com/locations/kfc)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)），仅以店名和编号辅助辨别，坐标取地图点或沿用原值。
- 项目根目录运行 `python -m sources.field.dec_cross.audit`，离线核对输入摘要、原始站表、餐饮点及所在轮廓、裁剪市界、公示和四份输出。加 `--write` 重建输出。合并时先应用 [remove.csv](remove.csv) 的 4 条配对编辑，再应用 [extra.csv](extra.csv) 的 4 条编辑和 2 条新增。
- 可选参数均指向已有缓存，不下载。`--boundaries` 使用 [dec_city](../dec_city/) 的 Parquet 分段复查完整市界和裁剪结果。`--locations` 读取 border-map.json 及 branch/SZ1298.html、branch/SZ1075.html。`--notices` 使用公示摘要 JSON。`--mcd` 读取 cn/card.html 及 fields/chinam/campaign.html。
