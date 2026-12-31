# 哪些地区有麦当劳公示，地图上却一站也没有？

**补漏版还有 52 个这样的地区，合计 117 行公示。** [麦当劳中国公示目录](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo)在 [2026 年 12 月 26 日快照](../../cn/disclosures.csv)中列出 314 个地区、8,620 行公示。[复核版](../../../data/revised/stops.csv)的 103 个零站地区涉及 340 行。相对复核版，补漏版 v1.9.0 在 148 个地区新增 360 个内地麦当劳编号，其中 51 个地区首次有站。长沙[合并一组重复编号](../dec_pairs/review.csv)，天津[移出推定为已关滨江一店的旧编号](../dec_venues/remove.csv)。另有 4 个旧编号从澳门改归珠海，内地麦当劳合计净增 362 个编号。

**本轮补录集中在已有站点的地区。** 与 v1.8.1 相比，88 个地区新增 237 个麦当劳编号。另有[珠海三处口岸餐厅](../dec_cross/)原来标为澳门，改归内地后坐标和编号不变。此前[珠海拱北一处校位](../dec_gallery_m/)也保留了原编号。两类更正都计入地区变化，均不列为新站。零站地区数与 v1.8.1 相同。此前[空白地区专项复核](../dec_blank/)在 18 个地区补入 20 个麦当劳参考点，让空白地区从 70 个降到 52 个。

[按地区查看](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=notices&scope=empty) · [补漏版表格](fieldcheck.csv) · [新增与移出编号](fieldcheck.json) · [本版汇总](fieldcheck-summary.json) · [复核版表格](revised.csv) · [公示统计方法](../../cn/README.md) · [矩形范围交叉检查](../dec_cnbox/)

| 地区 | 公示行 | 麦当劳旧版 | 麦当劳补漏版 | 地图差 | 肯德基补漏版 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 三明市 | 13 | 0 | 3 | -10 | 3 |
| 绵阳市 | 11 | 0 | 2 | -9 | 1 |
| 鄂尔多斯市 | 11 | 0 | 1 | -10 | 2 |
| 大庆市 | 10 | 0 | 3 | -7 | 0 |
| 泸州市 | 10 | 0 | 2 | -8 | 3 |
| 遵义市 | 10 | 0 | 2 | -8 | 4 |
| 长沙市 | 148 | 27 | 30 | -118 | 42 |
| 北京市 | 675 | 302 | 310 | -365 | 243 |
| 上海市 | 650 | 305 | 319 | -331 | 272 |
| 广州市 | 538 | 276 | 284 | -254 | 177 |
| 深圳市 | 529 | 288 | 306 | -223 | 238 |
| 杭州市 | 273 | 71 | 95 | -178 | 98 |
| 天津市 | 272 | 71 | 77 | -195 | 56 |
| 武汉市 | 245 | 60 | 65 | -180 | 56 |
| 珠海市 | 50 | 21 | 28 | -22 | 15 |
| 百色市 | 5 | 2 | 3 | -2 | 3 |
| 呼和浩特市 | 38 | 7 | 10 | -28 | 6 |
| 苏州市 | 163 | 31 | 38 | -125 | 56 |

**零点只表示这个版本在该范围内没找到编号。** 公示行可能重复，餐厅可能迁址、关店，地图也会重记或漏收。公示的地区分组未必遵循行政边界。差额为地图编号数减公示行数。衡阳、牡丹江、攀枝花的差额均为 +1，其余地区的地图编号数均未超过公示行数。肯德基只统计相同范围内的地图点，未拿麦当劳公示作分母。

## 分区方法与质量

1. 用 [Overture Maps Foundation 的 Divisions](https://docs.overturemaps.org/guides/divisions/) 2026-12-16.0 版。在 `division_area` 中选 `country=CN`、`class=land` 的区域，用 `names.common.zh` 与公示地区名逐字匹配。314 个名称各有唯一有效面，含 4 个 region、299 个 county 和 11 个 localadmin。这些是上游分类，覆盖直辖市、自治州、部分省直辖县市等多种行政层级。雄安新区和保定市各用自己的面。
2. 只取点表中地区码为 CN 的编号。按 WGS84 经度、纬度做点在多边形内测试。只接受严格落入唯一地区且不在任何候选边界线上的点。没有按地址、最近城市或缓冲区填补。公示地区无对应面时计数为空，已有面但没有入选点时为零。同址多个编号分别计数。
3. 复核版 2,986 个内地麦当劳编号中 2,984 个归入这 314 地，3,265 个肯德基编号中 3,249 个归入。补漏版 3,348 个麦当劳编号中 3,346 个归入，3,546 个肯德基编号中 3,529 个归入。两版分别有 16 个和 17 个肯德基编号在所选面外，另各有 2 个麦当劳编号在面外。两版均未遇压线或多重命中。本次新增的[平凉新民肯德基](../dec_sites/review.csv)位于这 314 个地区以外。麦当劳公示目录未列平凉市，故该站计入内地总数，不计入本表分区合计。未归入可能来自公示目录未列的地区，也可能来自海岸线、坐标误差或标签错误。未将这些编号算作城市已知漏店。
4. [矩形核查](../dec_cnbox/)连邻市也纳入。这里按陆地面计数，两种结果应分别看。例如深圳的矩形还圈到香港编号，本表只处理 CN 点。这些数据用于统计，不展示边界地图，也不用于认定行政管辖权。

## 复算

从仓库根目录运行。使用 Python 3.10 以上、NumPy、PyArrow、Shapely 2，首次联网再用 requests。脚本默认离线核对。新机器首次运行时给第一条命令加 `--fetch`，只读取[固定清单](segments.json)内的两份 Parquet 文件页脚和 33 个行组，共 448,303,867 字节。用 `--cache 目录` 指定独立缓存，默认目录为 `~/.cache/one-way-feast/qa/proof16/city`。上游版本可能轮换，离线复算请保留已校验的缓存。

```sh
python3 -B sources/field/dec_city/audit.py
python3 -B sources/field/dec_city/audit.py --stops data/fieldcheck/stops.csv --write
python3 -B sources/field/dec_city/audit.py --stops data/fieldcheck/stops.csv
```

`--write` 仅重建对应版本的分城 CSV、网页 JSON 与汇总。网页中 `city` 为公示地区名，`count` 为麦当劳编号数，`kfc` 为肯德基编号数。`fieldcheck.json` 的 `notes` 含各面内相对复核版新增的麦当劳编号，`removed` 列出按旧版坐标归区的移出编号。坐标或地区码更正导致归属变化时，`incoming` 和 `outgoing` 分别列移入和移出的旧编号。珠海的 4 个移入编号均不计为新站。用地区名与公示表连接。CSV 附 Overture 面编号及 OpenStreetMap 关系版本。汇总含点表、公示表和边界分片清单的 SHA-256。

清单源于 [AWS 公共分片目录](https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/2026-12-16.0/theme=divisions/type=division_area/)。遍历八片的 Parquet 行组统计，保留国家范围含 CN 且最小经纬度的值域与东经 69° 至 138°、北纬 16° 至 55° 相交的候选组，再固定实际命中的行组。每项依次为行组号、起始字节、结束字节（不含）、SHA-256 和匹配地区数。下载按段校验，缓存文件只包含指定范围，不能作为完整全球文件。仓库未收录面几何。

## 来源与许可

行政区域取自 Overture Maps Foundation，原始数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。314 个面的主来源均标注 OpenStreetMap，源版本为 2026-11-09。未采用其他语言的译名和显示规则。这里选择区域、匹配点位并发布汇总，提供方未背书。详见 [Overture 署名页](https://docs.overturemaps.org/attribution/)和[项目数据许可](../../../NOTICE.txt)。
