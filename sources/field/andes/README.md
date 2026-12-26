# 安第斯地区的肯德基漏点核查

2026-12-26 核查了原待核表里厄瓜多尔和秘鲁的 144 组肯德基记录。建议补入 37 个餐厅参考点，其中 31 个距原路线最近的同牌点超过 1 公里。107 组保留待核。这里的分母仅指原待核组，无法推算全国覆盖率。

| 国家 | 待核组 | 建议补入 | 距旧点超过 1 km | 代表点来源 |
|---|---:|---:|---:|---|
| 厄瓜多尔 | 79 | 25 | 20 | Foursquare / Overture |
| 秘鲁 | 65 | 12 | 11 | Foursquare / Overture |

## 先看伊基托斯

[Delosi 开店公告](https://es.linkedin.com/posts/delosi_mejorversi%C3%B3n-activity-7154955823960526848-pW0U)和[当地报道](https://clubfranquicia.pe/noticia/kfc-termina-el-ano-con-10-nuevos-locales-en-el-pais)提到伊基托斯的肯德基。[Entel 2025 年 7 月门店名录第 3 页](https://entel.cdn.modyo.com/uploads/518276f9-a030-4f49-a81a-28c5e4a9759c/original/locales-kfc-31-07-2025.pdf#page=3)给出 192 店和 Mall Aventura 的 FC-10 铺位。原 FSQ 点 `k-5be4f7b9443a0` 位于[商场轮廓](https://www.openstreetmap.org/relation/20255679)内，距边界超过 32 米，且避开内院。

最近旧点在普卡尔帕，两地球面距离 **533.136 公里**。[秘鲁环境信息系统收录的洛雷托地区资料，第 18 页](https://sinia.minam.gob.pe/sites/default/files/siar-loreto/archivos/public/docs/680.pdf#page=18)提到当地与全国公路网的隔离。规划实地行程时要另外查船班或航班。两点距离既不代表公路里程，也不能直接计作总路线增量。

## 证据怎样使用

- [review.csv](review.csv) 的 `propose` 逐行列出原组、原来源编号、人工整理的地点、主证据和可选补充网址。全部坐标逐字沿用原组的 FSQ 或 Overture 代表点。10 个来自 FSQ，27 个来自 Overture。没有取用订餐平台、商业地图或区域目录的坐标。
- [evidence.csv](evidence.csv) 是人工判断的输入。用西语名录、机构文件、商场或餐厅页确认店名和街区。秘鲁的 `entel_code` 是名录中的三位 KFC 店号。厄瓜多尔的 `regional_id` 仅供交叉查找。新闻、账单和名录可以证明曾经有店，无法保证今天营业。Tulcán 的历史广告、Isidro Ayora 的评论页尤其需要出发前再查。
- [geometry.csv](geometry.csv) 保留 61 个当地商场、道路或地标的几何，来自 [Overpass](https://overpass-api.de/api/interpreter) 的 [ID 查询](geometry.ql)，底图时间为 2026-12-26 08:08:36 UTC。道路保留为线，建筑轮廓保留为面，伊基托斯商场保留内环。按 `osm_urls` 的顺序，用以原点为中心的 WGS84 方位等距投影计算到各地物的最近距离 `distances_m`。首个地物为面时另记 `first_polygon`。即使在面内也只核到建筑或场地，无法定位柜台和入口。
- `nearest_id` 和 `nearest_km` 以原表全球 24,126 个肯德基点为参照，球半径 6,371.0088 公里。6 个建议点距旧点不足 1 公里，各行说明对应的不同街道、路口或店号。[holds.csv](holds.csv) 列出部分搁置理由，其他 `hold` 暂缺证据，保留原组编号方便复查，不据此判定关店。

## 容易混淆的地点

1. [Samborondón 市政府旅游目录](https://www.samborondon.gob.ec/directorio-turistico/) 分列 Village Plaza 和 Riocentro 两家。两点相距约 136 米，各在不同且不相交的商场面内。另一对近点在基多，Coral Magdalena 与 Santa María Villaflora 相距约 866 米，分别对应不同超市。
2. 瓜亚基尔 Vía a Daule 的 Paseo Shopping 点在该商场轮廓内。2.31 公里外旧点 `k-ca95bb25d0adc` 的 Overture 地址混写里程，旧点 FSQ 写的是 12.5 公里处。此处按商场名称与几何区分，仍建议核实旧点。
3. 钦博特的 [MegaPlaza 商场页](https://chimbote.megaplaza.com.pe/tiendas/kfc)与 Entel 081 店、同组 FSQ 的店号相互印证。原门牌存在出入，采用商场内的原组代表点。另一个同名候选偏离数公里，留待复核。

## 离线复核

在仓库根目录使用项目 Python 环境执行以下命令。

```sh
python sources/field/andes/audit.py
```

脚本核对待核组、原始记录、零偏移血缘、区域目录编号、地物距离、近邻和原表距离，并逐字节复算本目录的 review.csv。加 `--write` 仅重建本目录的结果。可选 `--entel 文件路径` 核对研究时 PDF 的 SHA-256。人工阅读的网页内容和门店现状需另行核实。更换基础快照后应重新审查近邻。

几何及衍生数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，依 ODbL 1.0 提供。区域编号筛选自 © 2026 [BizLocationDB 免费版](https://bizlocationdb.com/locations/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。原始来源及许可见[项目署名](../../../NOTICE.txt)。
