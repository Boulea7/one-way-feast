# 官方门店数能回答什么？

2026 年 9 月底，两家公司的报告共计 **81,975 个品牌门店单位**。这提供了检验地图规模的参照。报告没有逐店坐标、开放时间或公众准入信息，两个品牌在同一地址经营也可能各计一次。

| 报告期末 | 麦当劳系统餐厅 | KFC 部门餐厅 | 合计 |
|---|---:|---:|---:|
| 2025-12-31 | [45,356](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf#page=1) | [33,897](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000084/yum-20251231.htm) | 79,253 |
| 2026-09-30 | [46,554](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm) | [35,421](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm) | 81,975 |

两期均含公司经营和加盟等门店。季度数分别取 10-Q 的 “Total Systemwide restaurants” 和 “KFC Division”。KFC 只取该品牌，已包含百胜中国系统内的肯德基。例如 [百胜中国三季度报告](https://ir.yumchina.com/news-releases/news-release-details/yum-china-reports-third-quarter-2026-results) 的 14,307 家与百胜全球工作表 China 行完全一致，不能再加一次。日期采用集团披露的报告期末，各运营商盘点日可能不同。

[同日内地分项](mainland.csv)采用[麦当劳第三季度补表](https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm)的 8,395 家和[百胜中国季度报告](https://ir.yumchina.com/news-releases/news-release-details/yum-china-reports-third-quarter-2026-results)的 14,307 家肯德基，合计 22,702 家，已含在上述全球总数中。内地以外合计 59,273 家。比较地图时请同时看[各范围差额](../../report/coverage.md)。

## 怎么对照地图

- [global.csv](global.csv) 给出上述两个时点，全球行的 `country` 留空。比较全球时先选定一个日期。
- [markets-2025.csv](markets-2025.csv) 是同一年度基线，含麦当劳 97 个报告市场、KFC 149 个有店市场。
- [markets.csv](markets.csv) 按品牌使用查到的最新完整分市场表，麦当劳为 2025 年末，KFC 为 2026 年三季度末的 152 个市场。两组日期不同，请勿相加或与上表直接混算。两份市场文件共享麦当劳数据，请勿拼接。
- 每行的 `source` 指向原始披露。以 `brand` 和 `country` 为键，先将地图上的国家或地区码通过 [market_for](benchmark.py) 转成报告市场，再按品牌汇总。未匹配记录应单列，缺少对应市场行不足以判定某家店的营业状态。
- 地图记录数除以同期官方数只能表示**数量比**。重复点、搬迁、关店、缺测和新开业可以彼此抵消。即使两数相等，也无法据此证明逐店覆盖。若相差 100 家，也无法从总数推断具体缺哪 100 家。

## 口径与复核

麦当劳 [Restaurants by Market 2025，第 1–4 页](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf) 取 2025 栏，排除各级小计。第 4 页注释解释了 97 个报告市场如何涵盖其披露的 114 个国家或地区。按脚注，CU、GU、MP 并入 US，AS、FJ、NC、PF、WS 并入 AU，MC 并入 FR，AD、GI 并入 ES，LI 并入 CH，IM、JE 并入 GB。以 MP 代塞班、PF 代塔希提是地理近似。

百胜 [2025 Q4 工作表](https://s2.q4cdn.com/890585342/files/doc_financials/2025/q4/Q4-25-Website-Data_IR-Website-Copy.xlsx) 和 [2026 Q3 工作表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx) 均取 “Unit Summary Division & Market” 的 B 列市场名、F 列 KFC 合计。分别读取 19–180 行和 7–168 行，保留正数，排除总计和其他品牌。两期市场加总分别等于 F181、F169，并与 SEC 文件吻合。

`market` 保留原报告市场名，`country` 是项目用来连接数据的 ISO 3166-1 二字码，Kosovo 用非正式代码 XK。对商品市场名做了近似映射，例如 St. Marten / StMaarten 用 SX、Virgin Islands / USVI 用 VI、Korea 用 KR、West Bank 用 PS、Bonaire 用 BQ、Grand Cayman 用 KY。报告范围和地理边界未必一致。

在仓库根目录运行以下命令可检查市场去重、统计日期和总和。第二条可选，下载上述两份原始工作表并安装 openpyxl 后，可按文件摘要、品牌列、所有权拆分和市场逐行校验。

```sh
python3 sources/brand/benchmark.py
python3 sources/brand/benchmark.py --q4-25 2025q4.xlsx --q3-26 2026q3.xlsx
```

本目录仅摘录计数事实和来源，未收录或重新授权公司报告原件。
