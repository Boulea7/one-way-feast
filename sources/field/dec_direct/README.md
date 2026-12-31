# 内地地图直接标注的 23 条线索

对照 1.8.1 的 66,718 站，补入麦当劳 2 站、肯德基 4 站，暂缓 16 条，另 1 条由[跨境复核](../dec_cross/)处理。案号沿用原筛选表从 0 起的行号，未收录港澳、境外及边境外溢项。**六站均标记为待核。** 五个地图节点的业态写作咖啡馆，按下列正餐餐厅证据每处计一家。当前营业、公众准入、入口和铺位均未现场核实。

|案号|补入地点|依据与限制|
|---|---|---|
|1|三亚天涯小镇|区域表列 SYA054 餐厅，分店页写马岭街，页面位置距品牌点约 30 米。点距天涯小镇游客服务中心约 130 米。|
|2|北京马驹桥得来速|北京公示第 14 页第 5 行与 2023 年名单第 2215 行同名。地图标有麦当劳建筑，距旧马驹桥记录约 41 米，取楼体质心。|
|5|佛山河滨路|GZH462 的分店页位置相距约 24 米，两份历史表均指向新乐从家具城，地图另标汉堡。风度广场 GZ4182 页面位置相距约 658 米。肯悦咖啡 GZ6827 不另计。地图点最后修改于 2019 年。|
|6|长春重庆路活力城|[商场复核](../dec_sites/review.csv)第 84 案转交此处。长春公示第 3 页第 3 行、活动表第 3730 行均指向重庆路活力城。节点在商场内且街名相符。|
|9|满洲里新北方|SHY188 餐厅与肯悦咖啡 SY5809 各有编号。商户表列北五道街北方市场一层，地图点距五道街约 25 米、距北方市场标记约 33 米。缺少该店的分店页，正餐与咖啡柜台位置可能不同。|
|16|长春大经路|点在长春华联内，距大经路约 13 米。两份历史表均写 96 号，SHY180 分店页位置相距约 87 米。相邻粗格的 SY1113 在重庆路 618 号亚泰富苑，楼体相距本点约 656 米。|

[逐案结论](review.csv)中，10 号中苏路缺第二家正餐店的独立依据，11 号同济大学校内点标为私有，13 号亚运城广场与既有亚运商业街点不同，缺匹配商户。38 号善缘街的历史地址与旧站相同，尽管位置相差约 504 米，仍保留原站待查。48 号瀚海东岸由跨境复核第 6 案补入。其余暂缓原因包括名称冲突、停用、非餐厅、地址不符和只标运营者。

## 数据与核验

- [地图摘录](places.geojson)保存 47 个地物的版本、时间、部分标签和几何。源自 [OpenStreetMap France 中国提取](https://download.openstreetmap.fr/extracts/asia/china.osm.pbf)，数据时间为 2026-12-29 00:31:38 UTC，文件摘要见 GeoJSON。© OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)。路线坐标只取地图节点或楼体质心，保留七位小数。马驹桥的 13 米是中心到最远顶点的球面距离向上取整，不代表测量误差。
- [公示索引](../../cn/notice-lookup.csv)采用 2026-12-26 快照。页、行均从 1 起算，店名原文作 UTF-8 SHA-256。[肯德基区域表](../../regional/cn-kfc.csv)源自 © 2026 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，使用已分类的餐厅和咖啡编号辨别门店。分店页来源为 [Drive Thru Index](https://drivethruindex.com/)，仅辅助核对地址和位置。页面坐标参考系未明，间距只供对照。
- [17 条凭据](documents.csv)含原网址和 SHA-256。23 为[麦当劳活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)表头后从 1 起算的行号，摘要取店名、换行和地址。cm 为[商户兑换名单](https://api.jifenfu.net/cmpay/web/common_kfc_address.html)引用的 [address.js](https://api.jifenfu.net/cmpay/web/js/address.js) 行号与行内序号，均从 1 起算，摘要取原条目。yd 为[肯德基门店清单](https://www.yidianlife.com/kfc.html)首列编号，摘要取清理后前五列用换行连接的文本。branch 后接编号，摘要取页面 streetAddress。对照店、暂缓项也留凭据，不能据此认定同店。
- [核对结果](checks.csv)的 nearest、second 取全球基线同品牌最近两站。offset_m 以[旧暂缓记录](../../../data/review.csv.gz)为参照。sites_m 按 review 中 sites 顺序给出节点或楼心至地物的距离，先在经纬平面求最近点再取球面距离，单位米。另查 20 公里内同牌旧站的地址及名称关键词，并对照 dec_cross、dec_szm、dec_sites、dec_planet 和 dec_binjiang 的新增、编辑、入选公示及商户编号。分隔距离无法排除异名或错位重记。

项目根目录运行 `python -m sources.field.dec_direct.audit`，离线检查三份输入摘要、地图关系、目录、公示、基线和相邻批次，并逐字节复核 checks.csv、extra.csv 及 evidence.csv。加 `--write` 重建三份输出。extra.csv 只有新增，evidence.csv 仅关联两条入选的麦当劳公示。

可选参数均使用本地档案，不下载。`--archive` 指向含 cn/card.html 和 fields/chinam/campaign.html 的目录，`--notices` 指向公示缓存，`--cmpay` 与 `--yidian` 分别指定 address.js 和 HTML 文件，`--pages` 指向以分店编号命名的 HTML 目录，`--pbf` 指定同版中国提取文件。大文件和分店网页不随包分发。
