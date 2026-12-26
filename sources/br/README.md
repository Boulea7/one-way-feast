# 巴西肯德基商场店核对

[复核表](review.csv) 的 23 条 `propose` 建议恢复原餐厅点。另有 22 条 `hold` 暂缓。**[商场候选](candidates.csv) 的经纬度只表示商场，不能当作肯德基坐标。** 本次依据为 2026-12-26 UTC 可查的公开资料，未实地确认门店入口、营业状态及开放时段。

[门店底表](../../data/stores.csv) 的巴西肯德基有 174 行，较[市场表](../../data/markets.csv)中百胜 2026-09-30 披露的 262 家少 88 行。麦当劳有 1,287 行，较 2025-12-31 披露的 1,230 家多 57 行。两品牌的基准日不同，差额还可能包括开关店、点位偏差和重复记录。这次只提出肯德基补点，没有核实全巴西麦当劳逐店覆盖率。

## 复核依据

1. 对照 [KFC 巴西活动名单](https://www.infokfc.com/regulamento)，按州、市、商场名及可用地址手工辨认门店。多个活动可能重复提到同一门店。只记录原页面上的列表和序号，不转载原始名单。活动覆盖不完整，名称也可能过时。
2. 在 [QLever OSM Planet](https://qlever.dev/osm-planet) 检索带名称的 `shop=mall`，按位置和名称挑选 94 个商场面，保留 OSM 原名和[多边形](malls.csv)。索引以 [2026-12-14 Planet](https://planet.openstreetmap.org/pbf/planet-261214.osm.pbf) 为底，更新至 2026-12-25 23:00 UTC。商场代表点取面质心，若质心在面外则用内部代表点。只检查代表点离最近底表巴西肯德基超过 2 公里的商场，避免密集街区大量误配。名单是定向样本。
3. 商场官网的餐饮或店铺目录能独立对上肯德基的共 49 处，标记为 `directory`。另有 7 处仅有商场活动记录 `event`、2 处见商场介绍 `description`、1 处见开业报道 `opening`、35 处仅有品牌名单 `brand_only`。商场证据来自公开页面或其检索索引，索引可能滞后，个别页面未能直接打开。网址列在 `mall_url`。
4. 在[原待核表](../../data/review.csv.gz)中查找落在商场面内或距代表点不超过 500 米的巴西肯德基点。43 个商场匹配到 45 个原点。只有商场目录和品牌名单都能印证、原点在面内、距现有巴西肯德基超过 2 公里、同场歧义已排除才建议恢复。11 个点在面外，10 个点缺商场门店目录，另有 1 个同场重复嫌疑点，全部暂缓。其余 51 处商场未匹配到可用原点。
5. 逐点追溯[来源记录](../../data/lineage.csv.gz)中距离为零的条目，按来源和 ID 字典顺序选取坐标来源，回查[原始输入](../../data/inputs/world.csv.gz)中的品牌和经纬度。23 个建议点保留原餐厅坐标，其中 22 个来自 Foursquare，1 个来自 Overture。最近底表同品牌门店相距 2.599 至 280.098 公里，建议点两两相距至少 4.02 公里。距离用平均地球半径 6,371.0088 公里计算。

例如[库里蒂巴 Jockey Plaza](https://jockeyplaza.com.br/gastronomia/kfc/) 的官网列出 L2 的 2072/2073 铺，商场门牌为 Rua Konrad Adenauer 370。只建议恢复同门牌的 `k-33b9cf80de84b`。同场 `k-53f5981401e47` 的地址是 AV. INDUSTRIAL 600，未取得第二家店的证据。[伊瓜苏市 Catuaí Palladium](https://catuaipalladium.com.br/gastronomia/kfc/) 有 L2 铺位和原餐厅点，另一处 [Cataratas JL](https://www.cataratasjlshopping.com.br/lojas/filter?pagina=5) 有商场目录但缺符合条件的餐厅点，仅列入候选。

[库里蒂巴营业许可](https://dadosabertos.curitiba.pr.gov.br/conjuntodado/detalhe/?chave=be211e1f-cff5-44cb-9aaa-1be6b9ec3811)下载页面连接中断，[累西腓开放数据](https://dados.recife.pe.gov.br/dataset)连接失败，未把政府登记用作证据。品牌查店页返回 403，未尝试绕过。

## 字段与复验

- `review_id` 连接原待核表，`reason` 保留原搁置原因。`lat`、`lon` 是餐厅来源原点，`source` 和 `source_id` 可查原输入。以商场名补充缺失地址，`name` 由品牌加 OSM 商场名生成。`floor_or_unit` 只填已读到的楼层或铺位，城市与州为人工辨认。
- `osm_url` 连接三份 CSV。`inside` 表示原点是否落入商场面含边界，`mall_distance_m` 为原点到商场代表点的距离。`nearest_id` 和 `nearest_km` 取原点到巴西底表最近同品牌门店。`candidates.csv` 的 `nearest_br_kfc_km` 则从商场代表点起算。
- `brand_list` 和 `item` 指向核对时品牌页的列表及从 1 开始的条目序号。五个 HTML 列表依次为仅数字券两组 `digital1`、`digital2`，周二桶两档 `tuesday29`、`tuesday19`，优惠券组 `coupons`。分别有 68、145、14、220、253 行。页面 SHA-256 为 `14e04a73e2f2a667923e81eb831b170869b6e5b11e9cc098830ca214667f6fac`。页面会变，版本有差异时应按商场与城市重查。
- [离线脚本](audit.py)以人工核对的商场候选表和商场面为输入，核算空间关系、去重条件、原始坐标和复核表字节，不自动复查网页。使用项目依赖中的 Shapely，在仓库根目录运行。加 `--output 新文件路径` 可另存复算结果。

```sh
python3 sources/br/audit.py
```

三份 CSV 含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。商场面经筛选并转换成 CSV，名称、边界和几何来源见各行 OSM 链接。原餐厅点来源、许可及变更说明见[项目署名](../../NOTICE.txt)、[Foursquare](../fsq/NOTICE.txt) 和 [Overture](../overture/NOTICE.txt)。品牌和商场网页只作为事实核查链接，未将网页内容纳入上述授权。
