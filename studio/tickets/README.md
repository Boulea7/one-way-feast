# 三张双面路线票

[下载 A4 版](../../docs/one-way-feast-tickets.pdf) · [打开互动路线票](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=postcard)

**横向 A4，实际大小，双面短边翻转。** 先印一份，让两张纸面上的同号票重合，再沿角标裁切。单张票约 87.8 × 109.8 毫米。长边翻转会将左右两张票配错。二维码和 PDF 里的链接需要联网，票面的地图可以离线阅读。

正面从左至右是联合、麦当劳、肯德基三条预设路线，背面按相反顺序排版。正面的二维码和整张票都能打开对应版本。点背面的跨海地图可以在三维地球上看到这一段。网页中「地球另一面」旋转的是单张 PNG 的取景方向。

| 票 | 相邻两站 | 第几站到第几站 | 大圆距离 |
| --- | --- | ---: | ---: |
| 01 · 两家一起 | [Pāhoa 至 Arue](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=both&view=leg) | 87 → 88 | 4,159.88 公里 |
| 02 · 麦当劳 | [Porto Seguro 至 Vredenburg](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=mcd&view=leg) | 41,568 → 41,569 | 5,973.32 公里 |
| 03 · 肯德基 | [Hilo 至 Eureka](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=kfc&view=leg) | 15 → 16 | 3,747.08 公里 |

## 读图和复算

- 正面使用[网页导出的三张图](../../report/cards/)。每天三站的年数按总站数除以 3 和 365.2425 计算，未计入交通、停业或等待时间。少走的里程等于两条单品牌预设路线之和减去联合预设路线的长度。
- 背面的起讫点取自[补漏版门店表](../../data/fieldcheck/stops.csv)，按[三条路线的汇总数据](../../data/fieldcheck/summary.json)逐个校验。图线按半径 6,371.0088 公里的球面插值，再作墨卡托投影。格线间隔 10°，比例尺仅在标尺所在纬度适用。岛屿和海岸有简化。跨海弧线只表示球面距离。
- 最优差距上限对应这一版的固定坐标和自由端点。详见[里程和下界验证](../../data/fieldcheck/)。实际营业、入口和交通另需核查。请结合[覆盖情况](../../report/coverage.md)阅读。

## 生成与验收

在仓库根目录运行。使用 Python 3.13、Node、npm 和 Poppler 的 `pdftoppm`。第一次生成会下载并核对 Noto Sans SC 和 Natural Earth 陆地面数据的 SHA-256，后续可离线复用。可用 `--cache` 指向另一套同结构缓存。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r studio/book/requirements.txt
npm --prefix web ci
.venv/bin/python studio/tickets/sheet.py
.venv/bin/python studio/tickets/check.py .local/tickets/output/pdf/one-way-feast-tickets.pdf
pdftoppm -png -r 120 .local/tickets/output/pdf/one-way-feast-tickets.pdf .local/tickets/tmp/pdfs/proof
```

生成器核验实际坐标间距、字体字形和页数。检查器读取成品，用三份行程表复算节省里程和最长段站号，核对 A4 尺寸、票面点击范围、目标版本与双面位置，按 200、240、300 dpi 渲染三张票并解码二维码。以上是数字校样，打印机实际套准可能有偏差。

图表数据含 © OpenStreetMap contributors，数据库按 ODbL 1.0 共享，见[完整来源与许可](../../NOTICE.txt)。陆地来自 [Natural Earth 1:10m](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/)。嵌入字体为 Noto Sans SC、DM Sans、Barlow Condensed 与 IBM Plex Mono 的开放字体子集，[许可随网页提供](../../docs/web-licenses.txt)。
