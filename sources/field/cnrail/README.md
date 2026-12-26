# 中国内地铁路车站麦当劳候选

2026-12-26 UTC。19 座车站的 22 条餐厅公示中，[建议增补 10 个参考点](add.csv)，另 12 条暂缓。六个点取站房面质心，四个点保留原始商铺坐标。每站至多提议一个参考点。所有点都标注 railway 和 access_unknown，未核实营业、柜台位置、楼层、安检分区或无票通行。[12306 旅行须知](https://mobile.12306.cn/otsmobile/h5/otsbussiness/info/travelInstruction.html)说明进站乘车涉及实名查验。不能据此推断任何一间餐厅的准入规则。没有拿车站入口、轨道、检票口或列车停靠点代替餐厅。

## 逐站依据

从 [2023 活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)标题按 cnroad 既有规则匹配[品牌公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo)唯一名称散列。另用 [2022 礼品卡](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)交叉核对，二者同源。初筛以 [Wikidata](https://query.wikidata.org/) 中国铁路车站 Q55488 中文名及位置连接历史标题和地址，排除同名异地和非铁路场所后保留 55 站，其中 19 站距 v1.2.0 同品牌点超过一公里。车站实体只作检索和距离初筛，不用于发布定位。重新访问这 19 站对应的 22 条公示，城市、页码、行号、名称散列和整页解析摘要均与缓存吻合。公示在后续月份可能换页。[证据表](evidence.csv)保留行号、链接及 SHA-256，不含餐厅原始地址、电话、证照或证件编号。活动表及礼品卡行号均不含表头。摘要取紧凑 UTF-8 JSON，页摘要取 disclosures.parse 解析出的 rows。

|参考点|来源|证据与取舍|
|---|---|---|
|福建龙岩站|[站房](https://www.openstreetmap.org/way/759621809) 111.5 m|两期同指北站房候车厅夹层 JC-11。|
|河北保定东站|[站房](https://www.openstreetmap.org/way/1177562581) 97.6 m|两期同指本站。无名站房面包含车站实体，附近原始商铺点疑有坐标偏移，不单列。|
|内蒙古包头站|[站房](https://www.openstreetmap.org/way/538073719) 90.5 m|两期同指火车站一层，站前旧点在面外 75.5 m。|
|内蒙古呼和浩特站|[站房](https://www.openstreetmap.org/way/532089702) 133.2 m|活动标题指站内出发层西侧。|
|山东潍坊北站|[站房](https://www.openstreetmap.org/way/659500479) 196.9 m|商业夹层 WFB-10，与潍坊站分开。|
|重庆北站|[北站房](https://www.openstreetmap.org/way/404864283) 115.4 m|活动地址明确北广场站内候车室，未采用偏向南站房的铁路实体和无地址原点。|
|浙江杭州东站|Overture|旧点地址与活动表均指站内出发夹层。西广场到达层旧点与东广场地下公示方位不同，不另计。|
|山东潍坊站|Overture|旧点标注潍坊火车站且在北站房内，两期指候车区。|
|山西大同南站、贵州贵阳北站|Foursquare|旧点无街址，均在对应站房内，依站名公示和历史地址作站级匹配。无法对应至具体柜台，证据弱于杭州东。|

六个远离全部原始输入的站里，龙岩、呼和浩特、潍坊北入选。杭州南站门牌无法单独选楼，临沂北站标题有异且半径 220.4 m，娄底南站未核到可用站房面。其余 13 站中 7 站有建议，石家庄、南宁东的不同检票口不能共享一个无地址商铺点，青岛北站有多层交通设施，宜宾西站指站前广场换乘大厅，重庆西、兰州西只有经坐标假设才进入站房的无地址点，且站房过大。详见[逐条记录](review.csv)。

## 去重及精度

按照 v3 的 remove.csv 先移除 145 条，再纳入 extra.csv 的 352 条，对 66,410 条合并记录中的麦当劳复算。十个候选距最近同品牌点均超过 1 km，最小为潍坊站 1,147.1 m。原始输入按 lineage 组排重，并检查同批间距、源要素及已提议项目。未变换任何发布点。建筑半径按质心到最远顶点的局部平面距离计算，限 200 m，无法保证柜台误差。poi 仅表示上游商铺点，保留原始经纬度，所在站房仍可能大于 200 m。

[复核表](review.csv)的 lat 和 lon 为 Wikidata 初筛值，node 为 OSM 车站节点。origin 为离初筛位置最近的同品牌原始输入之一，不一定与餐厅相关。各 out_m 列测到站房面的最短距离，0 表示面内或边界。v3_km 对入选行使用发布点，对暂缓行使用初筛值。[附近记录](nearby.csv)列出发布点周围 2.5 km 内同品牌现存点和所有原始输入，按球面半径 6371.0088 km 计算。另用 [coord-convert 0.2.1](https://github.com/sshuair/coord-convert) 假设邻点原值分别为 GCJ-02、BD-09 并转回 WGS84，检查距离敏感性。保定东旧点从距质心约 510 m 缩至 12.7 m。潍坊最近在册点为 OSM 节点与 Foursquare 联合组，原值相距 1,147.1 m。机械套用 BD-09 可缩至 175.6 m，没有将 OSM 节点当作 BD-09 的依据。距离无法完全排除移址或同店误标。

车站实体数据遵循 [Wikidata CC0](https://www.wikidata.org/wiki/Wikidata:Licensing)。[站房面](geometry.csv)、车站节点及建筑参考点 © [OpenStreetMap contributors，ODbL](https://www.openstreetmap.org/copyright)，通过 [Overpass API](https://overpass-api.de/api/interpreter) 查询，2026-12-26 UTC 15:23:48 至 15:28:51。原始商铺点沿用项目 [NOTICE](../../../NOTICE.txt) 中的来源和许可。

## 离线校验

从仓库根执行。快照与下载页只在有本地存档时参与比对。

```sh
CACHE="$HOME/.cache/one-way-feast"
DIR="sources/field/cnrail"
nice -n 19 .venv/bin/python -B "$DIR/audit.py"
PYTHONPATH="$CACHE/offset/libs" nice -n 19 .venv/bin/python -B "$DIR/audit.py" --v3 "$CACHE/revised_inputs/v3" --cache "$CACHE" --coord
```

默认检查文件散列、源记录、谱系、几何和基础库间距。第二条附加 v3 快照、历史官网表及公示页面摘要和坐标敏感性校验。未提供缓存时无法独立复核原网页和 v3。`tools/revised_points.py` 默认读取本目录的 `add.csv`。`review.csv` 含暂缓记录，不作合并输入。
