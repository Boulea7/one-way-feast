# 哥伦比亚肯德基 · 商场与街段复核

[影片底表](../../data/stores.csv)有 112 个哥伦比亚肯德基点，百胜[市场表](../../data/markets.csv)在 2026 年 9 月 30 日列出 174 家。两者相差 62，受日期、歇业、门店形式和重记影响。**复核全部 41 个待核组，建议恢复 17 个原始点，暂缓 24 组。** [复核表](review.csv)可按 `decision=propose` 筛选。没有为凑足品牌数量而添加商场中心或虚构坐标。

## 怎么确认一家店

2026 年 12 月 26 日 UTC 查阅公开资料。所有建议点都能在 [Edenred 礼品卡商户表](https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf)中找到同一商场、店名或街段的记录，并有另一条证据。商户表的网页索引可见不同排版版本，页码仅作提示，复查时按市名、商场名与 KFC 一起搜索。部分 PDF 仅经搜索索引核对。品牌主站和国家开放数据门户的相关请求返回 403，未取得完整官方餐厅名录。

- **商场内 12 点。** 用原餐厅坐标测定是否位于 [OSM 商场面](geometry.csv)内，边界计入。7 个有独立商场店铺页，其余 5 个有开店报道、登记或订餐页。例如 [Llanogrande](https://www.ccllanogrande.com/tienda/kfc/) 列 302–303 铺，同组 Foursquare 原点明确标有 302。另一个例子是 [Viva Sincelejo](https://ccviva.com/sincelejo/tiendas/kfc)。OSM 面名为 San Francisco，另外两个 OSM 标记 Viva Sincelejo 与 Éxito 和原餐厅点都在面内，原点到两个标记分别约 37 米、19 米。
- **临街 5 点。** 核对门牌所在主街、相邻横街以及当地店名。原点距主街线均不到 15 米，距对应横街不到 75 米。[Melgar 卫生检查](https://invima.gov.co/biblioteca/download/135029#page=22)记录日期为 2025 年 3 月 13 日，编号 73449900439301，与餐券表均指向 Calle 7 的 24-49。原 Overture 记录写成 24-47，只保留街段精度。其他 4 处另有订餐平台证据。
- **去重。** 17 点来自 Foursquare 12 条和 Overture 5 条，距底表最近肯德基 1.039 至 185.734 公里，建议点彼此至少相隔 2.285 公里。底表 1 公里内的候选统一暂缓。商场面外且缺地址的 Arkadia、[商场目录](https://ccbuenavistamonteria.com/sabores/)和[旧址报道](https://ennuestrocampo.co/kfc-regresa-a-monteria-con-dos-restaurantes-en-centros-comerciales/)相互冲突的 Buenavista、[有永久停业提示的 Calle 33](https://restaurantguru.com/Kfc-Bogota-7)也暂缓。
- **登记数量不等于门店数量。** [波哥大商会登记公报 7854](https://assets.ctfassets.net/n1ptkpqt763u/5at4nVhM64kHhMiWmv7nq2/5f97e4554d0608c40105dcca31ad1b6a/_7854__09_de_Marzo_de_2026_publicado_10_de_Marzo_de_2026.pdf#page=133)于 2026 年 3 月 10 日公布。第 14 至 135 页续期名单里有 87 个含独立单词 KFC 的登记号，其中 22 个含 HELADERIA 或 POSTRES（冰激凌或甜品），另有 1 个含 EMPRESARIALES（企业业务）。例如 Hayuelos 的餐厅与冰激凌业务分开登记，本表只取一个参考点。6 个建议点有对应的续期记录，见 `ccb_id`、`ccb_url`，保留编号前导零。

没有实地核验店门、楼层、实时营业状态或公众准入。商户表可能滞后，外送菜单也可能由多个店面或同一厨房提供。商会登记只证明续期。以上证据支持对地点的判断，无法保证当前能到店用餐。

## 如何复算

[人工核对表](evidence.csv)用 `review_id` 连接[待核组](../../data/review.csv.gz)。`source_id` 指向[原始坐标记录](../../data/inputs/world.csv.gz)，可在[归组表](../../data/lineage.csv.gz)反查。Llanogrande、Hayuelos、Cafam Floresta 选用了原组中地址更匹配或冲突较少的另一条 Foursquare 坐标，与组代表点分别相距 85.0、51.1、14.3 米。其余建议点坐标与原组代表点一致。推荐地址字段只列商场、街段或当地店名。暂缓组的经纬度保留用于复核。

[复验程序](audit.py)使用项目依赖 Shapely。在仓库根目录运行以下命令，默认完全离线，重新计算来源归属、商场内含关系、街道距离和同品牌最近邻，逐字节比对复核表。另可提供商会的原始 PDF 核对文件摘要和 6 条登记，需要 Poppler 的 `pdftotext`。脚本不会自动重新判断网页内容。

```sh
python3 sources/colombia/audit.py
python3 sources/colombia/audit.py --registry /path/to/7854.pdf
```

`osm_url` 用竖线分隔，`distances_m` 按相同顺序列出到面、点或街道线的米数。短距离采用以餐厅纬度为基准的局部等距圆柱投影。球面距离 `nearest_km`、`shift_m` 分别表示到全球底表最近同品牌点和到原组代表点的距离，地球半径 6,371.0088 公里。OSM 数据由 [QLever OSM Planet](https://qlever.dev/osm-planet) 读取，索引基于 2026 年 12 月 14 日 Planet，更新到 12 月 25 日 23:00 UTC。按 OSM 链接提取 `osmkey:name` 和 `geo:hasGeometry/geo:asWKT`，只保留与复核相关的 29 处几何。

数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，派生表按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。原餐厅点来源和许可见[项目署名](../../NOTICE.txt)、[Foursquare](../fsq/NOTICE.txt) 和 [Overture](../overture/NOTICE.txt)。其他网站只用于核对事实，不转载其目录、电话、菜单或登记原文。
