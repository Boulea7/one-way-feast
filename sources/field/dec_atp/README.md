# 12 月中旬定位器增量

首轮在 19 个国家或地区建议补入 **45 站**，其中麦当劳 17 站、肯德基 28 站。[逐店复核](review.csv)保留原始编号、原始坐标、建议坐标、与[复核版](../../../data/revised/stops.csv)同品牌最近点的距离，以及核对链接。资料核查于 2026-12-27 UTC。只对比这份固定基线，未确认实时营业、堂食、公众通行或精确入口。

## 五处容易误读的位置

| 地点 | 与复核版最近同品牌点的球面距离 | 处理依据 |
| --- | ---: | --- |
| 阿根廷 Comodoro Rivadavia | 609.93 km | [运营商开业公告](https://arcosdoradosdigital.com/arg/llegamos-a-comodoro-rivadavia-con-nuestro-restaurante-no239/)确认丘布特省首店，门牌 1450，与定位器吻合。沿用定位器点，距 [Costanera Shopping 范围](https://www.openstreetmap.org/way/1346873829)约 13 米。 |
| 巴西 Rio Branco | 457.01 km | [商场餐饮目录](https://www.viaverdeshopping.com.br/gastronomia/mcdonalds)和[当地开业报道](https://www.vozdonorte.com.br/mcdonalds-inaugura-sua-primeira-unidade-no-acre-e-gera-50-empregos-em-rio-branco/)确认 Via Verde Shopping 的麦当劳。原点在[商场建筑](https://www.openstreetmap.org/way/412778544)外约 2,046 米，改用建筑轮廓的经纬度平面质心。质心到最远顶点约 144 米。这是建筑尺度，不能推定柜台位置。 |
| 安道尔 El Pas de la Casa | 79.48 km | 西班牙定位器写 ES。[肯德基伊比利亚公告](https://es.linkedin.com/posts/kfc-espa%C3%B1a-y-portugal_kfc-llega-a-andorra-hemos-abierto-activity-7538576897056636929-37Z6)及[当地报道](https://www.aldia.cat/andorra/noticia-kfc-impulsa-seva-expansio-internacional-amb-desembarcament-andorra-20261215120856.html)确认安道尔公国首店。点距[同名街道](https://www.openstreetmap.org/way/781529912)约 11 米，实际属地记 AD。百胜 2026 年三季度表未单列，早于 12 月开店。麦当劳将 AD 计入 ES 的[披露口径](../../brand/)不适用于肯德基。 |
| 哥斯达黎加 Jacó | 43.51 km | [运营商](https://arcosdoradosdigital.com/cr/mcdonalds-fortalece-su-presencia-en-puntarenas-con-la-apertura-de-su-restaurante-en-jaco/)确认新店，定位器点在 [McDonald’s Garabito](https://www.openstreetmap.org/way/1576430728) 内。 |
| 秘鲁 Lima | 5.34 km | 原始纬度约 −77°、经度约 −12°，落在南极地区。交换两轴后点落入[同名商场](https://www.openstreetmap.org/way/1003998955)。[商场](https://www.mallplaza.com/pe/comas/tiendas/mcdonalds)和[运营商](https://www.arcosdorados.com/peru-arcos-dorados-fortalece-su-presencia-en-lima-norte-con-un-nuevo-restaurante-en-comas/)均列 Mallplaza Comas 餐厅。只纠正这一行。 |

## 怎样查漏

1. [上游 2026-12-12 周包](https://alltheplaces-data.openaddresses.io/runs/2026-12-12-13-32-53/output.zip)共 3,591,513,151 字节。按[当周采集统计](https://alltheplaces-data.openaddresses.io/runs/2026-12-12-13-32-53/stats/_results.json)挑选 22 个有新增迹象的程序，仅请求 ZIP 尾部和有关成员，压缩成员共 2,156,391 字节。[清单](members.txt)依次记程序名、档内本地文件头偏移、压缩及解压字节数、解压后 SHA-256。采集时间以各成员记录为准。未把定位器缺失当作关店信号。例如当周美国麦当劳程序仅报 435 条。
2. 复用[首批筛选器](../../atp/collect.py)，与旧版 ATP [有坐标和未定位记录](../../../data/inputs/)按完整 ATP ID 取差集。[110 条带坐标的新候选](delta.csv)中 82 条距复核版同品牌点超过 500 米。新 ID 也可能是旧店换号、旧坐标修正、重新开门或历史漏采。差集包含误标和坐标错误，仅供查证。
3. 逐项看地址、编号、店名和附近旧点。建议表的 45 条均有源档周营业时间，且有店页、开业消息或旧待核点等佐证。11 家印度肯德基的分店页列出匹配地址和堂食选项。三家意大利麦当劳的编号含 McCafé 后缀，但品牌标识为 Q38076，类别为快餐，逐一核对了[乌尔比诺](https://www.mcdonalds.it/ristorante/marche/pesaro/urbino-porta-santa-lucia)、[塞雷尼奥](https://www.mcdonalds.it/ristorante/lombardia/monza-e-brianza/seregno)、[陶里亚诺瓦](https://www.mcdonalds.it/ristorante/calabria/reggio-calabria/taurianova)餐厅页。官网与定位器可能共用上游。部分官网直接访问受限，采用公开索引或其他可核对资料，链接不保证持续可用。
4. 首轮 45 个建议点均距复核版同品牌点超过 900 米。地址按 Unicode NFKC 规范化、忽略大小写和标点后，在同品牌、同国家或地区内未见已有完全相同的地址或非空编号。批内相距不足 900 米的同品牌对只有泰国 [89/3](https://www.kfc.co.th/restaurants/kfc-the-rest-village-ib/20110) 与 [89/2](https://www.kfc.co.th/restaurants/kfc-the-rest-village-ob/20110)，相隔约 437 米，服务区方向、铺号及取餐页均不同。距离筛查无法排除迁址、异名或地图误差。
5. 其余 65 条已[逐项复查](../dec_locator/)，新增 28 站，23 条疑似对应旧点，14 条待核。后两类不另计站。例如，法国定位器中的意大利 Pavia 记录带有 PTOCODE2 编号，Curitiba 的 Linha Verde PUC 坐标远离所写城市，两条均待核。未入选不等于不营业。

两轮共采纳 73 条。德国 Wiesbaden 的 Marktstraße 20 与 [OSM 增量](../dec_osm/)重合，[合并时](../../../tools/field_sources.py)采用定位器坐标，只计一站。法国 Saint-Romain-de-Colbosc 的 OSM 初查暂缓，后来由第二轮定位器复查补入。[补漏版](../../../data/fieldcheck/stops.csv)现有 66,721 个编号。[补点表](../../../data/fieldcheck/extra.csv)中仍可按两轮的复核文件找到 45 条和 28 条记录，含上述德国的这条共同记录。

## 数据与复验

定位器摘录来自 [All The Places](https://www.alltheplaces.xyz/)，按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 发布。仅保留核对字段，经纬度保留七位小数。[五条几何](geometry.csv)按对象编号和版本摘自 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。合并资料按[项目声明](../../../NOTICE.txt)提供。坐标变更见逐店表的 raw_lat、raw_lon 和 precision。gap_m 为建议点在 WGS84 局部等距方位投影中至所选地物的距离，面内为零。nearest_km 使用项目球面半径 6,371.0088 公里。

在仓库根目录用项目 Python 环境运行。第一行离线复验 ID、地址、几何、邻近距离和筛选数量。后两行可选，按需读取分段档案、核对摘要并重建差集。脚本不自动判定开店证据。原始成员仅缓存到已忽略的本地目录。

```sh
python3 -B sources/field/dec_atp/audit.py
python3 -B sources/field/dec_atp/fetch.py
python3 -B sources/field/dec_atp/audit.py --members
```
