# 修订站点的完整图距离下界

每个编号恰好访问一次，任选起终点，末站不返回起点。两站间按半径 6,371.0088 千米的球面短弧计费。程序把撤回、纠正和补入的站点合在同一张图上，分别计算肯德基、麦当劳和联合问题。三份证书各自适用于同一批站点的任意访问顺序。

## 独立复算

在仓库根目录执行。变更目录与[修订版工具](../revised_dual/)相同，可包含撤回编号表 `remove.csv` 和增补表 `extra.csv`。路线目录放 `kfc.csv`、`mcd.csv` 和 `both.csv`，每份至少有 `seq,id` 两列。证书目录放三个同名 JSON 文件。按实际位置修改下面的目录变量。

```sh
edition=data/revised
routes="$edition"
proof="$edition/bounds"
python3 -B solver/refine_bound/refine.py --changes "$edition" --verify "$proof" --routes "$routes"
python3 -B solver/refine_bound/test_refine.py
```

复算只需 Python 3.10+ 标准库及支持 `__int128` 的 C++17 编译器。没有 HiGHS 时跳过小图搜索测试。只查一份可加 `--brand kfc`、`--brand mcd` 或 `--brand both`。只查下界时省略 `--routes`。更换路线后重跑同一条复算命令即可。核验全程不运行搜索器，也不读取用于初始化的旧区域证书。

### 编号与证书

1. 从 [stores.csv](../../data/stores.csv)、[首批增补](../../data/updates/extra.csv)和[第二批增补](../../data/records/extra.csv)读取已知站点。先按 `remove.csv` 撤回，再按 `extra.csv` 补入。重复编号、未知撤回和未知品牌会报错。
2. 按品牌筛选。底表中撤回后又补回的同编号站点，若仍在本问题范围内，就把新记录放在旧位置。删除其他撤回行。剩余的历史增补和本次增补按原表顺序追加。内部编号从零开始，跟路线访问顺序无关。
3. 摘要按筛选后的 `id,brand,lat,lon` 四列计算，保留原十进制字符串，以 UTF-8、LF 换行和标准 CSV 引号编码。点表摘要、品牌、站数、价格、树边及全部约束随[完整 v3 证书](../bound/LOCAL.md)一起验证。修改坐标、编号或表序可能改变摘要。
4. [local.py](../bound/local.py) 重新投影，调用 [check.cpp](../bound/check.cpp) 的整数核验器。核验器检查梳状割的集合关系、每个局部约束中各组的互斥性，并用子集动态规划重新计算最大路径得分。它按候选树边的修正权重递增合并连通分量，每对点在且仅在一次合并中位于两侧。逐对确认无法用更便宜的边替换树路径中最重的边，再计入连向两间不同门店的最便宜虚拟边。下界以整数厘米计，数值必须与证书相同。

### 差距和节省比例

程序检查站号从 1 递增、所有编号恰好出现一次。读取路线的同一份字节计算 SHA-256 和里程，忽略展示用的距离列。逐段采用 [audit.py](../../tools/audit.py) 的整数投影和保守弧长。对接近或超过 90° 的长弧，用向上舍入的半圆周长减去到对跖点的弧长下界，因而也能处理任意重排产生的长边。

令每条路线的证书下界为 `L`，当前访问顺序的长度上界为 `U`。该路线相对未知最短路的差距至多是 `U/L − 1`，报告百分比向上取整到 0.01 个百分点。三条路线的最短长度分别记为 `K`、`M`、`B`。联合路线相对分开走的最优节省比例 `1 − B/(K+M)`，下端采用联合上界及两条单品牌下界，上端反过来，向外取整。这个区间仅适用于给定站点和距离模型。

## 重新搜索

另需[搜索依赖](../bound/find/requirements.txt)。建议在安装这些依赖的虚拟环境中运行，单线程，先后处理三个问题。输出文件若已存在会报错。下面先做一轮完整图重定价，再从通过复核的证书出发加入新的区域和局部约束。

```sh
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
work="$HOME/.cache/one-way-feast/refine-example"
mkdir -p "$work"
nice -n 19 .venv/bin/python -B solver/refine_bound/refine.py \
  --changes "$edition" --routes "$routes" --rounds 0 --write "$work/first" > "$work/first.json"
nice -n 19 .venv/bin/python -B solver/refine_bound/refine.py \
  --changes "$edition" --routes "$routes" --seed "$work/first" --rounds 6 \
  --write "$work/next" > "$work/next.json"
nice -n 19 .venv/bin/python -B solver/refine_bound/refine.py \
  --changes "$edition" --routes "$routes" --verify "$work/next" | diff -u "$work/next.json" -
```

第一次搜索从[区域证书](../bound/REGIONS.md)投影到剩余的底表站点，沿用[撤回时的约束修复](../revised_dual/)。新站先继承一个邻近站的价格，尝试并入其点组。原约束只提供初值。完整图最小生成树的合并次序给出用于线性规划的嵌套点簇。候选边保留一条可行路径，另收集接近树路径最大修正权重的边。使用 `--seed` 时，先独立复核所给完整证书，仅在下界严格提高且复核通过后采用新解。

线性规划要求每个站点和虚拟点的度为二，保留原有梳状割和局部路径约束。设点簇 `S` 的余量为 `|S|−1−x(E(S))`，每次合并两子簇时，连接两侧的边值之和加父簇余量，等于一加两子簇余量。非负余量排除簇内环。每轮在分数解上找[区域梳状割及子回路约束](../bound/REGIONS.md)，并在多种直径的点簇上用至多 13 组的窗口找局部路径不等式。轮流使用原合并树和按当前高权短边收缩的树。临时树的每个入选点簇都展开成实际站点编号，保证以后改变树时仍可使用该约束。

搜索反复扫描完整图，补入有望降低受限规划目标的边。最终只使用取整后的价格、约束和重建的最小生成树。浮点规划的目标值、候选边覆盖程度、轮数、内存阈值及定价容差都只影响找得到多强的候选。不同平台复搜可能产生不同结果，报告数值以固定证书的独立复算为准。
