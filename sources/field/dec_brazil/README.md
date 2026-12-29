# 巴西商场里的 26 家肯德基

2026 年 12 月 29 日 UTC 复核。以 [v1.7.1 的 66,640 个编号](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck)为底，本批从 24 个城市补进 **26 家肯德基**，巴西从 198 个编号增至 224 个。与[百胜 2026 年三季度披露](../../brand/quarter/)的 262 家相差 38 个。日期、开关店和统计范围都会影响这个差额。

[26 组核对记录](review.csv) · [地图轮廓](places.geojson) · [距离与旧点](checks.csv) · [新增站点](extra.csv)

## 为什么这次可以补进来

[前一轮的巴西样本](../../br/)按商场找餐厅。94 个商场中有 49 个同时出现在[品牌活动名单](https://www.infokfc.com/regulamento)和商场的店铺或餐饮目录里。此前仅采用落在场内并通过复核的 23 个餐厅点，这些点在 v1.7.1 仍全部保留。其余 26 个商场中，18 个未匹配到当时的餐厅候选，8 个匹配到的旧坐标落在场外。

本次重新核对 26 个商场各自的目录和地图轮廓。每个商场只计一家，8 个旧场外点仍搁置。其他 45 个商场缺少同等的目录证据，本批不补。每个新增编号都有 `check` 标记。21 个取建筑参考点，另 5 个只能定位到商业地块。无法据此确认营业、入口、公众准入或楼层之间的通行距离。

- [Shopping Rio Poty](https://shoppingriopoty.com.br/lojas/kfc) 在餐饮页写明 L4。[地图](https://www.openstreetmap.org/way/767382893)只标商场范围，所以按地块处理。这里距最近的旧肯德基点 329.325 公里，是本批最大值。
- [Cataratas JL](https://www.cataratasjlshopping.com.br/lojas/filter?pagina=5) 把三层 L307 和 L308 合列为一家。原麦当劳 `m-d93386e18a57c` 与新肯德基 `add-dc7faa8cc4326` 均在[同一座建筑](https://www.openstreetmap.org/way/362429835)内。麦当劳参考点离肯德基采用的建筑中心约 7.43 米。最近的旧肯德基点在巴拉圭，球面距离 3.710 公里。跨境通行另计。
- [Franca Shopping](https://francashopping.com.br/lojas/) 列出一层的肯德基。商场主页标 Rio Negro，地图标 Rio Amazonas。[官方交通说明](https://francashopping.com.br/como-chegar/)列出两条进场道路，归为同一商场。
- [Boulevard Shopping Vila Velha](https://www.boulevardvilavelha.com.br/lojas/KFC) 和 [Shopping Vila Velha](https://shoppingvilavelha.com.br/lojas/) 各有一家，两个参考点相距 4.934 公里。后者与旧站中 Praia da Costa 的肯德基相隔 1.503 公里，是本批距旧肯德基最近的一处。

## 怎么读表

- `review.csv` 的 `list` 和 `item` 对应[旧候选表](../../br/candidates.csv)的列表名与从 1 起算的条目序号。`item_sha256` 校验原页面对应条目内部的 UTF-8 HTML。`page` 表示本次直接读取商场页面，`index` 表示采用公开检索中该商场官网的索引片段，可能有滞后。17 组记录了楼层、铺位或餐饮区等位置说明。`prior_point` 只用于追溯仍被搁置的场外原点。
- [Overpass 查询](places.ql)取回 25 个路径和一个含两处内环的关系，快照时间为 2026-12-29 13:50:07 UTC。对比[旧轮廓](../../br/malls.csv)，25 个面完全重合，Manaira Shopping 两版交并比超过 99.98%，质心相差约 2 毫米。`building` 依据建筑标签，只有商场标签的用 `block`。取经纬度平面质心并确认其在轮廓内部。`radius_m` 是代表点到最远外环顶点的球面距离向上取整，范围 75 至 363 米。它描述地物大小，无法界定餐厅实际定位误差。
- `checks.csv` 的 `nearest_id` 与 `nearest_km` 在 v1.7.1 全部 24,644 个肯德基编号里找最近邻，不限国家。7 个点离最近旧站超过 100 公里。`same_brand_next_id` 与 `same_brand_next_km` 只在本批其他 25 个点里找最近邻。这两种邻距都不代表最终路线的先后次序。

## 复验

在仓库根目录执行。默认从已归档的分批表恢复旧版，逐条检查几何、候选归属和最近邻，再核对生成文件字节。关联网站和手工判断需另行核查。

```sh
python sources/field/dec_brazil/audit.py
```

如保有当时的 Overpass JSON 和品牌网页原件，可分别加 `--archive places.json` 与 `--promo info.html`。两者均可选。品牌网页哈希见[最初的巴西复核](../../br/)。更新后的网页不应覆盖旧版本。

地物及其衍生数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。仅保留本批地物的形状和部分标签。品牌与商场网页作为核对依据，保留链接与定位索引，未收录网页全文。
