# 印尼肯德基 2025 年关店核验

2026 年 12 月 27 日，对照[修订版](../../../data/revised/stops.csv)的 698 个印尼肯德基点，建议撤下 [6 个编号](remove.csv)，对应 5 家已报告关闭的餐厅。均为 `omit`，`same_as` 留空。一处旧址有两条记录，两个编号都撤下。未假定客人可在附近另一店完成同站访问。

PT Fast Food Indonesia Tbk 的 2025 年年报中，按月列示的关店事件共 24 条，含迁址。下列页码按网站翻页编号，分别是印刷页 212 至 214。事件数与旧路线点数不能直接相减。先以年报和原始店名、地址核对，再查后续重开、同城异店和缓存记录之间的来源关系。

## 建议撤下的五处

均出自[运营商年报第 214 页](https://annual-reports.kfcku.com/2025/files/basic-html/page214.html)。下表的第二来源有些只能识别旧址，停业日期以年报为准。

| 关店日 | 餐厅 | 旧点识别及交叉核对 |
| --- | --- | --- |
| 1 月 2 日 | Manggarai 车站 | Foursquare 地址和 Overture 名称都出现车站。另有[永久关闭标记](https://wanderlog.com/place/details/4351144/kfc-stasiun-manggarai)。保留 [Sultan Agung 路 Pasaraya](https://bizlocationdb.com/locations/kfc/indonesia/r/jakarta) 的 `k-dc358999f7f1b`。 |
| 2 月 22 日 | Gorontalo 的 Mega Zanur | 年报首词作 Maga。原始记录有商场名和 Agus Salim 51 号，[另一来源](https://restaurantguru.com/KFC-Gorontalo-2)同时给出该门牌、商场名及永久关闭标记。保留 [HB Jassin](https://bizlocationdb.com/locations/kfc/indonesia/r/gorontalo) 的 `k-38d7a84fbb8cc`。9 月新开的 Talaga 没有与旧商场配对。 |
| 2 月 28 日 | Bontang 的 Ramayana | Foursquare 原始名称明确到商场。[地方媒体 6 月现场报道](https://bekesah.co/kfc-cabang-plaza-taman-ramayana-bontang-resmi-tutup-kalah-bersaing-dengan-city-mall)也确认关闭。[东加里曼丹目录](https://bizlocationdb.com/locations/kfc/indonesia/r/east-kalimantan)另有 Brigjen Katamso 路 10 号，保留 `k-2a2e127b62658`。 |
| 3 月 8 日 | Samarinda 的 Plaza Mulia | [市政府登记](https://samarindakota.go.id/sarana-prasarana/pariwisata/kfc-plaza-mulia-samarinda-11/)给出 Bhayangkara 路 58 号及旧址位置，与 `k-4c7533d5fd699` 相符。`k-c51006261063b` 偏离约 5.2 公里，其 Foursquare 店名和地址仍指同一商场。两条 Overture 共用 Meta 编号 2067188893375327。 |
| 3 月 14 日 | Surabaya 的 City of Tomorrow | 原始地址为 CITO 美食区，另查[银行历史商户表第 294 项](https://www.bankmandiri.co.id/documents/20143/45659490/List%2BMerchant%2BKFC.pdf/d5865d9c-9982-aef4-1d1d-9757c3669369?t=1643767097610&version=1.0#page=7)。此处 Overture 和 Foursquare 源自同一编号，只算一项地址证据。[2026 年城市目录](https://bizlocationdb.com/locations/kfc/indonesia/c/surabaya)未提供可确认重开的材料。 |

## 其余 19 条事件暂不撤点

| 年报 | 事件及保留原因 |
| --- | --- |
| [214](https://annual-reports.kfcku.com/2025/files/basic-html/page214.html) | 1 月的 Malang 车站、The Hive Cawang、Cakung Grand Mall、Solo Grand Mall 未找到可唯一识别的同址点。不能拿 AEON Jakarta Garden City 或 Solo Square 替代。Permata Hijau 标为迁址，2 月已重开。 |
| [214](https://annual-reports.kfcku.com/2025/files/basic-html/page214.html) | 2 月 Batam 渡轮柜台与 Mega Mall 不混同。Makassar 的 `k-7f0808c8deb72` 有 Mall GTC 线索，但另一来源写 Poros Maros，尚不能确定整条都应撤下。 |
| [214](https://annual-reports.kfcku.com/2025/files/basic-html/page214.html) | 4 月 Transmart Cilandak 与仅写 Cilandak 商场或路名的点未能可靠配对，Pancor 无明确同址点。Pangkal Pinang 在 10 月有开店记录。Artha Gading 美食区与底层店共用路线点，见 7 月。 |
| [214](https://annual-reports.kfcku.com/2025/files/basic-html/page214.html) | 5 月 Grand Mall Bekasi、Hartono Mall 柜台无唯一对应。Sukoharjo 的 Hartono 记录亦指 Pakuwon Mall Solo Baru。 |
| [215](https://annual-reports.kfcku.com/2025/files/basic-html/page215.html) | 7 月 Padang 的 Purus Veteran 未明确匹配。[北雅加达目录](https://bizlocationdb.com/locations/kfc/indonesia/c/north-jakarta)仍列 Artha Gading 底层，保留 `k-5de9725010f93`。 |
| [215](https://annual-reports.kfcku.com/2025/files/basic-html/page215.html) | 9 月 Semarang 机场缺少具体柜台对应。[Lampung 目录](https://bizlocationdb.com/locations/kfc/indonesia/r/lampung)仍列 Kartini 49 号，保留 `k-0de5f5c39453b`。10 月 Kemanggisan 也有[西雅加达同址记录](https://bizlocationdb.com/locations/kfc/indonesia/c/west-jakarta)，保留 `k-ef76d7315999b`。 |
| [216](https://annual-reports.kfcku.com/2025/files/basic-html/page216.html) | 11 月 Gateway Ahmad Yani 仍见于[万隆同址目录](https://bizlocationdb.com/locations/kfc/indonesia/c/bandung)，保留 `k-8b12822153bd6`。 |

## 证据范围与复验

[品牌官网](https://kfcku.co.id/)的门店入口指向[点餐站](https://order.kfcku.co.id/en?search=)，本次访问返回 403，未能实测 2026 年可下单状态。2026 年 8 月公开目录只能作反查。页面缺店不能证明停业，出现同名同址则暂缓撤点。仍可搜到[Plaza Mulia 菜单](https://menukuliner.net/menu/838870/kfc-plaza-mulia-samarinda)及 [Manggarai 菜单](https://menukuliner.net/menu/375828/kfc-box-manggarai)，这类第三方菜单页的更新时间没有证明恢复营业。若有新开业公告或可实际下单的门店证据，应复查。

在仓库根目录执行 `.venv/bin/python -B sources/field/dec_id/audit.py`。默认离线只读，检查基线、来源映射、地址片段、位置、上游编号及输出字节。加 `--write` 只重建本目录的 remove.csv。年报、地方报道和公开网页为人工核验，脚本不复抓。未复制外部名录或菜单。地图与开放数据来源见[项目署名](../../../NOTICE.txt)。
