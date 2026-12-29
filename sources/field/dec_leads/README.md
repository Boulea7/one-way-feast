# 旧址能把麦当劳定位到哪一栋？

[20 组对照](evidence.csv)中，**15 组只支持地块，2 组已在路线，3 组区县冲突。这组对照新增 0 站。** 其中 19 组取自[全国地标筛查](../dec_east/)入围的 191 条线索。另选了未通过双向唯一匹配的杭州银泰百货作为同名冲突对照。样本带有选择偏差，不能外推漏店率。表中坐标指地物质心，不供导航。

用[现版](../../../data/fieldcheck/stops.csv)的 42,032 个麦当劳编号重查，15 个待核地块中有 14 个的最近邻与 v1.7.0 相同。沈阳曙光大厦的最近邻从 `m-565a862ba9ed7` 换成[历史门牌复核](../dec_recheck/extra.csv)补入的奥体万达店 `add-7561be2c92848`，距离由 1.845 公里缩短至 1.691 公里。15 处中距离最短的仍是昆明和谐广场，约 1.273 公里。

## 先查哪几处

| 待核地块 | 质心距补漏版最近麦当劳 | 证据与缺口 |
|---|---:|---|
| 宁波申菱广场 | 49.375 km | 宁波公示第 2 页第 6 行对应两期名单第 4583、3874 行。两期均指象山县石浦镇南屏路 195 号。[商场地块](https://www.openstreetmap.org/way/1473204473)质心落在象山县、石浦镇两层边界内，距[南屏路](https://www.openstreetmap.org/way/1309879329)中心线 56.5 米，地块边缘距路 17.2 米。半径 67 米，未核出门牌或楼栋。 |
| 肇庆尚东又一城 | 42.658 km | 两期街址均含环城东路及商住小区名称。地块离该路 10.8 米，商铺所在楼栋未定。 |
| 杭州赞成太和广场 | 1.872 km | [商业楼](https://www.openstreetmap.org/way/526835899)半径 34 米，距飞云江路 17.7 米。另有住宅楼距路仅 15 米。缺少 17 号门牌和铺位资料，不能排除住宅底商。 |

昆明和谐广场有三个商业楼轮廓，详见[楼栋表](buildings.csv)。其余 13 个地块在所查返回数据中未见楼栋质心，查询范围和建筑类别有限。东莞林润智谷的历史地址写松山湖园区，所用镇界指向大朗镇，保留疑问。历史地址可以重复沿用，均不能证明仍营业。

上海罗店宝龙广场和连云港吾悦广场对应 [dec_east 已有记录](../dec_east/evidence.csv)，前者仅匹配 2023 年名单。另三组同名地标分别错配温岭市与椒江区、临平区与上城区、清江浦区与金湖县。冲突行的道路仅作附近街道对照，剔除的是地标匹配，不能据此否定公示。杭州另有一个同名地块位于临平，附近找到旧坐标。见[独立插站试算](../dec_linping/)，未把它改算为第 16 个地块。

## 方法与复验

取 [2026-12-26 公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo)页行和名称摘要，与[礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)及[活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)按[名称规则](../../cnroad/audit.py)唯一匹配。行号从 1 开始，不含表头。[快照](snapshot.json)只保留选中样本的核验字段、行摘要及地图文件摘要。15 个线索在两期店名或地址中均有地标关键词，街址均含所列道路，地块到该路段不足 80 米。三处双路口另核线段相交，呼和浩特还核了东北方位。未用商业用地标签推断建筑。

在仓库根目录使用项目 Python 环境运行以下命令。

```sh
python -B sources/field/dec_leads/audit.py
python -B sources/field/dec_leads/audit.py --cache "$HOME/.cache/one-way-feast"
```

首条用仓库内[几何](geometry.csv)、[公示索引](../../cn/notice-lookup.csv)和既有数据重算两表，逐字节比较。加 `--write` 可重建两表。查重包括公示摘要、既有补点地物、样本间距以及全球麦当劳[补漏版](../../../data/fieldcheck/stops.csv)和[原始输入](../../../data/inputs/world.csv.gz)的最近邻（`route` 和 `input`）。15 个地块质心在两库中距最近记录均超过 1 公里，仍可能遇到旧点错位或迁址。距离采用球面直线，半径取质心至最远轮廓顶点向上取整至米。道路间距按局部平面计算，`road_gap_m` 从地物量起，`center_road_m` 从质心量起，道路均取所列 OSM 路段中心线。

第二条额外复验公示页行摘要缓存、两期名单原始 HTML、地图和行政区归属，需本地保留 `field/cn-public/`、`cn/card.html`、`fields/chinam/campaign.html`、`qa/proof16/cnmatch/{region,other,detail,infill}.json` 及 [dec_city](../dec_city/) 所用的 `qa/proof16/city/`。两条命令均不联网，均从选定样本开始，不重跑全国筛选。

地块、建筑和道路来自 2026-12-27 Overpass 快照，行政边界沿用 Overture Maps 中的 OSM 数据。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。网页及品牌权利归原权利人所有。
