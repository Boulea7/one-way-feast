# 被国界和水面筛掉的 65 条记录

冻结的 [原始来源](../../../data/inputs/) 中，有 65 条 All The Places 品牌定位器记录没有分配编号。其中 53 条与地图粗分国家冲突，12 条未落在陆地多边形内。[逐行复核](review.csv)把这些记录都列了出来。

| 结果 | 行数 | 如何计入 |
| --- | ---: | --- |
| `add` | 33 | 补入 27 家麦当劳、6 家肯德基，均标记待核 |
| `keep` | 29 | 已有对应门店，不重复计数 |
| `edit` | 2 | 卢森堡两处旧站，保留编号和坐标，修正资料 |
| `linked` | 1 | Paderno Dugnano 转交[意大利店号表](../dec_italia/) 2196 处理 |

33 家新增分布在 12 个市场。其中 31 家来自国别冲突，2 家来自落水筛查。25 个是来源中的餐厅参考点，6 个能核对到楼体，还有 2 个只按街区计。点落在楼体内也不能据此推出店面在第几层、入口在哪或是否营业。

## 怎么判

- **经纬度颠倒**。第 1692 行原坐标是北纬 32.2605977、东经 30.5770422。互换后落在埃及 Ismailia。[品牌目录](https://mcdonalds.eg/mccafe)列出 Temsah Lake 旁的 Carrefour，[另一份地址](https://restaurantguru.com/McDonalds-Ismailia-2)给出 H7G6+Q6W。按当地所在的 1° 网格补全短码，中心距调换后的点约 6 米。没有把所有落水点批量调换。
- **边界细节**。[印度两店](india.csv)各有品牌门牌和第二份坐标记录。地理资料可能同源。按当地经纬度比例投影到切平面，Jaigaon 和 Karimganj 的点分别距所选国界线约 261、832 米。通往不丹参照物的线段穿过国界，通往 Karimganj 参照物的线段未穿过。行政区、城镇和道路只作交叉检查。
- **不能只挑最近的点**。第 25330 行对应科威特 Gate Mall 的旧站，证据落在另一条记录上。第 30874 行对照[巴拿马品牌页](https://www.mcdonalds.com.pa/restaurantes/panama/frontera-p69)和[政府登记](https://www.panamaemprende.gob.pa/pdf-certificado/996407/2#page=1)，按巴拿马一侧的 City Mall 收录。FSQ 的国家和省份自相矛盾，保留疑点。
- **参考点优先级**。第 20215、27132、36841 行采用对应餐厅的地图楼体点。马来西亚第 13200、26641 行改用可与另一份记录相互核对的坐标。第 11475、33391 行保留原站坐标，分别订正 Bertrange 的名称及 Remich 的国别。

## 复验与范围

[inputs.csv](inputs.csv) 的 `world` 和 [review.csv](review.csv) 的 `row` 从原表第 2 行起计。`ref` 为来源携带的店号，缺失时留空。`nearest`、`distance_m` 按原坐标对前七批合入后的 67,166 站计算。`point` 指向最后采用的来源行，`swap` 表示经纬度互换。`id` 是最终编号，转交其他表的行在这里留空。`review.csv` 每行附有来源。

[areas.csv](areas.csv) 记录 [Overpass 包含查询](regions.ql)返回的行政区代码和关系编号，`R` 表示复查位置。[地图摘录](places.geojson) 和 [对象查询](places.ql) 包含本次复核采用的街道、参考点和建筑。2026 年 12 月 31 日 UTC 分次查询，地图内容会变化，离线复验使用随附快照。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。

从仓库根目录运行。第二条还会对照原始压缩表，逐行验证来源及 65 条记录的筛选范围。

```sh
python sources/field/dec_coast/audit.py
python sources/field/dec_coast/audit.py --archive
```
