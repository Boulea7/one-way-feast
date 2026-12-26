# 英国卫生登记远点逐条核对

2026-12-26 对照 [FSA 全国文件](source.json)和 [英国主库快照](summary.json)，复核从登记点到主库同品牌最近点超过 1 公里的全部 38 条。[逐条证据](review.csv)列有公开链接、FSA 评级日期、核查日期、理由、置信度和可能对应的主库 ID。结论仅针对该版主库，后续更新需重新匹配。未从品牌页面提取坐标。

**建议展示 Fraserburgh 麦当劳。** [登记 1843627](https://ratings.food.gov.uk/business/1843627) 的评级日期为 2026-01-13。[品牌定位页 8261585](https://www.mcdonalds.com/gb/en-gb/location/8261585.html)列出 Watermill Road、AB43 7ED 和节日营业时间。原始输入中 Foursquare 编号 `5f33404ab7a7675fb434872f` 也为该镇同街，距 FSA 点约 16 米。最近的主库麦当劳在 26.49 公里外。4 条同邮编登记共用 FSA 坐标，不能据此声称精确入口。

## 其余 5 公里以上的候选

- Wincanton 的 [KFC 旧页](https://www.kfc.co.uk/kfc-near-me/wincanton-lawrence-hill)仍显示营业时间。[2025-08-20 当地报道](https://somersetleveller.co.uk/business/starbucks-plans-for-wincanton-approved-with-fast-food-favourite-set-to-leave/)称改造获批，[开业方披露](https://www.linkedin.com/posts/bradley-smith-65010b27_drivethru-wincanton-starbucksdesign-activity-7458462775741358080-CiJw)明确称由原 KFC 改建。[新 Starbucks 登记](https://ratings.food.gov.uk/business/1940551)的检查日期为 2026-05-29。新旧店邮编尾段不同，结合改造证据判断旧址已关闭。
- [Sparkford 报道](https://somersetdaily.co.uk/mcdonalds-closes-long-standing-restaurant-on-busy-a303-near-yeovil/)于 2025-11-25 确认 Wake’s Garage 门店两天前永久关闭。FSA 评级早于闭店。
- Skelmersdale、Llanelli 和 Colsterworth 已有对应门店。Skelmersdale 登记坐标与另 17 条记录重合，涉及多个邮编。按商场、地址和店号核对可避免重复新增。

## 如何解读表格

- `missing` 1 条，`present` 25 条，`delivery` 7 条，`closed` 3 条，`possible` 2 条。Stoke-on-Trent 和 Runcorn 地址证据不足，保留可能匹配 ID，不据此增删门店。
- `open` 表示有近期营业或列店证据，未现场验证。`closed` 仅指登记旧址。`delivery_kitchen` 表示品牌列为外送厨房，未认定可堂食。高置信度依据具体门牌、商场或服务区与品牌、运营方或闭店报道吻合。中置信度存在道路、邮编、方向、单元号或来源强度上的不确定性。
- `nearest_m` 沿用 [far.csv](far.csv) 的球面距离。`store_id` 按地址和店名匹配，可能与最近点不同。
- `same_point_rows` 统计全国文件中经纬度原文完全相同的行数，含自身。10 条 `shared_postcode` 与其他登记共用同邮编同坐标，可能是邮编中心或楼宇代表点。5 条 `multi_postcode` 涉及不同邮编或空值。其余 23 条 `unknown` 无共点证据。未核定具体定位误差来源。

英国登记数据和项目主库署名见 [目录说明](README.md) 与 [NOTICE](../../NOTICE.txt)。品牌和媒体页面仅用于核对。
