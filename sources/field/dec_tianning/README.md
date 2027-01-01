# 天宁区的许可记录能佐证哪几站？

常州市天宁区[食品经营许可信息](https://opendata.cztn.gov.cn/open/index/datadetail/1615)在 2026 年 1 至 10 月有 8 行命中检索词。泰富餐厅在 2 月和 5 月的经营者、经营场所完全相同，合并后共 7 例。**5 例提供了已有肯德基站点的线索，另 2 例品牌未定。本附录不增删站点。**

| 案例 | 许可与地图如何对照 |
| --- | --- |
| 常润发 NJG040 | 许可写关河东路 58 号 1001 铺位，节点在大润发（关河店）地块内。同门牌的百胜关河路餐厅铺号不同，单列。 |
| 丽华车速取 NJG852 | 许可写丽华路餐厅、诺诚高第，节点在诺诚高第地块内，标有车速取。 |
| 广信悦动 NJ1358 | 许可写悦动广场 2 幢，节点在广信·悦动广场内。许可写「青阳北路」，地图写「青洋北路」，保留差异。 |
| 芳茂山服务区北 NJ1143 | 许可地址明确写北区。节点在 G42 北侧的 744100990 内，未落入另一侧的 744100991。仍需核对可达方向。 |
| 泰富 NJG135 | 许可地址写延陵西路 15 号「嘉宏世纪大厦」。节点落在「嘉宏大厦」地块内，在两个「泰富百货」轮廓之外。楼名差异待核。 |
| 关河路、茶山里 | 经营者只写百胜餐饮，无法据此认定品牌。 |

[月表](months.csv)列出文件指纹及 1,429 个 XML 行元素的分月计数，含表头和空行。按「肯德基、金拱门、麦当劳、上海鸾鼎、百胜餐饮、必胜客、联创建元」任一词检索，跳过前四行中含指定表头的行。[摘录](records.csv)仅保留定位字段及 C 列经营者、E 列经营场所。月表无法证明目前营业，也不能据此统计全区门店。

[逐例对照](checks.csv)中，许可与分店的关系由人工比对。常州[区域目录](../../regional/cn-kfc.csv)的 5 个分店名均与 [OSM 节点](sites.geojson)的 branch 逐字相同。[站号](../../../data/fieldcheck/stops.csv)按 [make_store](../../../tools/resolve.py) 的来源键重算。粗坐标、相距很近或同一地块都不能单独确认同店。DriveThruIndex 分店链接仅供查阅。

## 离线复核

在版本根目录用 Python 3.9 以上运行 `python sources/field/dec_tianning/audit.py`。可用 `--root DIR` 指定含 sources 和 data 的版本目录。脚本读取自身目录的四份数据，核指纹、合并键、分店名、站号及点与地块的包含关系。它不重读 PBF，不请求外链。

本次复核使用下载时的月表提要和地图切片。原始工作簿未随附，未重新验算其字节指纹。持有全部十份原件时加 `--xlsx-dir DIR`，按月表原文件名或 `2026-01.xlsx` 等月份命名。脚本先验 SHA-256，再检查 XML 行数、工作表、行号和两列文本。

地图数据 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，ODbL 1.0。[OpenStreetMap France 中国提取文件](https://download.openstreetmap.fr/extracts/asia/china.osm.pbf)复制时间为 2026-12-29 00:31:38 UTC，文件会更新，原 SHA-256 见 GeoJSON 顶层。区域编号和分店名筛选自 © 2026 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 对照。另见[项目声明](../../../NOTICE.txt)。
