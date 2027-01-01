# 麦咖啡活动名单与麦当劳餐厅公示

[麦当劳中国 2026 年 1 月 1 日的活动页](https://www.mcdonalds.com.cn/page/20260102-McCafe/)附有三张指定门店表。按店名、地址和城市三项完全相同合并，**1,896 行得到 1,601 组，涉及 70 个城市**。组号只标识这批历史记录。活动资格和同名公示均不能证明门店仍营业、地址未变或坐标准确。本表不增删路线站点。

| 表号 `batch` | 原附件 | 页数 | 数据行 | 与前表均不重复 |
| --- | --- | ---: | ---: | ---: |
| 0 | [双杯](https://officiaweb-afd.mcdonalds.com.cn/public/upload/attachment/2025/12/202512301843174628.pdf) | 53 | 1,600 | 1,600 |
| 1 | [四杯](https://officiaweb-afd.mcdonalds.com.cn/public/upload/attachment/2025/12/202512301421411085.pdf) | 10 | 288 | 0 |
| 2 | [伴手礼](https://officiaweb-afd.mcdonalds.com.cn/public/upload/attachment/2025/12/202512301422581336.pdf) | 1 | 8 | 1 |

仅表 0 有 1,312 组，恰在表 0、1 有 281 组，三表共有 7 组。按首次出现顺序分配 `group`。表 0 的组号等于数据行号，表 2 的第 2 条数据是第 1,601 组。

## 查公示与原行

[index.csv](index.csv) 保留全部原行。`n` 为附件内从 1 起算的数据序号，`page`、`row` 是从 1 起算的页码和页内格行，首页表头占第 1 行。`name_lines`、`address_lines` 记录单元格内的排版行数。按阅读顺序拼接词框，去排版空白，保留原大小写、标点和括注。`name_sha256` 和 `address_sha256` 分别为拼接文本的 UTF-8 SHA-256，`city` 沿用原表。

`query_sha256` 只在店名之前加“麦当劳”再计算。按相同城市和查询摘要查[品牌公示快照](../../cn/notice-lookup.csv)。1,522 组各自命中一行，不同组未共用公示。`notice_page`、`notice_row` 是公示页码和页内序号，均从 1 起算。`link_codes` 为该行证照链接所含不同数字目录名的数量，不能当店号。

| `status` | 组数 | 解释 |
| --- | ---: | --- |
| `linked` | 1,466 | 单一目录，保留名称关联 |
| `link_conflict` | 56 | 同行出现两个目录，保留公示位置待核，不能拆成两店 |
| `unmatched` | 79 | 未命中，公示位置留空，不能据此判断漏店或关店 |

[cities.csv](cities.csv) 按组分城市统计。杭州 46 组中有 32 组未命中。[summary.json](summary.json) 列出附件摘要、交集和分表统计，`batches` 按原行计数。

## 离线复验

在仓库根目录运行第一条即可用 Python 3.10+ 标准库校验索引和公示快照摘要，重建分组、关联与汇总。只有第二条会读取原文，需另备 Poppler 的 `pdftotext` 和 `pypdf`（实测 26.12.0、7.4.2）。将上述三份原附件以原文件名或 `coffee0.pdf` 至 `coffee2.pdf` 放在 `snapshots`。脚本不联网。

```sh
python3 -B sources/field/dec_coffee/audit.py
python3 -B sources/field/dec_coffee/audit.py --pdf-dir snapshots
```

完整复核按 PDF 边框和词框中心归格，再用另一解析器核对整页非空白字符顺序，逐字节比较三份输出。113 个店名、371 个地址在格内换行。例如表 0 第 17 页第 15 格行的“地”和“铁A出口”跨行，和表 1 第 7 页第 12 格行同属第 508 组。第 308、310 组去括注后会重名，原名可分别定位福州市公示第 7 页第 4 行和第 1 页第 1 行。[公路核验](../../cnroad/audit.py)中的去括注和“分店”改“餐厅”规则在这次复算中没有新增同城命中。
