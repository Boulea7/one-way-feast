# 日本食品营业许可与新店核对

2026-12-26 UTC，建议新增三间日本麦当劳。[逐店表](review.csv)均使用日本国土交通省街区代表点，标为 `block`。仅供路线估算，无法定位入口或柜台。未实地确认营业情况。没有可确认新增的 KFC。

| 新店 | 官网座位 | 最近同品牌旧站 | 核对依据 |
| --- | ---: | ---: | --- |
| [４４号根室](https://map.mcdonalds.co.jp/map/01661) | 60 | 53.151 km | 从待核库远点发现。[当地报道](https://hokkaido-nl.jp/article/44953)指向 12 月 11 日开业的西浜町七丁目[丰田经销商用地](https://www.kushirotoyota.jp/shops/nemuro/)。待核组三丁目地址不符，未沿用坐标。 |
| [山形西バイパス](https://map.mcdonalds.co.jp/map/06531) | 95 | 2.939 km | [加盟商](https://www.nomoto-mcd.jp/store)列出 11 月 30 日关旧店、12 月 10 日开新店。山形やよい町的旧许可列明 2032 年才到期。 |
| [菊川加茂](https://map.mcdonalds.co.jp/map/22657) | 90 | 7.646 km | [旧址关店报道](https://iwata-fukuroi-kakegawa.goguynet.jp/2026/12/12/kikugawamac/)与[品牌招聘页](https://crewrecruiting.mcdonalds.co.jp/map/22657)均列 12 月 25 日开新店，官网已列堂食时间。半済旧址许可到 2030 年。 |

## 覆盖和筛查

[Japan Food Facilities 索引](https://food.japan-facilities.com/api/prefectures/index.json)时间为 2026-10-19 UTC。逐一读取 47 个都道府县文件，记录数与索引一致，共 1,375,101 行。另有未归属 2,372 行未查。按屋号 NFKC 规范化、转小写、去空白，匹配 マクドナルド、mcdonald、ケンタッキー 或 kfc。[分区汇总](coverage.csv)中麦当劳 2,055 行、KFC 1,825 行，合计缺坐标 195 行。许可、申报及销售登记可能重复，可能包括过期、闭店、测试厨房等，不能据此推断在营门店数。

将有坐标的品牌登记分别和同品牌旧站、待核组做近邻筛查，辅以待核库远点复核。优先核查待核组 220 米内、该组距旧站超过 350 米的记录。仅抽查了部分门店。山形与菊川的线索来自旧址登记（06.csv 第 3059 条、22.csv 第 18737 条，不计表头）。根室来自待核库，三个新址均另查官网和外部资料。未采用许可整合站的坐标。

[笠岡](https://examplex.hatenadiary.com/entry/kfc-kasaoka_heiten)、[矢板](https://kaiten-heiten.com/kfc-yorkbenimaru-yaita/)、[太宰府](https://chikushino-dazaifu-asakura.goguynet.jp/2026/05/17/kfc_dazaifu/)等有闭店报道，均不补录。[八幡南山新店](https://map.mcdonalds.co.jp/map/26606)已找到[迁址报道](https://alco-uj.com/heiten-yawata20261031/)，但未在 2025 年街区表匹配到八幡南山 68 番，暂缓。

## 来源与复核

出典：Japan Food Facilities（各自治体・厚生労働省が公開する食品営業許可オープンデータを加工して作成）
https://food.japan-facilities.com/attribution.html

One Way Feast 仅发布按品牌筛选的统计和核查结论。待核组编号可回查[原数据来源](../../../data/README.md)。[人工证据表](evidence.csv)的 lead 仅标识线索，旧址未纳入。新址以官网事实整理。

出典：街区レベル位置参照情報　国土交通省（2025 年版）。One Way Feast 从[根室市](https://nlftp.mlit.go.jp/isj/dls/data/24.0a/01223-24.0a.zip)、[山形市](https://nlftp.mlit.go.jp/isj/dls/data/24.0a/06201-24.0a.zip)、[菊川市](https://nlftp.mlit.go.jp/isj/dls/data/24.0a/22224-24.0a.zip)提取[街区点](blocks.csv)，保留原文件名，按门牌匹配。遵循[位置参照情報利用約款](https://nlftp.mlit.go.jp/isj/agreement.html)，不得用于公共测量等要求高精度的用途或证明。

在仓库根目录运行 `python3 sources/field/jpfood/audit.py`。默认离线只读，检查 47 区汇总、待核组、街区门牌、日本麦当劳旧站三表及最近距离，逐字节比对逐店表。球面半径 6,371.0088 km。加 `--write` 可重建逐店表。离线程序不重新下载原始登记，也无法核验网页的实时状态。
