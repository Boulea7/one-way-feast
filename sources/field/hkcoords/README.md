# 油麻地的一家店，为什么变成了两家？

在[扩展版](../../../data/records/)的香港点位里，肯德基有 106 个编号。[其中一个](https://www.openstreetmap.org/node/3653620925)落在彌敦道 555 号[九龍行](https://www.openstreetmap.org/way/695023081)内，地址却写着对面的 [546–548 号旺角大樓](https://www.openstreetmap.org/way/695841962)。[餐饮目录](https://www.openrice.com/en/hongkong/r-kentucky-fried-chicken-yau-ma-tei-american-r26374)把旧铺列为停业。2026 年 12 月 26 日的食环署牌照 3861825513 对应 546 号的「棋子」，牌照 2261823309 对应 555 号地下 3 铺的肯德基。

另一个编号来自 [All The Places](../../atp/) 的分店 1246，地址正确，坐标偏了近 600 米。按同批点的偏移规律修正后，它落在九龍行内，距牌照参考点约 5 米。[复核记录](conflicts.csv)保留楼内原有的地图点，名称和地址用分店记录补齐，旧铺没有另计。

## 怎样得到 81 站

| 核对步骤 | 编号数 |
| --- | ---: |
| 扩展版的香港肯德基 | 106 |
| 其中有 ATP 编号的记录 | 96 |
| 去掉 [15 个测试和特殊编号](../harbour/)后的 ATP 分店 | 81 |
| 又一城等 [9 对同址记录](../harbour/pairs.csv)及九龍行 1 对，各保留一个地图点 | 10 |
| 其他分店按本批偏移估计位置 | 71 |
| 复核后保留的独立站数 | 81 |

81 个分店编号与 81 张牌照一一对应。[食肆牌照](https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-restaurant-licences)有 78 张，另有 3 张见[食肆以外的食物业处所牌照](https://data.gov.hk/tc-data/dataset/hk-fehd-fehdlmis-food-licences)，分别对应[又一城 L2-22](https://www.festivalwalk.com.hk/en/shop/kfc)、[置富南区广场 FC6A](https://www.chifulandmark.com/ct/dining)和[亚洲国际博览馆地下 F&B 04](https://www.asiaworld-expo.com/zh-tc/our-services/food-beverage/kfc/)。亚博馆只在特定活动开放。餐厅、外卖柜台和活动供餐点都保留，不能据此认定全都能堂食或随时到访。与必胜客等合用一个处所的牌照只给肯德基计一次。

## 一批点有偏移，其他点呢？

先试三种解释，再按分店、地址和楼层铺号检查牌照。[原表](../../../data/inputs/world.csv.gz)没有给出香港肯德基所用的原始坐标系。我们把同一批经纬度依次视作 WGS84、GCJ-02 和 BD-09，换到 WGS84 后查看 60 米内能否找到同品牌的 OSM 位置。每行统计原始 ATP 编号，包含尚未剔除的测试记录，可能有多条对应同一地点。

| 香港样本 | 原值 | 先按 GCJ-02 换算 | 先按 BD-09 换算 |
| --- | ---: | ---: | ---: |
| 肯德基 96 个编号 | 0 | 24 | 1 |
| 麦当劳 269 个编号 | 156 | 2 | 2 |

只对香港肯德基的这一批 ATP 点采用第二种估计。[逐条对照](licences.csv)显示，81 对中每一对与同一张牌照参考点的距离均有缩短。原值的距离中位数为 600 米，换算后为 40 米，最大仍有 260 米。两处地标点可能分居同一商场的两端。中位数描述这批点和牌照参考点之间的差距，不能当作已实测的店门定位误差。

- [分店与牌照](licences.csv)按分店号记录推算坐标、牌照号、相对牌照位置的原始和推算距离（四舍五入至米）与牌照中文地址字段的 SHA-256。配对先用位置缩小范围，再用门牌、商场及铺号逐项确认。
- [修订表](corrections.csv)的 `move` 采用从 CC0 来源原始点推算的近似位置。`edit` 保留 OSM 位置，补入分店资料。香港食环署和空间数据共享平台的坐标只用于交叉核查。
- [两个多边形](buildings.csv)以 [OSM 555 号](https://www.openstreetmap.org/way/695023081)和 [546–548 号](https://www.openstreetmap.org/way/695841962)的边界检验点落在哪一侧。10 个 OSM 锚点的编号可在[来源表](../../../data/lineage.csv.gz)追溯。对香港麦当劳按[分店单独核实](../hkmcd/)，没有套用这批修正。

## 复核

在项目根目录，第一条只用仓库数据检查两张输出表、地址对应、类别、范围和两处楼面。第二条另算推定坐标和两组对照。第三组命令适用于另存的 2026 年 12 月 26 日官方快照，核查牌照、地址摘要和两组距离。重新下载取得的是查询当天的文件，数据变动后会触发校验失败。

```sh
python3 -B sources/field/hkcoords/audit.py
uv run --no-project --with coord-convert==0.2.1 --with shapely==2.2.0 python -B sources/field/hkcoords/audit.py --reproject

cache=$(mktemp -d)
python3 -B sources/field/hkcoords/fetch.py "$cache"
python3 -B sources/field/hkcoords/audit.py --cache "$cache"
```

测量使用半径 6,371.0088 公里的球面。坐标换算见 [coord-convert 0.2.1](https://pypi.org/project/coord-convert/0.2.1/)。2026 年 12 月 26 日的政府空间数据参照层分别是 [FEHD_RL](https://portal.csdi.gov.hk/geoportal/?datasetId=fehd_rcd_1630036390312_58893) 和 [FEHD_FL](https://portal.csdi.gov.hk/geoportal/?datasetId=fehd_rcd_1630036111498_75446)。以食环署每日 XML 里的牌照名称和地址为准，按牌照号连接空间层。

香港特区政府食物环境卫生署资料来自 [DATA.GOV.HK](https://data.gov.hk/tc/terms-and-conditions) 和[空间数据共享平台](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)。政府及相关机构保留其数据的知识产权。本项目的匹配、计算和推断由作者负责。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。

### 门牌和铺号

以同一天的食环署牌照编号核对英文地址。元朗广场 2294809253 采用地下 065 至 070 号铺，山东街 2262257705 采用地下 A 铺，海富中心 2218818431 采用夏慤道 18 号的英文拼写 Harcourt Road。三处只更正文字，坐标判断与其他记录相同。
