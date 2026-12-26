# 同一地址为何相隔上千公里？

2026 年 12 月 26 日复核[扩展版](../../../data/records/)的 66,203 站。排除国家或地区代码 CN、HK、MO、TW 后有 58,928 站。各站在完整行程中的前后邻站保持不变。筛查包括单站绕行量、同城远点、同址异点和原始来源之间的冲突。[复核表](review.csv)列出十个有代表性的案例，供后续版本取舍。没有改变原版站点或顺序。

| 建议略过的站 | 已在行程中的对照站 | 两点相距 km | 单品牌少走 km | 联合少走 km |
| --- | --- | ---: | ---: | ---: |
| 墨西哥 Acapulco · k-573ad66bc2af0 | k-37c00c2a480b3 | 100.779 | 45.194 | 95.367 |
| 菲律宾 Vigan · k-66f040fc09c74 | k-000a8922c07e8 | 893.662 | 54.364 | 15.516 |
| 瑞典 Malmö · m-343d55793c652 | m-5e567e7cde1f1 | 425.795 | 1.689 | 1.747 |
| 智利 Antofagasta · k-9d4bad862c72a | k-963698dc5d764 | 1,532.866 | 1.084 | 1.084 |
| 印度尼西亚 Ambon · k-91e4cb6d15214 | k-541402108b8e1 | 2,391.413 | 0.003 | 0.003 |

智利的远点离同址店超过 1,500 公里，却近乎落在前后站连线上。五处一起略过，保留其他站顺序，肯德基少走 **100.646 公里**，麦当劳少走 **1.689 公里**，联合少走 **113.717 公里**。重新寻路后的差额未知。

## 如何读证据

[review.csv](review.csv) 的 `id` 对应[站点表](../../../data/stores.csv)。`omit` 建议在纠错版本跳过该坐标，`same_as` 指向已收录的同店判断，后续无需再添一站。`hold` 证据不足，暂不动。`retain` 有理由保留坐标。`compare_id` 仅提供其他对照，不能用于自动合并。`separation_km` 取到 `same_as` 的球面距离，若为空则取到 `compare_id` 的距离。无对照时留空。`solo_km` 和 `both_km` 逐站试算，包含保留和待核点。

- 墨西哥两处均超出 INEGI 2010 年公布的市域经度范围。[Acapulco](https://www.inegi.org.mx/contenidos/app/mexicocifras/datos_geograficos/12/12001.pdf#page=2) 最东约西经 99°28′，远点为 98.920466°。[Reynosa](https://www.inegi.org.mx/contenidos/app/mexicocifras/datos_geograficos/28/28032.pdf#page=2) 最西约西经 98°36′，远点为 99.266123°。Acapulco 的[电话簿](https://www.guiatel.com.mx/empresas/kfc-emiliano-zapata-acapulco-de-juarez-guerrero)与[品牌页](https://kfc.com.mx/stores/kfc-renacimiento-acapulco)街名有别，同店判断依据为同区、同邮编、同门牌和三源点位，仍有不确定性。Reynosa 写的是跨市公路，门牌也不同，暂缓。
- 菲律宾两条 Overture 记录的地址仅差空格。[品牌目录](https://www.kfc.com.ph/stores/kfc_xentro_mall_vigan)和其他三源支持 Vigan。瑞典远点的 Foursquare 和 Overture 记录更新日与经纬度完全一致，不能仅凭来源数视为独立验证。智利可在原始输入中交叉查找另一品牌的 Foursquare 记录 `6b19436353b4486f3406445d`，核对商场门牌。此记录仅辅助定位。
- 印度尼西亚的两条 Foursquare 记录坐标相隔不到十米，却各自指向不同岛屿。主记录对应 Ambon，另一条写 Manokwari 的 Hadi Mall，见 `compare_id`。两处已有各自的店，合并点没有雅加达本地地址佐证。
- 挪威 m-2e653d0214ad0 的 ATP 名称和地址指向另一城市，另两条记录却指向 Notodden。[品牌活动表](https://www.mcdonalds.com/content/dam/sites/no/nfl/documents/Tider%20ansiktsmaling%2024-26.%20okt.25.pdf#page=2)也列出 Notodden 的 Tuvenbøygen 2。此处建议改文字，保留坐标。其余保留案例中，单站略过能省一千公里以上的只有 Punta Arenas 与 Hamilton，两者都有品牌佐证。

## 离线复算

在仓库根目录执行 `python -B sources/conflicts/world/check.py`。只用标准库，逐条比对 [42 条原始记录摘录](evidence.csv)、[归组台账](../../../data/lineage.csv.gz)与[冻结输入](../../../data/inputs/world.csv.gz)，校验 18 个相关点的坐标来源，复算三条路线的覆盖、站序、各段里程与总里程。球半径为 6,371.0088 公里。中间站 B 的节省量为 AB + BC − AC，端点只扣邻段。多站一起略过时重新连接剩余站点。网页证据和同店判断仍需人工复核，抽查无法保证当前营业或排除其他误收。

坐标和摘录来自项目已有数据库，含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 ODbL 1.0 发布。其他来源与署名见[项目许可说明](../../../NOTICE.txt)。外部网页仅作事实核对，各自保留原有权利。
