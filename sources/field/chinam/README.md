# 中国内地麦当劳第二轮逐站核查

2026 年 12 月 26 日复核。18 个城市公示分组中，建议纳入 29 个现有 Foursquare 点，保留 5 个反例。只取 `review.csv` 中的 `propose`。这些点的门店身份有交叉证据，未核实今日营业状态、具体入口或室内楼层坐标。

## 怎样把历史门牌接回公示

- 先从主库待核表取内地麦当劳 1,985 组。剔除 [cnroad](../../cnroad/review.csv) 已检查的 33 组，余 1,952 组，含 3,010 个 Foursquare 与 Overture 记录。筛查中文地标、街道、门牌、商场及与已收录点的距离，再逐站审阅。每个提议均保留 Foursquare 原始坐标，能经 `lineage.csv.gz` 回到待核组，坐标偏移为零。
- [2022 年礼品卡适用餐厅](https://www.mcdonalds.com.cn/page/giftcard-available-stores/) 有 4,736 行。[2023 年 6 月 28 日活动页](https://www.mcdonalds.com.cn/news/20230629-LBS-Store) 有 5,084 行，第二栏混有街址和联系信息，21 行为空。两份表只用于历史名称和地址核对。表头后一行记为第 1 行。采用仓库既有 HTML 解析器，去表头后对紧凑 UTF-8 JSON 计算 SHA-256。2022 校验值在 [原摘要](../../cn/summary.json)，2023 校验值在本目录 `audit.py`。
- [官网公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo) 共 314 组、1,039 页、8,620 行，使用[既有逐市摘要](../../cn/disclosures.csv)所对应的本地缓存。每行给出当时公示页 URL、城市、页码、页内行号和名称摘要。页码会变化。沿用 [cnroad 名称归一规则](../../cnroad/audit.py)，只接受唯一命中的公示名。历史两份表分别找到 2,952 和 4,274 行唯一匹配，这些行数不能相加或当作开店总数。
- 29 个提议均有活动页地址佐证，26 个也有礼品卡旧址佐证。其中 28 个以活动页名称归一后命中公示。湛江大厦一例单列人工对照，源地址与两期历史表的街道、34 号和楼名全部相符，公示按城市和楼名核对。礼品卡旧名与新名有时不同，未将其算作独立门店。
- `raw_key`、`history_key` 两组长度和摘要用于复查人工选定的短片段。前者核源记录的名称、地址或城市，后者核活动表及有对应行的礼品卡表。片段可不同，例如原点只有城市时，须另核商场面和街址。摘要未收录联系方式。原始官方表格、名单、联系信息及证照图不随库发布。

## 地图交叉核查与保留意见

[geometry.csv](geometry.csv) 含 53 个 [OpenStreetMap](https://www.openstreetmap.org/copyright) 地物，© OpenStreetMap contributors，按 ODbL 1.0 提供。用 `https://www.openstreetmap.org/` 加 `osm` 或 `osm2` 可打开地物。2026-12-26 08:09:36 UTC 的 Overpass 快照逐一核对名称、轮廓。局部投影米距采用纬度每度 111,195 米，经度乘纬度余弦。面内记为零，线距按最近处计算，仅代表相对位置。所有站点的经纬度直接来自原记录。

- 28 个提议附地图旁证。徐闻天润广场没有可核的建筑面。源记录直接标出湛江市及商场，两份历史表均仅有一条该商场记录并指向徐闻，公示名也对应徐闻。此项靠店名与地址链核定，未从街道推算坐标。
- 与 65,843 + 35 + 140 条既有记录中全部 41,789 个麦当劳点复算球面距离。28 个提议距既有同品牌点超过 1 公里，同批最近一对相距 3.7708 公里。深圳田贝一路距既有洪湖花园点 995.4 米，原址小区不同，另有[深圳第 1 页第 10 行公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E6%B7%B1%E5%9C%B3%E5%B8%82)及活动表第 936 行独立佐证洪湖，既有点落在洪湖花园面内。武汉水果湖只取近横路的一个原点，另一条同片区旧记录不追加。
- 5 个暂缓案例分别涉及服务区南北侧、商场分馆、两处门牌冲突及同街候选竞争。其公示链接只用于解释比较对象。距离筛选和地址比对能降低重复风险，仍可能存在迁店、改名、旧点误差或多店同楼。

## 复核

在仓库根目录使用项目 Python 环境运行。默认只读本地仓库，检查分组、来源、原坐标、证据字段、历史基线最近邻、同批间距与地图距离。

```sh
python sources/field/chinam/audit.py
```

如果持有原始快照，可单独或同时传入以下参数。程序不发网络请求。

```sh
python sources/field/chinam/audit.py \
  --gift card.html --campaign campaign.html \
  --notices cn-public --overpass check.json
```

前两项为历史页 HTML，第三项为 [公示解析器](../../cn/disclosures.py) 的本地摘要缓存，最后一项为查询 `geometry.csv` 中全部 way ID 所得的 Overpass JSON，格式为 `[out:json];way(id:编号列表);out geom;`。未提供快照时，程序无法独立验证官网历史内容及地图版本。
