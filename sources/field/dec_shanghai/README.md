# 上海外卡商户与两份门店目录的交叉核对

[上海市商务委的外卡商户表](https://sww.sh.gov.cn/cmsres/ae/ae6658e3f1e646d5b6b5ac8c248309cc/6c5492862a5bd2d562a54410489fd0f2.pdf)（PDF 创建于 2023 年 11 月 3 日）收录当时可受理外卡的商户。两品牌共 978 行，按下述规则有 **469 行**可与另一份目录中的名称唯一关联。**本表不增加路线站点。** 同名可能搬迁，同址可能有两家店。不能据此推断仍在营业、坐标、漏店总数或门店总数。

| 处置 | 肯德基 | 麦当劳 | 合计 |
| --- | ---: | ---: | ---: |
| 名称关联 `linked` | 257 | 212 | 469 |
| 去通用词后不足三字符 `short` | 188 | 26 | 214 |
| 未匹配 `unmatched` | 63 | 188 | 251 |
| 门牌有出入 `address_review` | 5 | 4 | 9 |
| 入口、分期或楼名未核 `qualifier` | 3 | 0 | 3 |
| 原表待核 `source_review` | 6 | 25 | 31 |
| 疑似别名 `source_alias` | 0 | 1 | 1 |
| 共计 | 522 | 456 | 978 |

## 怎样查一行

打开 [index.csv](index.csv)。`no` 是 PDF 序号栏的原值，在全表中唯一。`page` 是从 1 起算的 PDF 页码，`district` 沿用原行政区栏。用页码打开 PDF 后按序号找原行。索引仅含两品牌，所以序号有跳跃。例如 [第 36 页](https://sww.sh.gov.cn/cmsres/ae/ae6658e3f1e646d5b6b5ac8c248309cc/6c5492862a5bd2d562a54410489fd0f2.pdf#page=36) 的 1627 对应区域编号 `SH1281`。第 85 页的 4028 与银行表门牌不一致，故不展示匹配编号。`unmatched` 也可能来自店名变体，不能解读为关店。

- `brand` 取 `kfc` 或 `mcd`。`name_sha256`、`address_sha256` 分别按外卡表商户名、地址的原始拼接文本计算 UTF-8 SHA-256，保留大小写和标点。摘要便于查错，不能用于定位。
- `match` 是原表分组。`candidate` 才进入关联，`review` 和 `alias` 仍参与冲突检查。最终看 `status`，只有 `linked` 填目标字段。若原表同名同址、同一目标多次命中或匹配多码会留置。`rule` 标识关联规则。
- 肯德基 `code` 引用 [BizLocationDB 内地目录](../../regional/cn-kfc.csv) 的 `id`，限定上海且 `decision=restaurant_name`，共 681 条。`k_stem` 按 NFKC 和小写化后比对独立店名，去掉外卡表末尾 KFC 和目录末尾“餐厅”及其括注。`k_store_suffix` 允许再去一个尾字“店”，保留“酒店”等完整词。不按近音、相邻路口或同一商场自动合并。
- 麦当劳对照[品牌公示索引](../../cn/notice-lookup.csv)中的上海市 650 行，要求 `link_codes=1`、名称摘要全国唯一。`notice_name_sha256` 为公示名称摘要，区别于外卡商户名摘要。`notice_page` 和 `notice_row` 是当次公示页码和页内序号，均从 1 起算。`m_brand_first` 将品牌置于城市名前，其他文字保持不变。仅 146、152、1118、16225 经历史门牌核对后增加变体，分别去连字符、统一英文大写、去括注、去括注，对应 `m_hyphen_address`、`m_case_address` 和 `m_annotation_address`。不会用相似度补齐余项。
- `evidence` 记录人工补证或门牌冲突。`shops/N` 是[浦发上海活动表](../dec_bank/)中的 `ordinal`，`22/N`、`23/N` 分别为[礼品卡旧表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和[活动旧表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)去表头后的第 N 行。这些表亦属历史资料。空值表示没有这三份表的专项补证标签，不能据此断言地址一致。
- `flags` 可并列。`company_only` 表示仅靠执照识别，`district_conflict` 表示地址另有行政区，`shared_name`、`shared_address` 分别为同品牌重名、同址。`address_is_name` 为店名代地址，9314 暂记 `alias_of=9323`，9323 自身仍待核。`multiple_halls` 为一行多馆，`possible_cut` 为疑似截尾，`no_digit` 为地址无数字，`parenthesis` 为括号不配对。仅有 `company_cut`（执照疑缺字）或 `repeated_city`（市名前缀重复）的行仍可比对。

## 离线复验

在仓库根目录运行。默认只用 Python 3.9 以上标准库，校验三份对照 CSV 与本表摘要、分组、引用和唯一性。仅有索引时无法复核商户原文。

```sh
python3 -B sources/field/dec_shanghai/audit.py
```

如持有相同快照，可用 Poppler 的 `pdftotext` 重新提取并与索引逐字节比较。下列路径为本地示例，脚本不联网。最后一条另外使用仓库的 [HTML 表格解析器](../../cn/audit.py) 核验两份历史网页的表格摘要及八行麦当劳补证或冲突。将它们命名为 `giftcard-available-stores.html` 和 `20230629-LBS-Store.html`。

```sh
python3 -B sources/field/dec_shanghai/audit.py --pdf snapshots/shanghai.pdf
python3 -B sources/field/dec_shanghai/audit.py --pdf snapshots/shanghai.pdf --pages snapshots
```

- 原 PDF 的 SHA-256 为 `bf4a674933cb72915d249bf4f370575f423fb270fc1091667213da526fd621c9`。仅支持该版面。读取绘图指令中的横线和 `-bbox` 词框，将每个词按中心落到单元格，依次按行、左右位置拼接，去掉排版空隙。每页再与 `-layout` 对照非空白字符及其出现次数。核验 366 页、六列表头、16,887 个连续序号、两品牌分组及异常行。字符总量相符不能排除原始填报错误。
- 索引 SHA-256 为 `e2953038491d4bd2f626d3782235357f08b9dfde769b6a4ee6972246f5dbed0b`。`--pdf` 配合 `--write` 只在重算结果与固定摘要一致后重写索引。不同日期的表格、不同排版或文字提取版本可能导致校验失败，需另行复核。目录独立测试可另传 `--root` 指向仓库根目录。

## 来源与使用边界

外卡表、品牌页面、银行表格的权利归各自权利人。这里只提供核对索引、来源定位和方法，不发布原始 PDF、网页、营业执照、完整商户名址表及联系方式。公开可读不等于可任意再分发。引用的肯德基目录来自 © 2026 BizLocationDB，依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用，筛出上海餐厅名称并关联其编号，详见[来源与修改](../../regional/)。该许可不扩展到其他资料。
