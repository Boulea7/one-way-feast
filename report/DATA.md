# 单程食旅的数据与求解器

v1.4.0 复核版收录 **66,415 个站点编号**。联合行程全长约 **664,393.386 千米**。每个编号访问一次，起终点自由，末站不返程。里程按大圆短弧计算，不代表驾车距离或地面通行方案。数据可能漏收、误收或重复，无法确认每家店当前营业。

## 从解压目录开始

- **读取行程**。打开 `data/revised/stops.csv`。联合行程按 `both_seq` 读取，单品牌先按 `brand` 筛选，再按 `single_seq` 排序。各路线的 `kfc.csv`、`mcd.csv`、`both.csv` 也可按 `id` 关联。`data/README.md` 有读取示例。
- **检查来源**。`data/revised/README.md` 说明如何查增补证据。影片底表可沿 `data/lineage.csv.gz` 查到 `data/inputs/` 中的候选记录。`sources/` 保存来源清单和判读依据，漏店与疑似误收见 `report/coverage.md`。
- **比较版本**。`data/records/summary.json` 记录前四版。`data/revised/summary.json` 载有本版的长度、端点和最优距离下界。已证明三条路线最多比各自最短路线长 0.87%、0.96% 和 0.92%，参见 `solver/refine_bound/README.md`。尚未证明全局最短。

## 离线复核

用 Python 3.13 和支持 C++17 的 Clang 或 GCC 复核。在解压后的顶层目录执行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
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
