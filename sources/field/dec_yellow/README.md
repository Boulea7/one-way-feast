# 河北、河南、山西、内蒙古、陕西、山东的麦当劳补查

[分城复核表](../dec_city/revised.csv)在这六省区内筛出 28 个没有麦当劳路线点的公示地区，另由[东北批次](../dec_north/)单独处理鄂尔多斯。此次查阅 98 行公示，为其中 **18 行提供单栋楼宇参考点，覆盖 16 个地区**。其余 80 行暂不新增。公示、品牌活动名单和地图都有时间差，公示行数不能直接当作在营店数。

| 省区 | 新增参考点 | 继续留空的公示地区 |
|---|---|---|
| 河北 | 沧州荣盛、邯郸万达 | 无 |
| 河南 | 安阳文峰万达、鹤壁万达、三门峡湖滨万达、商丘睢阳万达、商丘港汇万达 | 开封、驻马店 |
| 山西 | 孝义万达（吕梁）、朔州万达、运城万达 | 晋城 |
| 内蒙古 | 巴彦淖尔维多利万悦城及维多利摩尔城、赤峰众联广场、通辽万达 | 阿拉善盟、呼伦贝尔、乌海、乌兰察布、锡林郭勒盟、兴安盟 |
| 陕西 | 汉中吾悦、商洛万达 | 安康、渭南、延安 |
| 山东 | 滨州万达、德州万达 | 无 |

[建议表](extra.csv)逐行列出品牌公示、OSM 建筑链接及判定理由。全部为楼宇面质心，未核实实际铺位、入口或营业状态。“近”表示邻路。质心到最远顶点 82.7 至 251.8 米，最大的一栋是商丘港汇万达。这个范围描述楼宇大小，无法保证实际定位误差。

## 品牌与位置核对

- [证据表](evidence.csv)保存[公示快照](../../cn/)页码、行号与名称摘要，行号从 1 起算。18 个公示店名在 8,620 行中各出现一次。14 处可同时对应[礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和[2023 年活动名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)，核对活动名称、两期规范化地址和城市。汉中在线复查返回其他地区，改用已校验全市摘要的公示缓存，两行名称都与活动名单相符。
- 余下 4 处按公示中的商场名和楼宇位置核查。安阳万达在[文峰区](https://www.openstreetmap.org/relation/4485608)，和龙安店区分。巴彦淖尔维多利摩尔城与楼名逐字相符，[临河区规划](https://www.linhe.gov.cn/zwgk/fdzdgknr/ghjh/202609/t20260907_594932.html)也列出该商圈。赤峰众联广场采用同名商业楼，另见[红山区商业活动报道](https://www.chifeng.gov.cn/ywdt/qxdt/202507/t20250725_2631070.html)。商洛万达对应商州区商业楼，楼内[节点一](https://www.openstreetmap.org/node/14135087603)和[节点二](https://www.openstreetmap.org/node/14135088902)同名同坐标，仅计一处。
- 13 栋楼直接有名称。沧州荣盛由同一建筑关系的三段外轮廓闭合为一栋。另 5 处用具名商场用地核对单栋楼，详见证据表的 `site_id`。邯郸、鹤壁、三门峡及商丘两家万达的商场范围内分别只找到一个相交的已绘建筑面。质心都在商场范围内，三门峡约 96.1% 的建筑面积落在用地内，其余四处均为 100%。仍可能有未绘制的建筑。汉中万邦与商丘吾悦分别有多栋楼，未加入。德州蔚来城只有住宅用地，延安万达未能与当前公示相配，同样暂缓。
- 每栋楼都完整落在相应的[行政区范围](../dec_city/)内。到[复核版](../../../data/revised/)最近中国麦当劳的球面距离均超过 35 千米。[原始输入](../../../data/inputs/)中只有滨州存在 1 千米内的同品牌候选，Foursquare 编号 `5b594cc1d4cc9800396c2556` 距商场质心约 643 米，没有可核对的街道地址，未在复核版中保留，不再单独计入。

## 离线复算

[几何数据](geometry.csv)按[查询](selection.ql)提取，另用[分区查询](adm.ql)核对六处楼内点。响应来自 [Overpass](https://overpass-api.de/api/interpreter)，时刻与校验码见[快照](snapshot.json)。经纬度平面质心保留七位小数，要求位于楼内。邻路距离按当地纬度修正经度尺度，计算楼面边界与道路中心线的近似最短距离。代码复用 [dec_north](../dec_north/audit.py) 的 CSV 读取与邻路距离函数。

普通模式重算楼宇位置、范围、分隔距离和输出表。完整模式额外核对缓存的品牌页面摘要、历史地址、原始 OSM 响应与 Overture 边界，边界复算需要 pyarrow。两者均不联网。加 `--write` 仅重建本目录的建议表及证据表。

```sh
python3 sources/field/dec_yellow/audit.py
cache="$HOME/.cache/one-way-feast"
python3 sources/field/dec_yellow/audit.py --cache "$cache" \
  --boundaries "$cache/qa/proof16/city" --osm "$cache/qa/proof16/yellow"
```

地理数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，衍生数据库按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。行政区来自 Overture Maps Foundation，最近点引用项目多源数据，见[署名](../../../NOTICE.txt)。品牌页面仅供核对。
