# 多加一家店，要绕多远？

[在地球上看补站版](https://boulea7.github.io/one-way-feast/?edition=plus) · [逐家查证据](https://boulea7.github.io/one-way-feast/?view=updates) · [移动巴西商场中的坐标](https://boulea7.github.io/one-way-feast/?view=rio)

2026 年 12 月 26 日的补站版在[影片底表](../stores.csv)之外再加入 [35 条有独立佐证的坐标](extra.csv)。这是一批可复核的补充，仍然有漏店、关店和误定位的风险。影片底表、原路线和证明保持原样，方便逐镜复现。

| 访问范围 | 补站后 | 完整路线（公里） | 多走（公里） | 比允许全部重排的最短路至多长 |
|---|---:|---:|---:|---:|
| [只吃肯德基](kfc.csv) | 24,159 站 | 486,775.228 | 569.953 | 1.40% |
| [只吃麦当劳](mcd.csv) | 41,719 站 | 547,125.263 | 11.567 | 1.72% |
| [两家一起吃](both.csv) | 65,878 站 | 665,857.846 | 50.605 | 1.74% |

三份 CSV 都是从首站到末站的完整顺序。用 `id` 连到 [stores.csv](../stores.csv)，前缀为 `add-` 的新站改查 [extra.csv](extra.csv)。`seq` 从 1 起，`leg_km` 是从上一站到此站的球面距离，`total_km` 是累计里程。每条路线均已检查门店编号恰好出现一次，球面短弧没有检测到内部交叉或正长度重叠。实际交通与进店条件未验证。

## 这次能证明什么

已印好一张行程表，怎样把新店塞进来，才能多走最少的路？我们允许把新店放在最前、最后或两个旧站之间，也允许连续经过多家新店。唯一的限制是旧站的相对顺序不变。

给定本次坐标、球面距离和这个限制，三批插入各自有**唯一的最短方案**。[分组求解器](../../solver/insert/)对可能共用间隙的点联合定价和枚举，以整数区间把解与所有替代方案分开。联合路线的最小增量约 50.605109 公里，任何不同的插法至少增加 50.612125 公里。两数只差约 7 米，现场定位误差可能更大。

若允许任意重排，最优解仍未知。任何补站版路线都可以删去新站，靠球面三角不等式直接连接余下的点，得到一条不更长的影片版可行路线。于是[影片版下界](../summary.json)仍然适用。表格最后一列按 `补站里程 ÷ 对应下界 − 1` 向上取整到 0.01 个百分点。

## 门店从哪里来

| 地区 | 新增 | 单品牌多走 | 联合多走 | 如何核对 |
|---|---:|---:|---:|---|
| 巴西 | 23 家肯德基 | 405.638 公里 | 1.918 公里 | [活动名单、商场目录、餐厅点和商场范围](../../sources/br/) |
| 韩国 | 10 家肯德基 | 164.315 公里 | 37.625 公里 | [商铺登记及同址招聘](../../sources/semas/review.md) |
| 英国 | 1 家麦当劳 | 11.023 公里 | 11.044 公里 | [品牌店页、卫生登记及独立餐厅坐标](../../sources/fsa/review.md) |
| 日本 | 1 家麦当劳 | 0.544 公里 | 0.018 公里 | [大阪市许可、迁址店页及国土交通省街区代表点](../../sources/jp/) |

[detours.csv](detours.csv) 把每段旧路和取代它的新路列在一起。同一间隙中一连插入多站时，整组只能计算一次。`first_seq` 和 `last_seq` 含两端新站，`added_ids` 按访问次序以 `|` 分隔。`before_km` 和 `after_km` 是整段替换前后的长度，`extra_km` 是差值，显示值独立四舍五入。表中每组都属于单一国家。

## 为什么 23 家肯德基只多走 1.92 公里？

把另外三国的新增点全部拿掉，只给两条全球路线分别补上巴西的 23 家肯德基。独立求解后，两条线的巴西部分都没有改变。只吃肯德基时，23 点进入了 18 个间隙。两家一起吃时，它们分布在 23 个间隙里，其中 22 个夹在两家麦当劳之间，另一个从麦当劳连到肯德基。

以圣若泽杜里奥普雷图的 Shopping Iguatemi 为例。[商场列出了肯德基](https://iguatemi.com.br/saojosedoriopreto/lojas-e-alimentacao/kfc)，[麦当劳也列出了 ISJ 店](https://www.mcdonalds.com.br/restaurantes/sao-jose-do-rio-preto/shopping-iguatemi-rio-preto-isj-isj)。两份坐标相距 7.91 米。新站为 `add-4c420435bb36e`。

* [只吃肯德基的第 3,767 站](https://boulea7.github.io/one-way-feast/?view=stop&edition=plus&stop=add-4c420435bb36e&route=kfc)。Uberlândia 到 Ribeirão Preto 原为 257.983 公里。经这家店后，两段分别为 248.872 和 170.792 公里，多走约 **161.681 公里**。
* [联合路线的第 62,635 站](https://boulea7.github.io/one-way-feast/?view=stop&edition=plus&stop=add-4c420435bb36e)。上一站正好是同一座商场的麦当劳，下一站在 Catanduva。按公开坐标算，0.007913 + 55.111336 − 55.110628 公里，净增加约 **8.62 米**。

站号指完整补站版。测算使用餐厅参考点，无法据此判断真实店门距离。只把肯德基点向西移动 60 米，仍在[同一商场面内](https://www.openstreetmap.org/way/529263041)。重新优化 23 个新增点之后，最省路的插入位置从商场麦当劳之后变成之前，巴西总增量从 1.918127 公里变成 **2.008685 公里**。这是[假设试验](iguatemi.json)，没有修改实际记录。

## 从头核对

在仓库根目录安装 [Python 依赖](../../requirements.txt) 并准备 C++17 编译器。以下命令只做检查。任一命令加 `--write` 可重建对应文件。

```sh
python tools/update_routes.py
python tools/detours.py
python tools/iguatemi.py
```

[plan.json](plan.json) 含原路线和输出的 SHA-256、证据、插入索引、几何检查与证明区间。`extra.csv` 中 `source_id` 只在对应 `source` 内唯一。完整许可和署名见 [NOTICE.txt](../../NOTICE.txt)，含 © OpenStreetMap contributors。
