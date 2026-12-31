# 用同一季度的披露数核对各版地图

[补漏版](fieldcheck.csv)和[复核版](comparison.csv)都用 **2026 年 9 月 30 日**的品牌披露数作比较。地图在 12 月整理，不能还原 9 月底的营业状态。差额为地图编号数减去披露数，负数表示地图上的编号较少。

下表使用[补漏版 v1.9.1 的 67,458 个编号](../../../data/fieldcheck/stops.csv)，对应 67,389 个不同坐标。中国内地的 7,135 个编号对应 7,068 个坐标。多家餐厅共用同一坐标时，按各自的餐厅编号分别计数。[复核版的 66,415 个编号](../../../data/revised/stops.csv)对应三分钟正片。两版各自独立，全球净差从 −15,560 变为 −14,517。各版对比见[覆盖报告](../../../report/coverage.md)。

| 范围 | 肯德基站数 / 披露 | 差额 | 麦当劳站数 / 披露 | 差额 | 两品牌差额 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 全球 | 25,141 / 35,421 | −10,280 | 42,317 / 46,554 | −4,237 | −14,517 |
| 中国内地 | 3,775 / 14,307 | −10,532 | 3,360 / 8,395 | −5,035 | −15,567 |
| 内地以外 | 21,366 / 21,114 | +252 | 38,957 / 38,159 | +798 | +1,050 |

## 内地以外净多出的 1,050 个编号从哪里来？

- **肯德基多 252 个。** 内地以外的 151 个单列市场中，65 个偏多，合计多 862 个。55 个偏少，合计少 618 个。其余 31 个持平。以单列市场为例，[菲律宾多 162 个](../../field/dec_ph/)，[巴西少 37 个](fieldcheck.csv)，哥伦比亚少 49 个。波多黎各季末披露 83 家，补漏版因[季末后的停业消息](../../field/dec_stores/)暂缓全部 84 个旧编号，在此计 0 个，差额 −83。另有 4 个未单列地区共收录 8 个编号。
- **麦当劳多 798 个。** 内地以外的 15 个单列市场中，11 个偏多，合计多 463 个。4 个偏少，合计少 164 个，其中[印度有 686 个编号](../../field/dec_centres/india/)，比披露少 124 个。未单列市场合计多 499 个。

[墨西哥核查](../../field/dec_mexico/)后，v1.8.1 保留了 730 个肯德基编号。v1.9.0 [按店号再核](../../field/dec_mexico_id/)归并 11 个编号，余下 719 个，比季报的 617 家多 102 个。麦当劳在该国收录 396 个编号，季度表未单列墨西哥，计入 Other。

市场之间的差额会抵消。判断具体漏了哪家，仍要用分店编号、地址和日期核对。

## 两张季报怎样加回全球总数

**麦当劳。** [季度补表第 12 页](https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm)的 Systemwide Restaurants 表单列 16 个市场，合计 38,431 家。[摘录](mcd.csv)另保留两个 Other 小计，分别为 1,674、6,449 家。美国 13,821 家，加两个国际分部各 10,986、21,747 家，合计 46,554 家。与 [10-Q](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm)中加盟等 44,630 家和自营 1,924 家之和相同。其余市场在地图上合计 8,622 站，对应两个 Other 合计 8,123 家。季度表没有逐项分解，这里只比较总和。

**肯德基。** [百胜全球三季度工作表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)的 Unit Summary Division & Market 页中，B7:B168 是市场名，D、E、F 列是自营、加盟及许可、合计。已核实 152 个正值市场与[上一级表](../markets.csv)的肯德基记录逐项一致。F169 为 35,421 家，与[百胜 10-Q](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm)中 KFC Division 的自营 515 家加加盟 34,906 家相符。百胜在经营分析中说明，临时停业仍可能计入单位数。判断独立单位还要考虑独立经营、主营产品、加盟协议及销售情况。

**中国内地。** 麦当劳季度表的 China 行为 8,395 家，台湾另列。把 China 对应到内地，依据是[上年末同表](https://www.sec.gov/Archives/edgar/data/63908/000006390826000032/exhibit992-12312025.htm)与[年度分市场表](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf#page=2)的 Mainland China 行一致，后者另列香港、澳门和台湾。百胜全球工作表 F35 的 China 已包含[百胜中国季报](https://ir.yumchina.com/news-releases/news-release-details/yum-china-reports-third-quarter-2026-results)所列的自营 11,749 家和加盟 2,558 家肯德基。两级公司从各自角度划分所有权。百胜中国的[季度文件](https://ir.yumchina.com/static-files/73f7551f-2a0d-436e-bc8a-6ca630d022bb)明确其肯德基经营许可不含港澳台。两品牌内地合计 22,702 家，已计入全球 81,975 家。

## 如何使用对照表

仅对 `scope=market` 的 168 行逐市场比较。每行对应一个品牌在一个报告市场的数字。麦当劳有 16 行，肯德基有 152 行。两个品牌各自的 CN 行也在其中。

- `direct` 按市场名对应地区代码。门店名、坐标和国家标签仍可能有误。
- `grouped` 按麦当劳[年度表第 4 页的地区归并说明](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf#page=4)及[映射函数](../benchmark.py)处理美国、澳大利亚、英国、法国、西班牙。季报没重列归并细则，沿用此口径是推定。这里只借用分组，不取年度计数。
- `proxy` 表示肯德基报告名称与地区代码可能范围不同。AG、BQ、KN、KY、MP、PS、SX、TT、VC 涉及岛屿或局部地区，Korea 对应 KR。Trinidad 行比较整个 TT 的 61 站，其中两站标为 TT-TOB。若只计其余 59 站，恰与披露持平。UK 行只列 GB 的 1,017 站。工作表没有注明泽西岛与马恩岛是否并入英国，两个岛各 1 站另列 `unmatched`，保留在全球统计中，披露和差额留空。与影片版将两岛计入英国的做法有别。
- `other` 只列麦当劳剩余市场总和。`global`、`mainland` 和 `outside_mainland` 各有两个品牌与合计行，均为重复汇总，不能与分市场记录相加。
- 补漏版的肯德基还有安道尔（AD）1 站和[挪威（NO）5 站](../../field/dec_planet/)。这两地未在季度对照表中单列，按 `unmatched` 保留。未单列不能解读为当地没有餐厅。麦当劳的安道尔点位按其年度说明并入西班牙，两个品牌分别处理。
- `snapshot` 是该版编号数，`benchmark` 是披露数，`difference` 为前者减后者。`as_of` 是披露期末，`source` 多个网址之间用竖线分隔。来源网页可能更新，表格只反映本次复核。

## 网页离线基准

[quarter.json](quarter.json) 只存季度披露和分组信息。网页从当前版本的点表自行计数。每个 `markets` 数组依次给出地区代码、品牌、披露数和映射方式。来源网址按品牌保存在 `sources` 中，期末日期为 `asOf`。

仅给麦当劳套用 `groups`，把值列表中的地区代码归入键所示的报告市场。归并后仍未单列的麦当劳点位一起与 `otherMcd` 对照。肯德基直接按地区代码匹配，未匹配的点位只计入相应的汇总。

## 复算

在仓库根目录用 Python 3.10 以上运行。默认离线复算并按字节比对，不改文件。第一条检查上一级的市场基线，如需逐行核对原始肯德基工作表，可按[上级说明](../README.md)给第一条命令加 `--q3-26` 及本地文件路径。后两条分别核对复核版和补漏版，都会验证同一份 `quarter.json`。

```sh
python3 -B sources/brand/benchmark.py
python3 -B sources/brand/quarter/compare.py
python3 -B sources/brand/quarter/compare.py --edition fieldcheck
```

脚本读取 `data/<版本>/stops.csv` 和同目录的 `summary.json` 核对各品牌及总行数。默认版本为 `revised`。添加 `--write` 只在内容有变动时写入所选版本的 CSV 和公共基准。生成补漏版点表与汇总后，运行以下命令，不会改写复核版对照表。

```sh
python3 -B sources/brand/quarter/compare.py --edition fieldcheck --write
```
