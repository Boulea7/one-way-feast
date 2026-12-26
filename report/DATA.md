# 单程食旅的数据与求解器

[打开地图](https://boulea7.github.io/one-way-feast/) · [研究主页](https://github.com/Boulea7/one-way-feast) · [全部成品](https://github.com/Boulea7/one-way-feast/releases/latest)

解压后从 `data/README.md` 了解字段和单店溯源。三份有序行程在 `data/routes/`，按 `id` 联接 `data/stores.csv`。如希望直接使用带名称、地址和坐标的行程表，下载独立的 [CSV 和 KMZ 行程包](https://github.com/Boulea7/one-way-feast/blob/main/report/exports.md)。

`data/inputs/` 是经清理的原始候选快照。`data/lineage.csv.gz` 逐条记录归组和筛选结果。`sources/` 提供提取脚本、来源清单、财报对照及核对入口。`report/` 收录完整性、现实路网和冰岛八站的分析。`sources/regional/` 是独立的粗精度对照目录，没有加入路线。

12 月 26 日补站版在 `data/updates/`。它在影片版上加入 35 条带依据的记录。用相同的编号关联底表和 `data/updates/extra.csv`。说明、各地新增里程和坐标误差试验见 `data/updates/README.md`。

用 Python 3.13 和支持 C++17 的 Clang 或 GCC 复核。在解压后的顶层目录执行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/verify.py
.venv/bin/python tools/audit.py --savings
.venv/bin/python solver/switch/switches.py
.venv/bin/python solver/switch/supports.py --check
.venv/bin/python tools/update_routes.py
.venv/bin/python tools/detours.py
.venv/bin/python tools/iguatemi.py
```

核验不会重跑原始搜索。该模型允许选择任一端点，不返回起点。地点按门店编号区分，距离按球面短弧计算。没有证明全球最优，也没有核实全量在营门店或真实交通方案。

本汇编的门店数据库和路线采用 ODbL 1.0。含 © OpenStreetMap contributors 数据，来源、独立数据的各自许可和完整致谢见 `NOTICE.txt`。
