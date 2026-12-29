# 单程食旅的数据与求解器

**v1.8.1 墨西哥版**。这一版的 `feast-data.zip` 包含 24,685 个肯德基编号和 42,033 个麦当劳编号。联合路线共 66,718 站，分布在 66,708 个不同坐标。每个编号访问一次，起终点自由，末站不返程。相邻编号的坐标完全相同时记零千米。里程按球面短弧计算，跨海线段无法用于驾车导航。门店可能漏收、误收、重记或已经停业。

## 从解压目录开始

- 打开 `data/fieldcheck/stops.csv`，按 `both_seq` 排序查看联合行程。单品牌先按 `brand` 筛选，再按 `single_seq` 排序。也可从同目录的 `kfc.csv`、`mcd.csv`、`both.csv` 按 `id` 关联点表。读取示例见 `data/README.md`。
- 对照 `data/revised/stops.csv` 可查三分钟影片所用站序。本次新增和修订见 `data/fieldcheck/extra.csv`，移出和被替换的记录见同目录的 `remove.csv`。两表里的 32 项文字订正和 11 项位置更正各有新旧两条记录，只计一次。连同 567 个新增、264 个撤下的编号，共 874 项变动。按 `review_file` 从解压根目录查找依据。早期底表可沿 `data/lineage.csv.gz` 追溯至 `data/inputs/`。收录缺口见 `report/coverage.md`。
- 在 `data/fieldcheck/summary.json` 的 `routes` 下选 `kfc`、`mcd` 或 `both`，查看里程 `distance_km`、下界 `lower_km` 和差距上限 `gap_ceiling_pct`。用路线长度上界除以下界，减一后转为百分比，再向上取整到 0.01 个百分点。该值只适用于本版点集和对应预设路线。尚未证明全局最短。

## 门店复查与插站实验

以 v1.6.1 的 66,503 个编号为基准，共增加 319 个编号，移出 104 个，校正 11 个位置，另修正 2 个地名。净增 215 个，合计 66,718 个编号。三条路线和下界均已重算。`sources/field/` 下的 `dec_stores/`、`dec_venues/` 和 `dec_recheck/` 保存前两批复查的依据。`dec_assignment/` 计算一个肯德基编号至多解释一条区域目录线索时的匹配上限。

本轮对照墨西哥 DENUE、商场及品牌等来源。用 `sources/field/dec_mexico/review.csv` 查 16 个新增、2 个移位与 1 个暂因关闭线索移出的编号。另用 `retired.csv` 查 17 个合并及 1 个跨州错位点。该目录中的 `README.md` 解释为何两条记录只能暂计一处，也说明如何核对来源哈希。

v1.8.0 与 v1.7.1 相比，新增的 81 家分布在巴西（`dec_brazil/`）、印度（`dec_satara/`）和中国内地（`dec_gallery_k/`、`dec_gallery_m/`）。另有 1 次跨区校位（`dec_gallery_m/`）和 2 次地名更正（`dec_zhuhai/`）。旧版的印度核查单独读 `dec_india_followup/stops-1.7.1.csv`。

另有四组仍未确认的线索，保留作对照。详见 `sources/field/` 下的 `dec_cq/`、`dec_leads/`、`dec_india_followup/` 和 `dec_linping/`。临平的 `result.json` 单独记录固定旧站顺序的试算。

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
.venv/bin/python sources/field/dec_gallery_m/audit.py
.venv/bin/python sources/field/dec_gallery_k/audit.py
.venv/bin/python sources/field/dec_zhuhai/audit.py
.venv/bin/python solver/followup/island.py --runner-up
.venv/bin/python sources/brand/quarter/compare.py --edition fieldcheck
```

`--verify` 读取现有路线与 `bounds/` 中的证书，重新计算并比对 `audit.jsonl` 和 `bounds.json`，不会改写发布结果。检查涵盖编号、站序、逐段和累计里程、球面交叉、重叠和穿越第三站。想从复核版重新搜索时，按 `solver/followup/README.md` 使用新的输出目录。不同搜索参数和平台可能得到不同的站序。

`island.py` 在岛外站序不动、岛上连续访问的条件下复算毛里求斯站序。`--runner-up` 排除当前站序后重求，显示与下一条可行解的距离差。详见 `solver/followup/README.md`。

如需地图文件，另取 [v1.8.1 发布页](https://github.com/Boulea7/one-way-feast/releases/tag/v1.8.1) 的 `feast-routes.zip`，或按 `report/exports.md` 在本目录自行生成。离线网页和十二部影片在 `feast-offline.zip` 中。发布页的 `SHA256SUMS` 用于核对这三个压缩包、双面路线票 PDF、墨西哥 4K 影片和 Blender 工程包。完整网页构建需另取 Git 仓库。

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
