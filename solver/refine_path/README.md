# 重新接起长距离路段

三份结果都在[复核版点集](../../data/revised/)上搜索。先用[起始路线构造器](../revised_path/)吸收增删站和坐标变化，再在相同点集上寻找更短的单程路线。终点自由，首尾不相接。

## 局部重接

[run.py](run.py) 先验证起始文件里的所有编号。相同坐标的不同编号在搜索时成组移动，写入结果时逐个展开。同址不代表同一间店。长距离边的球面中点用来选取互相重叠的邻域，减少把太平洋两侧割裂的问题。

[region.py](region.py) 暂时断开邻域中的一批连接，保留每段内部的门店与顺序，允许整段掉头。把开放路线的两端接到一座零成本虚拟站，作为选择首末站的辅助变量。程序用候选边建立端点分配问题，逐轮排除子环，并尝试奇集合约束与有限次整数搜索。只接受能还原成一条路线、总长确有下降的方案。重新计算端点次序后进入下一个邻域。

不同邻域的边会重叠。上一步有时已经反转或换掉了这一步的目标边，程序先重新定位两端，在原连接消失时把两个端点都纳入候选。每轮独立比较所有改进量之和与整条路线的实际差值。最终再调用已有的 C++ 搜索器和[路线核验程序](../revised_path/audit.py)。

## 复现和进一步搜索

从仓库根目录执行，先安装[数值计算依赖](../../requirements.txt)和 C++ 编译器。输出目录须为空。`--scales` 指每轮先取多少条长边，再拆成小邻域。末尾加 `0` 会覆盖全部边，耗时相应增加。省略 `--brand` 时依次处理三条路线。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
work=$(mktemp -d)
python3 -B solver/revised_path/run.py --changes data/revised --output "$work/initial"
python3 -B solver/refine_path/run.py --changes data/revised --source "$work/initial" \
  --output "$work/shorter" --scales 92 360 1400 5600
python3 -B solver/revised_path/run.py --changes data/revised --output "$work/shorter" --verify
python3 -B solver/refine_bound/refine.py --changes data/revised --routes "$work/shorter" \
  --verify data/revised/bounds
```

[pool.py](pool.py) 还可从多个不同初解提取有希望的连接，再拼入当前最好的顺序。它与 `run.py` 共享 `--changes`、`--source`、`--output` 和 `--brand`。可用 `--trials 0 1 2` 指定候选批次。小规模测试含全排列对照、反子午线、同址、候选编号不匹配和子环。

```sh
python3 -m pytest -q solver/refine_path
```

这里的搜索限制了候选边、邻域和整数搜索节点数。不同求解器和编译器可能得到不同的可行顺序。公开结果的质量上限来自[独立的全图下界](../refine_bound/)，不依赖是否能重新搜到相同顺序。
