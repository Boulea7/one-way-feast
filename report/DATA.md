# 单程食旅的数据与求解器

**v1.9.1 收录 67,458 个门店编号，共 67,389 个坐标。** 在 `feast-data.zip` 中可以重查肯德基 25,141 站、麦当劳 42,317 站和两家一起走的联合路线。三条路线各自排序，每个入选编号访问一次，起终点自由，末站不返程。里程按球面短弧计算，跨海线段无法用于驾车导航。门店可能漏收、误收、重记或已经停业。

## 从解压目录开始

- 打开 `data/fieldcheck/stops.csv`，按 `both_seq` 排序查看联合行程。单品牌先按 `brand` 筛选，再按 `single_seq` 排序。也可从同目录的 `kfc.csv`、`mcd.csv`、`both.csv` 按 `id` 关联点表。读取示例见 `data/README.md`。
- 想找零米路段，筛出 `both_seq` 大于 1 且 `both_leg_km` 等于零的 49 行，再各看上一站。48 对跨品牌，曼谷的一对是同一商场不同楼层的麦当劳。商场参考点重合，室内步行距离未知。
- 对照 `data/revised/stops.csv` 可查三分钟正片所用的 66,415 站。相对这份点表，`data/fieldcheck/extra.csv` 有 1,335 条新增、38 项资料订正和 33 项位置更正。`remove.csv` 记录 292 个移出编号以及上述 71 项修订对应的旧记录。修订各计一次，共 1,698 项变动，净增 1,043 站。
- `review_file` 给出从解压根目录起算的证据路径，多个文件用 `|` 分隔。可沿 `data/lineage.csv.gz` 追溯早期底表至 `data/inputs/`。收录缺口见 `report/coverage.md`。
- 在 `data/fieldcheck/summary.json` 的 `routes` 下选 `kfc`、`mcd` 或 `both`，查看里程 `distance_km`、下界 `lower_km` 和差距上限 `gap_ceiling_pct`。用路线长度上界除以下界，减一后转为百分比，再向上取整到 0.01 个百分点。该值只适用于本版点集和对应预设路线。尚未证明全局最短。

## 门店复查与插站实验

**从 v1.9.0 到 v1.9.1 净增 261 站。** 下列目录均位于 `sources/field/`。逐站证据记录在 `data/fieldcheck/extra.csv`，可用 `review_file` 追溯文件，按 `id` 与路线连接。

| 核查范围 | 目录 | 新增 | 暂移 |
| --- | --- | ---: | ---: |
| 内地 83 城肯德基 | `dec_host/` | 224 | 0 |
| 上海外卡表与地址 | `dec_shanghai/`、`dec_shvenues/` | 17 | 0 |
| 印度、阿联酋和越南 | `dec_centres/` | 21 | 1 |

`dec_models/` 记录 306 处场地轮廓和对应的 375 个编号。`sources/regional/citations.csv` 对照 600 个明确引用目录编号的肯德基站与各格点的最近站，有 55 个编号的两种查法指向不同站。

**从 v1.8.1 到 v1.9.0 净增 479 站。** 从 66,718 个旧编号出发，十批核查合计新增 506 站、归并 27 个旧编号，另校正 22 处位置、修订 6 条资料。下表目录都在 `sources/field/` 下，各自的 `README.md` 和 `audit.py` 说明如何复查这批记录。

[地区索引与广州南站](https://github.com/Boulea7/one-way-feast/tree/v1.9.1/sources/field/dec_labels)可用 `python sources/field/dec_labels/audit.py` 离线复查。内地检索使用边界推定的地区和 253 个地图分店名，原始点表不变。

| 线索 | 目录 | 新增 | 校位 | 资料修订 | 归并 |
| --- | --- | ---: | ---: | ---: | ---: |
| 全球地图更新 | `dec_planet/` | 11 | 1 | 0 | 0 |
| 深圳麦当劳 | `dec_szm/` | 6 | 1 | 0 | 0 |
| 墨西哥店号 | `dec_mexico_id/` | 0 | 0 | 0 | 11 |
| 珠海和深圳跨境标注 | `dec_cross/` | 2 | 0 | 4 | 0 |
| 杭州滨江 | `dec_binjiang/` | 3 | 0 | 0 | 0 |
| 内地商场、楼体和地块 | `dec_sites/` | 431 | 0 | 0 | 0 |
| 内地地图直接标注 | `dec_direct/` | 6 | 0 | 0 | 0 |
| 同品牌 60 米近邻及延伸核查 | `dec_near/` | 1 | 20 | 0 | 9 |
| 国界和落水筛查 | `dec_coast/` | 33 | 0 | 2 | 0 |
| 意大利肯德基目录 | `dec_italia/` | 13 | 0 | 0 | 7 |

例如，`dec_sites/` 的 749 条候选中，431 条计入这批新增，另有 2 条归入滨江批次，316 条暂缓。431 站中有 283 站带待核标记。先前 `dec_leads/` 留下的 15 个地块参考点已经包含在 431 站中，逐条对应见 `dec_leads/followup.csv`。

### 早期复查

从 v1.6.1 到 v1.8.1，共新增 319 个编号，移出 104 个，校正 11 个位置，另修正 2 个地名。净增 215 个，从 66,503 站到 66,718 站。`dec_stores/`、`dec_venues/` 和 `dec_recheck/` 保存早期复查的依据。`dec_assignment/` 计算一个肯德基编号至多解释一条区域目录线索时的匹配上限。

v1.8.1 对照墨西哥 DENUE、商场及品牌等来源。用 `sources/field/dec_mexico/review.csv` 查 16 个新增、2 个移位与 1 个暂因关闭线索移出的编号。另用 `retired.csv` 查 17 个合并及 1 个跨州错位点。该目录中的 `README.md` 解释为何两条记录只能暂计一处，也说明如何核对来源哈希。

v1.8.0 与 v1.7.1 相比，新增的 81 家分布在巴西（`dec_brazil/`）、印度（`dec_satara/`）和中国内地（`dec_gallery_k/`、`dec_gallery_m/`）。另有 1 次跨区校位（`dec_gallery_m/`）和 2 次地名更正（`dec_zhuhai/`）。旧版的印度核查单独读 `dec_india_followup/stops-1.7.1.csv`。

早期的四组复查和插站实验保留作对照，详见 `sources/field/` 下的 `dec_cq/`、`dec_leads/`、`dec_india_followup/` 和 `dec_linping/`。临平的 `result.json` 单独记录固定旧站顺序的试算。

## 复验补漏版

在解压顶层使用 Python 3.13 和支持 `__int128` 的 C++17 编译器（Clang 或 GCC）。首次安装依赖通常需要联网。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

安装后可离线执行以下命令。先核对变更和公示索引，再检验三条路线及完整图下界证书，最后逐字节比对点表、汇总并核查季度对照表。

```sh
.venv/bin/python tools/field_sources.py
.venv/bin/python sources/cn/lookup.py
.venv/bin/python solver/followup/run.py --changes data/fieldcheck --output data/fieldcheck --verify
.venv/bin/python tools/fieldcheck.py --check
for batch in planet szm mexico_id cross binjiang sites direct near coast italia shanghai host shvenues centres models
do
  .venv/bin/python "sources/field/dec_${batch}/audit.py" || exit 1
done
.venv/bin/python sources/field/dec_stores/audit.py
.venv/bin/python sources/field/dec_stores/map/island.py
.venv/bin/python sources/field/dec_ph/audit.py
.venv/bin/python sources/field/dec_shakes/audit.py
.venv/bin/python sources/field/dec_bank/audit.py
.venv/bin/python sources/field/dec_venues/audit.py
.venv/bin/python sources/field/dec_assignment/audit.py
.venv/bin/python sources/field/dec_mu/audit.py
.venv/bin/python sources/field/dec_cq/audit.py
.venv/bin/python sources/field/dec_leads/audit.py
.venv/bin/python sources/field/dec_linping/audit.py
.venv/bin/python sources/field/dec_india_followup/audit.py
.venv/bin/python sources/field/dec_brazil/audit.py
.venv/bin/python sources/field/dec_satara/audit.py
.venv/bin/python sources/field/dec_mexico/audit.py
.venv/bin/python sources/field/dec_mexico/map/atlas.py
.venv/bin/python sources/field/dec_mexico/map/coast.py
.venv/bin/python sources/field/dec_gallery_m/audit.py
.venv/bin/python sources/field/dec_gallery_k/audit.py
.venv/bin/python sources/field/dec_zhuhai/audit.py
.venv/bin/python solver/followup/island.py --runner-up
.venv/bin/python sources/brand/quarter/compare.py --edition fieldcheck
.venv/bin/python sources/regional/citations.py
```

`--verify` 读取现有路线与 `bounds/` 中的证书，重新计算并比对 `audit.jsonl` 和 `bounds.json`，不会改写发布结果。检查涵盖编号、站序、逐段和累计里程、球面交叉、重叠和穿越第三站。想从复核版重新搜索时，按 `solver/followup/README.md` 使用新的输出目录。不同搜索参数和平台可能得到不同的站序。

`island.py` 在岛外站序不动、岛上连续访问的条件下复算毛里求斯站序。`--runner-up` 排除当前站序后重求，显示与下一条可行解的距离差。详见 `solver/followup/README.md`。

## 另取地图、影片与工程

从 [v1.9.1 发布页](https://github.com/Boulea7/one-way-feast/releases/tag/v1.9.1)下载 `feast-routes.zip`，或按 `report/exports.md` 在本目录自行生成。离线网页和 13 部影片在 `feast-offline.zip` 中。完整网页构建需另取 Git 仓库。

[零米篇](https://boulea7.github.io/one-way-feast/?view=zero)的 4K 成片为 `one-way-feast-zero-4k.mp4`，独立 Blender 工程为 `one-way-feast-zero-studio.zip`。发布页的 `SHA256SUMS` 校验四个 ZIP、4K 影片和路线票 PDF。每个 ZIP 请解压到单独的目录。[墨西哥篇的 4K 影片和工程](https://github.com/Boulea7/one-way-feast/releases/tag/v1.8.1)保留在 v1.8.1。

## 复核历史版本

以下命令核验 v1.4.0 复核版及更早的扩展版。

```sh
.venv/bin/python tools/revised_points.py --check
.venv/bin/python tools/revised_summary.py
.venv/bin/python solver/revised_path/run.py --changes data/revised --output data/revised --verify | diff -u data/revised/audit.jsonl -
.venv/bin/python solver/refine_bound/refine.py --changes data/revised --routes data/revised --verify data/revised/bounds | diff -u data/revised/bounds.json -
.venv/bin/python tools/record_points.py
.venv/bin/python tools/editions.py
.venv/bin/python -m solver.insert.records_insert --verify data/records/fixed-order.json --compare | diff -u data/records/comparison.json -
```

以下命令分别复核早期版本的行程、距离、换牌试验和首批补站研究。核验过程无需重跑全球路线搜索。

```sh
.venv/bin/python tools/verify.py
.venv/bin/python tools/audit.py --savings
.venv/bin/python solver/switch/switches.py
.venv/bin/python solver/switch/supports.py --check
.venv/bin/python tools/update_routes.py
.venv/bin/python tools/detours.py
.venv/bin/python tools/iguatemi.py
```

本汇编的门店数据库和路线采用 ODbL 1.0。含 © OpenStreetMap contributors 数据，来源、独立数据的各自许可和完整致谢见 `NOTICE.txt`。
