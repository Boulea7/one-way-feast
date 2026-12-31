# 墨西哥肯德基 · 十二组门牌复查

2026 年 12 月 29 日 UTC。以 [v1.8.1](https://github.com/Boulea7/one-way-feast/tree/v1.8.1/data/fieldcheck) 为基准，从当时墨西哥的 730 个肯德基编号里选取 12 对。同一门牌或共用上游编号是初筛线索。逐条查品牌页、店号、铺位、订餐目录和 [INEGI 企业名录](../dec_mexico/) 后，**11 对暂按同店归并，另 1 对保留两站**。下文只讨论这批变动。它没有重算此前已处理的 37 项，也不能据此推断当地营业中的餐厅总数。

## 从路口和铺号看两道难题

**Ciudad Juárez，两个旧点相距 2,237.22 米，暂并为一家。** 两点共用 Meta 记录号 489818694418791，且都能查到 Foursquare 记录。[品牌页](https://kfc.com.mx/stores/kfc-arciniega-cd-juarez)把 Arciniega 店列在 López Mateos 商场。近点的原始资料还有 2125，远点写 Perimetral Carlos Amaya 2125。名录 6291325 列出 661 店、Carlos Amaya 2125 和侧街 Perimetral Carlos Amaya。[订餐页](https://www.ubereats.com/store/kfc-arciniega-cd-juarez-661/oZ1c4391SNytmnJdoelVSg)又给出 Oscar Flores 路口。

[保留的餐厅轮廓](https://www.openstreetmap.org/way/931209669)旁是[同名商场](https://www.openstreetmap.org/way/310997900)。保留点距 [Carlos Amaya](https://www.openstreetmap.org/way/762389359) 与 [Oscar Flores](https://www.openstreetmap.org/way/762389362) 的一个共有节点约 112 米。另一个点虽距 Carlos Amaya 的一段中心线不足 3 米，距这个路口却约 2.28 公里。商场运营方年报的索引文本也提到 2125 和 Oscar Flores，原 PDF 未能直接核阅。几份资料的邮编不同，尚不能确认入口或完整迁址历史。

**San Pedro Cholula，两个旧点相距 435.64 米，暂保留两站。** [品牌](https://kfc.com.mx/stores/kfc-plaza-san-diego)和[商场地图](https://www.plaza-sandiego.com/public/mapa)都列 FS 4，名录 6272713 写 ES 4。只有一个旧点明确写这个铺号。另一个只写 Forjadores de la República 3401，街名后缀与前者的 Forjadores de Puebla 不同。此点更靠近另一座商场 [Pabellón Forjadores](https://www.openstreetmap.org/way/762716530)。较近的旧点也在 [Plaza San Diego 建筑轮廓](https://www.openstreetmap.org/way/646080244) 外约 123 米。缺少核对远点身份的铺位或店号证据，既不归并，也不把两个点视为已独立核实的餐厅。

| 地点 | 店号 | 决定与可复核线索 |
| --- | ---: | --- |
| Tampico | 677 | 归并 Carranza 605，另一个 601 号编号保留 |
| Tlajomulco | 720 | 归并 Concepción 22，保留两种邮编写法 |
| León | 773 | 近点关联记录补出 2920，另有 Francisco Villa 路口 |
| Mérida | 1347 | 品牌及订餐页均列 39 街 319 号 13 铺 |
| La Paz | 243 | 两点和品牌均列公里标 17.5，名录后缀为 KM 17+500，订餐目录另列 1075 |
| Ciudad Juárez | 661 | 按店号、商场及交叉街归并 |
| Ecatepec | 307 | 两点均列 Insurgentes 5，名录与两份订餐页对应 Emiliano Zapata 5 号地块 |
| Naucalpan | 308 | 两点同列 Camino Arenero 650，订餐页和名录还列相同的两条交叉街 |
| San Pedro Cholula | 1241 | 两点关系待核 |
| Tecamachalco | 544 | 名录 6354828 的 letra_int 字段确认 234 号 7 铺 |
| Atizapán | 272 | 两点均写 100 号第 1 街区，品牌所列 106 号另记为冲突 |
| Ensenada | 810 | 近点上游记录同时有 Juárez 2029 和内号 2049，名录和订餐页共用同一店号 |

## 读表

- [逐案判断](review.csv)以 marker 关联[品牌标点](../dec_stores/markers.csv)，以 denue 关联[名录节选](denue.csv)。keep 是较接近两份资料的旧站，candidate 是另一站。merge 将 candidate 暂并入 keep，hold 保留两个编号。分店号用于对照公开资料，没有把它当作 INEGI 的登记编号。
- brand 对应品牌标点的地址页，url 是搜索引擎索引中的品牌页，路径可能使用不同的连字符。listed 保留归档中的门牌。second_url 与 other_url 从左到右对应 evidence_checks，各列多项以竖线分隔。opened 表示核对过网页返回文本，index 只查到公开索引。品牌归档与索引、多个使用同一底表的目录都不能算多份独立证据。identity、conflict、unverified 分别说明归因、冲突与未核实项。
- [49 条上游线索](matches.csv)保留来源及原门牌，关联 [原始点](../../../data/inputs/world.csv.gz) 和 [编号沿革](../../../data/lineage.csv.gz)。[距离对照](distances.csv)按半径 6,371,008.8 米的球面短弧计算。在 730 个编号中，12 个近点均与所选品牌标点和所选名录点互为各自最近邻，比较池分别为 459 个品牌标点及 512 个名录信号。这只用于核对空间关系。[移出清单](remove.csv)只列 11 个被归并的编号。没有把归并解释为关店。
- [街图节选](places.geojson)取自 [Overpass 查询](streets.ql)，时间为 2026-12-29 17:18:06 UTC。GeoJSON 坐标顺序为经度、纬度。点到线与建筑轮廓的距离使用当地平面近似，南北每度 111,195 米，东西分别乘 0.851 和 0.945。点到路口节点的距离使用球面短弧。只检查列明的街段和轮廓。

## 离线复核

在项目根目录安装依赖后，运行下列命令。默认不联网。第一行复查旧编号、上游记录、名录坐标、指定街段、距离和输出文件。第二行仅重建三个派生 CSV。第三行另核对 32 份 [DENUE 归档文件](../dec_mexico/states.csv) 的哈希与字段。可选参数 --streets 接收最初的 Overpass JSON，校对十个地图地物的坐标、所选标签和时间。重新查询今日地图可能得到不同的结果。脚本不替代人工阅读网页和判断分店身份。

```sh
.venv/bin/python -B sources/field/dec_mexico_id/audit.py
.venv/bin/python -B sources/field/dec_mexico_id/audit.py --write
.venv/bin/python -B sources/field/dec_mexico_id/audit.py --archive /path/to/denue
```

Fuente: INEGI. Directorio Estadístico Nacional de Unidades Económicas (DENUE), mayo de 2026. Se seleccionaron registros y campos para esta investigación independiente. [Condiciones de uso](https://www.inegi.org.mx/inegi/terminos.html).

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。[项目署名](../../../NOTICE.txt)。
