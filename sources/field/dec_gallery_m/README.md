# 商场内的麦当劳，怎样确定是哪一栋？

2026 年 12 月 29 日复核了中国内地 28 组候选。[相对 v1.7.1](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck) **在 17 个城市新增 23 个编号，另将 1 个误落澳门的旧点移回珠海。** 这 24 处共涉及 18 个城市，其中 7 个定位到建筑，17 个定位到商业地块。另有 3 组暂缓，1 组排除错误配对。[逐组判断](review.csv)保留全部 28 组，包括没有加入路线的 4 组。

- **苏州吴江，第 14 组。** 店名写水秀街，两份历史地址均写开平商务中心 B 幢。水秀街距离[商务中心地块](https://www.openstreetmap.org/way/1355112728)约 21 米。地块里有[标明 B 的建筑](https://www.openstreetmap.org/way/1355112722)，因此取这栋楼的中心。名单中的多个铺号只计一站。
- **苏州斜塘，第 9 组。** [斜塘邻里中心](https://www.openstreetmap.org/way/827813585)距离松涛街约 17 米，符合两期名单中的松涛街 997 号。旧坐标在地块外约 448 米，另一处只叫[邻里中心](https://www.openstreetmap.org/way/406432427)的地块相隔 51.6 公里。采用前者，标为待核。
- **惠州世贸，第 6 组。** 旧点在[世贸中心楼内](https://www.openstreetmap.org/way/1496859179)，楼旁有[两个](https://www.openstreetmap.org/node/9676345769)[同名公交站](https://www.openstreetmap.org/node/9676345770)。品牌旧表与[餐厅资料](https://gs.ctrip.com/html5/you/foods/fooddetail/2184377/15448894.html)写府前路 1 号，地图上紧邻的是新岸路和麦地路。保留一处建筑参考点，门牌和入口待核。没有把公交站计入路线。
- **吉安，第 28 组。** 品牌名单写尚义路城南天虹。[候选商场](https://www.openstreetmap.org/way/675467472)在人民广场旁，距[城南天虹公交站](https://www.openstreetmap.org/node/12132124479)约 3.37 公里。[广东省连锁经营协会的开业报道](https://www.gdchain.org/sections/members-zone/member-news/?post_id=1051820)也显示当地有多家天虹。排除这次配对，未确认餐厅的位置。

### 相隔 528 米，为什么只算一家？

第 24 组在珠海拱北，隔着口岸就是澳门。只看中国内地，最近的旧站是 940 米外的迎宾广场。取消地区过滤后，最近的旧站变成了归在澳门的 `m-3828bbfff262b`。其旧地址里既有珠海站、来魅力口岸城 A 区，也有一层 A031/A032 和二层 2032，与[礼品卡名单](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)及[活动餐厅名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)一致。

因此在[原编号上改坐标](remove.csv)，向西北移 527.66 米至[该商场的地块](https://www.openstreetmap.org/way/1165029286)，保留待核标记。另一个附近的澳门编号 `m-9189725e30afa` 没有同样的地址证据，仍单独保留。`ref` 列的迎宾南路候选只提供查找线索，不等同于这家店。

## 选择和排重

从[待核组](../../../data/review.csv.gz)中找有商场名、门牌或附近地块的麦当劳线索，交叉查城市、品牌公示、历史地址、道路与地物。样本优先选择同品牌旧站较远、名称和地点可复查的记录。28 组是人工挑选的样本，不能据其入选比例推算全国漏店数。

1. **核对名称。** [品牌公示索引](../../cn/notice-lookup.csv)按城市、页、行和完整名称摘要匹配。所选 28 行的证照链接各只有一种路径编号。它只用于排查一行多编号风险，不能证明门店仍营业。[24 条对应关系](evidence.csv)可连接路线编号和公示。
2. **核对商场。** [历史行号和摘要](documents.csv)包括 [2022 年礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/) 24 行与 [2023 年活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store) 28 行。表头后从 1 起算。摘要取[解析器](../chinam/audit.py)读出的名称、一个换行符和地址栏组成的 UTF-8 字节的 SHA-256。两份名单来自同一品牌，未作为两个独立运营证明。地址栏可能含电话，此处不转发原始表格。
3. **定位和排重。** 在[地图摘录](places.geojson)中核对商场与道路、地标或建筑的关系。每个采用的点取所选轮廓经纬度平面质心，保留七位小数。半径是该点到最远轮廓顶点的球面距离向上取整，单位为米，不能代表实际误差上限。在上一版全球 41,996 个麦当劳编号中，23 个新增点离最近同品牌站至少 611 米。同一公示内的多个铺号或楼层不拆分，附近缺少地址的旧店仍可能重记。

[增补表](extra.csv)用 `gallerym-` 加组号作 `review_id`。`add` 为常规纳入，`check` 为新增且保留额外疑点，共 12 处。另有 1 处 `move` 复用旧编号。所有记录均未核实入口、准入和当前营业情况。`hold` 记录杭州金街美地、晋中万达的道路证据不足和武汉国贸门牌冲突。`reject` 只排除本次吉安的对应关系。

[距离复算表](checks.csv)的 `old_nearest` 与 `nearest` 分别记录旧点和参考点在上一版最近的内地麦当劳编号。新增的 `global_nearest` 及 `global_m` 同时列出不按地区筛选时，距参考点最近的同品牌编号及米数。`offset_m` 是旧点到参考点的距离，`site_gap_m` 是旧点到所选商场面的最短间距，`landmarks_m` 按审查表 `landmarks` 顺序记录商场面到各地物的间距。面内或相交的距离记为 0。第 14 组用 B 幢质心作参考点，用商务中心地块核对周边。未入选的 4 组仍保留候选质心的距离以供对照，路线编号留空。地物间距先在经纬度平面取最近点对，再按半径 6,371,008.8 米计算球面短弧。

## 离线复验

在仓库根目录运行，使用[项目依赖](../../../requirements.txt)。

```sh
.venv/bin/python -B sources/field/dec_gallery_m/audit.py
```

默认验算固定样本、来源摘要、几何和距离，并逐字节核对四张输出表。加 `--write` 可重建 `extra.csv`、`remove.csv`、`checks.csv`、`evidence.csv`。复验从这 28 组出发，不重做全国搜索或人工选址。以下参数可选，均读取本地快照。

- `--mcd 目录` 读取 `cn/card.html` 与 `fields/chinam/campaign.html`，核对整表摘要、历史记录和名称对应关系。
- `--boundaries 目录` 读取[城市边界缓存](../dec_city/)，复验参考点所在城市。
- `--locations 目录` 读取与 [CNm0](CNm0.ql)、[CNm1](CNm1.ql)、[CNm2](CNm2.ql)、[CNk](CNk.ql)、[CNk2](CNk2.ql) 同名且扩展名为 `.json` 的 Overpass 响应。后两份与肯德基核查共用。核对 73 个所选地物的底图时间、版本、所留标签和坐标。在线资料会变化，重新查询可能与本次快照不同。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。此处选取部分标签和地物，计算商场参考点与距离。历史数据的署名与许可见[项目声明](../../../NOTICE.txt)。外部页面仅供查证。
