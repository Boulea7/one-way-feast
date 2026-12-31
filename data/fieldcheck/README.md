# 补漏版 · v1.9.1

2026 年 12 月 31 日核查。三条路线各自优化，默认从夏威夷出发。每个门店编号恰好访问一次，到达末站就结束。坐标可能代表餐厅、楼宇或街区，营业状态和公众准入仍有不确定性。

| 路线 | 门店编号 | 坐标数 | 里程（公里） | 下界（公里） | 差距上限 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [只吃肯德基](kfc.csv) | 25,141 | 25,141 | 495,725.527 | 493,581.81084 | 0.44% |
| [只吃麦当劳](mcd.csv) | 42,317 | 42,316 | 554,674.718 | 550,056.07980 | 0.84% |
| [两家一起吃](both.csv) | 67,458 | 67,389 | 669,900.907 | 665,756.37474 | 0.63% |

按半径 6,371.0088 公里的球面短弧计算，允许跨海，起终点自由。差距上限采用[路线长度上界和独立下界](bounds.json)计算，向上保留两位小数。表中的里程四舍五入显示。联合行程共 67,457 段，其中 69 段零距离。67 处位于中国内地，一处在波兰，均为同坐标换品牌。另一处在泰国曼谷暹罗百丽宫，首层店与五楼影院店都属于麦当劳。这两家也在麦当劳单品牌路线中连续出现。共用坐标不代表无需步行。

[几何检查](audit.jsonl)验证了每条预设路线的编号、段长、累计里程及连续性。按 2 × 10⁻¹⁰ 弧度的容差复核，没有发现非零短弧正长度重叠、内部交叉或穿过第三个站点。反转任一连续站序都不能缩短这三条路线。全局最短仍未证明。自选起点另行重排。真实公路的连通性与重复行驶问题见[道路研究](../../report/roads.md)。

## 怎样读一条记录

- [stops.csv](stops.csv) 使用带 BOM 的 UTF-8。按 `both_seq` 排序得到联合路线，按 `brand` 筛选后以 `single_seq` 排序得到单品牌路线。`*_leg_km` 表示上一站到本站的距离，`*_total_km` 表示沿途累计距离。
- 总表的 `action` 保留先前版本留下的动作。统计本轮请按 [extra.csv](extra.csv) 和 [remove.csv](remove.csv) 分开读，也可查[行程包](../../report/exports.md)里的 `action` 和 `revised_action`。CSV 的 `review_file` 从仓库或研究包根目录解析。多条来源用竖线隔开。
- 相对[三分钟正片的复核版](../revised/)，本版新增 1,335 条，修订资料 38 条，修正位置 33 条，移出 292 条，净增 1,043 个编号。`move` 和 `edit` 先撤回旧行，再用相同编号写入新行。两者分别计一次，故 `extra.csv` 有 1,406 行，`remove.csv` 有 363 行，共 1,698 项变动。176 个被归并的编号用 `same_as` 指向保留记录，另有 116 条暂不纳入。
- 历史批次可查[门牌复查](../../sources/field/dec_recheck/)、[品牌目录](../../sources/field/dec_stores/)和[内地商场与门牌](../../sources/field/dec_venues/)。对比两个补漏版本时按编号求差集，另外比对共同编号的坐标、名称和地区。
- 相对正片新增的麦当劳 525 个、肯德基 810 个。346 个使用餐厅参考点，448 个使用建筑参考点，541 个使用街区或设施参考点。其中 938 行提供 `radius_m`。半径用于[固定站序的误差试算](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=research&topic=distance)，不能保证入口落在给定范围内。

- 同一国家或地区内仅修订文字时保留原地区。使用同一来源的修订也沿用来源组合、已有分店号和地区推断标记。原始目录键可查 `extra.csv` 的 `source_id`。

- [行政区检索与分店名](../../sources/field/dec_labels/)用于网页。3,982 条内地记录缺原始城市，其中 3,981 条可检索到市或区县。另有 253 个地图分店名。坐标推定的地区和这些分店名均未覆盖原表。广州南站案例保留三个麦当劳地图点和三个肯德基地图点，不能据六条麦当劳公示逐一配对。

## 为何两条路线在毛里求斯结束

以联合路线为例，最后 51 站都在毛里求斯。保持此前 67,407 站的顺序，允许重新选择终点，比较岛上所有站点之间的连线。最短的岛内顺序在 Rose Belle 麦当劳结束。排除这条顺序后再求解，次短顺序在同地肯德基结束，多走约 17.6 米。单品牌麦当劳线则止于 Port Louis。[局部复算方法和三条路线对照](../../solver/followup/README.md#毛里求斯的站序)限定岛上各站连续访问，全球路线仍有优化空间。

[当地品牌目录](../../sources/field/dec_mu/)补入 13 个编号。[Tribeca 独栋餐厅与美食广场](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-6832341395909)相距约 232 米，有各自的官网记录和建筑轮廓。另有两处肯德基的品牌标记在商场建筑外，改用楼内参考点。商场轮廓不能确定柜台位置。

## 如何复查长滩岛的三站

[联合路线](both.csv)第 3,678 至 3,680 站依次经过麦当劳主路店、麦当劳海滨店、半岛酒店肯德基。两段按球面距离共 446.749 米。详情见[交互地图](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay)、[底图](../../sources/field/dec_stores/map/)和[菲律宾复核表](../../sources/field/dec_ph/)。这三处的证据与菲律宾肯德基其余 271 个尚未直接对上品牌标记的旧编号分开列出。

## v1.9.1 净增 261 站

从 [v1.9.0 的 67,197 站](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck)出发，本期新增 243 个肯德基编号、19 个麦当劳编号。另暂移阿联酋 Dalma Mall 附近一条身份无法确定的麦当劳记录，未将其并入其他编号。

| 对照资料 | 肯德基新增 | 麦当劳新增 | 新增中标记待核 |
| --- | ---: | ---: | ---: |
| [内地 83 城商场](../../sources/field/dec_host/) | 224 | 0 | 107 |
| [上海外卡名录与门牌](../../sources/field/dec_shvenues/) | 5 | 12 | 10 |
| [印度、越南、阿联酋商场](../../sources/field/dec_centres/) | 14 | 7 | 13 |
| 合计 | 243 | 19 | 130 |

262 站中，1 站有餐厅参考点，96 站用建筑参考点，165 站用地块或设施参考点。[轮廓图](../../sources/field/dec_models/)涵盖本次新增的 260 站和全线的 69 组同坐标门店。[店号与距离核对](../../sources/regional/citations.md)统计 600 个有引用记录的肯德基站，其中 55 个与按格点就近选出的站不同。

## v1.9.0 新增的 506 站怎么来的？

从 [v1.8.1 的 66,718 站](https://github.com/Boulea7/one-way-feast/tree/v1.8.1/data/fieldcheck) 出发，肯德基新增 239 站、归并 26 站，麦当劳新增 267 站、归并 1 站。22 个原编号更换坐标，6 个只更正名称或地区。共 561 项变动，净增 479 站。新增点中有 49 个餐厅参考点、174 个建筑点、283 个地块或设施点。

| 核查批次 | 新增 | 归并 | 校位 | 更正资料 |
| --- | ---: | ---: | ---: | ---: |
| [开放地图增量](../../sources/field/dec_planet/) | 11 | 0 | 1 | 0 |
| [墨西哥旧编号](../../sources/field/dec_mexico_id/) | 0 | 11 | 0 | 0 |
| [深圳](../../sources/field/dec_szm/) | 6 | 0 | 1 | 0 |
| [杭州滨江](../../sources/field/dec_binjiang/) | 3 | 0 | 0 | 0 |
| [口岸附近的行政区](../../sources/field/dec_cross/) | 2 | 0 | 0 | 4 |
| [门牌与商场](../../sources/field/dec_direct/) | 6 | 0 | 0 | 0 |
| [内地商场](../../sources/field/dec_sites/) | 431 | 0 | 0 | 0 |
| [60 米内的同品牌门店](../../sources/field/dec_near/) | 1 | 9 | 20 | 0 |
| [海岸、国界与异常坐标](../../sources/field/dec_coast/) | 33 | 0 | 0 | 2 |
| [意大利肯德基目录](../../sources/field/dec_italia/) | 13 | 7 | 0 | 0 |
| 合计 | 506 | 27 | 22 | 6 |

[零米，要走多久？](https://boulea7.github.io/one-way-feast/?view=zero)按拍摄时的 49 对同坐标门店制作，图库现可查 69 对。秦皇岛万达广场的两个编号是联合线第 24,083 和 24,084 站。曼谷暹罗百丽宫的联合线第 15,881 站在五楼，第 15,882 站在首层。短片里的电梯从首层上行，影片按楼层介绍两间店。用[门店编号](../../web/src/pair-records.json)可追溯各自的来源行。

## v1.8.1 如何处理墨西哥的 37 项变更？

[墨西哥目录交叉核查](../../sources/field/dec_mexico/)对照了 32 个州级行政区的 DENUE。麦当劳新增 3 站、移出 2 站。肯德基新增 13 站、移出 17 站，另有两站沿用原编号并调整坐标。合计 17 个被移出的编号指向现存站点。新增 16 个点包含 7 个建筑、9 个街区或设施参考点。8 个有参考半径。

[两家，还是一家？](https://boulea7.github.io/one-way-feast/?view=mexico)把拍片时 v1.8.1 联合路线的第 61,300、61,301 站和第 60,702 站放在一起比较。三站在新版排第 62,040、62,042 和 61,441，梅里达两家肯德基之间多了一家麦当劳。前两站有两个店号，后一站只有一个店号。两条名录记录之间的 99.04 米只用于对照，不能加到行程里。[逐条查询](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-9a83db287d504) · [工程说明](https://github.com/Boulea7/one-way-feast/tree/v1.8.1/studio/mx)

## v1.8.0 改了哪些地方？

从 [v1.7.1](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck) 起新增 81 个编号，移动 1 个旧坐标，更正 2 个地名，保留全部原编号。3 个新增点定位到餐厅，46 个到建筑，32 个到街区或设施，72 个附有可用于误差试算的半径。

| 核查记录 | 肯德基新增 | 麦当劳新增 | 其他变动 |
|---|---:|---:|---|
| [印度西部与南部](../../sources/field/dec_satara/) | 0 | 13 | [萨塔拉现为第 19,352–19,353 站](https://boulea7.github.io/one-way-feast/?view=satara) |
| [巴西商场](../../sources/field/dec_brazil/) | 26 | 0 | [特雷西纳](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-ea4346bb7f30d) |
| 内地 [肯德基](../../sources/field/dec_gallery_k/)与[麦当劳](../../sources/field/dec_gallery_m/) | 19 | 23 | [校位 1 处](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=m-3828bbfff262b)，另[修正 2 个地名](../../sources/field/dec_zhuhai/) |

## v1.7.1 新增的 17 处能定位到哪里？

[地址复查](../../sources/field/dec_recheck/)的基准为 [v1.7.0](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/data/fieldcheck) 的 66,623 个编号。对照品牌公示、商户名单和地图轮廓后，7 处肯德基和 10 处麦当劳进入路线，原有编号及坐标全部保留。8 处用建筑、9 处用地块作参考，无法确定柜台或入口。打开[旧点对照图](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-f6d6eaed83ce9)后按左右箭头逐一查阅。

## 哪些门店仍在核对

[门牌筛查](../../sources/field/dec_address/)曾找到 134 组线索，其中 5 组有 6 个编号归并。按本期地图重算还有 128 组，涉及 278 个编号。另把[分店页、铺号与门牌写法](../../sources/field/dec_identity/)交叉比对，保留了法国 Serris 电话不同的相邻两家店。[同址对照页](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=addresses)可逐一检查。印尼闭店、菲律宾重复点及其他品牌误认的依据见[闭店报告](../../sources/field/dec_id/)、[重复记录](../../sources/field/dec_duplicates/)和[跨国核查](../../sources/field/dec_global/)。

中国内地麦当劳公示共 314 个地区，1,039 页，8,620 行。476 行公示关联到地图编号，含 372 个新增编号和 104 个旧编号。仍有 [52 个地区](../../sources/field/dec_city/)找不到已定位麦当劳。[肯德基区域目录](../../sources/regional/)只作复查线索。全球与内地的[同季度对照](../../sources/brand/quarter/)按 2026 年 9 月末统计，不能把点表与披露总量之比当作逐店覆盖率。

## 复算

如果使用 Git 工作树，按[安装说明](../../README.md)准备 Python 3.13 和支持 `__int128` 的 C++17 编译器，再在根目录执行 `make fieldcheck PYTHON=.venv/bin/python`。下载 `feast-data.zip` 时，请直接用压缩包根目录的 `README.md` 所列 Python 命令。单独复验三条路线和证书可以运行以下命令。

```sh
.venv/bin/python -B solver/followup/run.py --changes data/fieldcheck --output data/fieldcheck --verify
.venv/bin/python -B tools/fieldcheck.py --check
.venv/bin/python -B solver/followup/island.py --runner-up
.venv/bin/python -B sources/brand/quarter/compare.py --edition fieldcheck
```

可选的 `make field-areas PYTHON=.venv/bin/python` 另需 Node.js 与 Overture 边界缓存，首次运行会下载固定版本的边界。研究数据包的使用方法见包内 `README.md`。

含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。合并数据库和派生路线按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。[来源与授权](../../NOTICE.txt)。
