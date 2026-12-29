# 墨西哥门店核查 · 2026-12-29（UTC）

从 v1.8.0 的墨西哥 **1,129 站** 出发，新增 16 站、校正 2 站坐标、归并 17 个重复编号、另移出 2 站。合计 **37 条变动，净减 3 站**。补漏版在墨西哥计 **1,126 站**，全球由 66,721 站变为 66,718 站。每个版本的站号会随路线变化，复查请用站点 ID。

| 品牌 | 原有 | 新增 | 校位（不增减） | 归并移出 | 其他移出 | 现计 |
|---|---:|---:|---:|---:|---:|---:|
| 肯德基 | 734 | 13 | 2 | 17 | 0 | 730 |
| 麦当劳 | 395 | 3 | 0 | 0 | 2 | 396 |

这些数字描述[补漏版站点表](../../../data/fieldcheck/stops.csv)的收录范围。统计名录、品牌网页或一张票据都不能单独证明门店今天营业，也不能保证公众能进入。

## 近到什么程度算同一家？

### Mérida · 316.34 米，两家都计入

[两店订餐目录](https://web.didiglobal.com/mx/food/merida-yuc/categoria/pollo-alitas/)分别列出 1397 和 1129。核对[名录摘录](observations.csv)时，能在同一中心城区区分出两条街和两个街区。

- 新站 `add-a2fa8a247793f` 对应 [Centro III Piñatas 1397](https://web.didiglobal.com/mx/food/merida-yuc/kfc-merida-centro-iii-pinatas-1397/5764607700357611739/)。DENUE `9469356` 写 65 街 476 号，介于 54 和 56 街，街区 001。
- 旧站 `k-9e349e20ce418` 对应 [Mérida I Centro](https://kfc.com.mx/stores/kfc_merida_1_centro) 所在的 67 街。[旧站表](../../../data/revised/stops.csv)写 500 号，DENUE `6795425` 写 496 号，介于 58 和 60 街，街区 021。两者坐标仅差 0.67 米。保留这处门牌差异，不据此拆出第三站。

**316.34 米**量的是新站与旧站。若直接比较两条 DENUE 原始记录，则为 **315.79 米**。支持两站的是不同店号、街道和路口的组合。

### Veracruz · 99.04 米，暂只计一家

DENUE `11786131`（Plaza Kristal）和 `12296890`（Plaza Cristal）都在 Salvador Díaz Mirón，邮编 91940，AGEB 1057、街区 049，经营者均为 Grupo Xalapa。前者铺号写 SN，后者写 A15 Y A16。[州政府公开票据第 22 页](https://repositorio.veracruz.gob.mx/finanzas/wp-content/uploads/sites/2/2025/10/FR-332-ROSALIA-AGUILAR-CORRO-INF.pdf#page=22)的索引文本写作 `L15A-L16A`，出现票号前缀 `1439` 和邮编 `91940`。这与名录的字母顺序不同，视为同一商场的关联线索，不能据此断定两个铺位分别都是门店。商场店号另有 [DiDi Food](https://web.didiglobal.com/mx/food/veracruz-ver/kfc-plaza-crystal-1439/5764607669575618109/) 和 [Uber Eats](https://www.ubereats.com/mx/store/kfc-plaza-crystal-1439/oO1X2pX7XjiVSR0WuErCLg) 的同号记录。两家平台给出的邮编也不一致，球面距离按两条原始名录坐标计算。票据原站在部分网络上可能无法打开。

**99.04 米**量的是两条 DENUE 原始记录。采用带铺号的记录形成一站 `add-9a83db287d504`，另一行标记为 `same-site`。暂无第二家独立餐厅的证据。这里没有删除旧站，距上一版最近同品牌站的 **1,831.86 米**是另一组比较。

## 从全国名录到逐条决策

1. [州级清单](states.csv)固定 DENUE **2026 年 5 月版**的 32 个联邦实体（含墨西哥城），共 6,138,075 行。逐一核对文件字节数、SHA-256、行数和宽筛命中数。数据经[非官方 mxcensus 镜像](https://huggingface.co/buckets/gperaza/mxcensus)转换为 Parquet，校验值针对镜像文件。
2. [提取脚本](extract.py)先对店名去重音、转大写、去非字母数字，宽筛命中 1,791 行。第二轮在保留词界的名称上识别品牌拼法，排除部分甜品亭、咖啡点、仿品牌和非餐饮名称，再要求行业代码以 72 开头。[信号表](signals.csv)剩 931 行，肯德基 512、麦当劳 419。只用名称和行业筛选会漏掉别名、只写经营者或分类异常的餐厅，也会混入同名商户。
3. [核查脚本](audit.py)的 `v180()` 重建上一版全球站集。按品牌把经纬度转成单位球三维坐标，用 KD 树找最近旧站，再用[球面短弧](../../../tools/verify.py)复算距离。每个候选的最近旧站都在墨西哥。[筛查表](screen.csv)中严格超过 1 公里的 46 行全部给出处置，含 13 条新增、1 条校位和 32 条不另加站。其余 885 行中另选 7 行，含 3 条新增、1 条校位和 3 条不另加站。**空白的 878 行没有单独的筛查处置，不能解释成逐店证实。**
4. [名录摘录](observations.csv)共 77 行，取上述 53 个有处置的编号、16 个去重对照编号和 `extract.py` 中 8 个 `CROSS` 参照编号。保留地址、行业、街区等核对字段，省去联系方式，隐去 3 条无关商户名称。经营者仅导出符合指定名称的对照标记。编号、邮编和街区代码按文本读取，避免丢失前导零。近距离补查及去重均为定向复核，不能由此估计全国漏店率。

### 读懂几张表

- [review.csv](review.csv)有 18 条带 DENUE 编号的选址决策和 1 条独立移出。前 18 条均为行业 722516，导出 [extra.csv](extra.csv) 和 [checks.csv](checks.csv)。[remove.csv](remove.csv)的 3 行中，两条 `move` 与新增表中的同 ID 配对，另 1 条因 [Colima 397 店关闭](https://www.colimanoticias.com/mcdonalds-cerrara-sucursal-de-sevilla-del-rio/)移出。
- [other.csv](other.csv)的 35 条未另加站。19 条待核、4 条已有收录、4 条无关、2 条同址、2 条甜品点、2 条关闭、2 条资料冲突。机场 `6305420`、`6305496` 分列 221 和 219 店，却和麦当劳共用设施坐标，铺位及改造后的可达性尚待核实。保留两条线索，暂不生成两站。
- [duplicates.csv](duplicates.csv)对照[品牌定位表](../dec_stores/markers.csv)中的 459 个墨西哥标点，逐案列出 17 个移出 ID 和 16 个保留 ID。MX378 的三个编号同指 Miguel Alemán 427 号，归并两次。[复核代码](duplicates.py)检查街名、门牌和路口别名，再比较[两套位置差](distances.csv)。这批保留点距品牌标点均不足 30 米，距名录不足 47 米，唯 MX57 距名录 110 米。移出点距两份参照均超过 390 米。这些约束只校验列明的个案，不自动合并其他近邻。
- [conflicts.csv](conflicts.csv)单列 [7027](https://www.mcdonalds.com.mx/restaurantes/acapulco/mcdonalds-aca-la-gran-plaza-7027) 的跨州错位。旧点距 Acapulco 商场 KAP 站 563.22 公里。商场已有 KAP 和 027 两站，无法确认 7027 应归到哪一站，故移出并留空 `same_as`。[retired.csv](retired.csv)共含 17 条明确归并和这 1 条无指定归属的移出。

## 坐标与地图怎样生成

[places.ql](places.ql)选取 2 个节点和 46 条路径。[places.geojson](places.geojson)保留要素版本、相关标签及经度在前的几何。用 Shapely 在经纬度平面求最近点对，再按半径 6,371,008.8 米的球面计算距离。`checks.csv` 中 `map_offsets_m` 顺序对应 `review.csv` 的 `places`。与旧站比较时排除正在校位的自身 ID。

18 个选址中，9 个沿用 DENUE 点，9 个取首个指定 OSM 要素的节点或面质心。输出坐标保留七位小数，7 个标为楼体级、11 个为街区或设施级，12 个另带 `check` 标记。若有 `radius_m`，它是面质心至最远外环顶点的距离向上取整。坐标位数、图上距离小数和参考半径都不代表入口测量精度。例如 Acapulco 的 189 店，名录坐标距 Walmart 楼体约 4.86 公里，脚本另核对同门牌的 Foursquare 与 Overture 两条记录，采用楼体参考点，营业状态仍待核。

[街图脚本](map/atlas.py)将 37 个案例分成 11 批 Overpass 请求，每案生成对照图与细节图。画布 352 × 232，以视图中心纬度的余弦缩放经度，北向上，裁切、简化后写入 [atlas.json](map/atlas.json)。按范围取舍道路、建筑和水系，不用于导航。2026-12-29 的 OSM 数据基准时间为 15:26:19 至 16:03:17 UTC，各批时间戳和原响应哈希见 `files`。独立的选址要素响应基准时间为 15:55:06 UTC。[区域图](map/coast.py)以 7027 旧点为中心用方位等距投影，另存 [coast.json](map/coast.json)。

## 复查

在仓库根目录，用 Python 3.13 和[项目依赖](../../../requirements.txt)。以下命令只读已提交的输入，检查决策表、距离、几何、街图与区域图，不访问网络或重写结果。

```sh
D=sources/field/dec_mexico
python "$D/audit.py"
python "$D/map/atlas.py"
python "$D/map/coast.py"
```

用同一距离函数独立核对影片中的两组端点。预期依次为 316.34、315.79、99.04 米。

```sh
python - <<'PY'
import csv
from tools.verify import distance

def index(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {p["id"]: p for p in csv.DictReader(f)}

root = "sources/field/dec_mexico/"
s = index(root + "signals.csv")
new = index(root + "extra.csv")
old = index("data/revised/stops.csv")
for a, b in [(new["add-a2fa8a247793f"], old["k-9e349e20ce418"]),
             (s["9469356"], s["6795425"]), (s["12296890"], s["11786131"])]:
    print(f"{1000 * distance(a, b):.2f} m")
PY
```

若持有原始缓存，可进一步从源文件重放。下面的路径是示例目录，可换成任意本地路径。

```sh
C="$HOME/.cache/one-way-feast"
M="$C/qa/proof18/mexico"
python "$D/extract.py" --cache "$M/download"
python "$D/audit.py" --raw "$M/osm/approved2.json"
python "$D/map/atlas.py" --archive "$C/qa/proof181/tiles"
python "$D/map/coast.py" --archive "$C/art"
```

- 缺少 Parquet 时，仅给第一条提取命令追加 `--fetch`，从[镜像文件入口示例](https://huggingface.co/buckets/gperaza/mxcensus/resolve/denue_202605_01.parquet)按清单补齐。32 份合计 424,867,303 字节。默认校验数据和输出，不需要 `--write`。
- `approved2.json` 是 `places.ql` 的原响应，街图缓存为 `map/0.ql` 至 `map/10.ql` 对应的 `0.json` 至 `10.json`。可在 [Overpass Turbo](https://overpass-turbo.eu/) 查看查询。动态数据库会变化，重新查询不保证与原响应逐字节相同。没有历史响应时仍可运行第一组离线校验，不能据此声称已核对原始响应。
- 区域图使用 [Natural Earth 陆地](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip) 和 [一级行政区界](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_1_states_provinces_lines.zip)，分别放在 `$C/art/globe/ne_10m_land.zip` 和 `$C/art/brazilmap/admin_1_states_provinces_lines.zip`。脚本检查两份压缩包的哈希。
- 脚本校验存档、链接格式和地理约束，不自动重新阅读外部网页。复查营业状态、店号与铺位时，请打开各决策表的 `url` 和以竖线分隔的 `support`，并区分历史票据、品牌目录和实时营业证据。

## 来源与归属

**Fuente: INEGI, Directorio Estadístico Nacional de Unidades Económicas (DENUE), mayo de 2026.** [INEGI 名录](https://www.inegi.org.mx/app/mapa/denue/) · [自由使用条款](https://www.inegi.org.mx/inegi/terminos.html) · [mxcensus 转换项目](https://github.com/CentroFuturoCiudades/mxcensus)。镜像由第三方维护。本项目自行筛选、摘录、比对、判定、变换坐标和制图。上述分析与结果不代表 INEGI 的立场，未获其背书。

**© OpenStreetMap contributors** · [版权与归属](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。OSM 几何及由其生成的街图数据按该许可提供。区域底图 **Made with Natural Earth**，采用[公有领域数据](https://www.naturalearthdata.com/about/terms-of-use/)。
