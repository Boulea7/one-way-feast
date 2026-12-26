# 复核版 · 66,415 站

[直接下载点表](https://raw.githubusercontent.com/Boulea7/one-way-feast/main/data/revised/stops.csv) · [逐店核对 421 条变动](https://boulea7.github.io/one-way-feast/?view=review) · [五版离线地图](../../report/exports.md)

## 一张表看三条路线

[stops.csv](stops.csv) 每行一个编号，按两家合走的站次排列。单独看肯德基或麦当劳，先按 `brand` 筛选 `kfc` 或 `mcd`，再按 `single_seq` 作为整数排序。两家合走时会重新排序，不能直接拼接两条单线。

| 站序 | 起点 → 终点 | 编号 | 路线长度（千米） | 最短距离下界（千米） | 最多超出 |
| --- | --- | ---: | ---: | ---: | ---: |
| [肯德基](kfc.csv) | Līhuʻe → Kaitaia | 24,548 | 490,082.513 | 485,865.355 | 0.87% |
| [麦当劳](mcd.csv) | ʻEleʻele → Beau Vallon 附近 | 41,867 | 545,771.677 | 540,631.788 | 0.96% |
| [两家一起](both.csv) | ʻEleʻele → Rose Belle | 66,415 | 664,393.386 | 658,381.338 | 0.92% |

上表的距离下界向下截到 0.001 千米，差距百分比用未截断的界限向上取整。计算采用半径 6,371.0088 千米的球面。首末站都可选，每个编号恰好访问一次，最后不回起点。地球页面的「从这家出发」固定了首站，快速重排结果不适用此表的误差保证。

- `id` 在版本之间追踪同一条记录。`lat`、`lon` 是十进制度，`country` 是地区代码。`both_` 和 `single_` 后的 `seq`、`leg_km` 和 `total_km` 分别是站次、从上站过来的距离和累计距离。站次从 1 开始，第一站没有来程。
- `sources`、`ref` 和 `flags` 指向来源、参考编号和复查标记。`action` 为 `carry` 时沿用旧版，来源可沿[底表及增补清单](../README.md)追查。`url`、`second_url`、`basis` 留出复核依据，空白表示本表未另附。按 `id` 在 [extra.csv](extra.csv) 查 `review_file` 可回到仓库内的对照表。
- `precision` 区分既有参考点 `reference`、餐厅点 `poi`、楼宇 `building` 和街区等范围 `block`。`radius_m` 若有值，描述点与参考轮廓之间的范围，不保证门店定位精度。任何一类坐标都可能与实际柜台相隔一段路。
- [第 30,477 站](https://boulea7.github.io/one-way-feast/?edition=revised&view=stop&stop=k-cbf7063415c64)和下一站分别是弗罗茨瓦夫 Wroclavia 商场的[肯德基](https://www.westfield.com/pl/poland/wroclavia/restauracje/kfc/70271)与[麦当劳](https://www.westfield.com/pl/poland/wroclavia/restauracje/mcdonalds/70272)。商场目录将两家都列在 2 层，数据里两店同坐标，因此这一段算零米。联合路线一共经过 66,414 个不同坐标。

## 怎样得到这一版

从[扩展版](../records/)的 66,203 个编号出发。先按 [remove.csv](remove.csv) 撤下 150 条旧记录，再合入 [extra.csv](extra.csv) 的 362 条记录。生成规则在 [revised_points.py](../../tools/revised_points.py)。

| 变动 | 数量 | 如何读 |
| --- | ---: | --- |
| `add` | 271 | 使用新编号，包括[南美](../../sources/field/amazon/)和[偏远地区](../../sources/field/remote/)复核的十站。 |
| `omit` | 59 | 暂时移出。26 条用 `same_as` 指向保留的编号。疑点和重复均不能证明已关店。 |
| `move` | 80 | 两表使用同一个编号，位置变了。移动距离中位数约 595 米，最大约 1,936 米。 |
| `edit` | 11 | 保持编号和坐标，更新资料。 |

两张变动表里同编号的替换只算一次，因此一共变动 421 个编号，净增 212 个。来源链接、初步判定与不同证据的局限见各行 `review_file`。门店统计日期和定位资料不同，详见[范围对照](../../report/coverage.md)。仍可能漏收、重记或收录受限场所。

## 复算里程和误差

准备 Python 3.13 和支持 `__int128` 的 C++17 编译器，从仓库根目录运行以下命令。安装依赖后，核验使用仓库内的数据，不需要联系每一个来源网站。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/revised_points.py --check
.venv/bin/python tools/revised_summary.py
.venv/bin/python solver/revised_path/run.py --changes data/revised --output data/revised --verify | diff -u data/revised/audit.jsonl -
.venv/bin/python solver/refine_bound/refine.py --changes data/revised --routes data/revised --verify data/revised/bounds | diff -u data/revised/bounds.json -
```

[站序求解器](../../solver/revised_path/)与[分区重排](../../solver/refine_path/)负责找短路线。[audit.jsonl](audit.jsonl) 记录逐条路线的文件摘要、长度区间和几何核验。三条预设路线中，均未发现非零短弧内部交叉、正长度重叠或经过其他位置的站点。同坐标的编号连续访问。球面连线允许跨越海洋和国境，不能据此推断公路一定能通行或没有重复路段。

[完整图下界](../../solver/refine_bound/)用 [bounds/](bounds/) 的证书独立限定最短长度。[bounds.json](bounds.json) 和 [summary.json](summary.json) 给出结论。按发布站序，合走少走 371,460.804 千米。用联合路线的长度上界除以两条单线下界之和，再从 1 减去这个比值，得到理论最优节省率的下限。对调上界与下界，得到上限。向外舍入后为 **35.27% 到 36.45%**。这尚未确定哪一条站序全局最短。

数据库按 ODbL 1.0 发布。再分发请保留 [NOTICE.txt](../../NOTICE.txt) 中的来源与署名。
