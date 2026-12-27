# 四个原本空白的公示地区，五个麦当劳参考点

[66,415 站复核版](../../../data/revised/)在下列四个地区没有麦当劳编号。[2026 年 12 月 26 日公示](../../cn/disclosures.csv)共列 32 行，其中绵阳 11 行、泸州和遵义各 10 行、阿坝州 1 行。逐条核对后，[本批加入五点](extra.csv)。其余公示行不能直接换算成漏店数。五点均通过[行政区边界](../dec_city/)复查，未落在线上或两个城市的重叠区。

| 餐厅线索 | 公示第 1 页行号 | 礼品卡 / 活动表行号 | 坐标依据 | 至复核版内地最近麦当劳 |
| --- | ---: | ---: | --- | ---: |
| 绵阳兴达 | 1 | 4093 / 4427 | Foursquare 餐厅原点 | 70.36 km |
| 泸州汇通 | 1 | 4086 / 4429 | 汇通百货建筑，半径 24.1 m | 67.81 km |
| 遵义万里路 | 1 | 2073 / 4904 | 星力城建筑，半径 175.4 m | 120.23 km |
| 遵义吾悦 | 5 | 2072 / 5036 | 吾悦广场建筑，半径 148.0 m | 116.55 km |
| 阿坝州九寨沟 | 1 | 无 | Foursquare 餐厅原点 | 200.84 km |

三幢商场的参考位置取自经纬度平面上的建筑质心。半径从表中坐标量到最远外轮廓顶点，无法反映建筑画错、商铺搬迁等风险。两个餐厅原点都曾因资料薄弱被搁置。餐厅点也未实测，尤其绵阳点贴近道路。全部五处均未核实当前营业、楼内通道或入口。

## 如何确定位置

前四家对照麦当劳的 [2022 年礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和 [2023 年活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)。两期地址按[既有规则](../../cnroad/audit.py)规范化后，活动地址在两张表各匹配一行。公示、活动、礼品卡同属一个品牌，可能沿用同一份信息。每条公示链接在 [extra.csv](extra.csv)，[核对表](evidence.csv)列有来源行号、摘要和佐证。

- **绵阳兴达**。品牌写涪城路兴达广场。[茂业公司披露第 87 页](https://static.cninfo.com.cn/finalpage/2022-03-26/1212687174.PDF#page=87)将公园路 1 号和兴达广场联系起来，[2026 年半年报第 20 页](https://static.cninfo.com.cn/finalpage/2026-08-26/1225506474.PDF#page=20)也列出该门牌的兴达店。沿用 [Foursquare 原始输入](../../../data/inputs/world.csv.gz)中末尾为 `e23131` 的旧点。它距[涪城路](https://www.openstreetmap.org/way/481053988)线段约 3 米、[公园路](https://www.openstreetmap.org/way/1565195145)约 44 米、[茂业百货](https://www.openstreetmap.org/node/4739555013)标记约 52 米。另一条标出涪城路门牌的旧点距同一涪城路线段约 366 米，不采用。原餐厅点没有地址，分店归属为推断。
- **泸州汇通**。[商务部网站的泸州消费市场监测](https://cif.mofcom.gov.cn/newsite/html/sichuan/html/282506/2024/10/10/1728528050215.html)列有汇通百货水井沟店。[商场建筑](https://www.openstreetmap.org/way/615095110)距[水井沟商业步行街](https://www.openstreetmap.org/way/615095078)约 11 米。原始输入中最近的同品牌点距质心约 432 米，未作为第二家收入。
- **遵义万里路**。两期地址均写星力城 A 座。[A 馆区位](https://fangjia.fang.com/zunyi/process/3310136640.htm)指向万里路与洗花路口东北。[北栋](https://www.openstreetmap.org/way/442640874)位于该侧，距洗花路约 16 米，[南栋](https://www.openstreetmap.org/way/442640881)距同一路段约 295 米。两栋都临万里路。[考点交通表转载](https://gz.huatu.com/2022/0705/1695688.html)也将 A 馆与洗花桥站联系起来，但该页后文的学校地址与表格有出入，未用学校位置定点。A 座和 A 馆按同一地点处理，商场面狭长，位置误差可能较大。
- **遵义吾悦**。礼品卡与公示用吾悦，活动表用吾悦广场。两份品牌地址都写“青大道”，可能漏了“共”。[遵义人大公交报道](https://renda.yantai.gov.cn/art/2025/6/25/art_106918_4669.html)提到红花岗区吾悦广场站和共青大道片区。[同名商场](https://www.openstreetmap.org/way/1568846270)距[共青大道](https://www.openstreetmap.org/way/539987550)约 38 米。未单独确认品牌地址中的嵩山路口。
- **阿坝州九寨沟**。本例没有使用历史名单。2026 年 12 月 27 日单独核对[阿坝州唯一公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E9%98%BF%E5%9D%9D%E8%97%8F%E6%97%8F%E7%BE%8C%E6%97%8F%E8%87%AA%E6%B2%BB%E5%B7%9E)的食品经营许可，经营场所指向彭丰村智选假日酒店一层。仅核商业地址，不保存或转载证照。[洲际酒店官网](https://www.ihg.com/holidayinnexpress/hotels/cn/zh/jiuzhaigou/jihha/hoteldetail/directions)将酒店列在漳扎镇彭丰村。餐厅原点距[酒店建筑](https://www.openstreetmap.org/way/1228564816)约 20 米，保留在建筑面外的原点，未移入酒店。

[地物摘录](geometry.csv)另留八处用地作对照。绵阳、泸州、遂宁的三处万达广场只有用地标记，泸州佳乐金街内有多幢楼，万福大都汇跨两个地块，遵义常青藤有两块住宅用地。均没有用地块中心代替餐厅。

## 离线复查

在仓库根目录运行，按需使用已有缓存。默认检查地物、店名摘要、原点归组、邻近关系、最近距离和输出表。可选品牌缓存复核公示排序、网站目录摘要及历史表行，边界缓存检查五点是否各自只落入一个目标地区。网页中的商业地址、别名及公示中的许可内容需要人工复核。程序不请求网络。

```sh
python3 sources/field/dec_west/audit.py
python3 sources/field/dec_west/audit.py --cache /path/to/one-way-feast-cache --boundaries /path/to/dec_city-cache
```

品牌缓存需含 `cn/card.html`、`fields/chinam/campaign.html`、`field/cn-public/`。边界缓存沿用 [dec_city](../dec_city/) 的分段文件。两个参数独立可选。加 `--write` 按 [cases.csv](cases.csv) 与地物摘录重建本目录的两张输出表。

- 行号从 1 起，不含表头。`notice_path_sha256` 核对公示链接中的单一数字目录，不作门店编号。`review_id` 追溯原待核编号或建筑编号。
- `nearest_km` 比复核版，`input_km` 比原始输入，均限内地同品牌，按半径 6,371.0088 公里的球体计算。`point_to_anchor_m` 与 `site_to_street_m` 按局部平面近似，后者从餐厅原点或商场建筑面量到指定路段。
- 2026 年 12 月 27 日先用 QLever 的 OSM Planet 查询[商场名称](name.rq)与[其他名称](variants.rq)，再用 Overpass 检查[商场和道路](malls.ql)、[绵阳地标](anchors.ql)、[九寨沟酒店](inn.ql)。[快照](snapshot.json)记录查询及完整响应摘要。地物只保留核查所需的 OpenStreetMap 几何和属性，未使用商业地图坐标。

地物 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，采用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。餐厅原点 © 2026 Foursquare Labs, Inc.，见 [Foursquare OS Places 与 Apache 2.0](../../fsq/README.md)及[项目声明](../../../NOTICE.txt)。
