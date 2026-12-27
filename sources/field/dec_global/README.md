# 同一商场算几家

[16 个补点](cases.csv)里有 15 家肯德基与 1 家麦当劳。位置分别取 6 个餐厅参考点、6 栋建筑和 4 个地块或地址参考点。另查了 [11 个旧编号](actions.csv)，其中 2 个与别的编号合并，8 个暂时排除，1 个只改资料。判断基于 2026 年 12 月 27 日 UTC 能核对到的公开记录，不能保证当天营业。

## 从两张菜单到一座商场

- **斯里兰卡科伦坡。** [Havelock City Mall 店](https://www.ubereats.com/lk/store/kfc-havelock-city-mall/gDAOdqSoWe-bU2f5TqkOOg)和 [Maya Avenue 店](https://www.ubereats.com/lk/store/kfc-maya-avenue/ZngLsYhVTMSpy33lMJIdIw)各有订餐页，另有[工程公司项目表](https://demep.lk/projects)和 [137 号餐厅点](https://www.openstreetmap.org/node/10243861791)。商场中心到已有餐厅约 495 米，两处均保留。旧候选 `k-4c5570cabb91d` 偏离商场中心约 771 米，未用于定位或追加一站。
- **菲律宾圣马特奥。** 两点相隔 617 米，地址都含 229 和 General Luna。[品牌目录](https://www.kfc.com.ph/stores/kfc-san-mateo)确认了这一个门牌。到[对应街道](https://www.openstreetmap.org/way/60614343)的最短距离分别约 16 米和 576 米。保留前者，后者用 `same_as` 指向它。另有一条 Kambal Road 的来源把缩写写作 Krispy Fried Chicken，暂时移出。
- **尼泊尔加德满都。** 同一 [Maharajgunj 商场轮廓](https://www.openstreetmap.org/way/208843923)内有两个点。[2022 年](https://epaper.ekantipur.com/kantipur/download/2022-06-06#page=3)和 [2023 年](https://epaper.ekantipur.com/kathmandupost/download/2023-09-11#page=3)的品牌广告均只列一个商场店，两年联系方式相同。保留另有具名餐厅记录的一点。[当地报道](https://kathmandupost.com/money/2018/09/03/kathmandu-restaurants-employ-robot-waiters)确认另一个商场内的 KKFC 是当地品牌，移出 `k-19af0012667cc`。
- **加拿大多伦多。** [联合车站 224 号](https://torontounion.ca/locations/mccafe/)与 [472 号](https://www.mcdonalds.com/ca/en-ca/location/toronto/mcdonald-s---union-station/mcdonald-s---union-station-65-front-street-west-union-eatery-cru-472/40569.html)相距不到 28 米。按[品牌公告](https://corporate.mcdonalds.com/corpmcd/our-stories/article/Canada-New-Cafe.html)，前者为独立麦咖啡。延续[独立咖啡柜台单列的口径](../../atp/)，只保留后者。蒙特利尔机场也暂时移出一个独立 McCafé 编号。土耳其伊兹密尔的咖啡柜台和餐厅共用坐标，按[品牌名录第 2 页](https://www.mcdonalds.com.tr/Files/Kampanyalar/guncel/02869397-8fe4-4cc2-8309-41280ed860e9-surpriz-oyuncak-210926.pdf#page=2)订正为餐厅，沿用原路线编号。

## 有店名却没有可靠的落点

[尼泊尔自提页](https://kfc.com.np/page/outlets)列出 11 项，包含代表整个城市的选项。Itahari 的参考点落在具名商场建筑内，与品牌广告一致。Nepalgunj 有品牌广告和[商场资料](https://bbsm.com.np/stores/nepalgunj)，商场列出的面积超过 16,000 平方米，[同名地图轮廓](https://www.openstreetmap.org/way/558533248)却只有约 145 平方米，楼层标为零。自提页参考位置又相距约 1.7 公里。该点暂缓。Biratnagar、Damak、Birtamode 和 Birgunj 也未采用自提页点位。[运营商公告](https://np.linkedin.com/company/devyani-international-nepal-pvt-ltd)可用于跟进迁址和新店。

[印度麦当劳门店表](https://mcdindia.com/landing-page/)将 Guwahati 的 Beekay Tower 与 NewsLive 分列。旧站位于 G.S. Road，保留原记录，另加具名的 Beekay Tower。阿萨姆邦另外三个地点在[同一笔制图编辑](https://www.openstreetmap.org/changeset/176050650)中取得相同品牌标签，三栋楼相距约 50 至 125 米，均无门牌与分店号。半径 3.5 公里内检出的 7 段道路中，最近的道路距三点分别约 1.58、1.62 和 1.69 公里。道路稀疏也可能源于地图缺漏。这三条保留在历史表与待核记录中，不据此判断店铺关停或彼此重复。

## 复算

```sh
python3 -B sources/field/dec_global/audit.py
```

脚本从仓库根目录读取 [复核版](../../../data/revised/)、[原始候选与归组](../../../data/)和本目录的 [地图摘录](geometry.json)。对照 [extra.csv](extra.csv)、[remove.csv](remove.csv) 和 [evidence.csv](evidence.csv)。只有 `--write` 会重建三张表。脚本重算点位和距离，网页、分店名与门牌的取舍由人工复核，出处保留在两张输入表里。

- `prior_id` 记录先前未入选的候选，`offset_km` 是本次位置距候选的球面距离。`nearby_id` 取改动前最近的同品牌编号，含本版移出的点。
- `features`、`versions`、`distances_m` 顺序一一对应，最后一列为参考点到各个地图几何的近似平面距离。面内距离为零。建筑或地块半径为中心至最远轮廓顶点的球面距离向上取整，不代表定位精度。地址节点没有半径。
- 复查源图可使用 [跨市场](world-final.ql)、[加德满都](np-more.ql)、[圣马特奥道路](san-roads.ql)、[Kambal Road](san-mateo.ql) 四份带时间的 Overpass 请求。地图摘录只保留必要几何和标签。坐标为 WGS84，经度在前。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。其他坐标来源包括 FSQ、Overture 和 All The Places，见[来源与许可](../../../NOTICE.txt)。外部订餐、新闻与品牌页面仅用来核实个案。
