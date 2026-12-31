# v1.7.0 门店复核 · 同一枚图钉，几家餐厅？

曼谷暹罗百丽宫的麦当劳目录给出三个店号，三枚图钉落在同一点。把它们合并会漏掉五楼影院店，全部计入又可能重复计算首层店。我们保留两站，并把判断依据写进[二次复核表](secondary.csv)。

**本批新增 183 站，修正 8 站的位置，暂停纳入 84 个历史编号，净增 99 站。** 对照基准为 [v1.6.1 的 66,503 站](https://github.com/Boulea7/one-way-feast/blob/6285bdf87a368666c3266bb0b06e26e12294ba9f/data/fieldcheck/stops.csv)。下表只计算本目录的变化，后续[内地商场复核](../dec_venues/)净增 21 站，v1.7.0 合计 66,623 站。v1.7.1 又经[历史门牌复核](../dec_recheck/)补入 17 站，合计 66,640 站。v1.8.0 又在巴西、印度和中国内地新增 81 站，合计 66,721 站。v1.8.1 经[墨西哥核查](../dec_mexico/)净减 3 站，现为 66,718 站，见[补漏版点表](../../../data/fieldcheck/stops.csv)。

| 品牌 | 原编号 | 新增 | 原编号移位 | 暂缓 | 本批结束时 |
|---|---:|---:|---:|---:|---:|
| 肯德基 | 24,568 | 136 | 7 | 84 | 24,620 |
| 麦当劳 | 41,935 | 47 | 1 | 0 | 41,982 |
| 合计 | 66,503 | 183 | 8 | 84 | 66,602 |

[增补表](extra.csv)有 191 行，[移出表](remove.csv)有 92 行。8 个 `move` 编号在两张表都出现，先移出旧坐标再写入新坐标。只有 `add` 增加站数，只有 `omit` 减少站数。

## 从 3,339 行目录到 183 站

2026 年 12 月 27 日（UTC），从 [19 份肯德基和 7 份麦当劳地区官网目录](directories.csv)的公开网页中提取分店记录。范围限于当日页面内嵌的名单。网页可能滞后、只覆盖部分服务方式或把不同柜台分列，不能由此推断全球在营数。

1. **先找距离较远的点。** [原始标记](markers.csv)中有 3,199 行可直接比较。按品牌去旧点表找最近点，以球面距离复算。[首轮结果](screen.csv)中，2,962 行在 500 米以内（含），只表示附近有同品牌旧点。超过 500 米的 237 行（肯德基 191、麦当劳 46）逐行查门牌、商场或其他资料，新增 **160** 站、移位 8 站、暂缓 69 行。
2. **再找共用坐标或争用同一个旧点的门店。** 首轮另有 140 行未直接比距离，包括未启用或非开放状态 53、暂时关闭 9、同目录共坐标 51、无可用坐标 14、营业信息不明 11、占位记录 2。除波多黎各外，共坐标、无坐标及营业信息不明共 74 行。再加上首轮近邻中指向同一旧点的 24 对共 48 行，[二次复核](secondary.csv)共 122 行。63 行分别对应旧编号，16 行按别名处理，27 行暂缓，新增 **16** 站（近邻 10、共坐标 4、营业信息不明 2）。
3. **回查被海岸线筛掉的原始记录。** 在恢复的 14 个地点中，7 站已包含在首轮的 160 站里。另有 **7** 站来自独立核实的旧输入。新增合计为 160 + 16 + 7 = **183**。

[逐店判断](review.csv)共 261 行，包含首轮远点 237 行、二次复核新增 16 行、与 `CY20` 成对核查的暂缓项 `CY21`，以及独立补回的 7 行。不要再把整张二次复核表加到这个数字上。可用 `key` 连接各表，在增补表查 `review_id` 时加上 `stores-` 前缀。

## 近到什么程度还要分开？

[距离复算表](checks.csv)同时给出采用点距同品牌旧点、同批其他采用点的最近距离，以及移动旧址的实际距离。最终采用的 191 个点中，距同品牌旧点不超过 120 米的有三例。下表的距离相对于旧点，可能与两个官网图钉之间的距离不同。

| 新记录 | 至旧点 | 依据 |
|---|---:|---|
| 曼谷 `mcd-TH261` | 0 米 | [品牌开业公告](https://www.mcdonalds.co.th/news/6882f73dba9df840dd04ab33?lang=th)列出五楼影院店，[商场目录](https://www.siamparagon.co.th/directory?category=dine)列首层店。`mcd-TH231` 对应首层旧站，`mcd-TH52` 暂作首层别名。五楼另计，标记 `shared_pin`，路线未计楼层间距离。 |
| 墨西哥城 `MX430` | 48.231 米 | [Forum Buenavista](https://kfc.com.mx/stores/kfc-forum-buenavista) 与[二店](https://kfc.com.mx/stores/kfc-forum-buenavista-ii)官网标记只差约 4 米。[350 店](https://lasempresas.com.mx/suc-kfc-350-forum-buenavista/)在 N2-10，[389 店](https://lasempresas.com.mx/suc-kfc-389-forum-buenavista/)在 N2-02。旧点只有商场门牌，暂配首店。 |
| 比什凯克 `KG1019` | 59.803 米 | [Dordoi Plaza 餐饮名录](https://dordoiplaza.kg/foodcort)列有肯德基。旧点更接近街对面的儿童世界店 `KG08`，与后者[品牌标记](https://www.kfc.kg/en/stores)相距约 20 米，另有[承建方资料](https://www.proma.kg/)佐证。 |

共坐标也可能源于定位错误。塞浦路斯 [Coral Bay 和 Xylofagou](https://www.kfc.com.cy/en/contact-us) 共用一个图钉。前者 `CY20` 改用与[配送地址](https://wolt.com/en/cyp/paphos/restaurant/kfc-coral-bay)相符的 Foursquare 场所点，后者 `CY21` 有[门牌](https://wolt.com/en/cyp/ammochostos/restaurant/kfc-xylofagou)，但图钉偏离所在镇逾百公里，暂缓纳入。

采用点有 170 个地点级、18 个街区级和 3 个建筑级。部分使用[地图地物](footprints.geojson)作参照，面状地物只采用落在轮廓内的面积质心。`radius_m` 为至最远顶点的球面距离向上取整至米，不表示柜台位置。印度尼西亚 `mcd-ID212` 和 `mcd-ID220` 有独立地址资料，但页面未明确开放情况，保留 `hours_unclear`。

## 旧海岸线外的 84 条输入

[海岸复核表](coast.csv)逐条对应[原始裁决表](../../../data/lineage.csv.gz)中标记为 `off_land` 的输入。14 行 `restore` 各代表一家，31 行 `match` 为这 14 家提供旁证，39 行 `hold` 继续暂缓。每行已关联记录与目标同品牌、相距不超过 250 米。

- 菲律宾长滩岛有[麦当劳](https://www.mcdonalds.com.ph/store-locator)主路店 535 和海滨店 1031，[当地指南](https://www.boracaytravelapp.com/food_detail.asp?seq=107)可交叉核对。[肯德基](https://www.kfc.com.ph/stores/kfc-boracay)在半岛酒店一层。[岛图](map/)中两段球面连线约 347 米和 100 米。三站均已计入首轮。
- 青岛 `X58` 由[餐厅地址](https://www.trip.com/restaurant/china/qingdao/detail/restaurant-30991295/)与[原始地图点](https://www.openstreetmap.org/node/5177614322)交叉核对。法赫德国王大桥两侧的 `X41`、`X45` 各有独立建筑，位于边检区域，标记 `access_unknown`，不能保证旅客可进入。
- 马来西亚邦咯岛 `X56` 的[商户目录](https://www.malay.business/en-MY/kfc_1353Q)标明自 2019 年 9 月 25 日起关店。未找到重开证据，保留在暂缓表中。

## 另有 84 个波多黎各肯德基旧编号暂缓

这批编号与海岸复核的 84 条输入是两组独立数据。[波多黎各官网](https://www.kfcpuertorico.com/es/store-locator)仍列 81 行，其中 73 行有近邻，6 行远点均暂缓，`PR22` 和 `PR41` 共用坐标。网站上的记录和旧编号不能逐行等同。

[百胜三季报工作簿](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)的 `Unit Summary Division & Market` 表第 125 行单列波多黎各。9 月 30 日，自营 0 家，特许经营及授权 83 家，合计 83 家（D125–F125）。12 月底地图与季报的差额为 −83，不能据此推定漏掉了 83 家门店。

[当地报道](https://www.primerahora.com/noticias/consumo/notas/kfc-cierra-todos-sus-restaurantes-en-puerto-rico/)记载 2026 年 11 月 2 日全岛停业，[劳工部门公告](https://www.trabajo.pr.gov/docs/Prensa/2026-11-04%20Secretaria%20del%20Trabajo%20exhorta%20a%20empleados%20afectados%20por%20cierre%20de%20KFC%2C%20Taco%20Bell%20y%20Pizza%20Hut%20a%20reclamar%20sus%20derechos%20y%20solicitar%20beneficios%20disponibles.pdf#page=1)确认员工受影响。12 月 30 日，[法院批准了部分资产出售协议](https://www.elnuevodia.com/english/business/story/bankruptcy-court-approves-the-partial-sale-of-encanto-restaurants/)。[法院案卷索引](https://www.inforuptcy.com/browse-filings/puerto-rico-bankruptcy-court/3%3A26-bk-05345/bankruptcy-case-encanto-restaurants-inc)第 514 项记录了出售许可，未列出复业门店。截至 12 月 31 日，仍未找到逐店恢复营业的证据。[暂停规则](suspension.csv)仅针对旧表中地区为 `PR`、品牌为 `kfc` 的记录。保留编号供复业后逐店核查，未改动当地麦当劳。

## 离线复算

按 [requirements.txt](../../../requirements.txt) 配置环境后，在仓库根目录运行。第一条从影片点表和此前增量还原 v1.6.1，验证基准指纹、目录和证据关联，重算距离并核对四张派生表。第二条核对各批合并后的变更。两条命令默认均不联网、不改数据。

```sh
.venv/bin/python -B sources/field/dec_stores/audit.py
.venv/bin/python -B tools/field_sources.py
```

如持有当日 26 份原始 HTML，将文件按 `market` 小写加 `.html` 命名，例如 `cache/mx.html`、`cache/mcd-ph.html`，再执行以下命令。

```sh
.venv/bin/python -B sources/field/dec_stores/audit.py --pages cache
```

[提取脚本](locators.py)按目录内编号排序后，对市场、编号、名称、地址、经纬度、分店网址片段和状态生成 SHA-256。[目录表](directories.csv)记录这一整理后摘要，网页其他内容未计入。完整网页不随包发布，日后访问可能得到不同结果。离线复算可验证已存材料的一致性，不能代替对营业状态的实时调查。

地物与地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。衍生数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。其他输入来源及署名见 [NOTICE.txt](../../../NOTICE.txt)。品牌、商场与第三方网页各自保留权利及使用条款，本项目独立整理，未获品牌背书。
