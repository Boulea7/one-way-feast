# All The Places 门店证据

[All The Places](https://www.alltheplaces.xyz/) 将下载数据按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 发布。这里用的是它已发布的公开档案，未另行抓取品牌官网。原始记录格式、字段含义和标识符稳定性见[上游说明](https://github.com/alltheplaces/alltheplaces/blob/master/DATA_FORMAT.md)。

| 样本 | 麦当劳 | 肯德基 | 合计 |
| --- | ---: | ---: | ---: |
| 有坐标的候选记录 | 34,114 | 14,828 | 48,942 |
| 缺少坐标，单列待核 | 504 | 479 | 983 |

表中按 ATP 记录 ID 计数，尚未跨来源合并。有坐标的记录涉及 71 个国家或地区代码，其中 46,765 条有地址，43,068 条有可保留的来源参考编号。门店状态、地址及坐标均有误差。同品牌同坐标的记录比唯一点位多 66 条，部分位于机场、商场等多柜台场所。

## 时间和范围

- 主档是 [2026-12-05 周次 ZIP](https://alltheplaces-data.openaddresses.io/runs/2026-12-05-13-32-33/output.zip)，大小 3,229,951,148 字节。目标数据采集于 12 月 6–7 日，共得到 45,716 条有坐标的候选。主档 SHA-256 为 `afab4e17b73d5de0ad74d741aa469aebafdee6809c77a4f954a7cadbda0e3c59`。
- [该周运行统计](https://alltheplaces-data.openaddresses.io/runs/2026-12-05-13-32-33/stats/_results.json)显示若干采集程序报错或返回零条。美国麦当劳的文件缺少集合尾部，脚本按行解析出 12,595 条完整记录。根据[历史版本索引](https://data.alltheplaces.xyz/runs/history.json)选取 11 月 28、21、14 日三期的 13 个文件，从新到旧补充 3,226 条有坐标的记录。每个文件的版本、采集程序名、解压后字节数和 SHA-256 见 [members.txt](members.txt)。
- `updated` 取采集程序的日期，跨度为 2026-11-16 至 2026-12-07。它不能证明当天仍营业。较早档案可能包含已关闭的店。新档出现过的 ID 优先，包含在新档已被排除的 ID。
- 未定位的记录主要来自印度尼西亚肯德基（477 条）、南非麦当劳（413 条）和摩洛哥麦当劳（88 条）。保留名称和可用地址，不根据城市中心点补坐标。不同来源的未定位记录可能与已知点位重合。

## 筛选

品牌使用 `brand:wikidata` 的 Q38076、Q12061542 和 Q524757。全档检查额外找到了美国加盟商 `kbp_foods_us`。与美国 KFC 档案对照，同邮编且街道首个数字一致，或相距不到约 200 米的加盟商记录视为重叠，包括已关店记录。此规则可能误合并邻店。固定版本仅留下 7 个未匹配的加盟商编号。

排除了 6,791 条品牌标记为 McCafé 的记录、2,110 条拉美甜品或附属柜台、301 条停业或尚未开业标记、75 条测试门店、配送厨房及明显坐标错误等记录。规则仅覆盖可明确识别的部分。有 3 条品牌标为麦当劳、分店名含 McCafe 或 McCafé 的记录，保留在此来源的候选表中。原始 ATP `id` 用作 `source_id`，可能随采集方式变化。`ref` 只保留格式受限的来源编号，不保证全球唯一。仅提取门店识别和定位所需字段，不输出联系方式或来源请求链接。

## 复现

从项目根目录执行，需 Python 3.11 及以上和 curl。建议把输出目录设在仓库外。历史档案通过 HTTP Range 分段读取，按 ZIP 校验和及已固定的 SHA-256 核对。

```sh
D="$(mktemp -d)"
curl -fL --retry 3 -o "$D/output.zip" \
  https://alltheplaces-data.openaddresses.io/runs/2026-12-05-13-32-33/output.zip
python3 sources/atp/recover.py "$D/prior"
python3 sources/atp/collect.py "$D/output.zip" "$D/candidates.csv" \
  --prior "$D/prior" --unlocated "$D/unlocated.csv"
```

加 `--scan-all` 可重新逐个检查其他采集程序的品牌标识。常规模式直接读取该版已确认的采集程序。复现结果可核对以下 SHA-256。

```text
6b4cd2fb8cb15ccf5b3e97d3ff1e026fc0b0ce98d1b643764e78f43954f20554  candidates.csv
28d54455394c3d74371e472d173648ff6ee70f456ec336d6126f6eb61a855cdf  unlocated.csv
```
