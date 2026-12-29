# 旧地址能补回几站？

2026 年 12 月 29 日（UTC），我们从中国内地 34 个城市的 63 组待核记录中，补回了 **13 个城市的 17 站**，其中肯德基 7 站、麦当劳 10 站。8 站定位到建筑，9 站定位到地块。另有 3 组已在路线上，1 组与本批另一组归并，3 组排除错误对应，39 组待核。

[看南宁街对面的两个门牌](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-f6d6eaed83ce9) · [看石家庄的两个旧点](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-04f96e4ae10a8) · [逐组判断](review.csv) · [新增表](extra.csv)

| 品牌 | 待核组 | 新增 | 已收录 | 归并 | 排除误配 | 仍待核 |
|---|---:|---:|---:|---:|---:|---:|
| 肯德基 | 22 | 7 | 0 | 0 | 0 | 15 |
| 麦当劳 | 41 | 10 | 3 | 1 | 3 | 24 |
| 合计 | 63 | 17 | 3 | 1 | 3 | 39 |

## 三个容易数错的例子

- **南宁，第 5 组。** 肯德基盛天地店（`NNG060`）的商户名单和分店页写中越路 8 号。旧坐标却在对面的 [7 号](https://www.openstreetmap.org/way/1551346368)内。采用标有 [8 号的盛天华府地块](https://www.openstreetmap.org/way/1004738666)，三个铺号计一家。新旧参考点相距 147 米。旧点原来就没进路线，此次增加一站。
- **石家庄，第 31、39 组。** 两组历史坐标相距 2.53 公里，区名写法也不一致。两组都指向中山东路 188 号，回查的是同一条[麦当劳公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E7%9F%B3%E5%AE%B6%E5%BA%84%E5%B8%82&page=2)（快照第 2 页第 7 行）和同两条历史名单记录。只采用一次明确标注门牌的[北国商城楼体](https://www.openstreetmap.org/way/802148977)。两旧点分别距新点约 3,147 米、2,770 米。
- **上海与北京，第 46、52 组。** 上海第 46 组的裕民南路 68 弄 1 号与周祝公路 268 弄 1 号都以“68 弄 1 号”结尾，完整门牌不同，排除这次配对。北京第 52 组的望京街 9 号已用英文 `9 Wangjing St` 收录，保留原站。门牌比较既要查截短后的误配，也要查翻译造成的漏配。

## 样本怎么选

固定对照 [v1.7.0 的 66,623 个编号](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/data/fieldcheck)。审计脚本从[目录复核](../dec_stores/)之前的底表依次应用该批及[商场复核](../dec_venues/)的增撤。仅把地区码为 CN 的同品牌点作为近邻。

从[历史待核表](../../../data/review.csv.gz)挑出地址含数字门牌、能接到店名或商户资料的线索。旧坐标到最近对照点的球面距离取整到米后大于 1,000 米。保留初筛误配和不能判定的组。这里的 `ref` 是历史候选组，不能当作旧路线中的站号。63 个不同的 `ref` 对应 62 个不同的公示页行或区域编号。

这是定向抽查。优先查有门牌、能找到对照资料、旧点周围收录较稀疏的地点，会漏掉无地址、地址缺字、邻店密集以及没有可用旧点的地区。**17/63 不能外推全国漏店率。** 历史活动名单与地图资料可能沿用同一旧址。核到门牌仍不能确认当前营业、公众准入或楼内入口。

## 证据和取舍

[审查表](review.csv)与[来源行索引](documents.csv)、[场所表](sites.csv)、[距离表](checks.csv)用 `case` 连接。新增表用 `review_id=door-组号` 回查。`documents.csv` 的 100 行包括跨期和跨组重复引用，不能算作 100 份独立证据。

| 来源标识 | 引用行 | 如何回查 |
|---|---:|---|
| `22` | 35 | [2022 年礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)，按表头后第 1 行起算 |
| `23` | 41 | [2023 年 6 月活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)，同上 |
| `cmpay` | 20 | [商户兑换名单](https://api.jifenfu.net/cmpay/web/common_kfc_address.html)引用的 [address.js](https://api.jifenfu.net/cmpay/web/js/address.js)，行号与城市数组内序号均从 1 起算 |
| `spdb` | 4 | [浦发银行活动表](../dec_bank/)，用页面、城市及表内序号回查。上海 `shops` 为 2023 年活动，`ct` 日期未明 |

前两种 `receipt` 为解析出的店名、换行符和地址拼接后的 UTF-8 SHA-256。`cmpay` 对解析后的单项字符串取 SHA-256，`spdb` 沿用银行筛查表的 `name_key`。兑换表资料日期未确定。行号对应留存版本，现网页可能已改变。

**麦当劳。** 对照 [2026 年 12 月 26 日公示索引](../../cn/notice-lookup.csv)的城市、页、行和店名摘要。所选行的证照链接均只出现一种路径编号，这个编号只用于筛查。新增的十家另核完整公示店名，见[公示对应表](evidence.csv)。第 26 组门牌指哈尔滨，旧坐标落在济南。第 36 组黄岛旧点与市南区香港中路不符，香港中路永旺的地图门牌为 74 号，名单为 72 号，未据此认定同店。

**肯德基。** 用 [2026 年 8 月区域目录](../../regional/cn-kfc.csv)中标记为 `restaurant_name` 的编号，对照审查表链接的分店页及商户门牌。旧点距该编号格点须小于 1.5 公里。7 个新增点都有兑换名单记录，且距格点小于 900 米。目录只给两位小数，坐标系未确认，不能用格点定位。第 15 组的 2088 号和 2088–2098 号、第 7 组的 193 与 195 号都需保留门牌范围或分隔。第 21 组的旧坐标虽离最近肯德基约 5.66 公里，也离所指云山大道约 492 米，暂缓采用。

**位置。** [56 个地图地物](places.geojson)保留对象版本和 2026 年 12 月 29 日 07:01:51 至 07:11:59 UTC 的底图时间。用 WGS84 经纬度平面上的多边形质心，保留七位小数，要求仍在轮廓内。`radius_m` 是到最远外环顶点的球面距离向上取整，本批为 52 至 182 米。它描述轮廓尺度，无法保证柜台离参考点有多远。10 处带额外的 `check` 标记，需留意地块名差异、定位范围或附近同名店等问题。

- `old_gap_m` 与 `nearest_m` 分别从待核旧坐标、采用后的参考点量到各自最近的旧版同品牌站。所有新增点距旧版同品牌站超过 500 米，本批同品牌新增点两两至少相距 500 米。距离只供筛查。
- `shift_m` 为待核旧坐标到新参考点的距离。`footprint_gap_m` 量旧点到所选面，落在面内记零。`road_m` 量该面到所选道路中心线。后两者先在经纬度平面上找最近点对，再算球面距离。
- 除第 37 组外，轮廓到参照道路均不足 60 米。北京珠江摩尔 8 号楼距北清路约 554 米，另核园区范围与楼号。第 41 组参照公示店名中的天坛南街，地址为营盘西街。第 58 组品牌写海宇道，地图写海宇路。新城凯虹与旧版的定海凯虹相距约 9 公里，分开计站。

## 离线复核

在仓库根目录使用装好[项目依赖](../../../requirements.txt)的 Python 环境运行。以下两条默认只读，不访问网站。

```sh
.venv/bin/python -B sources/field/dec_recheck/audit.py
.venv/bin/python -B sources/field/dec_recheck/map/atlas.py
```

第一条从选定的 63 组开始，核对历史编号、门牌、品牌公示或区域编号、相关地物、部分邻店和距离，重算并逐字节比较 `extra.csv`、`checks.csv`、`evidence.csv`。加 `--write` 只重建这三张表。脚本不会重新从全国筛选样本，也不会替代对旁证网页和待核理由的人工判断。

如有原始缓存，可给第一条单独或组合添加下列参数。路径按本机目录替换。

```sh
.venv/bin/python -B sources/field/dec_recheck/audit.py \
  --mcd /path/to/cache --bank /path/to/bank \
  --locations /path/to/reserve --boundaries /path/to/city
```

- `--mcd` 读取 `cn/card.html` 与 `fields/chinam/campaign.html`，按[历史表解析方法](../chinam/)检查表指纹、店名及门牌。
- `--bank` 读取 `ct.html`、`shops.html` 和 `address.js`，核对所引商户记录。
- `--locations` 读取 `checks/<区域编号>.html` 和 `old0.json`、`old16.json`、`old32.json`、`old48.json`、`old64.json`、`old80.json`，检查分店页、地图版本、所选标签和几何。
- `--boundaries` 使用[分城核查缓存](../dec_city/)，核对新旧点所在的城市，并复查第 26 组错位。

## 34 幅街区图的取图与回放

[地图文件](map/districts.json)为 17 站各存一幅局部图和一幅旧点对照图。两图北向上，各自带比例尺。石家庄的对照图保留两个旧点，南宁中越路另画街对面的轮廓。底图经局部等距圆柱投影、裁切、简化和取整，远景会省略小巷和楼宇。图上旧点来自待核表，距离单位为米，不用于步行导航。

[制图脚本](map/atlas.py)不自行联网。无参数时，从仓库内的数据重新计算每张图的范围、标记、距离、比例尺及场所轮廓，检查存储的道路等背景图层路径。要逐字节复验背景图层，需要原始的四份 Overpass JSON，按查询顺序命名为 `0.json` 至 `3.json`。原快照的底图时间为 2026 年 12 月 29 日 07:21:02 UTC，各份响应的 SHA-256 见地图文件的 `files` 数组。

```sh
.venv/bin/python -B sources/field/dec_recheck/map/atlas.py --archive /path/to/maps
```

如需另取一批新底图，可依次提交 [0](map/0.ql)、[1](map/1.ql)、[2](map/2.ql)、[3](map/3.ql) 四份查询。下例使用新目录。按服务端提示控制请求间隔，遇忙时停止，保留原始响应。线上索引会滚动，新响应通常与历史快照不同。

```sh
maps="$(mktemp -d)"
for i in 0 1 2 3; do
  curl --fail --show-error --silent --data-urlencode "data@sources/field/dec_recheck/map/$i.ql" \
    https://overpass-api.de/api/interpreter --output "$maps/$i.json" || break
done
printf '%s\n' "$maps"
```

收齐并核实四份响应后，只有决定更新仓库底图时才运行以下命令。第一行生成新的 `districts.json`，第二行回放同一批数据。

```sh
.venv/bin/python -B sources/field/dec_recheck/map/atlas.py --archive "$maps" --write
.venv/bin/python -B sources/field/dec_recheck/map/atlas.py --archive "$maps"
```

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。肯德基区域编号与分店词来自 © 2026 [BizLocationDB](https://bizlocationdb.com/)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 筛选和对照。历史输入来源及许可见[项目声明](../../../NOTICE.txt)。商户和品牌网页仅提供核对依据，仓库不分发原始完整名单。
