# 其他九地的麦当劳建筑参考点

[九条建议](extra.csv)各有一条[官网公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo)，且 [2022 年礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/) 和 [2023 年活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store) 均能唯一回查到同一公示。两份名单可能沿用同一地址。路线取地图建筑的面内质心，不能据此确认餐厅楼层、入口或今日是否营业。东方市在[复核版](../dec_city/revised.csv)中有两条公示、零站，这次只定位了一处。

| 公示地区 | 建筑 | 用来区分分店的证据 |
|---|---|---|
| 长春 | 赛德购物中心 | 历史地址和 [OSM 门牌](https://www.openstreetmap.org/way/556882085)均指仙台大街 1228 号 |
| 哈尔滨 | 华润万象汇 | 聚源街与世茂大道交口 |
| 新乡 | 万达广场 | 宏力大道与学院街交口西南角 |
| 大同 | 万达广场 | 永和路与南环东路交口东北角 |
| 长治 | 万达广场 | 英雄北路 |
| 平顶山 | 万达广场 | 建设路 |
| 石家庄 | 汇华广场 | 两期地址还写有汇华学院。[桥西区检查名录第 29 条](https://www.sjzqx.gov.cn/columns/e71aa704-a0a9-4a06-937b-3eaa9aef5ca0/202309/11/1a618509-0715-4dc8-816a-b5ae3752db44.html)把该门牌红旗大街 469 号与汇华广场关联，仅用于核对楼名 |
| 攀枝花 | 银泰城 | 历史地址写攀枝花大道，邻路标作攀枝花大道南段。未独立核到门牌 |
| 东方 | 万达广场 | 解放东路相符，另一条交叉道路未在本次地图节选中核实 |

[全国筛查方法](../dec_east/)及[复核程序](../dec_east/audit.py)与首批共用。[证据表](evidence.csv)中页码、行号从 1 起算，历史表均跳过表头。最近同品牌[复核版](../../../data/revised/)及[原始输入](../../../data/inputs/)内地记录分别至少相距 2.25 和 2.14 公里。已排除[黄河流域等地补查](../dec_yellow/)中的重复候选。西安北辰路得来速可能是单独建筑，攀枝花万达的历史路名与地图不一致，两者均未加入本表。

在仓库根目录运行 `python3 -B sources/field/dec_extra/audit.py` 可离线复算，完整缓存核查参见[共用说明](../dec_east/#离线核查)。[Overpass 查询](other.ql)仅用于寻找邻路和建筑，保留的 [21 个地物](geometry.csv)来自 [2026-12-27 16:18:05 UTC 快照](snapshot.json)。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。项目节选地物、计算质心和距离，未采用商业地图坐标。详见[来源与许可](../../../NOTICE.txt)。
