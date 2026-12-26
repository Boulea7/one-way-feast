# 韩国门店复核 · 2026-12-26

[本轮清单](review.csv)新增 87 家 KFC、5 家麦当劳，另校正 4 个 KFC 旧点。新增中 84 家距此前最近同品牌店超过一公里。全部使用韩国小商户市场振兴公团（SEMAS）公开的楼址坐标，精度为 building，不能据此判断入口、楼层或商场内铺位。

## 两次比对

- [原登记远点](../../semas/review.csv)共 102 处。[逐点处理](far.csv)中 10 家 KFC 已纳入 updates。安城公道、水原塔洞两家麦当劳的道路门牌和官网店号分别对应主库 0719、0722，登记坐标偏离，沿用原店。余下 56 家 KFC 见本轮清单，19 个 KFC、15 个麦当劳暂缓。仁川机场 T1 与旧机场点都写公路 272 号，无法据此拆店。万德两处同名、富川驿谷和大邱教大错配也未采纳。
- 反向逐一比对 [KFC Korea](https://www.kfckorea.com/store/findStore) 和 [韩国麦当劳](https://www.mcdonalds.co.kr/kor/store/main) 的公开门店名录与三表 66,203 点。当天 KFC 查询返回 281 个不同 store_index，麦当劳返回 416 个不同 code。筛取与旧点差距超过 150 米的门店复查门牌、地号、店名与营业时段，同门牌偏移不直接加店。KFC 公开页面的 selectStoreList 查询使用 WEB、show_search=Y、initYn=N、rows=400，麦当劳公开查询 [store/list](https://www.mcdonalds.co.kr/api/v1/kor/store/list?view_rows=500&page=1&searchWord=&Sido=&lat=&lng=) 使用 view_rows=500。KFC 按每行详情链接核查，麦当劳可搜韩文店名再核对 locator_id。仅引用核查结果，不分发网站响应、网站坐标、图片或联系方式。在线名录会更新，营业时段不保证现场开门。

[坐标依据](anchors.csv)的 source_id 是登记号，building_id 是建筑物管理号。63 行 brand 可直接追溯至 [品牌提取](../../semas/kr.csv)，33 行 address 只以同楼登记定位，在这些行中登记号可能属于完全不同的行业，品牌与营业依据来自官网。核对市区、道路、门牌及可用地号后，同一建筑物管理号有多个近邻坐标时取登记频次最多的一组，再取最小登记号。所选 96 处与官网点比对偏差均在 30 米内。独山洞登记 197 号与官网 195 号有出入，仅用 195 号同楼坐标。暂缺对应楼址的 KFC [永川](https://www.kfckorea.com/store/findStore/7235)、[东豆川](https://www.kfckorea.com/store/findStore/7167)、[济州教育城](https://www.kfckorea.com/store/findStore/7047) 和麦当劳 0748、0755 未加入。

## 容易混淆的点

- [方背站](https://db114.kr/place/food/view/F22_3210000_3210000-101-2026-00177)现址 105 号，旧点靠近 82 号。[梁山勿禁](https://www.diningcode.com/profile.php?rid=J3XFSyL3tusz)现址 황산로 527，旧点靠近同名登记 범어로 72。两处按同一分店保留旧 ID，不能据此确认法人或原铺位沿革。新金湖、鹭梁津按原门牌校正旧点。东滩湖水公园和乐天世界原点已在相同建筑范围，未调整。
- 新增中离旧点不足一公里的 KFC 共六家。水原市厅与仁溪 DT、杨亭与莲堤超市、面牧与四佳亭、安山古栈与安山中央、芦原与仓洞、首尔大学入口与奉天分别为不同地点。麦当劳铜雀区厅、松岛中央公园分别区别于旧库鹭梁津 0007、松岛 GS 0562。新增之间最近的同品牌两店为济州老衡、济州莲洞新罗，分别位于 노형14길 14 和 연동4길 2，相距约 748 米。
- [榛接](https://www.kfckorea.com/store/findStore/3639)在 해밀예당1로 28，另有旧商场记录 금강로 1447。不能仅凭名录缺项删除旧点。本轮以补缺为主，基线 240 个 KFC、414 个麦当劳中分别有 42、3 处距当天最近品牌名录点超过 500 米，包括本轮校正前的部分偏移点。旧库包含历史点，合并后的总数不能当作当日营业店数。

## 三表旧编号逐店复核

[match.csv](match.csv) 每个旧编号一行，计入 4 个原 ID 迁点。与新增合看，参与双向距离比较的 KFC 有 327 点，麦当劳有 419 点。[conflicts.csv](conflicts.csv) 另列所有未配对、超过 150 米和需说明营业状态的旧点。只有 omit 在生成新版本时隔离，hold 仍留在合并结果中，原三表不变。

| 品牌 | 旧点 | retain | hold | omit | 新增 | 合并后 |
|---|---:|---:|---:|---:|---:|---:|
| KFC | 240 | 191 | 38 | 11 | 87 | 316 |
| 麦当劳 | 414 | 408 | 5 | 1 | 5 | 418 |

- locator_id 表示一对一身份匹配，允许停业记录仍有编号。nearest_locator、nearest_m 给出最近同品牌官网编号和球面距离（米）。reverse_id、reverse_m 从该官网点反查最近的旧 ID 或新增 review_id。nearest_semas、semas_m 给出最近的同品牌登记组首号及距离。后三组都是空间线索，不单独证明身份或营业。
- 190 个旧 KFC 与 87 个新增分别配到 277 个官网编号。超过 150 米的 4 个旧点有同楼、同门牌或地号佐证。除前述 3 个缺坐标店，仁川机场 5933 的官网坐标离两旧点均逾两公里，免税区说明与旧门牌不能同时对上，保留未配对。409 个旧麦当劳均与官网原 code 相符，加 5 个新增配到 414 个编号。另 2 个未落点。
- KFC 隔离 4 个重复编号，same_as 指向保留的旧点。西归浦中文 DT 同门牌两点只保留靠近登记的一个，营业状态仍为 hold。另隔离 7 个与[首尔许可公示](https://data.seoul.go.kr/dataList/datasetView.do?infId=OA-23059&serviceKind=1)注销信息相符的旧点。公示按 BPLCNM 搜 KFC，共 78 条，permit_id 对应 MGTNO，注销日期取 DCBYMD。许可注销只涉及该证，未覆盖所有拼写、许可类别和后续换证。4 个存在换证或场内位置疑问的点保持 hold。蚕室棒球场同址有正常许可，虽未配到官网仍保留。
- 麦当劳 0277 官网状态 T，1 月 29 日起暂停营业，未列复业时间，本版暂时隔离。KFC 3151 装修明确截至 12 月 28 日，保留门店。两者核查日均不宜作营业点。其他 hold 缺当日营业佐证，不能由官网缺项或登记距离推断永久关店。

## 复验及授权

[SEMAS 数据集](https://www.data.go.kr/data/15083033/fileData.do)为 2026-09-30 版，2026-10-30 发布，[目录](https://www.data.go.kr/catalog/15083033/fileData.json)标注 이용허락범위 제한 없음。原包校验值与许可链接见 [source.json](../../semas/source.json)，主库对照遵循 [NOTICE](../../../NOTICE.txt)。官网和目录网页仅作引用。

从项目根目录运行。默认离线核对三表最近同牌、重复门牌、同批距离、登记坐标、远点覆盖、其他 field 复核表。第二条可用本地原包逐行核对全部 96 个来源的建筑编号、地号、门牌和经纬度，以及 102 个远点门牌。离线检查无法确认官网实时状态。

```sh
nice -n 19 .venv/bin/python -B sources/field/krfood/audit.py
nice -n 19 .venv/bin/python -B sources/field/krfood/audit.py --zip ~/.cache/one-way-feast/field/Korea-Sep26.zip
```

下列第一条检查三表旧编号覆盖、一对一约束、登记最近距离和隔离引用。第二条需要同日私有快照 list、mlist 和 23059KFC，按 SHA-256 校验后，对两个品牌分别穷举门店与官网编号的双向距离，并核对公示记录。快照不随库发布。

```sh
nice -n 19 .venv/bin/python -B sources/field/krfood/check_matches.py
nice -n 19 .venv/bin/python -B sources/field/krfood/check_matches.py --snapshot ~/.cache/one-way-feast/krfood
```
