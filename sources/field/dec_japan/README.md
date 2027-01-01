# 日本门店复核

2026-12-31 UTC，以 v1.9.1 为基准。[25 条反查](review.csv)涉及麦当劳 18 条、肯德基 7 条。表中 `nearest_atp` 对应 12 月 26 日这期 [All The Places](https://www.alltheplaces.xyz/) 的日本品牌定位器，`gap_m` 为球面距离。相邻站 `peer` 只供比较，合并关系以 [remove.csv](remove.csv) 的 `same_as` 为准。[旧名和门牌](historic.csv)来自[存档](../../../data/README.md)中关联的 Foursquare 记录，只用于辨认旧址。

- 暂撤 15 个旧址。其中 J02 东广岛寺家店改建，预计 2027 年 2 月中旬重开，届时需复核。另合并 4 个重复点。J17 保留和歌山商场的品牌点。J21–23 保留商铺编号及坐标，补品牌店名和门牌。友部、石川两处有商场名、品牌店页和第三方资料，OSM 和 Foursquare 同品牌点相距约 10 米、9 米，品牌定位器坐标却距商场中心逾 400 米。立川立飞另有商场目录和电话对应。
- 共编辑 8 站，含上述 3 站、J24–25 两个商场单点、限制进入的 J10 横须贺基地，以及待核的 J11 大网白里、J19 陆奥。同址出现其他商户不足以证明闭店。J18 篠山沿用站号，迁至官网 28708 新址，旧店从名单移除不代表已确认永久闭店。
- 对照 [KFC 12 月 28 日更新的公告](https://japan.kfc.co.jp/news_release/8211)整理[18 家开业信息](announcement.csv)。[交叉表](crosswalk.csv)按店名及规范化市区、门牌核对。16 家已在旧版，富田林的エコール・ロゼ店归 `dec_locator26/L110`，此处只新增[姫路別所店](https://search.kfc.co.jp/points/5149)。日期采用公告日期栏所列开业日，未实地核验营业情况。

出典：街区レベル位置参照情報　国土交通省（2025 年版）。One Way Feast 从[姫路市文件](https://nlftp.mlit.go.jp/isj/dls/data/24.0a/28201-24.0a.zip)中提取 28201_2025.csv 的別所町別所二丁目 66 街区代表点，按 `block|check` 估位，无法定位柜台。遵循[位置参照情報利用約款](https://nlftp.mlit.go.jp/isj/agreement.html)，不得用于公共测量等要求高精度的用途或证明。

仓库根目录运行 `python3 sources/field/dec_japan/audit.py`，默认只读离线，重建 v1.9.1 并比对 historic、crosswalk、extra、remove 四表。加 `--write` 重新生成。可加 `--source 目录` 核对本地 himeji.zip、atp26/mcdonalds_jp.geojson、atp26/kfc_jp.geojson 的 SHA-256，重放街区筛选和 25 次最近点查询。程序不重新核验网页。
