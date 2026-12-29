# 同一门牌，是否同一家店？

2026 年 12 月 27 日 UTC，按门牌复查当时的 66,547 个编号。[134 组同址线索](groups.csv)共涉及 290 个编号，麦当劳 92 组、肯德基 42 组。米兰这组归并一条。随后[分店与铺号复核](../dec_identity/)又从两组中归并三条。法国奥布河畔巴尔的两条同指 1525 号店，印度马图拉的两条则都并入同一加油站旁的第三个编号。

[现版点表](../../../data/fieldcheck/stops.csv)有 66,718 个编号。对现版直接应用下方分组规则，得到 **129 组、280 个编号**，其中麦当劳 90 组、200 个编号，肯德基 39 组、80 个编号。同一商场可有多个柜台，一条地址也可能被贴到相距十几公里的不同点上。

[墨西哥核查](../dec_mexico/)后，比 v1.8.0 少了两组。Cuernavaca 的 Emiliano Zapata 801 号[归并了一个重复编号](../dec_mexico/duplicates.csv)。另一组曾同写 Alfredo del Mazo 705 号，托卢卡的 `k-cb45644c169f3` [校位并补写商场和 30 号铺](../dec_mexico/review.csv)后，地址不再与 `k-17dc62d4997d9` 完全相同。这两个编号都保留。

## 米兰 Merlata Bloom

[意大利肯德基定位页](https://www.kfc.it/ristoranti)同时列出普通名称和带 `NCR` 前缀的名称。两条都写 Milano、Merlata Bloom、Via Daimler 61。定位器里的不同编号值得保留作线索，尚无证据将前缀解释为另一家实体分店。

- [品牌服务条款的餐厅名单](https://www.kfc.it/termini-condizioni)在该商场只列一项，电话 02 72198946。[商场目录](https://www.merlatabloommilano.com/la-nostra-offerta/food/kfc/)也只找到一份肯德基店铺介绍。这两份资料都可能漏列独立柜台。
- [肯德基 2023 年 11 月 13 日开业公告，第 1 页](https://strapi-kfc-bucket.s3.eu-west-3.amazonaws.com/CS_KFC_Milano_Merlata_Bloom_def_357fc12d17.pdf#page=1)写明餐厅位于底层主入口广场，面积 160 平方米，由 Just in food 经营。11 月 15 日同时开业的是商场和餐厅。开业资料无法证明今天的营业状态。

[复核版点表](../../../data/revised/stops.csv)两点相距 **216.73 米**。按[原始坐标](../../../data/inputs/world.csv.gz)计算，同门牌的两个第三方参考点都更靠近普通名称这一条。

| 地图编号 | All The Places 的 ref | 距 Foursquare 点 | 距 Overture 点 | 本批处理 |
| --- | ---: | ---: | ---: | --- |
| `k-4f8212db439d8` | 1901 | 131.99 米 | 132.91 米 | 保留原坐标 |
| `k-6e24547387b91` | 906 | 301.38 米 | 314.96 米 | 暂归并到 1901 |

Foursquare 的 `655f87485971ef05d4761e9d` 在[来源表](../../../data/lineage.csv.gz)中已关联 1901。Overture 的 `e1614515-6702-40d7-98ad-4a6678401798` 标作 `outside_locator`，仅作空间对照。两份记录的来源可能重叠。距离用于选择保留点，不能确认入口或排除第二个柜台。[撤换记录](remove.csv)保留两个编号的关系，未将 906 判为停业。若能核实独立铺号及同期营业资料，可以重新分列。

[在地球上打开米兰对照](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=addresses&case=k-4f8212db439d8)。选「看归并依据」可以跳到[两版坐标和地图编号](https://boulea7.github.io/one-way-feast/?view=fieldnotes&case=k-6e24547387b91)。

## 布宜诺斯艾利斯 Abasto

Avenida Corrientes 3247 的三处麦当劳相距 52.50 至 77.33 米。[商场目录](https://www.abasto-shopping.com.ar/)及[英文版](https://www.abasto-shopping.com.ar/home-en/)列出三个铺号。按定位器中的店名与位置对应，保留三站。

| 定位器编号 | 铺号 | 位置与类型 |
| --- | --- | --- |
| AB1 | N03L018 | 美食广场，普通餐厅 |
| AB2 | N01L001 | 底层，普通餐厅 |
| AB3 | N03L009 | 美食广场，犹太洁食餐厅 |

AB1、AB2 已在复核版中。[第二轮定位器复查](../dec_locator/)补入 AB3。三处距离按地图点计算，未计楼层和室内通道。[在地球上查看三站](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=addresses&case=add-cb49ac0f78a85)。

## 中国内地的六组线索

| 品牌 | 地址 | 编号数 | 组内距离 |
| --- | --- | ---: | ---: |
| 肯德基 | 广州白云区远景路 172 号 | 2 | 1,263.55 米 |
| 麦当劳 | 北京前门大街 116 号 | 2 | 491.02 米 |
| 麦当劳 | 上海潍坊路 162 号 | 2 | 641.66 米 |
| 麦当劳 | 株洲一带，400 Xinhua West Road | 10 | 1,300.76 至 15,507.36 米 |
| 麦当劳 | 南朗岭南路 62 号 | 2 | 11,310.59 米 |
| 麦当劳 | 广州江南大道中 348 号 | 2 | 153.39 米 |

**广州。** `m-7f27d78e67364` 和 `m-c911ea6ea44c2` 分别取自 [OSM 节点 5232371650](https://www.openstreetmap.org/node/5232371650)和[节点 13514305856](https://www.openstreetmap.org/node/13514305856)。快照中两个节点的地址栏均为空。相同门牌出现在另行关联的两条 Foursquare 记录里，距各自节点 27.4 米和 88.4 米。其中一条与 Overture 记录的坐标、门牌相同。仍需核对具体铺位，不能把来源数量当作独立佐证数。

**株洲。** 十个 OSM 点的地址都写 `400 Xinhua West Road`，快照所列更新时间均为 2026 年 12 月 15 日，城市字段为空。[一个较早编号的节点](https://www.openstreetmap.org/node/5107802321/history)与[另一处节点](https://www.openstreetmap.org/node/14492406095/history)可查编辑历史。仅凭十点共用的地址和更新时间，无法排除批量复制地址，也无法判断哪一处真正对应这个门牌。[地区表](../dec_city/fieldcheck.csv)列株洲市 17 行公示、16 个麦当劳地图编号。总数接近不能证明这些点逐一匹配。

**北京。** [银联活动名单第 2 页](https://youhui.95516.com/page/web/95516portal/201511/mcdonalds_hce.pdf#page=2)列前门大街餐厅（116 号），[第 3 页](https://youhui.95516.com/page/web/95516portal/201511/mcdonalds_hce.pdf#page=3)还列大栅栏餐厅（大栅栏街 41 号）。这个街区历史上有不同分店。无法把两个地图编号直接对应到两家店。

**上海。** [品牌餐厅名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)把浦东潍坊路餐厅列在崂山路 600 号，地址里出现潍坊路不能直接归到这家。两条 162 号记录的铺位仍需核实。

**广州的另两组资料。** [麦当劳礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)曾将江南酒店分店列在江南大道中 348 号。[浦发历史活动名单第 46 和 57 项](https://www.spdbccc.com.cn/zh/wap/newwap/news/news_1153_md.html)分别列出肯德基万客隆、远景，后者地址为远景路 172 号。南侧肯德基地图节点自身未写门牌。上述活动名单只适合核对名称和历史地址。

## 离线复算

在仓库根目录安装项目依赖后执行。默认只读，无需访问网络。

```sh
python3 -B sources/field/dec_address/audit.py
```

脚本从[补漏版点表](../../../data/fieldcheck/stops.csv)读取记录，从复核版恢复米兰 906、后续分店复核的 56 条归并记录与 5 条订正前资料。另排除后续[毛里求斯](../dec_mu/)新增的 13 条、[品牌目录](../dec_stores/)新增的 183 条、[内地商场复核](../dec_venues/)新增的 22 条和[历史门牌复核](../dec_recheck/)新增的 17 条，恢复 84 个波多黎各旧编号、天津滨江一店旧编号及 8 条移位前记录。再排除 v1.8.0 新增的 81 条和 v1.8.1 新增的 16 条，恢复珠海校位或订正前的 3 条及墨西哥归并、移出或校位前的 21 条。脚本核对的是原筛查的 134 组，现版的 129 组需直接对现版点表分组。脚本还比对两条 ATP 记录及其源编号、Foursquare 关联、同址参考点距离和归并方向。它不能自动核验网页或在营状态。用 `--stops` 指定另一路径，加 `--write` 只重建本目录的 `groups.csv`。

1. 对地址应用 Unicode NFKC、`casefold()`，仅保留 `isalnum()` 字符。结果至少八个字符且含至少一个十进制数字才纳入。短地址、缺门牌和拼写变体可能漏掉。
2. 按品牌、国家或地区代码、处理后的地址分组，仅保存至少两个编号的组。不按城市细分，异地同名道路也可能成组。`ids` 按 ASCII 排序，用竖线分隔。
3. 遍历组内所有点对，按半径 6,371.0088 公里的球面短弧计算。表中 `min_m`、`max_m` 以米保留两位小数。按未舍入距离，原筛查的 23 组至少一对在 300 米内，22 组全部点对在此范围内。差别来自泰国一个三点组，最近 151.39 米，最远 1,030.96 米。现版按同样方法分别为 22 组和 21 组。300 米只用于安排复查顺序。

在仓库根目录用同一个 `normalized` 函数复算现版，无需还原历史点表。输出依次为品牌、组数和编号数。

```sh
python3 -B - <<'PY'
from collections import Counter
import csv
from sources.field.dec_address.audit import normalized

groups = Counter()
with open("data/fieldcheck/stops.csv", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        address = normalized(row["address"])
        if len(address) >= 8 and any(c.isdecimal() for c in address):
            groups[row["brand"], row["country"], address] += 1
for brand in ("kfc", "mcd"):
    counts = [n for (b, _, _), n in groups.items() if b == brand and n >= 2]
    print(brand, len(counts), sum(counts))
PY
```

## 资料与许可

[All The Places](../../atp/) 定位器摘录适用 CC0 1.0。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 ODbL 1.0。[Foursquare OS Places](../../fsq/) 适用 Apache 2.0。[Overture Places](../../overture/) 按来源及字段保留各自许可。合并数据及署名见[项目声明](../../../NOTICE.txt)。商场目录、活动名单及开业资料仅供核对，沿用各网站条款。
