# 如果补进临平这一站，要多走多远？

**联合线增加 36.745 米，麦当劳线增加 221.803 米，肯德基线不变。** 联合线原本就在两家肯德基之间经过临平一带。最近的已收录麦当劳距候选点约 2.992 公里。绕行增量只计算改道后比原路段多出的距离。

这是一次模拟。[补漏版 v1.9.0](../../../data/fieldcheck/stops.csv)的站点、顺序、里程和下界证书都未改动。只在两条开放路线中各插一次，保留全部旧站的先后次序。

| 路线 | 尝试位置数 | 原相邻站序号 | 原段 km | 前站到临平 km | 临平到后站 km | 增加 km |
|---|---:|---|---:|---:|---:|---:|
| 联合 | 67,198 | 13,185 → 13,186 | 3.299109 | 0.999268 | 2.336586 | 0.036745 |
| 麦当劳 | 42,300 | 9,043 → 9,044 | 54.996409 | 2.991588 | 52.226624 | 0.221803 |

[计算结果](result.json)中 `before` 和 `after` 含原站编号、坐标及从 1 开始的原序号。`insert_seq` 是模拟插入后的新站序号。`total_km`、`new_total_km` 和 `delta_km` 分别是原里程、模拟里程及增量。各项独立舍入。

[在网页上切换两条路线](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=sources) · [底图提取与复算](map/)

## 这个点能确认到哪里？

[待核组](../../../data/review.csv.gz) `m-82cc9a5714214` 因置信度低被搁置。[归组台账](../../../data/lineage.csv.gz)把它接回[原始记录](../../../data/inputs/world.csv.gz)中的 Foursquare 和 Overture 两行。两行都写麦当劳，没有街址，坐标同为东经 120.2983800°、北纬 30.4253700°。[Overture 提供方表](../../overture/upstream.csv.gz)列出主来源 Meta。两条记录可能并不独立。实验原样使用这个点，未移动到商场中心。

- [杭州公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E6%9D%AD%E5%B7%9E%E5%B8%82)在 [2026 年 12 月 26 日索引](../../cn/notice-lookup.csv)第 1 页第 3 行可核到“麦当劳杭州临平利群餐厅”的名称摘要。[2022 年礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)第 4401 行与 [2023 年活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store/)第 3745 行均写临平北大街 **134–136 号**银泰百货一楼。行号不含表头。
- [杭州日报](https://news.sina.com.cn/c/2007-10-25/053512782844s.shtml)和[浙江日报](https://zjrb.zjol.com.cn/html/2007-10/01/content_289479.htm)记载，利群购物中心于 2007 年成为银泰百货临平利群店，位于北大街中段。[旧名单](https://creditcard.cmbc.com.cn/active/web/wonderful/active/history/mcDonald_mj/zj_list.shtml)写北大街 **58 号**利群购物中心一楼。[临平区融媒体中心](https://www.hi-lp.cn/tt/202610/t20261012_7749907.shtml)于 2026 年 10 月报道，银泰百货位于北大街 **132 号**，一楼正在调整品牌布局。[旧址餐厅页](https://us.trip.com/restaurant/china/hangzhou/detail/mcdonalds-hangzhoulinpingliqun-11295756/)和[电话目录](https://www.chahaoba.com/0571-86145770)对 58 号和 132 号列出同一联系电话，仅作旁证。
- [临平区](https://www.openstreetmap.org/relation/3221184)内的[银泰百货](https://www.openstreetmap.org/way/1184598372)是零售用地，原点在地块外约 7.4 米，距质心 56.0 米。先前[同名冲突对照](../dec_leads/)中的[银泰百货](https://www.openstreetmap.org/way/331855225)位于[上城区](https://www.openstreetmap.org/relation/4591409)，本次未采用那一栋。

公示只能核店名。综合历史地址、商场沿革和原始点位置，证据支持到商场层级。三个门牌写法的缘由、是否迁铺、实际入口和当天营业情况均未确认。

## 如何复算

在仓库根目录用项目 Python 环境执行。默认只读、离线，重算并逐字节对比结果。只有显式加 `--write` 才会重建本目录的 `result.json`。

```sh
.venv/bin/python -B sources/field/dec_linping/audit.py
.venv/bin/python -B sources/field/dec_linping/audit.py --cache "$HOME/.cache/one-way-feast"
```

第一条核对原始记录、归组、提供方、公示索引、[地块几何](geometry.csv)及两条路线。全库按品牌查重，包含原始国家字段为空的记录。排除本组后，原始输入中最近的麦当劳是 `node/9335017025`，相距约 11.727 公里。补漏版另有[临平华元欢乐城](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-a47ce6d912f3f)一站，采用地块参考点，位置仍待核实。它是麦当劳线本次模拟插站的前一站。

取半径 6,371.0088 公里的球体，在每对相邻旧站之间计算两段新弧长之和减原弧长。首尾另各试一次，只增加一段。比较全部位置的未舍入增量，不重新优化原顺序，不推断全局最短。地块边距按[局部平面](../../cnroad/audit.py)计算。

[球面检查](../../../tools/verify.py)覆盖各自最小增量位置插入后的整条路线，移除被替换的旧边。两条模拟线均未检出短弧内部交叉或正长度重叠，角容差为 2 × 10⁻¹⁰ 弧度。新点与旧站不同坐标，联合线仍有 49 段原有零距离边，麦当劳线仍有 1 段。检查跳过零长度边，未排除所有端点接触或容差内的情形，也未逐一检查未选位置。

第二条另需缓存中的 `field/cn-public/`、`cn/card.html`、`fields/chinam/campaign.html`、`qa/proof16/cnmatch/detail.json` 和 [dec_city](../dec_city/) 使用的 `qa/proof16/city/7.parquet`。它复查公示页行摘要、两期 HTML 名称和街址、[Overpass 快照](../dec_leads/snapshot.json)及行政区归属。报刊和其他网页为人工核查，脚本不访问网页。

原点来自 [Foursquare OS Places](../../fsq/)（© 2026 Foursquare Labs, Inc.，Apache 2.0）和 [Overture Maps](../../overture/)（Meta，CDLA Permissive 2.0）。地块摘自 2026-12-27 16:07:04 UTC 的 Overpass 快照，区界来自 Overture Maps 2026-12-16.0 的 OSM 数据。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。地物节选、比对和里程模拟由本项目完成。完整来源及授权见 [NOTICE.txt](../../../NOTICE.txt)。
