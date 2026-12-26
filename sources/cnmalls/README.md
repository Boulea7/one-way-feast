# 中国内地商场参考点复核

2026 年 12 月 26 日复核 [43 个候选](review.csv)，建议只采用 `decision=mall_building` 的 **32 个建筑参考点**。坐标取自商场或零售场所的地图轮廓。未核实柜台、入口、营业状态和通行条件。同名地标有可能指向邻楼或商圈，门店也可能已经搬迁。建议在行程中保留 `precision=building`、`radius_m` 与出处。

| 品牌 | 建议采用 | 暂缓 | 主要依据 |
| --- | ---: | ---: | --- |
| 肯德基 | 26 | 8 | 目录分店名与附近地标完整同名 |
| 麦当劳 | 6 | 3 | 2022 和 2023 两份地址均含地标，店名可对应到 2026 公示 |
| 合计 | 32 | 11 | 全部按建筑级 C 类处理 |

## 怎样读一条记录

- 寿县的肯德基对应[区域目录](../regional/cn-kfc.csv)编号 NJG353 和[寿州时代广场](https://www.openstreetmap.org/way/407186983)。[携程餐厅页](https://gs.ctrip.com/html5/you/foods/fooddetail/2628/13575336.html)也指向该广场一层。面质心离最远顶点约 68 米，距底表最近肯德基约 56.96 公里。霍邱的 NJG497 另有[门店清单](https://www.yidianlife.com/kfc.html)第 120 条指向[霍邱商之都](https://www.openstreetmap.org/way/1211303782)一楼。这两个页面只作文字佐证，未取其坐标。
- 天水的麦当劳在[礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)第 772 行、[活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)第 5061 行和[天水公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E5%A4%A9%E6%B0%B4%E5%B8%82)第 1 页第 2 行对应。两期历史店名和地址都写[兰天城市广场](https://www.openstreetmap.org/way/406632135)。其面半径约 108 米，距底表最近麦当劳约 140.58 公里。这个距离反映底表缺口，不能据此估计当地实际门店密度。
- 暂缓项保留在表中以便复查。济南、濮阳、武汉泛海和信宜的四个肯德基地标距目录粗格超过 1 公里。蓝天碧水、人和广场、快乐小镇存在地名歧义，海纳天地附近另有合胜广场分店线索。麦当劳的钻石活力汇和凯元广场只有店名吻合，阳光盛源可能是同品牌其他零售分店。

## 选取和排重

1. 使用已有 OpenStreetMap 查询快照。[商场查询](../cnroad/mall.rq)取 `shop=mall`，[零售查询](retail.rq)另取百货、超市和购物中心。筛出 11,061 个质心在内部、名称含汉字的面，其中也有境外地标。所选地标在这批面中按归一名各出现一次，无法保证现实中只有一家。原始几何节选在 [geometry.csv](geometry.csv)，`kind` 标记查询来源，`osm_url` 可查当前对象。
2. 肯德基只从 10,954 条 `restaurant_name` 中筛。先在粗格周边 1.55 公里搜索含相同字串的商场，人工选取双向无冲突的记录。去掉品牌、餐厅和末尾的店字，统一全半角、大小写和标点，要求地标完整同名且至少四个字符。保留粗格数值距离不超过 1.2 公里的候选，推荐项缩至 1 公里内。目录坐标只有两位小数且坐标系未知，`coarse_km` 是把两组数字代入球面公式得到的筛查量，不能视为实测误差。城市栏为目录分组的中文标注，未据此推定市界。未将粗格坐标用于路线。
3. 麦当劳按 [cnroad](../cnroad/audit.py) 的规则归一店名，两期各自能唯一匹配到同一条公示。筛查时参考 45 公里内与公示城市前两字相同的地名，再核对地标。表格行号从去掉表头后的第一行开始，公示页内单独计数。`match` 表示两期的地标命中位置，`both` 为名称及地址，`address` 为地址，`title` 为名称。复核用[公示摘要](../cn/disclosures.csv)，不收录整表地址、联系方式或公示图片。两期同源资料可能重复使用旧址。
4. 每个 WGS84 面按经度、纬度计算平面质心，保留七位小数后仍须在面内。沿用 cnroad 的局部投影，取质心至最远凸包顶点的距离，要求不超过 200 米。`radius_m` 只描述面大小，无法保证门店在面内。个别零售面可能覆盖整个场地。
5. 基准为 [原站](../../data/stores.csv)、[增补](../../data/updates/extra.csv)和[逐站版增补](../../data/records/extra.csv)中的 6,189 个内地点。三重检查要求距最近同品牌底表点、[同品牌输入](../../data/inputs/world.csv.gz)和其他同品牌候选均大于 1 公里。输入先按北纬 15–56 度、东经 71–139 度粗筛。以 6,371.0088 公里为球半径，`nearest_*` 为底表，`input_*` 为原始输入，同距取编号字典序最小者。另查先前 cnroad、field/chinak 和 field/chinam 复核使用过的目录编号、名称摘要，避免重复。距离不能排除偏移或迁址造成的重复。

## 离线复算

在仓库根目录安装项目依赖后运行 `python3 -B sources/cnmalls/audit.py`。脚本从 [cases.csv](cases.csv) 的人工判读、几何、目录和底表重建并逐字节比较复核表。加 `--output 新文件.csv` 可另存。`id` 沿用 [record_points.py](../../tools/record_points.py) 的品牌、来源和 OSM 对象编号散列。`review_id` 是本批独立编号，不对应待核表里的餐厅组。暂缓项的编号仅供追踪。

若持有原始快照，可追加以下本地参数。脚本全程不联网。

- `--gift 2022.html --campaign 2023.html --notices 公示缓存目录` 使用[既有核查程序](../field/chinam/audit.py)核验历史表摘要、公示页顺序和摘要、店名对应及地标在名称或地址中的位置。缓存格式见 [disclosures.py](../cn/disclosures.py)。
- `--maps 地图目录` 用原查询输出的 mall.csv 和 retail.csv 核对每个对象的名称、几何和快照中的同名数量。地图和公示后续可能变化。
- 无快照时只核对保存的面、目录、行号范围、摘要格式、链接、距离、判读规则和重建结果。无法离线重现全部初筛历史、网页文字或现场营业情况。

## 来源和许可

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 使用。经 [QLever OSM Planet](https://qlever.dev/osm-planet) 取得面，节选并计算质心、半径和距离。目录据 © 2026 [BizLocationDB](https://bizlocationdb.com/data/kfc)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，仅保留编号、城市、比对结果及必要出处。本文筛选和判读由本项目完成。其余来源见[署名和许可](../../NOTICE.txt)。
