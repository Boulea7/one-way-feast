# Overture Maps · Places

本次选取 [2026-12-16.0 发行版](https://docs.overturemaps.org/blog/2026/12/16/release-notes/) 的全球 Places。原始数据在 [AWS 公共桶](https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/2026-12-16.0/theme=places/type=place/) 的 16 个 GeoParquet 分片中，共 99,022,406 条记录、13,038,027,426 字节。[清单](objects.json) 给出对象键、大小、ETag 及本次下载得到的 SHA-256。上游会轮换可用版本，过期时须自行取得同校验值的存档。换用新版会改变结果。

## 本次筛选结果

初筛留下 81,868 个不同 GERS 编号，分属 171 个国家或地区代码。其中麦当劳 53,093 条，肯德基 28,775 条。这些数字统计**候选记录**，同一家门店可能被多次收录。23,216 条标为营业，其余 58,652 条未明确标记状态。筛选过程中排除了 632 条永久关闭和 31 条暂时关闭的记录。空缺市场、改名和已退出的品牌仍需对照其他来源核查。

| 主来源 | 候选记录 |
|---|---:|
| Meta | 51,306 |
| AllThePlaces | 14,362 |
| Foursquare | 9,086 |
| Microsoft | 5,917 |
| BrightQuery | 671 |
| Uberall | 476 |
| PinMeTo | 50 |

2026-12-19 UTC 提取的 `candidates.csv` 的 SHA-256 为 `bafa0e751dbcece1c275f820148c99a14df7cdde39a16325d23a8888a70ad1c5`。所有候选均可在来源表中找到唯一的主来源记录，另有置信度、营业状态等字段级声明。反向查询时，同一提供方的同一编号可能对应多个 GERS 编号。按提供方与来源编号去重会减少 972 条记录，不能将两种编号直接视为一一对应。

## 重现采集

在项目根目录，使用 Python 3.13、DuckDB 2.0.1、Shapely 2、requests 2。建议给缓存预留 16 GB 空间，使用独立目录。

```sh
python sources/overture/download.py .local/overture
python sources/overture/collect.py .local/overture
```

下载器运行两个并行请求，支持续传。对已缓存的文件再次运行下载器可检查 SHA-256。第二步逐片读取原始地理点，生成候选表 `candidates.csv`、来源表 `upstream.csv` 和压缩副本、[营业状态表](status.csv.gz)，并在缓存内输出筛选明细 `audit.csv`。检查原始输入总行数、主键唯一性、坐标范围和许可白名单。程序仅使用坐标、品牌与营业信息、门店招牌、首个地址和来源信息，不采集联系电话或电子邮箱字段。

[营业状态表](status.csv.gz) 按 `source_id` 对齐候选表，`operating_status` 为上游状态原值。空字符串表示来源未说明，不能按确认营业计。

## 入选条件

- 在主要名称、品牌和 Wikidata 品牌编号（[McDonald’s](https://www.wikidata.org/wiki/Q38076)、[KFC](https://www.wikidata.org/wiki/Q524757)）中初筛。支持多语言拼写，PFK 限加拿大，McDo 限法国、比利时、菲律宾、加拿大，Macca’s 限澳大利亚、新西兰。
- 只保留餐饮类别。排除已标记永久或暂时关停、置信度低于 0.1、品牌冲突、疑似办公室或慈善机构等对象。保留状态未说明的候选，`updated` 来自主来源的更新时间，均不能证明现时可营业。
- `source_id` 为 GERS 标识符。`country` 取首个地址的国家或地区代码，缺失时留空。`confidence` 为上游给出的场所可信度，不等于该门店仍营业的概率。一个门店可能对应多个 GERS 标识符。甜品站、联营店、分店搬迁、社交账号的定位误差都会影响统计。最终路线另行跨源筛选和去重。

## 许可与修改

[来源和许可说明](https://docs.overturemaps.org/attribution/) · [Places 指南](https://docs.overturemaps.org/guides/places/) · [逐条来源表](upstream.csv.gz)

按 `source_id` 连接来源表。每个地点可以有多条声明，空 `property` 表示主来源，其他条目说明具体字段的提供者。仅保留结构简单的公开来源记录编号，缺失或不符合格式的编号留空。原始许可随记录保留。One Way Feast 对原数据做了筛选、字段提取、名称规范化、品牌分类、去重和路径计算，未获原提供方对处理结果的背书。

- Meta、Microsoft、PinMeTo、Krick、RenderSEO、DAC、BrightQuery、Birdeye、Uberall、OpenTravel Alliance 及 Overture 的相应字段适用 [CDLA Permissive 2.0](CDLA-Permissive-2.0.md)。
- Foursquare OS Places 数据已由 Overture 转换格式。Copyright 2024 Foursquare Labs, Inc. All rights reserved. 适用 [Apache License 2.0](Apache-2.0.txt)，并附 [Foursquare 完整声明及修改说明](NOTICE.txt)。
- AllThePlaces 的原始条目适用 [CC0 1.0](CC0-1.0.txt)。

再次分发数据时应一并提供适用的许可文本、声明和修改记录。
