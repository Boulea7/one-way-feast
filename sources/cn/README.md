# 中国内地门店核查

截至 **2026-09-30**，两家品牌在中国内地共报告 **22,702 家餐厅**。这个数字可用来检查地图的规模。两份季报都没有逐店坐标，无法据此判断具体漏了哪些店。

| 品牌 | 餐厅数 | 2026 年三季度依据 |
| --- | ---: | --- |
| 麦当劳 | 8,395 | [麦当劳业绩补充报告，第 12 页](https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm) 的 Systemwide Restaurants 表，取 China 行。 |
| 肯德基 | 14,307 | [百胜中国三季报](https://ir.yumchina.com/news-releases/news-release-details/yum-china-reports-third-quarter-2026-results) 的 Unit Count by Brand 表，取 KFC 合计。百胜集团全球数已包含这些餐厅。 |

麦当劳季度表只单列部分市场。[2025 年末季度表](https://www.sec.gov/Archives/edgar/data/63908/000006390826000032/exhibit992-12312025.htm)中的 China 有 7,740 家，与[全年分市场表第 2 页](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf#page=2)的 Mainland China 一致。全年表另列香港、澳门和台湾。因此这里按中国内地解读季度表中的 China。

## 为什么补充目录单独列出

[区域补充目录](../regional/)使用 [BizLocationDB 肯德基免费数据](https://bizlocationdb.com/data/kfc)。2026 年 8 月版的 CN 记录有 15,725 个不同编号，只有 10,794 个不同坐标。坐标保留两位小数，精度约 1 公里。相邻餐厅可能落在同一格，也无法仅凭距离排除与已有路线点重复的记录。

原始记录还包含肯悦咖啡、KPRO、甜品站、临时店和取餐点。百胜中国三季报将 KCOFFEE 和 KPRO 列为与主店并设的业务。补充目录可用于查找待核实的区域，不能把编号数加到路线门店数上，也不能把格点当作餐厅入口。[麦当劳免费数据](https://bizlocationdb.com/data/mcdonalds)的 2026 年 6 月版没有 CN 记录。

以上统计由 [BizLocationDB](https://bizlocationdb.com/) 的免费 CSV 按国家代码筛选和汇总，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[许可说明](https://bizlocationdb.com/license)与[使用条款](https://bizlocationdb.com/terms)区分免费和商业数据。商业版的高精度记录不允许直接再分发。

## 为什么不能直接从官网生成路线

[麦当劳礼品卡适用餐厅](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)标注 2022-09-30，共 4,736 条地址，只有 4,733 个不同的店名。仅按名称去重会把不同地址合并。[2026 年 10 月活动页](https://www.mcdonalds.com.cn/news/20261008-McCrispy/)称有超过 8,000 家餐厅参与，只列出 12 城的 16 家旗舰餐厅。两表均未提供坐标或可再发布的完整在营清单。[麦当劳附近门店查询](https://open.mcd.cn/docs/)和[肯德基点餐页](https://order.kfc.com.cn/)可以辅助个别核对，附近可点餐的集合随位置与时段变化。

另查了[覆盖 66 个城市的第三方地图项目](https://wadesha.github.io/china-brand-poi-maps/)。该项目标注为 GCJ-02，未找到允许重发相关地图供应商明细的明确授权。本项目使用 WGS84，混用坐标系也会导致同店错位。未导入这些记录。

## 复核步骤

2026-12-19（UTC）复核。补充目录的原始行数、不同坐标数和文件校验值见[区域汇总](../regional/summary.json)。

在仓库根目录执行 `python3 sources/cn/audit.py`。脚本用标准库读取礼品卡和活动两张官网表格，输出行数、不同名称与地址数及表格摘要。对照 [summary.json](summary.json) 可识别后续网页变动。摘要采用顺序不变的单元格数组，每格去掉首尾空格，去掉表头后用紧凑 UTF-8 JSON 计算 SHA-256。官网页面日期不保证每家店的最近核验日期。

在 [QLever Wikidata](https://qlever.dev/wikidata) 运行 [label.sparql](label.sparql) 可另查带坐标的中英文品牌名称。此次返回 11 个不同实体，其中 7 家餐厅均在香港，其余为培训中心、慈善设施、道路或事件，未增加内地路线点。该查询依赖名称、国家与坐标属性的完整性，不能用来证明现实中没有其他门店。

## 另一个较全的公示目录

[社区项目的原始核对说明](https://github.com/Jay1023CN/mcd-china-map/blob/873cd0d219432d7d24728c18e611a8800a98c520/docs/NATIONAL-STORES.md)记录了 312 个城市选项、1,028 页、8,448 条麦当劳内地公示，其中只有 3,628 条有点位，且其内地坐标标记为 GCJ-02。这个项目可用来追查具体城市的名单。它的 [NOTICE](https://github.com/Jay1023CN/mcd-china-map/blob/873cd0d219432d7d24728c18e611a8800a98c520/NOTICE) 将 MIT 授权限定在原创代码和文档，门店信息另有[品牌平台条款](https://www.mcdonalds.com.cn/page/McDonalds-Internet-Site-Terms-and-Conditions/)。这里引用核查结果，未复制逐店清单。

## 其他公开页面的筛选结果

2026 年 12 月 19 日核查。以下页面可查数据口径，没有从中导入分店明细。

- [全国西式快餐门店 POI 面板](https://www.gis5g.com/dataset/2822/)标注 2025 年，包含两个品牌及 WGS84 和 GCJ-02 两套坐标。页面展示会员获取、许可未标注，未找到直接重发授权。同站另一份[中国快餐店数据](https://www.gis5g.com/dataset/2000371155293573122/)来自 2025 年的 OpenStreetMap，和本项目已有来源重叠。
- [CnOpenData 的全国西式快餐店表](https://www.cnopendata.com/data/m/poi/POI-xskc.html)有经纬度字段，目录对应 2024 年，未提供可公开再发布的全国明细。[CREHQ 肯德基库](https://crehq.com/data-store/kfc/)标准许可限内部使用，另行授权前不能公开展示和再分发。
- [麦当劳亲子活动项目](https://github.com/Candace666/mcd-kids-calendar)标注的 7,116 是门店与活动的配对数，一家门店可能出现多次。[体验活动图](https://github.com/johnny37/mcd-experience-atlas)的 3,664 家限能举办体验活动的餐厅，不能代表全国门店清单。

## 按 314 个地区复查官网公示

2026 年 12 月 26 日 UTC 从[麦当劳中国公示目录](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo)的下拉列表取得 314 个地区选项。逐个选项核查全部 1,039 个分页，得到 8,620 行公示、8,619 个不同名称。北京 675 行、上海 650 行、广州 538 行、深圳 529 行、成都 216 行。参见[逐地区统计与原页链接](disclosures.csv)、[全国汇总](disclosures.json)和[交互查询](https://boulea7.github.io/one-way-feast/?view=notices)。

一个名称不一定只对应一家店。7,802 行的证照链接只有一个不同的数字目录名，这些数字在本次样本中互不重复。另有 818 行的多个链接指向不同的数字目录。目录名是页面存储路径的一部分，不能当作统一的餐厅编号或食品经营许可证号。每条公示只能按一行计数。目录只列出公示信息，无法确认全部餐厅都在营业，也未给出可直接纳入路线的精确坐标。

[采集程序](disclosures.py)按网站的 robots 规则顺次读取公开 HTML，两次请求之间至少间隔 2.5 秒。它不调用点餐接口，不下载证照图片。每页只留日期、分页信息、链接及用于比对的摘要，公开的检索表保留地区、页码、行号、店名摘要和不同链接编号数。`digest` 对该地区按页排列的行数组计算 SHA-256，每行由名称摘要、单一编号时的编号摘要（否则为空）和不同编号个数组成。源字符串以 UTF-8 编码，数组用无空格 JSON。

```sh
python3 sources/cn/disclosures.py --cache .local/notices --out .local/results --fetch
python3 sources/cn/disclosures.py --cache .local/notices --out .local/offline
diff -ru .local/results .local/offline
```

第一条命令会访问网站。复用缓存时只会补齐缺页，若要重做新快照请用新的本地目录。后两条只读本地缓存。本次两个输出逐字节相同。与此前社区查询的地区、分页和行数不同，两个抓取时点之间的行数差不能解释为新开门店数。

## 用店名查一行公示

打开[查完整店名](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=notices&scope=lookup)，输入「三明新市北路」。这期快照的「麦当劳三明新市北路餐厅」位于三明市第 1 页第 3 行。点「本站核查」可看[补点依据](../field/dec_first/)，点「门店详情」可定位地图点。官网以后可能调整分页。

[检索程序](https://github.com/Boulea7/one-way-feast/blob/v1.9.0/web/src/notice-search.ts)在浏览器本地计算输入名称的 SHA-256，与[逐行索引](notice-lookup.csv)精确比对。可以省略开头的「麦当劳」和结尾的「餐厅」。同名结果按公示位置分别保留。查询无需提供电话或地址，网页不会上传店名，也不会把它写入分享链接。查不到时可以切到「按地区对照」，核对城市和分店名的写法。

**476 条公示已关联地图编号，其中 372 个是补漏版新增的，104 个在复核版已有。** 其中 379 条可直接查看变动手记，涉及全部 372 个新增编号、2 个校位和 5 个资料更正。本轮[上海外卡表及门牌复核](../field/dec_shvenues/)关联 12 个新增站。v1.9.0 关联 237 个新增站、深圳校位 1 个、珠海地区更正 3 个，补全北京朝外与上海龙腾大道两条历史更正的公示链接。详见[商场地址](../field/dec_sites/)、[滨江](../field/dec_binjiang/)、[直接门店点](../field/dec_direct/)、[跨境](../field/dec_cross/)、[深圳](../field/dec_szm/)与[全球增量](../field/dec_planet/)。 v1.8.0 [商场复核](../field/dec_gallery_m/)关联 23 个新增编号和 1 个校位至珠海的旧编号。v1.7.1 通过[历史门牌复核](../field/dec_recheck/evidence.csv)新增 10 条关联。此前[奶昔活动名单](../field/dec_shakes/)中的五处也保留在索引里，天津吉利大厦仍显示同一公示链接出现多个候选编号的提示。[索引脚本](lookup.py)按地区、页码、行号校对店名摘要，再按核查表中的编号或来源地物关联站点。其余行可能已有对应地图点，只是缺少逐行关联的证据。不能把未关联的公示都算成漏店。

[地区统计](../field/dec_city/)另按陆地边界清点全部内地麦当劳编号。与复核版相比，补漏版在 148 个地区新增 372 个编号。另有 4 个旧编号从澳门改归珠海，其中 1 个校位，3 个只订正地区。长沙和天津各移出 1 个编号，内地合计净增 374 个。314 个地区中，地图上没有麦当劳编号的地区从 103 个降到 52 个，所涉公示由 340 行降至 117 行。即使一个地区已有站点，仍可能遗漏其他分店。

从仓库根目录执行第一条命令即可离线校验索引、地区统计和关联记录。若保留了采集时的分页缓存，第二条命令还会从缓存重建索引并逐字节比对。

```sh
python3 -B sources/cn/lookup.py
python3 -B sources/cn/lookup.py --cache .local/notices
```
