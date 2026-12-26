# 用三条路线互相改进

每条路线各自覆盖所选品牌的完整编号集，起终点自由，终点不接回起点。计算目标是相邻站之间的球面短弧总长，半径 6,371.0088 公里。插入次序和临近关系只用于构造初始顺序，搜索阶段仍可自由改动所有门店。

原表 65,843 站分两次补入 35 和 325 站。下表用同一批点比较[固定旧序的最优插法](../insert/RECORDS.md)与[最终自由重排路线](../../data/records/)。固定旧序指保留 `data/updates` 的访问顺序。节省值按[未取整的里程区间](../../data/records/comparison.json)计算。

| 路线 | 站数 | 保留旧序 km | 自由重排 km | 节省 km | 至多比最短路长 |
|---|---:|---:|---:|---:|---:|
| 肯德基 | 24,375 | 490,434.80 | 486,832.77 | 3,602.03 | 0.83% |
| 麦当劳 | 41,828 | 548,419.06 | 544,446.18 | 3,972.88 | 0.96% |
| 联合 | 66,203 | 668,760.34 | 662,550.64 | 6,209.69 | 0.82% |

最后一列用路线长度上界除以同一批点的[区域下界](../bound/REGIONS.md)，减一后向上取整到 0.01 个百分点。只想核验公开结果，可跳过搜索，从仓库根目录执行以下命令。第一项核验覆盖、里程和几何性质，第二项复算下界及差距，第三项核对固定旧序的证书和节省值。

```sh
python3 solver/path/audit_relay.py --folder data/records --extra data/updates/extra.csv --extra data/records/extra.csv
python3 solver/bound/audit_local.py --model regions --records data/records --control data/records/control
python3 -m solver.insert.records_insert --verify data/records/fixed-order.json --compare | diff -u data/records/comparison.json -
```

## 为什么可以缩短

1. 从同一组补站重新出发。取已有的 65,878 站优化顺序，补上余下各站，重新搜索并与 [portfolio](PORTFOLIO.md) 产生的完整路线交叉。这给三个品牌范围各提供一条备选路线。
2. 在三条路线之间传递顺序。从联合路线中删去另一品牌，可得到单品牌路线。反向操作时，保留一家品牌的路线作为骨架，按另一家品牌的访问次序逐站插入。还可以把同一区域两家品牌的最近邻对应起来，从一家的稀疏访问次序提取另一家的骨架。
3. 试验不同的取样间距和插回次序。每次插入，在骨架上找最近的 8 站，在完整点集上找最近的 20 个编号并留下已插入的部分。检验这些点两侧的接入代价，若候选点是端点，也可从端点延长。之后使用已有的 [relay](RELAY.md) 搜索，保留不同阶段的候选路线。
4. 每条备选都可贡献一小段好走法。先按共享边分组交叉，再尝试直接组合两条路线的非共享边。为起终点添加两条零长度边连接到同一虚拟点。固定两条路线共有的无向边，对其余边逐条设置 0 或 1 的选择。每个点最后必须恰好有两条边。若结果包含多个环，则要求每个分离的环至少有两条边接往外部，重解。每次组合限 32 轮，每次调用 HiGHS 限 80 个分支节点。预算用完保留已有可行路线，再次从共享边交叉并精修。

这些都属于启发式搜索。两条已有路线只提供了全部可能边的一小部分。即使找到了仅用这部分边的最好路线，也不能据此判断全局最短距离。距离上界、门店覆盖和几何性质另由独立脚本验证。

## 复算

先按 [portfolio](PORTFOLIO.md) 生成 `.local/joined/{kfc,mcd,both}.csv`。下方的 `--baseline` 读取这三条组合结果。另一组输入 `--control` 读取第一批补站后已重排的三条路线，可直接用公开的 `data/records/control/`，也可按 [relay](RELAY.md) 重建后改用 `.local/relay`。开发时使用同一机器、编译器、C++ 标准库和锁定的 Python 依赖。不同平台的浮点运算、近邻并列次序和随机排列实现可能影响搜索结果。

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
work=.local/transfer
mkdir -p "$work"
c++ -O3 -std=c++17 -DFEAST_RELAY solver/path/search.cpp -o "$work/search"
for stage in seed project reverse sparse far repeat coarse shift remote mirror distant gaps sweep assemble final; do
  for b in kfc mcd both; do
    python3 solver/path/transfer.py --stage "$stage" --brand "$b" \
      --input data/stores.csv --extra data/updates/extra.csv --extra data/records/extra.csv \
      --control data/records/control --baseline .local/joined \
      --engine "$work/search" --folder "$work"
  done
done
python3 solver/path/audit_relay.py --data data --folder "$work/final" \
  --extra data/updates/extra.csv --extra data/records/extra.csv --seed-folder .local/joined
python3 solver/path/test_transfer.py
for b in kfc mcd both; do cmp "$work/final/$b.csv" "data/records/$b.csv"; done
```

同一阶段三个品牌可并行。进入下一阶段前先等三条完成。重跑某个阶段后请更新依赖它的后续阶段。保留各阶段目录和 `donors/`，有些中间结果只含编号。`final/` 内三条 CSV 包含重新计算的每段及累计里程，末行命令逐字节比较公开文件。`bonus.py` 是额外试验，复现本表到 `final` 即止。重排时合并重合坐标，写出结果时恢复各个编号。
