# 土耳其旧站与重开名录的交叉核对

2026-12-26 UTC。在 v1.2.0 的 11 个旧站中建议保留 5 个、待核 1 个、暂隔离 5 个。合并 [42 个新增建议](review.csv)和[旧站决定](conflicts.csv)后为 **48 个路线点，含 1 个待核点**。未验证实时营业。

[百胜向 SEC 提交的 2025 年二季度报告](https://www.sec.gov/Archives/edgar/data/1041061/000104106125000057/yum-20250630.htm)确认一季度关闭土耳其 283 家肯德基。重新检索[当地官网门店目录](https://www.kfcturkiye.com/restoranlar)的公开搜索索引（显示上周抓取），逐项比对了 51 个带时段的条目。未通过验证页。表内 listing 是这版目录从 1 开始的顺序号，随网页变化会失效。

- 42 条对应新增建议，5 条对应旧站。Tuzla Evora、Torium、Firuzköy 的门牌至少匹配到楼栋。旧站坐标分别落在 [Agora](https://www.openstreetmap.org/relation/12008698/history/4) 和 [MaviBahçe](https://www.openstreetmap.org/relation/5960237/history/8) 的商场外环内、内环外。由此保留两站，但不能确认旧铺号或入口。
- 第 46 条 Katip Celebi 与 Çiğli 旧点门牌不同。旧 [OSM 节点](https://www.openstreetmap.org/node/12353643622/history)始于 2024 年。没有足够依据判为两家，也未证实同址。hold 在合并工具中仍保留原点。
- 第 8、11、24 条分别为 Bahçeşehir Gölet、Beşiktaş、Şişli，定位歧义见[初查](README.md)，未新增。

## 隔离依据

对批量关店前的旧址，若新目录没有对应店，且存在旧运营商记录、停业标记或仅沿用旧资料的迹象，建议从本轮行程暂时排除。此处 omit 不表示永久关店。单凭地图编辑时间也无法确认重开。

- [Esenler](https://yandex.com.tr/maps/org/kfc/62438248150/) 与 [Kadıköy Yenitepe](https://yandex.com.tr/maps/org/kfc/153731169426/) 的同址旧条目均标为不再经营。[Konak Pier](https://wanderlog.com/tr/place/details/3733517/kfc) 标为暂时关闭，旧点位于[商场](https://www.openstreetmap.org/way/1360403893/history/3)内。以上第三方页面只用于核对状态，可能滞后，未采用其坐标。
- 无门牌点位于 [Tema World 商业区](https://www.openstreetmap.org/way/1545842957/history/6)内。[İŞ Gıda](https://tr.linkedin.com/posts/isgida_kfc-markam%C4%B1z%C4%B1n-yeni-restoran%C4%B1-tema-world-activity-7271112289234108416-7c6r)曾宣布这里开店。2026 年的[地图改动](https://www.openstreetmap.org/changeset/186642059)涉及整个片区，未确认新运营商接手。
- [Adana 的 Bülent Angın 139/B](https://www.openstreetmap.org/node/12340803904/history) 在 2024 年已标 KFC。2026 年 9 月的[本地知识编辑](https://www.openstreetmap.org/changeset/189122171)补了品牌、鸡肉分类和外带，沿用旧时段。此项有反向证据，隔离把握较低，宜优先实访。官网第 30 条同区店在 Turgut Özal 159/A，已另列新增建议。

## 复查

仓库根目录运行 `python -B sources/field/trfood/check_previous.py`，检查旧站与原始 OSM 节点对应关系、目录编号覆盖和合并计数。另运行 [audit.py](audit.py) 核对新增点。网页证据和上述四处点面关系为本次单独核对，脚本不联网重取。几何来自 [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，采用 ODbL 1.0。合并参数为 `--reviews sources/field/trfood/review.csv --conflicts sources/field/trfood/conflicts.csv`。
