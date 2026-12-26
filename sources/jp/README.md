# 大阪市食品营业许可与日本路线门店核对

截至 2026-12-26，核对出一间主库遗漏的可堂食餐厅。将[新址](additions.csv)与[许可快照](permits.csv)分开保存。这里只比对大阪市，不向全日本推算漏店率。

## 天満駅前店

[日本麦当劳门店 27852](https://map.mcdonalds.co.jp/map/27852)列出北区錦町 3-6、90 个座位及堂食时间，周日午夜后有维护时段。[当地开店报道](https://kansai-kaiten.com/mcdonalds-tenmaekimae2612/)记录 2026-12-17 迁址开业。9 月许可编号 1003725 仍指向天神橋 4-12-1，与[旧店招聘资料](https://crewrecruiting.mcdonalds.co.jp/map/o27037)相符。旧址不补录。未到店核实。

新址位置采用[国土交通省街区代表点](https://nlftp.mlit.go.jp/isj/)（北区錦町 3 番，34.705032, 135.512697），精度标为 `block`。该点与[国土地理院住居表示住所](https://www.gsi.go.jp/kihonjohochousa/jukyo_jusho.html)的 3 番 6 号基础编号位置相距 14.2 米。后者仅用于核对，未转载坐标。两个参考点均不能确定柜台或入口。新街区参考点与旧址许可点相距约 87 米。

检查 [stores.csv](../../data/stores.csv) 的 JP 麦当劳 3,078 条，未找到同名分店及新旧门牌。新、旧两点分别距主库最近同品牌店 633.75 米和 584.98 米，都指向天神橋筋六丁目店 `m-12b64f07b65eb`。距离依本次对照时的主库计算。

## 查缺依据

大阪市[食品営業許可施設一覧](https://www.city.osaka.lg.jp/kenko/page/0000575579.html)的 2026-09-30 快照于 2026-11-26 发布。按 CSV 记录计共 62,892 行。限定飲食店営業，屋号做 NFKC 规范化、转小写、去空白，匹配マクドナルド、mcdonald、ケンタッキー或 kfc。未计仅登记为 Mc Cafe、只写经营公司名或未明示品牌的场所。原文件将纬度装在「経度」列、经度装在「緯度」列，提取时对调并检查大阪范围。

| 品牌 | 许可行 | 不同 No | 同址同坐标分组 | 不同坐标 | 最近同品牌距离超过 100 米的组 |
|---|---:|---:|---:|---:|---:|
| 麦当劳 | 98 | 98 | 96 | 95 | 7 |
| KFC | 29 | 28 | 26 | 26 | 4 |

`ids` 保留原表 No，以竖线分隔，`records` 为组内行数。大阪巨蛋 KFC 有 4 行、3 个 No、一个地址。梅田 3-1-1 与 3-1-3 的麦当劳共用坐标，门牌不同，保留两组。[最近邻](nearest.csv)将每组和新址分别与主库全日本同品牌点比较。采用半径 6,371,008.8 米的球面距离，允许多组指向同一店。许可行用 No 回查，新址用品牌店号回查。

许可未到期也可能已经停业。千日前 5007216 于 [2023 年闭店](https://www.lmaga.jp/news/2023/10/746337/)，后续店见主库 `m-68cae8ba33e97`。寺田町 9001374 于 [2021 年闭店](https://tennoji-ku.goguynet.jp/2021/08/01/macdonaldsteradacho-2/)，[2024 年新店](https://tennoji-ku.goguynet.jp/2024/08/10/macdonald-teradacho-open/)对应许可 90067918 和主库 `m-d2c350443ceca`。其余距离较远的点也有商场、车站及场馆。未逐店验证营业状态。

## 署名和复现

- 出典：大阪市「食品営業許可施設一覧」令和8年9月30日時点，[原始 CSV](https://www.city.osaka.lg.jp/contents/wdu280/260930zenku.csv)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。One Way Feast 筛选、分类、对调经纬度列并分组。
- 出典：街区レベル位置参照情報　国土交通省（2025 年，`27127_2025.csv`），[大阪市北区 ZIP](https://nlftp.mlit.go.jp/isj/dls/data/24.0a/27127-24.0a.zip)。[位置参照情報利用約款](https://nlftp.mlit.go.jp/isj/agreement.html)第 2 条第 3 项要求转载注明来源。One Way Feast 选取錦町 3 番街区代表点，匹配门店地址。不得用于公共测量等要求高精度的用途或证明。
- 独立核对用[国土地理院大阪市北区包](https://saigai.gsi.go.jp/jusho/download/data/27127.zip)，`27127/j27127k_20250731.csv` 的前四列为 27127、錦町、3、6。品牌及报道页面仅供人工核对。项目主库 ID 和对照结果见 [NOTICE](../../NOTICE.txt)。

三份政府数据下载于 2026-12-26。运行下列命令时位于仓库根目录。第一条从现有提取表重算距离，第二条从本地缓存的大阪市 CSV 和国土交通省 ZIP 重建三张表。[脚本](audit.py)仅使用 Python 标准库，校验两份原文件 SHA-256。国土地理院核对不参与生成。

```sh
nice -n 19 python3 -B sources/jp/audit.py
nice -n 19 python3 -B sources/jp/audit.py --extract ~/.cache/one-way-feast/field/jp
```
