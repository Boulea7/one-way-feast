# 越南肯德基 · 商场补漏

2026 年 12 月 31 日核查。以 [v1.9.0 的 67,197 站](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck)为基准，越南有 223 站肯德基。[百胜第三季度分市场表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)截至 9 月 30 日列 260 家。两份数据日期和口径不同，不能由差额推断具体漏店数。

[复核表](review.csv)建议补入 **8 家**，另有 1 家待核。若采纳 8 家，越南将增至 231 站。此批次只给出证据和建议，未改动原路线。品牌招聘和商场名录可能早于实际开业或滞后于闭店，均未实地验证。

## 如何判断

先读[品牌招聘列表](https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung)和商场租户页，按工作地点核对城市、商场和地址。招聘编号只用于检索。同址多期招聘只计一次。表内每条记录都列出证据链接、最近的在册肯德基编号、其地址和球面距离。九处与最近旧站均相距超过 1 公里，两两至少相隔 1,852 米。距离只用于排查重号，仍需对照商场和街道。

| 案例 | 复核要点 |
|---|---|
| 1 · Lộc Ninh | 招聘 303 写 Mini GO! 01 号铺，三期合为一站。最近旧站在 Tây Ninh 的 30 Tháng 4 路，约 78 公里外。 |
| 2–3 · 两座永旺商场 | [Hà Đông](https://aeonmall-hadong.com.vn/cua-hang/kfc/) 与 [Hải Phòng Lê Chân](https://aeonmall-haiphong-lechan.com.vn/danh-muc-cua-hang/kfc/) 均有商场目录和招聘页。最近旧站分别是 Quang Trung 路和 Trần Nguyên Hãn 路的街铺。 |
| 4 · Gigamall | [商场](https://gigamall.com.vn/vn/am-thuc/kfc/)与招聘 282 都写 B1。标题中的数字 2 不能单独支持第二站。最近旧站在 Hiệp Bình 路。 |
| 5 · Smart City | **待核**。[2025 年新店招聘](https://tuyendung.kfcvietnam.com.vn/nhan-vien-nha-hang-kfc-vincom-smart-city-ha-noi-sap-khai-truong-3)和[后续列表](https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung?pagenumber=2&province=376)均写 L3-26，[商场分店页](https://vincom.com.vn/store/kfc-vincom-mega-mall-smart-city)也存在，但 [Vincom 的 KFC 汇总](https://vincom.com.vn/brand/kfc)未列此店。最近旧站在 Mễ Trì。 |
| 6 · Bắc Từ Liêm | 招聘 153 与商场资料均写 234 Phạm Văn Đồng。该门牌的 OSM 商场点距 FSQ 餐厅点约 6 米。最近旧站在 Hoàng Quốc Việt 路。 |
| 7 · Cộng Hòa | Overture 名称含 Cmt8，但门牌是 Cộng Hòa 路 15 号，距对应商场约 8 米。FSQ 也指向 Cộng Hòa，商场写 15–17 号，限计一站。最近旧站在 Hoàng Văn Thụ 路。 |
| 8 · Ba Tháng Hai | [招聘工作地点](https://tuyendung.kfcvietnam.com.vn/nhan-vien-nha-hang-kfc-vincom-32-nha-hang-moi)写第十郡 3C，第三区是面试地点。[商场地址表](https://vincom.com.vn/trend/nha-hang-chau-a)和 [Vincom Retail 2025 年报告](https://phattrienbenvung.vincom.com.vn/wp-content/uploads/2026/05/ESGReport_2025.pdf#page=26)支持 3C 或 3–3C。KFC 汇总页另写 107/2A。采用包含原餐厅点的北楼，旁边同名楼不再计数。最近旧站在 Ngô Gia Tự 路。 |
| 9 · Vinh | 招聘 224 列 Lotte Mart 三楼 3F-17。原餐厅点距同名路段约 12 米，距 Lotte 地图节点约 70 米。最近旧站在 Lê Hồng Phong 路。 |

## 定位与复验

[地物文件](places.geojson)使用经度在前的 WGS84 坐标。2026 年 12 月 31 日在 [QLever OSM Planet](https://qlever.dev/osm-planet) 按地物名称核对，并与此前的商场几何或 [Overpass](https://overpass-api.de/) 回包比对。可按每个要素的 OSM 链接和编号查原对象。案例 6 使用商场节点，案例 9 使用 Overture 餐厅点，其余使用七个面在经纬度平面上的面积质心。建筑轮廓已确认的 7 和 8 标为 `building`，其余商场参考点保守标为 `block`。案例 9 标为 `poi`。面半径是从最终参考点到最远顶点的球面距离向上取整，不能保证入口误差。

从 v1.9.0 仓库根目录运行 `python3 路径/verify.py`，也可以显式指定 `python3 verify.py --root 仓库根目录`。只用 Python 标准库，无需联网。程序校验文件摘要、球面距离、面内质心、最远顶点和所有 24,898 个旧肯德基编号。案例 6–9 的 `review_id` 可追溯到该版 `data/review.csv.gz`，再按 `data/lineage.csv.gz` 查 `data/inputs/world.csv.gz` 的原点。另五处与 181 个越南待核点也相隔超过一公里。招聘页可能变更，离线复验不重判网页内容。

地图与派生数据含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。Overture Maps Foundation、Foursquare 和其他来源见[基准版本署名与许可](https://github.com/Boulea7/one-way-feast/blob/v1.9.0/NOTICE.txt)。
