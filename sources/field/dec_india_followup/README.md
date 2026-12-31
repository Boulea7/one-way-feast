# 印度西南区麦当劳州页复查

2026 年 12 月 27 日（UTC），用[州页快照及网站地图](pages.csv)复查补漏版 v1.7.1 的 666 个印度麦当劳站。**18 个标记距最近同品牌站超过 500 米，当时未据此增站。** 本次接续[上一轮复核](../dec_india/)，范围限于这批页面，无法估算全国漏店数。

下文的距离和行号以 [v1.7.1 站表](https://github.com/Boulea7/one-way-feast/blob/v1.7.1/data/fieldcheck/stops.csv)为准。后续[萨塔拉等地的复核](../dec_satara/)另补入 13 个编号。[v1.9.1 的印度麦当劳](../../brand/quarter/fieldcheck.csv)在[本轮复查](../dec_centres/india/)后共有 686 个编号，未用于重算这份历史样本。

九个州参数中，`andhrapradesh` 和 `madhyapradesh` 返回相同的空列表，不能推断当地无店。其余七页共 240 项。卡纳塔克邦第 44 项缺坐标。239 个标记中有三对重合，共 236 个位置。按半径 6,371.0088 公里算球面短弧，500 米内有一个站的标记 207 个，有两个站的 14 个。距离只用于筛查，近点也可能是不同柜台。

## 哪些值得追查

[18 项逐条判断](cases.csv)按州页文件和列表序号关联[来源记录](links.csv)。11 项距最近原始点不足 1 米，另 3 项相距 16 至 21 米。对应 14 个不同的[待核组](../../../data/review.csv.gz)，其中未确认 9 组、置信度低 3 组、过旧或无日期 2 组。余下 4 项距最近原始点均超过 300 米，包含下列冲突项中的一项。

- **优先 3 项**。Vapi 的 Empress、R T Nagar 的 Shobha Arcade 和 Ulhasnagar 的 Bansuri 都距已收录站超过 2 公里，距原始点不足 1 米，楼名和门牌或铺号吻合。每组至少两条记录，来源可能重叠，最近原始点的 `updated` 均为 2020-12-15。需查近期店号和营业证据。
- **冲突 4 项**。卡纳塔克邦第 33、45 项共享两组编号，标记相隔 1.565 公里。马哈拉施特拉邦第 32 项与第 59 项的街道、街区和邮编相同，标记相隔 7.080 公里，第 59 项靠近已收录站。Himayat Nagar 附近已有同名站。
- **缺少邻近原始点 3 项，其他暂缓 8 项**。其他项中的 RK Cineplex 也满足上述距离和记录数条件，但原始地址未写影院名。[上轮查到的 41 号地址](https://drivethruindex.com/restaurants/in/ts/hyderabad/mcdonalds-41)指向已收录的 City Centre Mall（Source: Drive Thru Index）。

Vapi 的[品牌旧活动表](https://mcdonaldsindia.com/tac.html)分列 Empress 40 号铺和 Gunjan C7/67/1，[District](https://www.district.in/dining/vapi/mcdonalds-2-vapi-locality)也指 G40。已收录的是 Gunjan，距州页第 31 项约 3.4 米。订餐路径 254 写 Gunjan，425 只指向 Valsad 公路。两者都不能证明 G40 仍营业。

## 离线复验

在仓库根目录执行。第一条需要[项目依赖](../../../requirements.txt)和仓库数据。第二条还需按 [pages.csv](pages.csv) 命名的同版 HTML、XML 本地文件。

```sh
.venv/bin/python -B sources/field/dec_india_followup/audit.py
.venv/bin/python -B sources/field/dec_india_followup/audit.py --pages "$HOME/.cache/one-way-feast/qa/proof16/india/"
```

`item` 和网页行号从 1 开始。`raw_row`、`lineage_row`、`stop_row` 分别指[原始输入](../../../data/inputs/world.csv.gz)、[归组台账](../../../data/lineage.csv.gz)、v1.7.1 全球站表的第几条数据，不计表头。

[历史行号索引](stops-1.7.1.csv)按原表顺序仅保留印度麦当劳的行号与编号。脚本用[门牌复查前的登记表](../dec_recheck/audit.py)加上[当批新增记录](../dec_recheck/extra.csv)复原 66,640 站，从中取出印度麦当劳，逐一校验索引。按索引顺序将每行的行号、编号、纬度、经度以英文逗号连接，每行结尾加 LF，不含表头，按 UTF-8 计算 SHA-256，与从 v1.7.1 站表提取的相同四列的摘要比对。

默认检查关联、原始点到站距离及三边关系。加 `--pages` 后校验网页 SHA-256，重算标记到最近站和原始点的距离，核对 442 个订餐路径编号和[选取的 25 个链接](compared.csv)。网站地图的 `lastmod` 均为 2026-05-06。店号归属和外部佐证仍需人工核实。

只发布筛查结果、距离和查证链接，未转发定位器、菜单或品牌坐标。外站保留原有条款。既有数据的筛选与标注见[项目署名](../../../NOTICE.txt)、[Foursquare](../../fsq/NOTICE.txt)及 [Overture](../../overture/NOTICE.txt)。
