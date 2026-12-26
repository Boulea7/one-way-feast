# 高速服务区的两侧怎么数

2026 年 12 月 26 日 UTC 核对内地 10 处服务区。[复核表](review.csv)建议补入 **13 家肯德基、2 家麦当劳**。其中 10 处用建筑或建筑的一部分作参考，5 处用单侧服务区作参考。宁都东服务区西区仅为排查对照，标作 `hold`。所有坐标均由 OpenStreetMap 面计算，未确认门店入口、当天营业或乘客能否跨区。

## 哪些证据能区分两侧

- **宁都东只取东区。** Windmemories 的 [2023 年室内实拍](https://commons.wikimedia.org/wiki/File:20230207_KFC_restaurant_at_East_Ningdu_Service_Area.jpg)可见肯德基招牌、柜台及就餐区。文件页的相机位置按原值落在[东区](https://www.openstreetmap.org/way/961231617)，镜头朝向约 176°。[菜单页 JYM008](https://drivethruindex.com/restaurants/cn/jx/%E8%B5%A3%E5%B7%9E/kfc-JYM008?lang=en)明确标注东区。相机坐标基准和室内误差未经验证。OSM 未绘出营业楼，另查 [Overture 建筑图层](https://docs.overturemaps.org/examples/overture-tiles/)也未能锁定完整楼面。取东区面质心，距拍摄点 17.3 米，距底表最近肯德基 **116.74 公里**。[西区](https://www.openstreetmap.org/way/961231618)与东区隔着济广高速，没有找到西区独立门店证据。
- **朴里同楼两店。** 晋江食品安全检查表[第 85 页](https://www.jinjiang.gov.cn/xxgk/zfxxgkzl/bmzfxxgk/scjdglj/zfxxgkml/202402/P020240229602016387249.pdf#page=85)和[第 86 页](https://www.jinjiang.gov.cn/xxgk/zfxxgkzl/bmzfxxgk/scjdglj/zfxxgkml/202402/P020240229602016387249.pdf#page=86)分别列出朴里一店、二店的许可证号，对应跨线楼 A、B 区二层。[泉州网](https://www.qzwb.com/gb/content/2024-10/07/content_9076454.htm)确认 A 区为泉州往厦门方向、B 区为厦门往泉州方向，符合 MAI007 与 MAI008 的行驶方向。[泉州晚报 2025 年报道](https://szb.qzwb.com/qzwb/pc/cons/202504/29/content_132444.html)确认二楼设有肯德基，未分别核实两家。旧检查表两店都写晋江，两个菜单页都写南安，无法凭行政区拆分。取[跨线建筑](https://www.openstreetmap.org/way/1481164533)与各侧服务区的交集质心，相距 97.3 米。实际铺位在楼内的分界仍未知。
- **按侧列出的五组店里，另四组缺少逐店证照。** [武当山走访](https://finance.sina.com.cn/stock/wbstock/2026-02-16/doc-inhmyqur7371083.shtml)只明确到银川方向，[湖北日报](https://news.hubeidaily.net/pc/311594.html)确认福银高速孝感服务区引入肯德基。武当山、孝感两组分别有南北独立编号和相应菜单，取各侧服务区面质心。孝感只取 G70，避开另一条高速的同名地标。上饶有[北区招聘](https://m.yupao.com/qiye/208290868.html)及南北两条菜单，取各侧主要建筑，南楼约 95.9% 的面积在服务区面内。安徽清溪有武汉、上海方向的单独菜单，各侧建筑均标有 `amenity=restaurant`。未另计肯悦咖啡。目录和菜单有可能共用上游，地图标注也不能单独证明品牌。
- **双向共用只取一家。** [桂林晚报](https://epaper.guilinlife.com/glwbh5/glwb/20241016/Page10BC.htm)走访确认桂林服务区引进肯德基，两个方向共用商业设施。[重庆高速](https://www.cegc.com.cn/html/1160154899077058560/web/content_1160154899077058560.html)和[大足区政府](https://www.dazu.gov.cn/rsdz/dzly/xing/202411/t20241112_13789291.html)介绍大足石刻服务区为单侧双向互通。后者的品牌依据是 MAF001 目录和菜单。桂林、大足均以综合商业建筑作参考。
- **另一侧列为快捷小站时只取餐厅。** 麦当劳[合肥公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo%26page%3D14?data%5BSearch%5D%5Bcity%5D=%E5%90%88%E8%82%A5%E5%B8%82&page=3)与[东莞公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?locale=114&page=162)可按店名查找。按[礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和[活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)对应新桥北区和黄江往深方向，各取该侧主要建筑。新桥南侧[原待核点](../chinam/review.csv)距北侧参考点 211.2 米，南侧仍暂缓。黄江最近的同品牌输入在所选服务区面外，距参考点 634.0 米。未从旧点推算店址。

## 位置与复核

[证据表](evidence.csv)保存人工选侧、来源链接和标识。[几何表](geometry.csv)的 `site_id` 对应服务区，`building_id` 对应建筑，`road_id` 对应有方向的单向高速主线，均通过几何表的 `source_id` 关联。坐标按经纬度平面质心保留七位小数。朴里以各侧服务区号区分记录，使用楼面交集。其余按所用楼面或单侧服务区编号。表内 `radius_m` 为参考点至所选面最远顶点的球面距离，不能保证真实铺位落在面内。脚本检查单侧区域质心相对主线方向位于右侧，未模拟行车路线。

以 v1.2.0 的 [原站](../../../data/stores.csv)、[增补](../../../data/updates/extra.csv)和[逐站版增补](../../../data/records/extra.csv)共 66,203 站为基准，另查[商场复核表](../../cnmalls/review.csv)及第二批 8 条商场候选。`nearest_km` 为至同品牌基准旧站的最近距离，`input_km` 为至[原始输入](../../../data/inputs/world.csv.gz)同品牌最近点的距离，后者预筛北纬 15–56 度、东经 71–139 度。球半径为 6,371.0088 公里。大间距反映底表缺口，不能据此推断当地实际门店分布。

在仓库根目录运行 `python3 -B sources/field/highway/audit.py`。默认从本地依据重建、逐字节比较复核表，`--write` 可重写该表，`--data` 可指定同版本数据目录。持有原始材料可追加 `--study 第二批商场复核表.csv`，以及 [chinam](../chinam/) 使用的 `--gift`、`--campaign` 与 `--notices` 三项。完整核验另查 8 条商场记录、两期麦当劳名单和 314 组城市公示缓存。网页及人工判读需另查，公示页码随时间变化，以本批缓存的行号和名称摘要为准。

## 来源与许可

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。复用[服务区初筛](../../cnroad/rest.rq)，经 [Overpass](https://overpass-api.de/) 核对并节选道路和面，`osm_time` 是各次数据时点。肯德基编号及名称线索来自[区域目录](../../regional/cn-kfc.csv)，© 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。仅将原两位小数坐标代入 `coarse_km` 作粗筛，坐标系未明。JYM008 只见于菜单，未作粗筛。照片由 Windmemories 按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 发布，此处仅引用文件页。未转载照片、商业地图坐标、菜单明细或证照图片。其余许可见[项目署名](../../../NOTICE.txt)。
