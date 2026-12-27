# 用麦当劳公示与开放建筑数据复核门店

全国筛查留下 **191 条待核线索**。结合历史街址、邻路、建筑范围和既有记录，[本表](extra.csv)采用六省市 14 个建筑参考点，[另一表](../dec_extra/extra.csv)采用其他九地 9 个。合计 **23 处、21 个公示地区**，其中滁州、黄冈和东方在[复核版](../dec_city/revised.csv)中尚无麦当劳点。其他批次独立核查的地区可能与筛查线索重合，不把线索数累计进路线。

## 全国筛查

[官网公示目录](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo)按 [2026 年 12 月 26 日快照](../../cn/disclosures.csv)统计，共 314 个地区、1,039 页、8,620 行。公示只供比对。采用[既有名称归一规则](../../cnroad/audit.py)，其中 4,284 行可唯一对应到 [2022 年礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)或 [2023 年活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)。两期可能沿用同一旧址。另以地标名、城市前缀和餐厅后缀组合对照公示名摘要。

从 [QLever OSM Planet](https://qlever.dev/osm-planet) 选取[商场](../../cnroad/mall.rq)、[零售场所](../../cnmalls/retail.rq)、[商业用地](commercial-land.rq)及[商业楼宇](commercial-buildings.rq)。按 OSM 编号去重，保留规范名至少四个字符、含汉字且质心明确落入一个[公示地区](../dec_city/)的地物，排除道路名、学校等。52,962 个候选地物覆盖 312 个地区。无中文名、未绘制或分类不同的建筑会遗漏。

| 同一批公示行逐步筛选 | 行数 |
|---|---:|
| 地标名出现在旧店名或旧地址，或组合店名命中公示摘要 | 1,096 |
| 在该查询范围内双向唯一，排除 cnroad、cnmalls、chinam 已审摘要 | 763 |
| 距[复核版](../../../data/revised/)最近同品牌点超过 1 公里 | 358 |
| 距[原始输入](../../../data/inputs/)最近同品牌点也超过 1 公里 | 285 |
| 有效面内质心，初筛半径约 200 米以内，并排除附近候选冲突 | 191 |

[统计结果](screening.json)的 191 行中，57 行有地标名在两期地址出现，或同时出现在名称与地址中。另 94 行能用地标组合命中公示名，40 行只在历史店名或地址中匹配。三组分别采用 5、13、5 处。共有 144 行能接到历史表，最终 23 处均有活动表街址，17 处也有礼品卡表佐证。未对其余全部线索作否定判断。

同城地标名即使在查询结果中唯一，也可能认错分店。台州的 [锦江百货](https://www.openstreetmap.org/way/900586606)位于椒江区，两期历史店名却指温岭，未采用。上海、杭州另抽查 923 行公示，只有 45 行能在样本中匹配街名和数字门牌，两套同品牌点各避开 1 公里后为零。最终沪杭三处依靠楼名、历史店名和邻路定位。杭州大厦有同名前缀，用“501”和景昙路区分。

## 六省市的 14 个建筑参考点

| 省市 | 数量 | 楼宇 |
|---|---:|---|
| 上海 | 2 | 周浦海印·哈邻里、罗店宝龙广场 |
| 江苏 | 4 | 南京龙湖·紫金 mall、淮安吾悦、连云港海州吾悦、泰兴鼓楼新天地 |
| 浙江 | 3 | 杭州大厦 501、台州意得、舟山定海凯虹 |
| 安徽 | 2 | 滁州苏宁、滁州万达 |
| 江西 | 1 | 南昌经开天虹 |
| 湖北 | 2 | 武汉万隆、黄冈万达 |

[逐条证据](evidence.csv)用公示页码、页内行号、历史表行号和摘要定位，均从 1 起算，历史表跳过表头。官网会调整顺序。舟山[楼宇](https://www.openstreetmap.org/way/482784485)可核至东瀛路 199 号。黄冈、滁州两处万达使用商场地块内唯一已绘的商业或零售楼。泰兴未能单独确认 6 号楼，滁州苏宁附近地图写天长路，历史地址写天长西路。

23 个坐标均取 OSM 建筑轮廓的面内质心，距最远顶点 47.2 至 156.4 米。建筑至邻路的距离按局部等距圆柱投影计算，最远约 120 米。全批最近两点相距 2.14 公里，距离复核版和原始输入中最近同品牌点分别至少 1.46 和 1.06 公里。逐表证据中的最近点仅比较内地记录。未核实商铺、入口、楼层和当前营业状态，不能排除迁址。

## 离线核查

在仓库根目录运行以下命令，从[节选几何](geometry.csv)、[记录与摘要](snapshot.json)和仓库原表复算距离、检查面与街道并逐字节比较两批证据和建议表。两批均支持 `--write` 重建各自的两张表。

```sh
python3 -B sources/field/dec_east/audit.py
python3 -B sources/field/dec_extra/audit.py
```

原始缓存齐全时可进一步验证公示、两期历史表、Overpass 原响应和行政归属。以下命令中的目录可换成自己的缓存路径。

```sh
CACHE="$HOME/.cache/one-way-feast"
for AREA in dec_east dec_extra; do
  python3 -B "sources/field/$AREA/audit.py" --cache "$CACHE" \
    --osm "$CACHE/qa/proof16/cnmatch" --boundaries "$CACHE/qa/proof16/city"
done
python3 -B sources/field/dec_east/screen.py --cache "$CACHE"
```

[全国复算](screen.py)使用缓存中的 `zh-open/{mall,retail}.csv` 和 `qa/proof16/cnmatch/{mosaic,merged}.csv`，对应上述四个查询。商业楼宇查询曾中断，按 OSM 标识续取，重叠的 2,439 行逐字节相同后去重。原表校验值见统计结果。完整门店名录、联系信息、全量几何及行政边界缓存不随库发布。

[街道核查](region.ql)与[建筑补查](infill.ql)的 Overpass 数据时点为 2026-12-27 16:14 和 16:16 UTC。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。行政归属另经 [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) 的 OSM 行政区核对。选取几何、计算质心、排重和判断由项目完成，详见[来源与许可](../../../NOTICE.txt)。
