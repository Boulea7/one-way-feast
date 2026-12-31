# 从一站追到原始记录

## 先选路线，再按 `id` 查站点

| 版本 | 路线目录 | 肯德基 | 麦当劳 | 联合 | 所需点表 |
|---|---|---:|---:|---:|---|
| v1.9.1 补漏版 | [fieldcheck/](fieldcheck/) | 25,141 | 42,317 | 67,458 | [完整点表](fieldcheck/stops.csv) |
| v1.4.0 复核版 | [revised/](revised/) | 24,548 | 41,867 | 66,415 | [完整点表](revised/stops.csv) |
| v1.2.0 扩展版 | [records/](records/) | 24,375 | 41,828 | 66,203 | 底表 + 两批增补 |
| 同站重排对照 | [records/control/](records/control/) | 24,159 | 41,719 | 65,878 | 底表 + 首批增补 |
| 补站版 | [updates/](updates/) | 24,159 | 41,719 | 65,878 | 底表 + 首批增补 |
| 影片版 | [routes/](routes/) | 24,126 | 41,717 | 65,843 | 底表 |

每个目录的 `kfc.csv`、`mcd.csv`、`both.csv` 分别给出肯德基、麦当劳和联合行程。联合行程将两组点一起排序。每个编号代表一个推定门店或参考点，仍可能有漏收、误收、重复或迁址，无法保证今天营业或允许公众入内。
**直接取最新路线。** [stops.csv](fieldcheck/stops.csv)已将联合行程和两条单品牌行程合在一张表。看联合行程按 `both_seq` 排序，单品牌行程先筛选 `brand` 再按 `single_seq` 排序。首站没有来程，里程记零。后续出现零里程时，可以对比两站坐标。

```python
import csv
from pathlib import Path

with Path("data/fieldcheck/stops.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
for brand in ("kfc", "mcd", "both"):
    stops = rows if brand == "both" else [s for s in rows if s["brand"] == brand]
    prefix = "both_" if brand == "both" else "single_"
    plan = sorted(stops, key=lambda s: int(s[prefix + "seq"]))
    print(brand, len(plan), plan[0]["id"], plan[-1]["id"], plan[-1][prefix + "total_km"])
```

### 哪些零米值得查？

补漏版的 **67,458 个编号分布在 67,389 个坐标**。联合行程有 69 对相邻门店共用坐标，其中 68 对跨品牌，另 1 对都是麦当劳。把首站排除后，筛选 `both_leg_km` 等于零的记录，可以找到每对的后一站。室内通道和楼层间的步行距离未测。

| v1.9.1 联合站次 | 编号与次序 | 证据 |
| --- | --- | --- |
| 15,881 → 15,882 | `add-711076f5dd1f0` → `m-f1ba72b3d59c8` | 曼谷暹罗百丽宫，[五楼 TH261 与首层 TH231](../sources/field/dec_stores/secondary.csv)。[短片](https://boulea7.github.io/one-way-feast/?view=zero&pair=TH261&t=12)从首层拍到五楼，实际站序由求解器决定。 |
| 24,083 → 24,084 | `add-265c0e1b6ca4d` → `add-26779afcd061e` | [秦皇岛万达](../sources/field/dec_sites/)的 1025、1026 铺合为一家麦当劳，1033 铺是一家肯德基。两站使用同一地块参考点。 |

### 对照不同版本的变动

以下两张表都以[三分钟影片使用的复核版](revised/)为基准。位置或资料修订在两表各出现一次，按 `id` 合并计数。

| 变动 | [新增和修订表](fieldcheck/extra.csv) | [撤换表](fieldcheck/remove.csv) |
| --- | ---: | ---: |
| `add` 新增 | 1,335 | 0 |
| `move` 校正位置 | 33 | 33 |
| `edit` 修订资料 | 38 | 38 |
| `omit` 移出 | 0 | 292 |
| 合计 | 1,406 | 363 |

合计 **1,698 项变动，净增 1,043 个编号**。移出的 292 条中，176 条用 `same_as` 指向保留编号，其余 116 条暂移。完整点表 `stops.csv` 的 `action` 会沿用旧版标记。统计变动请用这两张表，或按编号对照两个版本的点表。

从 [v1.9.0 的 67,197 站](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck)到 v1.9.1，[三批核查](fieldcheck/)带来 262 站，另暂移 1 个编号，净增 261 站。商场、建筑或街区的参考点并不代表实际入口。[306 张平面轮廓](../sources/field/dec_models/)对应 375 个编号。可用[肯德基编号与距离对照](../sources/regional/citations.md)核查同名和同格的门店。

从 [v1.8.1 的 66,718 站](https://github.com/Boulea7/one-way-feast/tree/v1.8.1/data/fieldcheck)到 v1.9.0，分十批新增 506 站、校位 22 站、修订资料 6 站、归并 27 个编号，净增 479 站。[分批复核说明](../report/DATA.md)列出每批来源。查一处变更时，按 `review_file` 中的相对路径找原表，多个文件用 `|` 分隔。

[v1.8.1 墨西哥核查](../sources/field/dec_mexico/)相对 v1.8.0 有 37 项变动。新增 16 站、校位 2 站、归并 17 个重复编号、另移出 2 站，净减 3 站。这些变动已计入上表。v1.9.0 又[归并 11 个墨西哥旧编号](../sources/field/dec_mexico_id/)，两轮分开保留。

### 对照旧版

[底表](stores.csv)冻结于 2026 年 12 月 19 日。[首批增补](updates/extra.csv)含 35 站，[第二批增补](records/extra.csv)含 325 站。三表的列不同，请按列名读取。下例只用 Python 3 标准库，按访问顺序取出扩展版联合行程的坐标。

```python
import csv
from pathlib import Path

def read(path):
    with (Path("data") / path).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)

points = {}
for table in ("stores.csv", "updates/extra.csv", "records/extra.csv"):
    for row in read(table):
        assert row["id"] not in points
        points[row["id"]] = row

coords = []
for stop in read("records/both.csv"):
    point = points.pop(stop["id"])
    coords.append((float(point["lat"]), float(point["lon"])))
assert not points and len(coords) == 66203
```

两批增补分别见[首批依据](updates/README.md)和[扩展版复核表说明](records/README.md)。下文介绍影片底表的形成与复核。

## 追查影片版第一站

双品牌第一站在夏威夷考艾岛。打开 [both.csv](routes/both.csv)，用首行的 `id` 去 [stores.csv](stores.csv) 查到 Eleele 的 4469 Waialo Rd。想知道坐标从哪来，可以在仓库根目录运行下面的代码。只需 Python 3 标准库。

```sh
python3 - <<'PY'
import csv, gzip, hashlib
from pathlib import Path

def rows(name):
    path = Path("data") / name
    with (gzip.open if name.endswith(".gz") else open)(
            path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)

sid = next(rows("routes/both.csv"))["id"]  # 也可以直接填入其他站的 id
shop = next(r for r in rows("stores.csv") if r["id"] == sid)
links = {(r["source"], r["source_id"]): r for r in rows("lineage.csv.gz")
         if r["id"] == sid}
print(sid, shop["city"], shop["address"], shop["lat"], shop["lon"])
assert len(links) == int(shop["evidence"])
assert sum(r["disposition"] == "anchor" for r in links.values()) == 1
for r in rows("inputs/world.csv.gz"):
    key = r["source"], r["source_id"]
    if key not in links:
        continue
    item = links.pop(key)
    if item["disposition"] == "anchor":
        digest = hashlib.sha256("/".join((r["brand"], *key)).encode()).hexdigest()
        assert sid == r["brand"][0] + "-" + digest[:13]
    print(*key, item["disposition"], item["offset_m"], r["updated"])
assert not links
PY
```

这家店的定位来自 All The Places。Foursquare、OpenStreetMap 和 Overture 的记录分别离它 1.3、2.7、8.9 米。追查 Overture 时，继续用它的 `source_id` 查[提供方表](../sources/overture/upstream.csv.gz)。本例的主来源是 Meta，另有两行说明置信度和营业状态字段来自哪里。**来源数量不等于独立核实次数**，Overture 也可能引用其他三份数据中的记录。

## 读表

CSV 为 UTF-8，首行为列名，扩展名 `.gz` 表示用 gzip 压缩。请用 CSV 解析器读取带逗号的地址。编号、地区码和店号按文本处理。空白表示未提供、未保留或不适用。名称、地址和参考编号等字段经过清理，可能截短或因疑似联系方式、表格公式而清空。

### 门店和行程

| 表与字段 | 含义 |
|---|---|
| `stores.csv` → `id`, `brand` | 快照内唯一门店编号，按上例的主记录生成。换源或更换主记录可能改变编号。`kfc` 为肯德基，`mcd` 为麦当劳。 |
| `lat`, `lon`, `country` | 主记录的纬度、经度，十进制度，南纬和西经为负。保留七位小数不代表实测精度。两字母地理代码按地图单元推定，共 164 种。 |
| `region`, `city`, `address`, `name`, `ref` | 地区、城市、地址、店名、来源参考号。逐字段取距主记录 100 米内按优先序首个非空值，可能来自不同记录。`ref` 不保证唯一。 |
| `sources`, `evidence`, `flags` | 来源列表、组内记录条数、核对提示。列表用竖线分隔，同一来源可有多条。 |
| [routes/](routes/) → `seq`, `id`, `leg_km`, `total_km` | 从 1 开始的访问序号、关联门店编号、上一站至本站的千米数、到本站累计千米数。首站两项为零，末站后不加返程。双品牌有一对同坐标异品牌店，因此另有一段为零。 |
| [places.csv](places.csv) | 7,330 条 Natural Earth 聚居地参考点。`name`、`zh` 为原名和中文名。网页在同一地理代码内选 25 千米以内最近点供搜索。附近地名不能当作门店实际地址。[提取脚本](../tools/places.py) |

`flags` 可叠加。优先复查仅一种来源的 `single`、主记录来自 Overture 或 Foursquare 的 `check`、距另一同品牌主记录不足 150 米的 `near`（含待核组），以及组内有记录偏离超过 125 米的 `displaced`。`corrected` 表示组内有坐标修正，`inferred` 表示主记录未提供地区代码，`coast` 表示地理归属使用了近岸容差，`restricted` 提醒核实古巴点位的准入条件。没有标记也不能推断可以进入。

### 候选记录和去向

[inputs/world.csv.gz](inputs/world.csv.gz) 收录四份来源分别初筛后的 **265,246 条有坐标记录**。以 `(source, source_id)` 为联合键，逐条对应 [lineage.csv.gz](lineage.csv.gz)。每份来源的筛选、版本和许可见下表链接。

| 来源 | 行数 | `source_id` | `updated` 的含义 |
|---|---:|---|---|
| [atp](../sources/atp/) | 48,942 | 原编号加前缀 `atp:` | 采集程序日期 |
| [osm](../sources/osm/) | 54,573 | 地物类型与编号 | 最后编辑日期 |
| [overture](../sources/overture/) | 81,868 | GERS 编号 | 主提供方更新日期 |
| [fsq](../sources/fsq/) | 79,863 | Foursquare 场所编号 | 参考信息刷新日期 |

输入的 `country` 是来源声明，`geo_country` 是[地理判定](../tools/geography.py)。未命中地图多边形时容许在经纬度平面上寻找最近单元，阈值 0.035 度，命中记 `coastal=1`。该容差不移动坐标。`confidence` 为上游可信度，不能据此估计开店概率。`updated` 也不代表到店核查日。

| `lineage.csv.gz` 中的记录 | 行数 | 如何继续查找 |
|---|---:|---|
| `disposition=anchor` 或 `linked` | 218,976 | 用 `id` 查门店表。每组一条主记录，其余为关联记录。 |
| 其他 `disposition` 且有 `id` | 42,565 | 用 `id` 查 [review.csv.gz](review.csv.gz) 的 32,904 个待核组。字段同门店表，附原因 `reason`。 |
| `id` 为空 | 3,705 | 分组前已排除，`disposition` 记录原因。部分人工判断见[复核依据](../sources/eligibility/review-notes.md)。 |

`offset_m` 为修正后记录到本组主记录的球面弦长，单位米，四舍五入至一位小数。无组时留空。要复核修正前坐标请查输入表和[坐标更正表](../sources/corrections/)。[selection.json](selection.json) 的 `decisions` 按输入行计数，`flags` 按入选门店计数。

另有 983 条 ATP 记录缺少坐标，见 [inputs/unlocated.csv.gz](inputs/unlocated.csv.gz)。它们不进入上述流程。[unlocated.csv](unlocated.csv) 只在品牌、地区与规范化地址一致、地址至少十字符且含数字、两表中都唯一时填写 `possible_match`。此提示不增加站点或证据数。

## 怎样决定两条记录算不算同一家店

1. **先检查位置与品牌。** [筛选脚本](../tools/resolve.py) 应用人工排除和 16 条坐标修正，检查上游排除记录、地图归属、地区冲突、[市场退出](../sources/eligibility/)、报告市场与非餐厅名称。不会按财报总数补点。
2. **每组固定主记录。** 按 ATP、OSM、Overture、Foursquare 的顺序处理，同源再按置信度、日期数字、有无地址和编号排序。只比较同品牌、同地理代码且 450 米内的已有主记录。若甲和乙近、乙和丙近，但丙离主记录甲太远，丙不会仅凭乙并入该组。
3. **按证据选择半径。** 默认同源 ATP 26 米，OSM 同类 26 米、异类 52 米，Overture 80 米，涉及 Foursquare 125 米，其余 100 米。规范化地址符合规则时放宽到 300 米，参考号相同且至少三字符时可达 450 米。同源 ATP 或 OSM 若两条非空参考号不同，限制到 0.01 米。可识别的同一上游编号在搜索范围内优先匹配，其次比较地址匹配、距离和主记录顺序。
4. **再判断整组去向。** 按当地 ATP 记录规模、来源、营业标记、时效、地址和最近同品牌主记录距离筛选。部分市场另有核对条件。非 ATP 主记录距 ATP 同品牌关闭点不足 65 米时也会暂缓纳入。判定顺序及例外见脚本的 `eligibility` 与 `build`。待核组可能包括正常营业的店，入选组也可能有误。参见[去重半径敏感性分析](../report/coverage.md)。

[markets.csv](markets.csv) 的 249 行按品牌和**报告市场**汇总，`country` 在此用作报告市场代码，可能合并多个地理单元。归并规则见脚本的 `market_for`。`market` 是市场名，`snapshot` 为入选组数，`single_source` 为其中单来源组数，`locator_rows` 为分组前通过初筛的 ATP 行数。`dense` 依 ATP 行数与报告数之比取 0、1、2，分界为 85% 和 97%，供筛选使用。`benchmark`、`as_of`、`source` 为报告数、日期和出处，`difference` 为入选数减报告数。麦当劳和肯德基的完整市场表日期不同，全球比较请用[同季披露](../sources/brand/)。[区域补充目录](../sources/regional/)单独保存，不加入主表。

## 离线复核影片底表

使用完整仓库，保留 `sources/` 的复核表及上游信息。在装有 NumPy、SciPy、RapidFuzz、GeoPandas 和 Shapely 的 Python 环境中，从仓库根目录运行。下例将重建结果写入新的临时目录，保留原文件。

```sh
set -e
out=$(mktemp -d)
python3 tools/resolve.py --output "$out"
for file in stores.csv selection.json markets.csv unlocated.csv lineage.csv.gz review.csv.gz
do
  cmp "data/$file" "$out/$file"
done
python3 tools/verify.py --skip-replay
```

前六项逐字节比较。若只有 gzip 文件不同，可解压后再比较，以区分压缩器差异。[inputs/snapshot.json](inputs/snapshot.json) 的 `archive_sha256` 对应已发布的 `world.csv.gz`，`raw_sha256` 对应[冻结前](../tools/snapshot.py)的候选表。离线重建不用重下载原始档案。

最后一条命令校验随仓库发布的门店、路线及[摘要](summary.json)。里程取半径 6,371.0088 千米的球面大圆短弧，不代表驾车距离。去掉 `--skip-replay` 可用支持 C++17 和 `__int128` 的编译器重放 [bounds/](bounds/) 中的[下界证书](../solver/bound/)。[全球搜索](../solver/path/)给出可行行程及最优差距上限，未证明全局最短。[iceland.json](iceland.json) 单独记录[八站穷举](../tools/iceland.py)的点集、顺序、最短及次短等统计。

[四组行程摘要](records/summary.json)采用更新的[区域下界](../solver/bound/REGIONS.md)，复算步骤见[扩展版说明](records/README.md)。

门店数据库与路线按 ODbL 1.0 发布。再分发请保留[署名、来源与完整许可](../NOTICE.txt)。
