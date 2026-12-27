# 英国远距离异常复核 · 2026-12-27

## 能到店点餐吗？

[建议移出清单](review.csv) 包含 4 个纯外送厨房，均按 `action=omit`、`same_as` 留空处理。它们有单独的麦当劳编号，不应按重复店或停业店计数。仅使用到店路线的排除标准。合并时应在重复店配对检查之外校验这批记录。

从 Kings Heath 8261722 距筛选后最近同品牌登记 2.66 公里的异常，追到了 [FSA 1695814](https://ratings.food.gov.uk/business/1695814)。登记明确标注外送厨房，原表缺经纬度。按英国麦当劳店名反查，又找到 Plymouth 8261683、Bermondsey 8261681 和 Nottingham 8261644。前三家名称末尾截断为 `DELIVERY KITCHE`，最后一家只剩 `DELIVERY`，都无法命中 [ATP 原筛选](../../atp/collect.py) 中完整的 delivery kitchen。

[逐店证据](evidence.csv) 列出编号、FSA 记录、邮编和评级日期。前三家由品牌分店标题辨认业态，Nottingham 由[开业报道](https://www.inkl.com/news/first-look-inside-nottingham-s-first-delivery-only-mcdonald-s-restaurant-with-big-differences)核实。FSA 评级日期并非开业日期，其余三家登记仅佐证地址。不可凭店名含 delivery 一概排除门店。

## 距离异常与漏收

[原距离表](../../fsa/far.csv) 的两个方向分别核验。只用登记坐标重算同品牌球面距离，单位米，未把邮编质心作为门店点位。

- [38 条登记侧线索](hold.csv) 全部复核。对照[上轮判定](../../fsa/review.md)、[英国基线](../../../data/revised/stops.csv) 2,521 家与[本轮补录](../../../data/fieldcheck/extra.csv) 1 家，25 家已有、3 家关闭、7 家外送，Fraserburgh 8261585 已补入基线，距离从 26,494.23 米缩至 15.97 米。Stoke-on-Trent 的 Fenton 和 Runcorn 的 Clifton Lane 两处地址仍无法证明确有独立新店。全部暂缓新增，[新增表](extra.csv) 仅保留表头。
- 418 条门店侧异常均核对基线 ID。另对仅有 ATP 或缺 ATP 的 [8 条记录](reverse.csv) 逐个查看品牌页。最远的 Fort William 8260670 和 Aberystwyth 8260853 都有分店记录。Belfast Kennedy Centre 标示零点至零点，尚不能确认关店。未对全部 418 家逐店核验营业状态。

## 离线复查

在仓库根目录执行。第一条使用仓库文件复算距离、校验样本与三张输出表。第二条可选，额外验证 [FSA 原始文件摘要](../../fsa/source.json)、邮编与评级日期。加 `--write` 仅重建本目录的 hold.csv、review.csv、extra.csv。品牌网页和报道为人工判读，不随脚本联网更新。

```sh
python3 sources/field/dec_uk/audit.py
python3 sources/field/dec_uk/audit.py --national /path/to/all.csv
```

Food Standards Agency, Food Hygiene Ratings, © Crown copyright 2026. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [FSA copyright notice](https://ratings.food.gov.uk/crown-copyright) · [项目来源声明](../../../NOTICE.txt)
