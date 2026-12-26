# 再看四个地址

2026 年 12 月 26 日 UTC，在第一轮[世界地址冲突](../../conflicts/world/)、[商场](../../cnmalls/)及[亚马孙地区](../amazon/)核对后补查。旧表保留当时的判断。这里记录改变判断的依据，未实地确认店铺是否营业或允许到店用餐。

| 地点 | 本次采用的操作 | 站数变化 |
|---|---|---:|
| 西安西北商贸中心 | [一份补站提案改为迁点](identity.csv)，沿用 `m-5d4eec72fb126` | 0 |
| 挪威 Notodden | [改名称、城市和地址](review.csv)，保留坐标 | 0 |
| 墨西哥 Reynosa | [略过错位坐标](conflicts.csv)，同店关系待查 | −1 |
| 巴西马瑙斯 Sumaúma | [恢复一个餐厅参考点](review.csv) | +1 |

## 西安

[原始数据](../../../data/inputs/world.csv.gz)中，Foursquare `4dd0988388778512442c8f05` 和 Overture 指向同一个位置，都写长乐西路 218 号。[品牌名单](https://www.mcdonalds.com.cn/page/Mchappyrun-2020-restaurant-list)、[礼品卡餐厅表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)第 3,575 行和[餐厅活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)第 2,786 行可以将门牌与西北商贸中心关联起来。[商场范围](https://www.openstreetmap.org/way/1264317253)质心却在原点约 1,061 米外。距离筛选会把新位置当成另一家店。

保留原编号，坐标换成[商场核查](../../cnmalls/review.csv)的建筑参考点。原提案编号 `add-0ccecb4094023` 不再新建。105.3 米是商场质心到最远外环顶点的距离，不代表实际误差。

## Notodden 与 Reynosa

- `m-2e653d0214ad0` 的 ATP 位置离另两个来源仅约 37 米和 66 米，但把另一座城市的名称和地址带到了这里。[麦当劳挪威活动表第 2 页](https://www.mcdonalds.com/content/dam/sites/no/nfl/documents/Tider%20ansiktsmaling%2024-26.%20okt.25.pdf#page=2)和 Overture 都写 Notodden、Tuvenbøygen 2。坐标不动，原文字及参考号 92 留在原表。
- `k-7057f6ebcdf65` 指向西经 99.266123°。[墨西哥国家统计与地理研究所的市域图第 2 页](https://www.inegi.org.mx/contenidos/app/mexicocifras/datos_geograficos/28/28032.pdf#page=2)列出的西界是 98°36′。同纬度算，相差约 66.69 公里。原记录的公路门牌是 100，[企业目录](https://www.afrpm.com.mx/Franquiciatarios-Fast_Food_Noreste.html)在 1000 号列出多处门店。不能据此认定同址或关店。只略过远点，不并入 `k-19dac6e5c70c3`。

## 马瑙斯

原待核组 `k-59e4dcb759da5` 的两份记录同源，都写 Avenida Noel Nutels 1762。消防登记的门牌有出入，第一轮暂缓。这次补了四条证据。

- [商场联系页](https://sumaumaparkshopping.com.br/contato/)指向同一个 1762 号。
- [当地订餐合集](https://linktr.ee/kfc_redesaudavel)将 Sumaúma 和另外两家店分开列出。它是当地经营者的线索。
- [旧企业记录](https://manaus.cidades.io/pt/estabelecimento/21812817000487)和[新企业记录](https://cnpj.biz/70494990000147)同址。4002A 和 4002B 的差异不足以支持拆成两站。
- [OSM 46553966](https://www.openstreetmap.org/way/46553966)覆盖原餐厅点。按以店点为中心的等距方位投影计算，到商场边界约 34.39 米。要素标签同时含 `shop=department_store` 和 `landuse=recreation_ground`，只作范围对照。继续采用 Foursquare 餐厅原点，不用商场质心。

## 复核

运行 `python sources/field/second/audit.py` 可离线核对旧表编号、上游来源、门牌与位置。运行 `python tools/revised_points.py --check` 会校验补站编号、迁点、删除与最终清单。两者不会重新抓取外部网页。

[商场边界](geometry.csv)从 [Overpass](https://overpass-api.de/) 的 `way(46553966); out geom;` 答复整理而来，保留 WGS84 顶点与源时间。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。数据库按 ODbL 1.0 分享。[其他来源与许可](../../../NOTICE.txt)。
