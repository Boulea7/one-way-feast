# BizLocationDB 独立目录

还可对照 [31 个地区的 Drive Thru Index 采价数量](dti.md)。同一省级地区，两份目录的差额既可能为正也可能为负。此处只对比规模，不能确定哪一家店被漏掉了。

[600 个店号的对照表](citations.md)把两个问题分开。地图上的哪一站明确引用了这个编号？从取整后的格点出发，哪一站最近？两种查法有 55 次指向不同门店。[在广州试一例](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=GZ3159)

按省份查找内地肯德基，请打开 [逐条 CSV](cn-kfc.csv) 或 [分省汇总](cn-kfc-regions.csv)。逐条表可筛选 `region_zh`、`city`、`name` 和 `decision`。建议先看 `restaurant_name`，再看 `review`。编号按文本导入。目录独立于路线，所有点都保留原始两位小数，精度不适合导航。

**15,725 个内地编号只对应 10,794 对坐标。** 8,568 条记录与其他记录共用坐标，最多 11 条重合。目录保留所有编号，包括同一网格内的多条记录。未将其计入路线门店数。

## 来源与修改

位置数据 © 2026 [BizLocationDB](https://bizlocationdb.com/)，免费版按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 发布。此处的两个压缩文件、内地目录及其分省统计沿用该许可。品牌和标志权利归原权利人所有。数据可能过时、遗漏或有误，来源方和品牌未为本项目背书。详见[许可说明](https://bizlocationdb.com/license)、[使用条款](https://bizlocationdb.com/terms)和[项目署名](../../NOTICE.txt)。

| 免费 CSV 副本 | 数据说明及列表页日期 | 文件行数 | 国家或地区代码数 | CN 行数 |
| --- | --- | ---: | ---: | ---: |
| [肯德基](bizlocationdb-kfc-free-2026-08.csv.gz) | [数据说明](https://bizlocationdb.com/data/kfc) · [2026-08-13](https://bizlocationdb.com/locations/kfc) | 30,413 | 48 | 15,725 |
| [麦当劳](bizlocationdb-mcdonalds-free-2026-06.csv.gz) | [数据说明](https://bizlocationdb.com/data/mcdonalds) · [2026-06-11](https://bizlocationdb.com/locations/mcdonalds) | 21,307 | 27 | 0 |

2026-12-19 UTC 手动下载。肯德基说明页写有 30,447 行、49 个国家或地区，列表页与下载文件均为 30,413 行、48 个代码。这里按文件统计。免费版均为八列，只有编号、名称、国家代码、国家、城市、地区、邮编、坐标。没有单独的地址、电话或营业时间字段。部分名称本身是街道地址。

两个文件均保留全部行及顺序。肯德基的三个名称末尾带疑似本地电话的八位数字，发布前替换为 `[已遮盖]`。麦当劳解压后字节与下载文件一致。已检查字段中的控制字符、邮件地址、公式前缀和名称中的长数字。原始、脱敏、压缩及派生文件的 SHA-256 见 [summary.json](summary.json)。

## 内地目录怎样分类

只读肯德基免费版中的 `CN` 行。原样保留名称、英文城市和地区标签，补充中文省名，把坐标拆为纬度和经度。31 个省级地区共有 294 种地区与城市标签组合。标签沿用上游口径，不代表完整行政区划。未补地址、定位城市中心、移动点或合并记录。

| decision | 行数 | 判断依据 |
| --- | ---: | --- |
| `restaurant_name` | 10,954 | 含“餐厅”10,307 条，另有明确品牌词 560 条或车速取、DT 字样 87 条。仅表明名称可供进一步核实，不能确认菜单、实际营业或公众可进入。 |
| `review` | 544 | 需复核的附属编号、精选店与小站、出入限制提示、缺少明确餐厅词的名称。 |
| `excluded` | 4,227 | 包括咖啡 3,366 条，KPRO、爷爷自在茶等其他业态 498 条，以及甜品饮料、餐车、临时活动、配送、取餐和测试等记录。 |

[分类规则](directory.py)先排除，再标记待查，最后识别餐厅词。每行的 `reason` 给出首个命中原因，例如名称有“餐厅”的甜品站仍归入 `dessert_or_drink`。仅凭名称可能误判，完整原始行可按编号回查。`flags` 中 `coarse` 表示低精度，`crs_unknown` 表示未确认坐标系，`shared_cell` 表示存在相同坐标，`redacted` 表示名称经脱敏。

## 坐标能支持什么判断

[肯德基](https://bizlocationdb.com/data/kfc)和[麦当劳](https://bizlocationdb.com/data/mcdonalds)的数据说明都写明免费版四舍五入至两位小数。纬度相差 0.01° 约等于 1.11 公里，经度间距随纬度变化。即使原点准确、坐标系相同，单纯舍入也可能造成接近 0.8 公里的位移。

[独立对照脚本](compare.py)只输出[汇总统计](comparison.json)。参照物为项目[门店表](../../data/stores.csv)，包含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 和其他来源，详见[署名和许可](../../NOTICE.txt)。对照不参与上述目录分类。没有公开逐店配对结果，也没有将差距推算成新增门店数。

- **同编号检验**。同品牌、同国家代码内去掉来源编号的国家前缀，只取两侧各出现一次、至少两字符的编号，样本不少于 20 对才汇总。未按距离预筛。澳大利亚肯德基 852 对中，舍入吻合 852 对，向零截断吻合 224 对。匈牙利麦当劳 123 对中分别为 123 和 20。日本肯德基的 538 对同编号记录全部相距超过 1.2 公里，提示编号体系可能不同。
- **内地同名检验**。规范全半角和大小写，去除品牌、餐厅、店、车速取餐点及标点。取两侧各出现一次且至少两字符的名称。18 对里有一对相距约 187 公里。同名不足以确认同店。
- **内地坐标系检验**。保留目录的坐标不变，仅在内存中对参照点尝试不同坐标系假设。将参照点分别按舍入和向零截断处理，统计落入任一 `restaurant_name` 格子的参照点数。下表中同名检验也使用相同假设。GCJ-02 加舍入的吻合数最高，但密集街区可能偶然同格，不能据此认定全表坐标系。

| 参照点假设 | 舍入命中格子 | 截断命中格子 | 同名 18 对舍入吻合 | 同名 18 对截断吻合 |
| --- | ---: | ---: | ---: | ---: |
| 原始 3,162 个参照点 | 1,607 | 968 | 14 | 0 |
| 转为 GCJ-02 | 2,505 | 1,322 | 15 | 6 |
| 转为 BD-09 | 1,092 | 2,198 | 1 | 12 |

**地区差异**。对两侧均至少 20 行的同品牌、同国家代码分组，按未经转换的坐标计算每条免费记录到最近参照点的球面距离。下表选列若干市场，完整数字见 `same_country_nearest`。1.2 公里是查看差异的阈值，距离较大的记录可能来自遗漏、停业、坐标误差、边界差异或非餐厅条目。

| 品牌及地区 | 免费版行数 | 距最近参照点超过 1.2 公里 | 超过 10 公里 |
| --- | ---: | ---: | ---: |
| 肯德基 · 美国 | 3,396 | 300 | 112 |
| 肯德基 · 印度 | 1,514 | 95 | 21 |
| 肯德基 · 沙特阿拉伯 | 328 | 81 | 23 |
| 肯德基 · 阿联酋 | 241 | 74 | 11 |
| 肯德基 · 哥伦比亚 | 174 | 55 | 18 |
| 肯德基 · 日本 | 1,356 | 1 | 0 |
| 麦当劳 · 美国 | 13,748 | 31 | 3 |

**停业、测试和配送专用点影响很大。** 肯德基全球名称中有 107 行含 `Closed`，17 行含 `Test`、`Testing`、`Lab` 或 `Laboratorio`。英国麦当劳有 23 行含 `Delivery Kitchen` 或 `McDelivery Kitchen`。汇总中 `without_name_warnings` 另列暂时剔除这些词后的结果。印度肯德基超过 1.2 公里的行数从 95 降至 70，澳大利亚肯德基从 6 降至 0，英国麦当劳从 6 降至 1。词表覆盖有限，未命中也不能证明可到店消费。

## 从仓库根目录复算

目录生成只需 Python 3.10 以上标准库。默认读取本目录中已脱敏的快照，无网络请求。可加 `--output` 写到其他目录。若持有与原始散列一致的两份手动下载文件，将其按上表的文件名去掉 `.gz` 后放在同一目录，给脚本加 `--originals <目录>` 即可重做脱敏和压缩。压缩时固定时间戳为零、文件名为空。不同 zlib 版本可能生成不同压缩流，可核对解压后的散列。

```sh
python3 sources/regional/directory.py
python3 -m unittest sources.regional.test_directory
```

可选对照另需 NumPy、SciPy 和 [coord-convert 0.2.1](https://pypi.org/project/coord-convert/0.2.1/)。下面在独立虚拟环境中复算，脚本只用该包的坐标变换模块。依赖缺失时测试会跳过相关项目。

```sh
python3 -m venv .local/regional
.local/regional/bin/python -m pip install numpy scipy
.local/regional/bin/python -m pip install --no-deps coord-convert==0.2.1
.local/regional/bin/python sources/regional/compare.py --stores data/stores.csv
.local/regional/bin/python -m unittest -v sources.regional.test_directory
```
