# 冰岛八站，为什么先去稍远的那家？

从 Selfoss 出发，沿途吃遍冰岛的肯德基，最后停在西边的 Keflavík 店。**七段合计 94.23 公里，反向走也一样短。** 这是对八个固定坐标、起终点任选、每站恰去一次、按球面短弧计程的穷举结果。开车得另看[路网](roads.md)。

可以先玩一局[冰岛八站挑战](https://boulea7.github.io/one-way-feast/?view=game)。走到第三站 B，试试接下来先选 G 还是 H。

## 换成街道，先走哪条路？

[街道路网实验](../solver/iceland/)以各门店附近的街道节点为接入点。允许重走时 122.012 公里。若每条无向路段至多走一次，起点从 F 换到 A，只增 39.158 米。若连路口也不能重复，起点回到 F，多走 106.035 米。三者都在同一截取的路网和转向模型上求得。[独立复算](../solver/iceland/INDEPENDENT.md)

## 路线中间的一次交换

从 B 去 G 只要 5.19 公里，去 H 却要 5.78 公里。先去 G 看起来更划算，但走完这两站，还得往南去 E。

| 走法 | 第一段 | 第二段 | 第三段 | 全程八站 |
|---|---:|---:|---:|---:|
| B → G → H → E | 5.19 | 2.12 | 5.71 | 95.72 公里 |
| B → H → G → E | 5.78 | 2.12 | 3.63 | **94.23 公里** |

第二种走法在第一段多走约 590 米，却能在第三段少走约 2,080 米。两种走法的其余四段完全相同。把所有起点、终点和中间顺序都试过，发现它们恰好是第二名和第一名。

| 站序 | 挑战字母 | 对应分店或街道 | 从上一站到此的公里数 |
|---:|:---:|---|---:|
| 1 | A | Selfoss · Austurvegur | 起点 |
| 2 | D | Mosfellsbær · Háholt | 42.80 |
| 3 | B | Grafarholt · Þjóðhildarstígur | 5.11 |
| 4 | H | Reykjavík · Sundagarðar | 5.78 |
| 5 | G | Reykjavík · Faxafen | 2.12 |
| 6 | E | Kópavogur · Bæjarlind | 3.63 |
| 7 | C | Hafnarfjörður · Hjallahraun | 3.78 |
| 8 | F | Keflavík 店 · Krossmói，地址在 Njarðvík | 31.02 |

表中各段分别四舍五入，全程用未取整的距离相加。

## 门牌有出入，答案会变吗？

[冰岛肯德基的介绍](https://www.kfc.is/about_us)列出首都地区六家、Reykjanesbær 一家、Selfoss 一家。按城市和街道比对，[品牌门店目录](https://www.kfc.is/locator)的八家都能在[地图样本](../data/stores.csv)中找到对应点。核对日期为 2026 年 12 月 19 日。样本没有逐店确认入口或营业状态。

最显眼的出入在 D。官网列 Háholt 14，OpenStreetMap 和 Foursquare 写 9，Overture 写 14。这三个点离选定坐标都不到 11 米。E 和 H 也有门牌尾字母差异，官网分别写 18 和 2，样本写 18a 和 2b。

**即使八家店都换用各自其他来源的坐标，最短顺序仍然相同。** 从[归组表](../data/lineage.csv.gz)追到[原始点位](../data/inputs/world.csv.gz)，八组共 26 条记录，每条与所属样本点相距都不到 24 米。按三角不等式，一段两端各移动 24 米，距离最多变化 48 米。七段合起来最多变化 336 米。就算最短路线变长、竞争路线同时变短，差距最多缩小 672 米，仍小于原先约 1,492 米的领先距离。这个检验只覆盖已归组的坐标，不能排除各来源一起标错或漏店。

## 怎么复算

首站有八种选择，下一站剩七种，依次相乘得到 8! = 40,320 种顺序。按半径 6,371.0088 公里的球体计算每对门店的短弧长，再对每种顺序加总七段。最短值只出现两次，正好互为反向。全部顺序的中位数为 177.49 公里，最长为 215.17 公里。

在仓库根目录用 Python 3.10 或更新版本运行以下命令。结果写入临时目录，可与[已发布的结果](../data/iceland.json)对照。字母 A 至 H 依次对应 `nodes` 数组的八个编号。

```sh
work=$(mktemp -d)
cp data/stores.csv "$work/"
python3 tools/iceland.py --folder "$work"
diff -u data/iceland.json "$work/iceland.json"
```

不同平台的三角函数可能有末位差别。下面这段可独立核对 24 米这个上限，直接从两份坐标计算距离。

```sh
python3 -B - <<'PYTHON'
import csv, gzip, json
from tools.iceland import km

ids = json.load(open("data/iceland.json"))["nodes"]
stores = {s["id"]: s for s in csv.DictReader(open("data/stores.csv", encoding="utf-8"))
          if s["id"] in ids}
with gzip.open("data/lineage.csv.gz", "rt", encoding="utf-8") as f:
    groups = {(r["source"], r["source_id"]): r["id"]
              for r in csv.DictReader(f) if r["id"] in ids}
offsets = []
with gzip.open("data/inputs/world.csv.gz", "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        key = r["source"], r["source_id"]
        if key in groups:
            offsets.append(km(r, stores[groups[key]]) * 1000)
print(len(offsets), round(max(offsets), 2))  # 26 23.21
PYTHON
```

[穷举程序](../tools/iceland.py)只处理这八站。把冰岛放回全球行程，前后可能还要接别国门店，最佳进出点也可能改变。全球三条路线的质量要靠各自的[距离下界](../data/bounds/)来衡量。

点位含 © OpenStreetMap contributors 数据，衍生数据库按 ODbL 1.0 发布。详见[完整来源与许可](../NOTICE.txt)。
