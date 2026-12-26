# 越南肯德基复核

[影片底表](../../data/stores.csv)有 193 个越南肯德基编号。[百胜分市场披露](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)在 2026 年 9 月 30 日列出 260 家，相差 67。两个时间点、口径不同，逐条补点不能据此宣称补齐门店。

2026 年 12 月 26 日 UTC，从[待核表](../../data/review.csv.gz)的 181 个越南肯德基候选出发，按距已收录肯德基的球面距离降序查找。先核实地点容易区分的餐厅，再抽查部分城市内门店。[复核表](review.csv)列出其中 40 个找到品牌佐证的参考点，其余 141 个不作结论。

| decision | 条数 | 含义 |
|---|---:|---|
| `propose` | 25 | 品牌与地物核对通过，距最近原肯德基 1.599 至 128.367 公里。建议采用原坐标。 |
| `close` | 6 | 通过同一地物核对，距旧点仅 776 至 967 米。未达到一公里的补点门槛。 |
| `hold` | 9 | 有品牌同地名线索，但位置、地址或多个候选之间存在疑点。原因逐条列在 `note`。 |

## 用什么证据？

每一行的 `url` 都指向 [KFC 越南招聘网站](https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung)的单条 2026 年餐厅岗位。核对标题、城市和招聘列表中的工作地点。`job_code` 取公告标题上的编号，空缺时保留为空，没有当成统一门店编号。`published` 按详情页的月／日／年转换。`city` 沿用了可辨识的当地地名，可能是原行政区、城区或县，未全部改为行政区划调整后的新名称。招聘信息会下架或跳回列表，工作地点也可能仅显示在列表中。可按编号和店名查找其他期次。

`also` 给出部分补充出处。其中[同奈省卫生厅 2026 年许可公示第 1 页](https://syt.dongnai.gov.vn/uploads/syt/news/2026_04/danh-sach-cap-du-dieu-kien-05-3-2026-08-4-2026.pdf#page=1)可核对 Nhơn Trạch 的 Mini GO!。该省[2025 年公示第 4 页](https://syt.dongnai.gov.vn/uploads/syt/news/2025_11/danh-sach-cap-du-dieu-kien-16-10-den-14-11.pdf#page=4)列明 Biên Hòa 的 Bùi Trọng Nghĩa 店，[第 7 页](https://syt.dongnai.gov.vn/uploads/syt/news/2025_11/danh-sach-cap-du-dieu-kien-16-10-den-14-11.pdf#page=7)还列出 Trảng Bom 的店。第三家有两种路名，仍然暂缓。公示中地址采用营业地点，未采用河内总部。

同街可能开两家店。例如胡志明市的 [Nguyễn Thị Tú 2](https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung/330--nhan-vien-nha-hang--kfc-nguyen-thi-tu-2-9) 与 [Nguyễn Thị Tú](https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung/194--nhan-vien-nha-hang--kfc-nguyen-thi-tu-33) 有不同公告编号和门牌。新增候选对应 60–62 号，距底表同名街道门店 1.87 公里。

## 坐标如何复核？

1. 从 `data/lineage.csv.gz` 定位同一待核编号、标注偏移量为零的原始记录，再逐条回查 `data/inputs/world.csv.gz` 中的品牌、国家和经纬度。建议的 25 点中，22 个来自 [Overture](../overture/)，3 个来自 [Foursquare](../fsq/)。沿用原餐厅坐标，没有把商场中心或街道中心添加为餐厅。
2. 通过 [QLever OSM Planet](https://qlever.dev/osm-planet) 核对同名街道、商场和超市。该索引以 [2026 年 12 月 14 日 Planet](https://planet.openstreetmap.org/pbf/planet-261214.osm.pbf) 为底，增量更新至 12 月 25 日 23:00 UTC。[证据表](evidence.csv)保存逐点匹配的地物链接、名称和 WKT 几何。未找到近旁地物时留空。只保留用于复核的对象，未收齐全部道路和商场。
3. `street` 要求与地址或分店名相符的道路线段距离不超过 50 米。`inside` 要求原点位于对应商场面内。`near` 允许同名商场外侧 10 米内的点。入选建议中分别有 18、6、1 条。用参考点纬度作局部等距圆柱投影，`osm_gap_m` 表示到所选地物的近似最短距离，点在面内记零。它不代表坐标误差、入口或步行距离。
4. 全部 25 个建议点彼此相距至少 2.82 公里。对原始表里的全球肯德基逐点计算球面距离，半径 6,371.0088 公里，最近的底表编号见 `nearest_id`。这些检查不能排除迁址、旧店、并店、错标或坐标偏移。我们没有确认现场营业状态或公众准入条件。

## 离线重算

在仓库根目录安装 [Python 依赖](../../requirements.txt)，运行 `python3 sources/vietnam/audit.py`。它从人工核对的 `evidence.csv` 和冻结底表生成复核表，在内存中逐字节比较。另存用 `--output 新文件名.csv`。脚本检验数据出处、地物关系和复核决定，未联网重新认定公告内容。

地址、分店名和公告日期是核对用事实。保留原链接，不附招聘正文、商户照片或页面副本。地物和合并表含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。其余来源条款见 [NOTICE.txt](../../NOTICE.txt)。
