# 从几条较长的路里，拼出一条更短的路

在原表的 65,843 站上加入[第一批 35 站](../../data/updates/extra.csv)和[第二批 325 站](../../data/records/extra.csv)，得到 66,203 个门店编号。每个编号只访问一次，起终点自由，终点不接回起点。里程按半径 6,371.0088 公里的球面短弧计算。

| 路线 | 站数 | 42 轮基线 km | 组合后再精修 km | 节省 km |
|---|---:|---:|---:|---:|
| 肯德基 | 24,375 | 488,765.25 | 488,563.43 | 201.81 |
| 麦当劳 | 41,828 | 546,539.36 | 546,410.88 | 128.48 |
| 联合 | 66,203 | 667,107.52 | 666,763.40 | 344.12 |

节省值先相减再四舍五入。这里的三条组合路线作为下一步[跨品牌重排](TRANSFER.md)的输入，最终联合路线还能缩短到 **662,550.64 公里**。

## 两条不够短的路线，怎么一起变好？

肯德基的第一条备选路线长 489,256.19 公里，比基线多绕约 491 公里。只合并这两条路线，就得到了 488,721.67 公里，比基线少 43.57 公里。

1. 首尾接到同一个虚拟点，两条虚拟边的距离为零。固定两条路线共有的无向边，忽略行走方向。其余边只要相接，就放在同一组。每一组可以整组沿用原方案，也能换成备选方案。这样每个点仍有两个邻点。
2. 两个邻点还不足以保证走完所有站。行程可能会断成多个环。把保留的连续段各缩成一条链。沿着原路线读出改动组的出场顺序。如果某个连续区间包含了区间内各组的全部出场，这段就只有两个出口。可把区间单独拿出来求解，因为最终必须从一个出口经过全部内部站点走到另一个出口，再跟外面接通。
3. 每块先挑各组较短的走法。如果已经连成一圈就直接采用。如果分成多个环，要接回其中任何一个环，都得更改至少一个同时触及环内外的组。选可更改组数最少的环，按付出的额外里程从小到大尝试。已经付出的里程超过当前最好方案，就可以停掉这条分支。
4. 每个分块最多访问 50,000 个搜索状态，未找到更好组合时保留父方案中较短的选择。逐条引入备选路线，最后再做一次局部重排、成组换边及全区间反转检查。备选顺序和分组会限制能看到的解，整套算法不保证全局最优。

## 重建

在仓库根目录安装 [Python 依赖](../../requirements.txt)，再运行下面的命令。第一步从同一张补站表开始，把尚未出现的 325 个站点（单品牌只取相应部分）按记录次序插入，接着做 [42 轮重排](RELAY.md)。如已有相同输入下的完整基线，可复用相应的 CSV，直接运行第二步。

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p .local/baseline .local/joined
c++ -O3 -std=c++17 -DFEAST_RELAY solver/path/search.cpp -o .local/baseline/search
for b in kfc mcd both; do
  python3 solver/path/relay.py --mode record --engine .local/baseline/search \
    --input data/stores.csv --extra data/updates/extra.csv --extra data/records/extra.csv \
    --brand "$b" --route "data/updates/$b.csv" --output ".local/baseline/$b.csv"
  python3 solver/path/portfolio.py --engine .local/baseline/search \
    --input data/stores.csv --extra data/updates/extra.csv --extra data/records/extra.csv \
    --brand "$b" --route "data/updates/$b.csv" --baseline ".local/baseline/$b.csv" \
    --output ".local/joined/$b.csv"
done
python3 solver/path/audit_relay.py --folder .local/joined \
  --extra data/updates/extra.csv --extra data/records/extra.csv
python3 solver/path/test_portfolio.py
```

`portfolio.py` 依次生成五条备选路线，均从 `--route` 指定的次序开始。前三条使用 `wide` 模式，随机种子依次是 49、50、51，各三轮。第四条用 48 做五轮 `wide`。第五条用 47 依次做 `resume`、`braid`、`wide` 各三轮，每步都重置种子为 47。按以上顺序合并后，以 52 为种子做一轮 `resume` 再重置成 52 做两轮 `braid`。三个品牌选择共用相同参数。各阶段从上一张 CSV 读取时只使用门店编号和次序。

`test_portfolio.py` 使用 442 组小型随机案例，在独立构造的无向图上枚举可行的整组替换，与分块搜索比对。实际路线用 `audit_relay.py` 复核全部编号、距离区间、几何相交、重叠与单次反转。此处仅继承影片原表的下界。最终路线另用[区域证书](../bound/REGIONS.md)复核。不同系统的标准库洗牌、排序和浮点实现可能影响具体搜索序列。复现环境与 [RELAY.md](RELAY.md) 相同。
