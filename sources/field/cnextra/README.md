# 内地麦当劳补充复核

[复核表](review.csv)列出 8 个 C 级商场参考点，均为 `mall_building`。坐标只代表商场面质心。未确认当前营业、能否入内、门店所在铺位或入口。步行街或地下商铺也可能在所选面外。

| 公示城市 | 历史地址所属区县 | OSM 地标 | 区域目录参照 |
| --- | --- | --- | --- |
| 临汾市 | 尧都区 | 世纪百悦购物中心 | TY1077 临汾安达圣 |
| 天津市 | 静海区 | 家世界商业广场 | TJN130 东方红 |
| 淮安市 | 淮安区 | 淮安楚州万达 | NJ1195 淮安区万达 |
| 徐州市 | 鼓楼区 | 鼓楼广场 | NJ2013 徐州鼓楼广场 |
| 苏州市 | 太仓市 | 五洋滨江广场 | SZH185 太仓港区 |
| 南通市 | 如皋市 | 如皋万达广场 | SU1006 如皋万达 |
| 成都市 | 新都区 | 七一国际广场 | CDU402 新都苏宁易购 |
| 北海市 | 银海区 | 和佳广场 | NNG111 银海大润发 |

## 判断依据

[2023 年活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)店名经[既有规则](../../cnroad/audit.py)处理后，唯一对应一条[品牌公示](../../cn/disclosures.csv)，再用活动地址全文查找 [2022 年礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)。规范化后，该地址串在两期表里各出现一次，旧址含公示城市与表中区县。两期名单同源，旧店名可能已变。仅记录行号、摘要及链接，未转载品牌表格。行号从首条数据算起，页码和行号对应当时快照。

商场全名须出现在活动地址中。在 [mall](../../cnroad/mall.rq) 和 [retail](../../cnmalls/retail.rq) 两个地图快照里，包含自身质心的同名面合计须为一个。人工另核各地归属。例如“鼓楼广场”还出现在异地的历史地址中，这里只采用徐州一条。未收录同名异地或区域证据不足的初筛结果。目录里的肯德基只供核对地名与大致位置。粗格坐标系未知，`region_check_km` 是数值间距，均小于 1.2 公里。

## 离线复核

在仓库根目录执行 `python3 -B sources/field/cnextra/audit.py`。从[人工对应表](cases.csv)、[商场面](geometry.csv)及仓库数据重建复核表并逐字节比较。质心按经纬度平面计算，保留七位小数。`radius_m` 为按当地纬度缩放后至最远顶点的近似米数，上限 200 米。脚本检查本批、[第一批商场](../../cnmalls/)、[道路调查](../../cnroad/)和其他 field 复核及修正表的重复记录。

`nearest_km` 对照 v1.2.0 的 [原站](../../../data/stores.csv)、[增补](../../../data/updates/extra.csv)和[逐站版增补](../../../data/records/extra.csv)中国区同品牌站点。`input_km` 对照[原始输入](../../../data/inputs/world.csv.gz)中北纬 15–56 度、东经 71–139 度的同品牌点。两项均须超过 1 公里。大间距反映底表覆盖情况。

可用 `--write` 重建复核表。另加 `--cache DIR` 会读取本地的 `cn/card.html`、`fields/chinam/campaign.html`、`field/cn-public/`、`zh-open/mall.csv` 和 `zh-open/retail.csv`，验证两期表与 314 组共 1,039 页公示的摘要、名称与地址对应及地图面唯一性。无缓存时仅检查已保存的依据，不能重现原文匹配或人工判断。

## 许可

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，依 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。经 [QLever OSM Planet](https://qlever.dev/osm-planet) 取得地标面，节选并计算质心、半径和距离。[区域目录](../../regional/cn-kfc.csv)来自 © 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 选用编号、简化名称与城市并计算间距。其他来源见[项目署名](../../../NOTICE.txt)。
