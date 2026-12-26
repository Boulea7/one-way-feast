# 扩展版的 66,203 站

v1.2.0 在[补站版](../updates/)的 65,878 站上增加 325 个编号。三条路线均可自由选择起终点，每个入选编号访问一次，末站不返程。距离按半径 6,371.0088 千米的球面大圆短弧计算，不代表驾车里程或实际可通行的路线。

| 行程 | 本批新增 | 总站数 | 里程（千米） | 比同一批点的最短路线至多多走 |
|---|---:|---:|---:|---:|
| [肯德基](kfc.csv) | 216 | 24,375 | 486,832.772 | 0.83% |
| [麦当劳](mcd.csv) | 109 | 41,828 | 544,446.181 | 0.96% |
| [联合](both.csv) | 325 | 66,203 | 662,550.644 | 0.82% |

里程四舍五入到米，差距上限来自[区域下界证书](../../solver/bound/REGIONS.md)。该上限只衡量给定坐标下的排序，无法反映漏店、误收或坐标偏差。

## 按编号查证据

先把[影片底表](../stores.csv)、[首批 35 站](../updates/extra.csv)和[本批 325 站](extra.csv)按列名合并，再用行程的 `id` 查找。两批增补中的 `source` 和 `source_id` 指明坐标来源，`basis`、`evidence`、`url` 给出纳入依据。影片底表的[字段和溯源方法](../README.md)另列。

例如，联合行程中搜索 `add-b29c649e7f170`，可在本批增补表找到瓦溪服务区西侧的肯德基。用同一编号查[复核表](review.csv)，再用 `directory=cnroad` 和 `review_id=k-b29c649e7f170` 查[原始判读](../../sources/cnroad/review.csv)。相邻新点距它约 244 米，年报提到开出两家，地图可区分服务区两侧。

| 复核表字段 | 读法 |
|---|---|
| `directory`, `review_id`, `decision` | 来源目录、原待核组编号及初审标签。建筑参考点的组编号留空，可按来源对象查找。初审暂缓后又收录的八例见[邻店复核](../../sources/districts/)。 |
| `precision`, `radius_m` | 299 个 `poi` 沿用原候选坐标，26 个 `building` 取建筑参考点。半径描述地物范围，不能保证门店位置或入口。 |
| `old_id`, `peer_id`, `other_id` | 依次指最近的同品牌旧站、另一同品牌新站、全部新旧站中最近的异品牌站。对应的 `old_m`、`peer_m`、`other_m` 为球面距离，单位米。 |

十份清单中，前四份来自[中国内地](../../sources/cnroad/)、[哥伦比亚](../../sources/colombia/)、[印度](../../sources/india/)和[越南](../../sources/vietnam/)。其余六份在 `sources/field/` 下，分别为[内地肯德基](../../sources/field/chinak/)、[内地麦当劳](../../sources/field/chinam/)、[阿联酋](../../sources/field/ae/)、[厄瓜多尔与秘鲁](../../sources/field/andes/)、[埃及、约旦与摩洛哥](../../sources/field/levant/)和[巴基斯坦与斯里兰卡](../../sources/field/southasia/)。[另审的 32 个商场参考点](../../sources/cnmalls/)未计入。

## 加站后为何反而更短？

[四组结果](summary.json)中的 `film` 是影片版，`plus` 是首批补站版，`control` 是[保留首批点集、重新排序](control/)的对照，`record` 是扩展版。联合行程从补站版的 665,857.846 千米降到对照的 664,214.756 千米。仅调整顺序就能少走 1,643.090 千米。

再看相同的 **66,203 站**。若保留补站版旧站的相对次序，按[最优插法](../../solver/insert/RECORDS.md)补齐 325 站，全长 668,760.336 千米。允许调整旧站顺序后，已找到的路线比它短 **6,209.692 千米**。[比较表](comparison.json)给出两种里程及其差值的上下界。[唯一最优证明](fixed-order.json)只适用于固定旧序的插入问题。更多站点的已知路线更短，说明旧路线还有改进空间。

## 离线复核

在仓库或数据包根目录安装[依赖](../../requirements.txt)，准备支持 `__int128` 的 C++17 编译器。依次核对增补与邻点、四组路线与距离证书、固定旧序的插法与比较表。

```sh
python3 -B tools/record_points.py
python3 -B tools/editions.py
python3 -B -m solver.insert.records_insert --verify data/records/fixed-order.json --compare | diff -u data/records/comparison.json -
```

[覆盖与误收分析](../../report/coverage.md)列出仍需复核的点。数据含 © OpenStreetMap contributors，按 ODbL 1.0 提供，详见[来源与许可](../../NOTICE.txt)。
