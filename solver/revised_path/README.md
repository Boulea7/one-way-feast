# 删站、补站后重新排列三条路线

[程序](run.py)从 [v1.2.0 的 66,203 站](../../data/records/)出发，分别计算肯德基、麦当劳和联合行程。每个入选编号访问一次，同址编号连续访问。起点和终点都可以调整，终点不返程。相邻站取半径 6,371.0088 千米的球面短弧。

## 重建与核验

在仓库根目录安装 [Python 依赖](../../requirements.txt)。重新搜索需要 C++17 编译器。下面以[四个待核编号](../../sources/questions/points.json)为例，只在临时目录中演示删站。复算其他清单时将 `changes` 指向对应目录，跳过生成示例清单的步骤。

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
work=$(mktemp -d)
changes="$work/example"
mkdir "$changes"
python3 -B - "$changes/remove.csv" <<'PY'
import csv, json, sys
from pathlib import Path
rows = json.loads(Path("sources/questions/points.json").read_bytes())
with open(sys.argv[1], "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["id"])
    writer.writerows([r["id"]] for r in rows)
PY
python3 -B solver/revised_path/run.py --changes "$changes" --output "$work/routes" > "$work/search.jsonl"
python3 -B solver/revised_path/run.py --changes "$changes" --output "$work/routes" --verify > "$work/check.jsonl"
cmp "$work/search.jsonl" "$work/check.jsonl"
python3 -B -m unittest solver.revised_path.test_revised
```

- 变更目录至少包含一张 UTF-8 CSV。`remove.csv` 需要 `id` 列。`extra.csv` 需要 `id,brand,lat,lon` 四列，经纬度用度表示，品牌取 `kfc` 或 `mcd`。忽略其他说明列。未提供的表按空表处理。
- 顺次读取 `data/stores.csv`、`data/updates/extra.csv`、`data/records/extra.csv`。先删除，再按增补表的行序加入。允许同一编号先删后加以更正位置或品牌。未知删除、重复删除或增补后编号重复会报错。
- 结果目录下的 `kfc.csv`、`mcd.csv`、`both.csv` 各有四列，依次为 `seq,id,leg_km,total_km`。重新搜索时使用新目录，程序不会覆盖既有结果。可加 `--brand kfc` 等只处理一条路线。验证已有路线只需加 `--verify`，无需编译或重跑搜索。
- 标准输出每行一份 JSON。`seed_interval_km` 是删站并插入新站后的初始里程区间，`route_interval_km` 是重排后的区间，`saved_interval_km` 是同一批站重排节省的里程区间。计算节省值前先消去共有的无向地理连接。`changed_pairs` 按编号统计替换的无向连接数。

## 搜索方法

先检查旧行程恰好覆盖旧表入选编号，按原顺序留下未删除的编号。按[临近插入法](../path/TRANSFER.md)逐站加入新编号，每次寻找保留站中最近的 8 站，以及完整点集中最近的 20 个编号里已经在行程中的站。试算这些站两侧的接入代价，端点也能向外延伸。这是一个便于复算的初始顺序，未保证在旧序固定时最短。

再使用 [relay](../path/RELAY.md) 让所有站自由换序。编译参数为 `c++ -O3 -std=c++17 -DFEAST_RELAY solver/path/search.cpp`，也可用 `--engine` 提供同样编译的可执行文件。每次按当前顺序读取坐标、合并同址站，近邻数 36。先以种子 113 运行一轮 `resume`，再从所得次序出发，以种子 142 运行两轮 `wide`。加 `--steps 1` 可仅做第一步。同址站展开后按编号排序。编译器、标准库、浮点计算和近邻并列时的选择会影响具体结果。

## 如何排除球面交叉

[核验程序](audit.py)独立读取行程，检查编号、无向连接、每段里程和累计值。先调用[球面几何检查](../../tools/verify.py)筛查短弧交叉与重叠，再用[整数区间算法](../../tools/audit.py)做两项核验。

1. 检查任一连续区间反转，包括首段和末段。若两条非相邻短弧在各自内部横穿，交点把两条弧分成四段。按反转后的两条连接配对，这两组折线都能由更短的球面短弧代替。因此排除单次反转收益也排除了此类交叉。
2. 同址编号必须连续。对每条非零短弧 AB，排除其他位置 X 满足 AX + XB = AB。若 X 在短弧上，AX 的弦长不会超过 AB 的弦长。整数投影中以 AB 的向下取整弦长加 9 个单位作为筛查半径，覆盖两次投影误差与取整误差。按边长至少为该半径的立方网格查 A 所在格和周围 26 格，再以距离下界和上界严格比较。这样也排除了穿过另一站、沿同一大圆部分重叠或原路折返。完全重合的非零弧会重复访问同一位置，已由前面的检查排除。

上述核验适用于至少三站、初始和结果中每段短于四分之一大圆的样本。区间精度不足以排除疑点时程序报错。单段反转不能继续省路，仍可能有更好的多段重排。删站后原点集的距离下界未必成立，程序不会沿用它计算差距。
