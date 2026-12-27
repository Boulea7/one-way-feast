# 南美商场里的肯德基

2026-12-27 核对 [66,415 站修订版](../../../data/revised/README.md)后，找到五个尚未列入路线的商场店。商场官网列有肯德基的店名及楼层或铺位。官网和原始记录的时间不同，无法保证抵达时仍在营业。

| 商场官网 | 核对位置 | 最近既有肯德基的球面距离 |
|---|---|---:|
| [Sambil San Cristóbal](https://www.sambil.com/san-cristobal/tiendas/kfc) | Feria 层 FC-10 | 122.296 km |
| [Boulevard Shopping](https://boulevardshopping.com.ar/) | 上层 223-224-253 | 6.127 km |
| [Pinedo Shopping](https://pinedo.com.py/gastronomia-locales/kfc/) | 7 号 | 5.154 km |
| [Nuevocentro Shopping](https://nuevocentroshopping.com.uy/locales/kfc/) | 2 层 | 3.497 km |
| [Punta Carretas Shopping](https://www.puntacarretas.com.uy/tiendas/gastronomia/kentucky-fried-chicken/) | 3 层美食区 | 2.751 km |

[review.csv](review.csv) 有五条 `add` 和一条 `hold`。阿根廷 Palmares Open Mall 的候选点有[开业报道](https://www.elsol.com.ar/empresas/kfc-llega-a-palmares-open-mall/)和[外送名录](https://www.rappi.com.ar/restaurantes/delivery/6592-kfc)支持，暂未在商场官网核实，继续搁置。

## 坐标和重记

六条记录都使用原始餐厅点，`precision` 标为 `poi`。商场范围用于位置核对，未用建筑中心替代坐标，也未定位柜台和出入口。四个新增点在商场面内。Pinedo 的原点在同名商业用地边界外约 0.2 米，距商场建筑约 2 米，只作商场附近参考。

对照原待核表，在六点周围一公里内另有三组未收录候选。圣克里斯托瓦尔有两个点落在同一商场，选取同组 Foursquare 地址明确提到 Sambil 的代表点。Pinedo 另有一个同名场外点和一个同街点，均离建筑更远，未作独立分店处理。蒙得维的亚两店分别位于不同商场，与 Ana Monterroso de Lavalleja 的旧点分开。圣克里斯托瓦尔最近的旧点在哥伦比亚，跨境球面距离不能代替通行距离。

## 离线核验

在仓库根目录执行以下命令。

```sh
.venv/bin/python sources/field/dec_andes/audit.py
```

脚本核对原组、原始输入、零偏移来源、修订版收录状态、附近候选组、全球 24,548 个肯德基近邻和商场边界，逐字节比较结果。加 `--write` 仅重建本目录的 review.csv。网页由人工核读，`review_date` 记录核对日期。球面半径取 6,371.0088 公里。`boundary_m` 为 WGS84 局部方位等距投影下到首个轮廓边界的距离。

坐标来自 Foursquare 或 Overture 记录。[商场轮廓](geometry.csv)由 Overpass API 按公开 way 编号读取后转为 WKT，保留底图时间。几何与衍生数据库含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 ODbL 1.0 提供。其他来源见[项目署名](../../../NOTICE.txt)。
