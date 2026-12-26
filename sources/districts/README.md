# 一公里内的邻店与同址疑点

初审时，[印度](../india/review.csv)两处麦当劳标为 `hold`，[越南](../vietnam/review.csv)六处肯德基标为 `close`。它们距已收录的同品牌点都不足一公里，可能是同一家店的不同标注。逐对核对新旧地址和附近地物后，研究版保留这八个参考点及其初审标签。其他暂缓记录不会因此自动入选。路线按编号去重，无法保证每个编号都对应一家独立、仍在营业的餐厅。

| 初审编号 `review_id` | 新点 | 最近同品牌旧点 | 球面距离（米） |
|---|---|---|---:|
| m-f6344a4596402 | Korum Mall | Viviana Mall | 915.638 |
| m-ff9646f08429d | Seawoods Grand Central Mall | Centurion Mall | 560.259 |
| k-b6835eda233dc | Nguyễn Văn Huyên，D 地块 | Hòa Bình Tower | 966.645 |
| k-eae45110a7c70 | Big C，Lê Trọng Tấn 3 号 | Mipec Tower | 960.690 |
| k-31530ab9df1e1 | Parc Mall，547–549 号 | Centre Mall Phạm Hùng | 899.706 |
| k-e8b8ac3b2762c | AEON Thanh Khê | Vĩnh Trung Plaza | 892.681 |
| k-7805a6c22ffca | Nguyễn Trung Trực 317 号 | Citimart Rạch Giá | 797.254 |
| k-54a9808899f25 | Lê Thị Hà 296 号 | Quang Trung 1/25 | 775.685 |

[印度四个商场](india.csv)中，每对新旧坐标各落在一个互不相交的商场面内。Korum 有品牌点餐编号 323。Seawoods 有招聘信息和 S-40 铺地址，尚未核实点餐编号，采用初审表的 `jobs_url`。

[越南新点证据](../vietnam/evidence.csv)包含招聘地点和对应地物。Big C 点在 Artemis 商场面外约 9 米。[本目录的六个越南地物](vn.csv)仅补充表中最后四个旧点的周边环境，前两对旧点依据[底表](../../data/stores.csv)地址区分。Parc Mall 新点在该商场内，旧点在 Centre Mall 内。另一个[待核候选](../../data/review.csv.gz) `k-a3eeb2cfbcf5f` 也写 Parc Mall，但门牌为 4 号，相距 663.231 米，未另计。

## 哥伦比亚的地址冲突

- [Premium Plaza 与 El Tesoro](landmark.csv)的两点相距 3,701.438 米。新点 `k-fd85d0223ad95` 在 Premium Plaza 内，餐券和订餐页列 2284 铺。旧点 `k-c8efa75dbfb72` 也写该铺，坐标却在 El Tesoro 内。保留地址冲突记录，不能据此认定同店。这一对并非最近邻。
- Fontanar 的 `k-84d7b678d768d` 原地址写 Unicentro 417，采用[登记及餐券记录](../colombia/review.csv)和[商场范围](../colombia/geometry.csv)支持的 Fontanar。
- 波哥大两个旧编号 `k-ac1d7fca82ca3`、`k-5d3dc7e4f9805` 都在 Santafé 内，相距 125.492 米。来源中的 371 与 3-71 可能指同一铺位，仍有重复或分柜计数的可能。

## 离线复验

在仓库根目录装好[依赖](../../requirements.txt)后运行 `python3 -B sources/districts/verify.py`。[脚本](verify.py)读取冻结表，打印八对编号、距离及三组疑点间距。点间距离用半径 6,371,008.8 米的球面计算。越南点到地物的距离用以该点为中心的 WGS84 方位等距投影复算，新点与初审近似值容差为 0.5 米，旧点到所列周边地物均不足 60 米。靠近道路或商场不能证明具体铺位。

按 `review_id` 查[复核表](../../data/records/review.csv)，用 `id` 查[新增坐标](../../data/records/extra.csv)，用 `old_id` 查底表和[此前增补](../../data/updates/extra.csv)。勿按编号尾部拼接。早期四个市场共 140 个新增点，其中 16 个距同品牌旧点不足一公里。当前十份清单共 325 个新增点，其中 26 个符合这一条件。全量最近邻由 [record_points.py](../../tools/record_points.py) 重算，`peer_m` 和 `other_m` 分别按全部新增同品牌点和全部异品牌点计算，随收录范围变化。

三个 CSV 保存从 [QLever OSM Planet](https://qlever.dev/osm-planet) 选取的 13 个地物，含对象链接、名称和 WKT（经度、纬度）。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。其他来源见 [NOTICE.txt](../../NOTICE.txt)。
