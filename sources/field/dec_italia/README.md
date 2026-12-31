# 意大利肯德基的 183 个目录号

2026 年 12 月 31 日 UTC 保存的[意大利肯德基目录](https://www.kfc.it/ristoranti)有 183 条明细和 183 个地图标记。按店号一一对齐，再与这一轮前七批合入后的 175 个意大利肯德基旧编号核对。**保留 168 个身份，补入 13 个，合计 181 站。** 这是一份可以追到目录号的快照。是否仍在营业、是否已正式开门、能否进入机场管制区，需要另查。

| [复核表](review.csv) | 目录号 | 站数变化 | 证据 |
| --- | ---: | ---: | --- |
| `keep` | 161 | 0 | 原站匹配，含 4 个旧号更新 |
| `omit` | 7 | −7 | 7 对旧站各保留一个，旧定位器编号指向地图站 |
| `add` | 13 | +13 | 有独立店号和对应地址，未见匹配的旧站 |
| `hold` | 2 | 0 | 1264 标为 Test TCPOS，坐标双零。906 带 NCR 前缀，和 1901 同址，未证实是另一餐厅 |

- `number` 为目录号。`old_id` 指匹配或被归并的旧编号，`old_ref` 保留原店号。`id` 为采用的站号，在 `omit` 行即为归并去向。2222、2224、2244、2254 分别与原号 833、801、810、783 对应。812 的官网地图点与地址冲突，仍保留原地图点。
- `days` 为周时刻表里的天数，`mobile_visible` 是目录的移动点餐标记。两者都不能单独证明营业。邮编和省份按官网保留，例如 Sassuolo 的 `49149` 与[当地市政资料](https://www.comune.sassuolo.mo.it/amministrazione/uffici/sassuolo-gestioni-patrimoniali-s-r-l/amministrazione-trasparente/patrimonio-immobiliare/immobili-in-concessione-1.pdf/%40%40download/file/Immobili%20in%20concessione%20%281%29.pdf#page=40)常见的 `41049` 有差异，未用于定位。
- `official_lat`、`official_lon` 原样记录品牌点，`lat`、`lon` 只填此次新增站。`origin` 为 `official` 时取品牌参考点，写地图对象号时取建筑或场地轮廓内部代表点。7 个餐厅参考点、3 个楼体点、3 个街区点都带待核标记。

## 三个容易放错位置的店号

1. **2196，Paderno Dugnano**。[品牌](https://www.kfc.it/offerte/587)列出 SS35，[Brianza 购物中心](https://www.centrobrianza.com/)确认商场，原坐标却在公路上。改用 [way/173283911](https://www.openstreetmap.org/way/173283911) 的楼体点。与[国别核查](../dec_coast/review.csv)第 38937 行指向同一家，只计一次。
2. **2197，San Martino Siccomario**。[意大利目录](https://www.kfc.it/offerte/590)和[当地开业报道](https://radiogold.it/news-pavia/455889-primo-ristorante-kfc-pavese-san-martino-siccomario/)共同指向帕维亚附近的汽车餐厅。[旧目录](../dec_locator/decisions.csv)第 18 行的临时号 PTOCODE2 仍留在原表，使用意大利店号和街区参考点。
3. **2243，Grugliasco**。Via Crea 5 的 MO.DE 与 Le Gru 隔路相望。原点在另一侧，改用 [MO.DE 园区](https://www.openstreetmap.org/way/1382427120)内部的参考点。只确定到商业园。

## 如何复验

[inputs.csv](inputs.csv) 列出身份归并涉及的上游行及第 38937 行。[地图摘录](places.geojson)含 23 个点或轮廓，附[按编号查询](places.ql)。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。品牌目录、商场公告与其他资料的链接见每行 `url` 和 `second_url`。

默认离线核对旧站集合、店号映射、地图楼体、两个代表点和变动表。`--archive` 加查上游压缩表。若另有当日原始 HTML，可追加 `--html` 核对目录中的两个视图。网页会更新，脚本只接受校验值与当日相同的原文。

```sh
python sources/field/dec_italia/audit.py
python sources/field/dec_italia/audit.py --archive
python sources/field/dec_italia/audit.py --html /path/to/ristoranti.html
```

HTML 的 SHA-256 为 `b76be91302aa1f2c17158008fb8d7763a657d6ef758d43298a6fd23c5ca9679c`。仓库只保存核对字段，未附官网页面。
