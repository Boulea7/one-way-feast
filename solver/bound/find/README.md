# 重新找局部路径下界

只需核验证书时，请走[独立核验入口](../LOCAL.md)。下列程序用于重新搜索候选，耗时明显更长。它读取现有 v2 证书和门店表，不读取任何已有路线或 v3 证书。

实验使用 macOS、Apple Silicon、Python 3.13 和支持 `__int128` 的 Clang。先在空白环境安装这个目录的依赖。每次给程序一个尚不存在的新工作目录。每个品牌单独运行。

```sh
python3 -m pip install -r solver/bound/find/requirements.txt
python3 solver/bound/find/run.py kfc .local/candidate-kfc
python3 solver/bound/find/run.py mcd .local/candidate-mcd
python3 solver/bound/find/run.py both .local/candidate-both
```

成功后检查新目录的 `candidate.json`。脚本会用标准核验器复算它。CPU 上单线程运行，保留逐轮中间解和基文件，不覆盖已发布的证明。浮点选基、编译器和内存条件可能影响求解过程，结果不承诺逐字节重现。

1. `alpha.cpp` 在原 v2 证书的价格下建立完整图生成树。对每个点，保留最接近其树路径最大权重的若干条边。
2. `lp.py` 将之前的树按权重依次合并，构造每个点度数等于二、每个树簇内无环、每个原始梳状割成立的受限线性规划。变量包含真实边、虚拟边和非负余量。把既有价格移入目标，减少数值跨度。
3. `separate.cpp` 使用局部窗口。在窗口中求若干线性森林的最小权重覆盖，使每条边都获得至少等于当前分数解的覆盖量。若权重之和超过一，尝试把覆盖对偶转为小整数边分数。分离器会跳过过于复杂的窗口。其选择与停止条件只影响找到的候选。
4. `forest.py` 维护候选边和新行。`price.cpp` 在所有原始点对上寻找需要补回的边，还会单独检查虚拟边。它在整数价格下反复重建候选树，并在每次合并时找出可能更便宜的跨簇边。
5. `compact.py` 去掉零奖励及未使用点簇。`local.py` 在不了解线性规划和候选边的情况下，重新检查每组互斥性、局部得分上限、全部边和声明的总数。只有通过这一步的整数证书才能用来报告下界。
