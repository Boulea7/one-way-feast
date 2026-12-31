# 把邻市的点也算上，够得上公示行数吗？

**补漏版 v1.9.0 的四城矩形内有 1,091 个麦当劳编号，官网共列 2,099 行。** 原范围比公示少 1,008 条。把每条边外推 0.05° 后有 1,154 个编号，仍相差 945 条。两种范围内都比复核版多 55 个编号，深圳多 20 个、上海多 15 个、北京多 13 个、武汉多 7 个。见[补漏版重算](fieldcheck.csv)和[输入校验值](fieldcheck.json)。

## 保留原范围复算

**四城共 2,099 行麦当劳公示，复核版在四个矩形内只有 1,036 个麦当劳编号。** 我们按市政府部门公布的经纬度范围画矩形，不按地址筛选。这样连落进矩形的邻市餐厅也算进去。把每条边再向外推 0.05°，地图共计 1,099 个编号，比公示少 1,000 行。这说明样本和公示存在显著差距，无法由此得出少了恰好 1,000 家在营餐厅。

下面只讲 [66,415 站复核版](../../../data/revised/stops.csv)和 [2026 年 12 月 26 日公示快照](../../cn/disclosures.csv)。前四城是对照案例，另外四城用来查具体疑点。没有按概率抽样，不能据此估计全国覆盖率。

| 麦当劳 · 点击城市查看范围出处 | 公示行 | 原范围内编号 | 向外 0.05° | 向外 0.10° | 原范围内四源候选行 |
|---|---:|---:|---:|---:|---:|
| [上海](https://lhsr.sh.gov.cn/cmsres/ca/ca2e2b60faab401a982c8e9897298e1a/12b2a37ad8c76aa0979bfa9f6055c31a.pdf#page=8) | 650 | 319 | 319 | 323 | 875 |
| [北京](https://yllhj.beijing.gov.cn/zwgk/ghxx/gh/202612/P020261209535476679075.pdf#page=5) | 675 | 311 | 311 | 311 | 929 |
| [深圳](https://swj.sz.gov.cn/xxgk/zfxxgkml/szswgk/tjsj/swjcsj/content/post_12568123.html) | 529 | 343 | 406 | 514 | 862 |
| [武汉](https://www.wuhan.gov.cn/zjwh/whgk/202004/t20200414_999422.shtml) | 245 | 63 | 63 | 63 | 215 |
| **四城并集** | **2,099** | **1,036** | **1,099** | **1,211** | **2,881** |

[上海麦当劳第 600 家餐厅](https://www.mcdonalds.com.cn/news/20260123-Shanghai-City-Center-Flagship-Restaurant)在 2026 年 1 月亮相。[百胜中国](https://ir.yumchina.com/zh-hans/news-releases/news-release-details/kendejizhongguozaishanghaimendianshutupo500jia/)在 2023 年 7 月就宣布上海第 500 家肯德基开业。复核版上海原范围里有 319 个麦当劳点和 301 个肯德基点。这两个历史里程碑可供对照，无法替代同一天的在营门店清单。

## 为什么扩大范围后只有深圳多了许多点？

深圳按市水务局所列经纬度取值，原矩形内已有 46 个地区码为 HK 的麦当劳点。每边外扩 0.05° 后有 102 个，外扩 0.10° 后有 204 个。四城并集共增加的 175 个点中，158 个来自这项变化。另有[深汕特别合作区](https://www.sz.gov.cn/cn/zjsz/fwts_1_3/qyfb/gqcyjs/content/post_13084641.html)等地理范围与行政管理范围不完全一致的情形，我们未另加飞地，也未确认品牌对这些门店的归属规则。

矩形大小和公示范围各有局限。经纬度取整、距离单位、旧地址错位和城市分组都可能影响结果。角度缓冲不等于固定公里数。未核实每条公示对应独立、开放或仍在营业的餐厅。公示总量直接按四市行数相加，无法按门店身份跨市去重。

## 哪些地方值得先补查？

- **武汉。** 外扩 0.10° 后，四源全部麦当劳候选加在一起仍只有 215 行，少于 245 行公示。即使把每条候选都当成独立门店，仍达不到公示规模。候选数涉及初筛，不能代表四个上游原始数据库所知的全部餐厅。
- **[福建三明](https://www.sm.gov.cn/sq/sqgk/zrhj/202310/t20231020_1967184.htm)。** 品牌公示有 13 行，原范围内只有 7 行候选，复核版麦当劳为零。需要重新核对候选地址和来源日期。
- **[西藏昌都](https://www.changdu.gov.cn/cdrmzf/c100649/zjcd.shtml)。** [品牌唯一公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E6%98%8C%E9%83%BD%E5%B8%82)的名称摘要与“麦当劳昌都茶马广场餐厅”吻合。[西藏自治区政府的介绍](https://www.xizang.gov.cn/xwzx_406/dsdt/202504/t20250414_472857.html)把茶马广场定位在卡若区城关镇。即使外扩 0.10°，原始候选和复核版中都没有麦当劳点。没有把广场中心当作门店。
- **[江苏东台](https://www.dongtai.gov.cn/art/2025/1/16/art_6941_4276847.html)。** [市政府 2026 年 4 月报道](https://www.dongtai.gov.cn/art/2026/4/9/art_7799_4416329.html)提到三仓、弶港、时堰、唐洋和溱东等镇的肯德基布局。原范围内复核版却只有一个肯德基编号，四源只有两条肯德基候选。并未逐店核定营业状态，报道中的乡镇不能代替坐标。
- **[重庆](https://admin.cq.gov.cn/zjcq/sqgk/cqsq/202412/t20241231_14378525.html)。** 76 行麦当劳公示、40 个复核版点、104 条候选。和武汉的差异说明，有些城市需要补采候选，有些城市还要细看重复和筛选原因。

## 文件与复核

[范围表](extents.csv)各坐标按度分整数存放。末两位为分，例如 12052 表示东经 120°52′。来源页和经纬度于 2026 年 12 月 27 日核查。各边界均纳入统计。[结果](revised.csv)中四城在三档范围下的 6 对矩形都两两不交。程序仍对门店 ID 集合求并集，对[四源候选](../../../data/inputs/world.csv.gz)按来源和来源编号求并集。相同坐标的不同编号各计一次。公示字段为空表示没有可比的公示分组。

- `notice_rows` 为品牌公示行数，`notice_digest` 与 `notice_url` 来自[分市表](../../cn/disclosures.csv)。`stops_minus_notice` 为站点数减公示行数。
- `raw_rows` 是地图初筛候选行数，含同一店的多来源记录。`hk_stops` 是站点中地区码为 HK 的子集。
- `overlaps` 是相交或相切的矩形对数，`double_counts` 是各矩形编号数量之和减去并集大小。仅四城并集行填写。
- [指纹文件](revised.json)记录输入表、来源、结果及行数。默认命令同时复验 CSV 和 JSON。脚本只用 Python 标准库，不访问网站。

从仓库根目录运行以下命令。第二条可选，需要当时保存的公示摘要缓存。第三条使用补漏版点表，写出独立的 CSV 和同名 JSON。去掉 `--output` 及其参数后可复验两表。

```sh
python3 -B sources/field/dec_cnbox/audit.py
python3 -B sources/field/dec_cnbox/audit.py --notices cn-public
python3 -B sources/field/dec_cnbox/audit.py --stops data/fieldcheck/stops.csv --output sources/field/dec_cnbox/fieldcheck.csv
```

地图数据包含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)、Overture Maps、Foursquare 与 All The Places，经本项目筛选汇总。衍生数据库按 ODbL 1.0 提供，完整声明见 [NOTICE](../../../NOTICE.txt)。品牌网页仅用于核查，不转载证照或地图供应商坐标。
