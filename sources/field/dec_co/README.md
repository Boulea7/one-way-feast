# 哥伦比亚商场的肯德基，怎样分清错址和重记

2026-12-27 UTC 对照 [66,415 站修订版](../../../data/revised/stops.csv)。合并波哥大三组和阿尔梅尼亚一组重复编号，修正十个保留点的门店名称和地址。所有保留点沿用原始餐厅坐标。商场轮廓只能核到场地，无法据此定位楼层、柜台或入口。

## 波哥大 Santafé 只算一家餐厅

两个编号相距约 125 米，均在[同一商场轮廓](https://www.openstreetmap.org/way/28551320)内。单独的 Overture 记录写 371，另一组 Foursquare 写 3-71。两组地址对应[商场官网](https://centrocomercialsantafe.com/)列出的 Calle 185 #45-03。[订餐页](https://web.didiglobal.com/co/food/bogota/kfc-santafe-bogota/5764607759300166645/)和 [Edenred 商户表第 88 页](https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf#page=88)都把售卖鸡肉套餐的餐厅列作 371 铺。

[波哥大商会 2026 年 3 月 10 日公报第 134 页](https://assets.ctfassets.net/n1ptkpqt763u/5at4nVhM64kHhMiWmv7nq2/5f97e4554d0608c40105dcca31ad1b6a/_7854__09_de_Marzo_de_2026_publicado_10_de_Marzo_de_2026.pdf#page=134)列出两个续期编号。02227623 是肯德基，03526386 则标明冰淇淋业务。没有找到第二家正餐门店的铺号。保留有 Overture 和 Foursquare 两项记录的 `k-5d3dc7e4f9805`，把 `k-ac1d7fca82ca3` 并入该点。保留点距轮廓边界约 39 米。

## 麦德林两处错址

[同一份商户表第 22 页](https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf#page=22)分别列出下面四座商场。每对商场的边界均不相交。距离按两处餐厅参考点计算。

| 原编号 | 坐标所属商场 | 错配的旧地址 | 距离 |
|---|---|---|---:|
| `k-c8efa75dbfb72` | [El Tesoro](https://eltesoro.com.co/marcas/kfc/) 的 Plaza Fuente 一层 1191 铺 | Premium Plaza 的 2284 铺已有 `add-ad86d4c5d4172` | 3.701 km |
| `k-d0800b23c9b08` | [Santafé Medellín](https://www.santafemedellin.com/marca/kfc) 的 [4306 铺](https://web.didiglobal.com/co/food/medellin/kfc-sta-fe-medellin/5764607580194997097/) | [Florida 的 2171 铺](https://floridapc.co/portfolio/kfc/)已有 `k-9ae90251a272b` | 8.294 km |

第一组的 Foursquare 原记录写明 El Tesoro，两项原始坐标都在该商场里。第二组的 Foursquare 记录给出 Carrera 43A #7 Sur-170，符合 Santafé Medellín 地址。两点分别位于商场边界内 61 米和 28 米。直接按旧地址搬动会让原商场漏掉一家，同时使另一座商场重复。

## 上游编号只能作为线索

[波哥大商会公报第 133 页](https://assets.ctfassets.net/n1ptkpqt763u/5at4nVhM64kHhMiWmv7nq2/5f97e4554d0608c40105dcca31ad1b6a/_7854__09_de_Marzo_de_2026_publicado_10_de_Marzo_de_2026.pdf#page=133)和 [Edenred 商户表第 88 页](https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf#page=88)可以帮助区分同一上游标识下的多个坐标。以下编号来自 [Overture 上游记录](../../overture/upstream.csv.gz)。

- **Avenida Jiménez。** `k-affaea3b0281c` 与 `k-60b84e5377d9c` 共用 Meta 2137058913214812，但商会登记号 02887511 和 03652560 分别对应 Jiménez 和 7-12。前者距 Jiménez 大道约 9 米，剔除误接的卡利 Unicentro 地址，两个点都保留。[订餐页](https://www.rappi.com.co/bogota/restaurantes/delivery/8642-kfc---pollo)和餐券表的门牌不同，仅写街名。
- **Fontibón Centro。** `k-c4aa9908cec30` 与 `k-aa3e9104f35df` 的 Carrera 100、Calle 20C 地址完全相同，均来自 Meta 544796945941373。商会登记号 03028935 对应该店。前者落在 Carrera 116，后者距两条目标道路约 11 米与 15 米，另有 Foursquare 点相距约 10 米。两点相隔约 1.535 公里，保留后者。它与 Viva Fontibón 是分开登记的门店。
- **Centro Mayor。** `k-ab5b34c62e5d5` 与 `k-2f81ccb5bb50d` 都列同一商场和 Calle 38A Sur，均来自 Meta 115646579031570。[商场餐厅](https://centromayor.com.co/marca/kfc/)在二层 2-027，[甜品柜台](https://centromayor.com.co/marca/kfc-postres/)在一层。对应商会登记号为 02512332 和 03573040。两点无独立铺号，不能判断哪个对应柜台。依照只计正餐门店的口径，保留有 OSM、Foursquare 和 Overture 支持的后者。

## 阿尔梅尼亚的 Portal del Quindío

[商场餐饮目录](https://elportaldelquindio.com/gastronomia)列出一家肯德基，[商场店铺页](https://elportaldelquindio.com/index.php/gastronomia-marca/222/kfc)标作二层外侧。[餐券表第 151 页](https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf#page=151)列同商场 1 号铺，另列市中心的门店。两组原记录都指向 Portal del Quindío、Carrera 14 与 19 Norte 路段，间距约 107 米。保留距两条街约 12 米和 15 米、位于商场面内约 2 米的 `k-d56ad7661f7ed`。另一组 `k-f3cdd798527a4` 偏出商场约 44 米，未找到第二家餐厅的依据。楼层和铺号取自不同名录，修订地址只用商场方的楼层描述。

## 其他地址修正与保留疑点

- [Bulevar Niza](https://bulevar.com.co/marcas/kfc/) 和 [Tintal Plaza](https://tintalplaza.com/categoria-restaurantes/) 采用核实过的商场名称和铺号。卡利的 [Unicentro](https://web.didiglobal.com/co/food/cali/kfc-hamburguesas-unicentro-cali/5764607688932329746/) 与[商户表第 182 页](https://creecer.com/wp-content/uploads/2026/11/Listado_Almacenes_Tarjeta_Regalo_Edenred.pdf#page=182)均列 Carrera 100 #5-169。
- [Viva Fontibón 官网](https://ccviva.com/fontibon/tiendas/kfc)列 028，[订餐页](https://web.didiglobal.com/co/food/bogota/kfc-viva-fontibon/5764607535840232442/)列 101。[同址商户](https://dollarcity.com/ubicaciones/es-gt/locations/colombia/cun/bogota/dollarcity-viva-fontibon)将 Viva Fontibón 和地图中的 Portal de la Sabana 对应到同一门牌。只取 Diagonal 16 #104-51。
- [Plaza de las Américas 官网](https://plazadelasamericas.com.co/marcas/kfc/)确有餐厅。原点在商场内约 66 米，旧地址却接近北区 Toberín 的门牌。商场与餐券表的铺位不完全相符，保留商场级地址，未拆成多店。
- [Salitre Plaza 官网](https://salitreplaza.com.co/kfc/)列 377 铺。`k-6bd70d061ba20` 和 `k-665e9e7c35a89` 都在商场内，后者却写着 Bazzar 80。缺少支持同铺位的第二条记录，暂不搬动或合并。

## 离线核验

在仓库根目录运行下列命令。

```sh
.venv/bin/python sources/field/dec_co/audit.py
```

脚本回查原始坐标、来源归属、分店字段、13 个商场内的编号集合及互不相交的场地，核对 10 组同编号修订和 4 组重记，再逐字节比较 [extra.csv](extra.csv) 与 [remove.csv](remove.csv)。加 `--write` 仅重建本目录这两份文件。[人工核查表](evidence.csv)记录地址依据和补充网页。商户 PDF 的索引版本可能重新分页，复查时可检索所在城市、商场名和 KFC。部分页面通过公开网页索引核读，脚本不联网，也不能验证实时营业。

点间距离按半径 6,371.0088 公里的球面计算。轮廓距离采用逐点居中的 WGS84 方位等距投影。[几何](geometry.csv)从此前哥伦比亚核查保存的 QLever OSM 查询中选取，底图时间为 2026-12-25 23:00 UTC。[查询](geometry.rq)保留所用对象编号。[六条道路](streets.csv)通过 Overpass API 按 way 编号查询，保留原始折线和底图时间。含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，数据库按 ODbL 1.0 提供。原始资料署名见 [NOTICE](../../../NOTICE.txt)。
