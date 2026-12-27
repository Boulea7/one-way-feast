# 三明补两个商场参考点，昌都暂留空

[三明市地理范围](https://www.sm.gov.cn/sq/sqgk/zrhj/202310/t20231020_1967184.htm)的经纬度外接矩形内，[原始输入](../../../data/inputs/)有 7 条麦当劳候选，[复核版](../../../data/revised/)没有麦当劳路线点。[品牌公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E4%B8%89%E6%98%8E%E5%B8%82)有 13 行。矩形可能包含邻市，公示与在营统计也有时间差，不能将这 13 行直接当成漏店数。

本批[新增两条参考记录](extra.csv)，均采用 OpenStreetMap 商场建筑面的经纬度平面质心。两处到复核版最近麦当劳的球面距离分别约 136 和 137 千米。两点的楼宇参考范围相差很大，请勿据此导航。

| 公示店名对应街道 | 公示页和行 | 2022 礼品卡表行 | 2023 活动表行 | 商场建筑面 | 质心到最远顶点 |
| --- | --- | ---: | ---: | --- | ---: |
| 新市北路 | 第 1 页第 3 行 | 650 | 698 | [梅列万达广场](https://www.openstreetmap.org/way/905719348) | 162.0 米 |
| 新市南路 | 第 1 页第 5 行 | 651 | 771 | [永嘉天地](https://www.openstreetmap.org/way/905719360) | 87.6 米 |

[麦当劳礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)与[活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)来自同一品牌。两次都能根据街道和商场匹配到唯一地址。另对照 2026 年 12 月 26 日的[城市公示快照](../../cn/)，两份店名摘要在全国均唯一。页序变化时请核对摘要。旧名单无法证明最新营业状态，也不保证柜台就在标注的建筑范围内。

- **新市北路**。当地政府的[2020 年人防表第 121 项](https://www.sm.gov.cn/zw/zfxxgkzdgz/zhsgjy/bncs/202010/t20201010_1577285.htm)和[2025 年人防表第 120 项](https://www.sm.gov.cn/zw/zfxxgkzdgz/zhsgjy/bncs/202508/t20250820_2147768.htm)均把三明万达广场列在新市北路。两表分属梅列区和三元区，OSM 建筑名沿用了梅列。
- **新市南路**。品牌两期地址使用悦禾汇。[三元区政府工作报告](https://www.smsy.gov.cn/zwgk/gzbg/202101/t20210126_1625495.htm)将悦禾汇与永嘉天地并称。[区市场监管局许可资料](https://www.smsy.gov.cn/zwgk/cpzljdjc/zfgs/202208/t20220822_1819928.htm)在新市南路 99 号列有两种商业中心名称。此处只用于核实场所名称，未把其他经营者的许可证当作麦当劳的。

## 为什么昌都仍留空

[昌都市公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E6%98%8C%E9%83%BD%E5%B8%82)的一条店名摘要与茶马广场餐厅相符。[市政府介绍](https://www.changdu.gov.cn/cdrmzf/c100670/202602/8bb6d89c42134e38b01005ce977bf394.shtml)指明广场两侧有商业群和住区。[茶马广场](https://www.openstreetmap.org/way/528533026)是步行空间，[茶马城](https://www.openstreetmap.org/way/529982448)是商业用地。没有足够证据指向其中或附近某栋楼，未将广场中心或相邻商场替代餐厅坐标。同理，三明的[建国佳苑](https://www.openstreetmap.org/way/1538435095)只查到住宅用地范围。

## 离线复算

按仓库根目录的依赖运行。普通模式复算商场坐标、范围、店名摘要、站点距离、矩形统计和输出表。有历史缓存时，额外检查全部城市公示摘要和两期名单行号。两种模式都不请求网络。人工读取政府页面、比对别名的判断已列在上文。

```sh
python3 sources/field/dec_first/audit.py
python3 sources/field/dec_first/audit.py --cache /path/to/one-way-feast-cache
```

可选缓存路径下应有 `cn/card.html`、`fields/chinam/campaign.html` 和 `field/cn-public/`。使用 `--write` 只重建本目录的 [evidence.csv](evidence.csv) 与 [extra.csv](extra.csv)。两张表的行号从各来源的第一条数据起计。最近候选距离按中国内地同品牌记录计算，与最近的已收录点分列。坐标来自 [QLever OSM Planet 名称查询](name.rq)，再按 [Overpass 区域查询](places.ql)核查同编号的建筑和用地标记。[五个地物](geometry.csv)保留两幢楼及三个未用对照。[原响应摘要](snapshot.json)对应 2026 年 12 月 27 日检索，在线索引后续可能变化。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。品牌门店信息仅留行号、摘要和核对依据，完整署名见 [NOTICE.txt](../../../NOTICE.txt)。
