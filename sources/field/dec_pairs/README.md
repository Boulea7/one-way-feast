# 两条记录共用一个上游编号，能合并吗

2026-12-27 UTC 在上轮登记表中回查原始来源。先扣除本轮前四组已经移出的编号，再按 Overture 来源中的 Meta 记录号找同品牌的候选。104 个共用号产生 **108 对**，其中 **50 对**的非空地址去掉首尾空格、忽略大小写后完全相同。

[完整对照](review.csv)保留每对编号、地址、来源组合、球面距离和处置。[判定记录](actions.csv)列出逐组证据。[地址改动](addresses.csv)给出改动前后仍能追溯到同一坐标的原始来源。原始资料可能引用同一底层目录，来源数量不代表独立票数。

| 判定 | 对数 | 处理方式 |
|---|---:|---|
| merge | 35 | first 并入 second，保留两侧旧编号的关联 |
| distinct | 5 | 分店有独立证据，两站同时保留 |
| closed | 1 | 两条都指向同一处已停业餐厅，由[印尼闭店核验](../dec_id/)统一撤下 |
| hold | 6 | 有相反或不完整证据，暂不删点 |
| unresolved | 61 | 只有关联线索或铺位归属不清，不据此删点 |

三个可复查的例子

- [Vila Real 大学大道店](https://www.mcdonalds.pt/restaurantes/vila-real)与[购物中心店](https://www.mcdonalds.pt/restaurantes/vila-real-nosso-shopping)共用上游号，但有不同门牌。墨西哥的 [Antea](https://kfc.com.mx/stores/kfc-antea) 和 [Jurica Palmares](https://kfc.com.mx/stores/kfc-jurica-palmares-queretaro) 甚至共用 12401 号，仍分别有品牌店页。
- 长沙八一路的两期品牌资料给出不同门牌。一点贴着[阿波罗商业广场](https://www.openstreetmap.org/way/271093626)轮廓，另一点离轮廓约 336 米。安提瓜的两点同在 Old Parham Road，一点在[肯德基建筑](https://www.openstreetmap.org/way/627178600)内，另一点距[汉堡王建筑](https://www.openstreetmap.org/way/396795967)约 2 米。两组均结合场所证据取一个点。
- [品牌活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)和[礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)可以核对上海龙腾大道和云锦路、杭州新华路和延安南路。另核对了北京朝外、葡萄牙两处分店。五处仅修订地址等资料，未移动坐标。

从仓库根目录运行 `python sources/field/dec_pairs/audit.py`，用本地来源链回放候选集合、地址、距离、部分建筑关系、改动与撤点。加 `--write` 可重建 review.csv、extra.csv 和 remove.csv。网页的历史内容及分店判断需按链接人工复核，脚本不验证实时营业情况。球面距离按地球平均半径 6371.0088 公里计算，近距离轮廓使用局部平面。

[建筑轮廓](buildings.json) © OpenStreetMap contributors，按 [ODbL 1.0](https://www.openstreetmap.org/copyright) 使用。其他来源见仓库 [NOTICE](../../../NOTICE.txt)。
