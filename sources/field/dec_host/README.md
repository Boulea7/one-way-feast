# 在 83 座城市补查商场里的肯德基

[逐店记录](extra.csv)新增 224 个编号，80 个定位到建筑，144 个只能定位到街区或项目。其中 107 个标有 `check`。楼层和铺号是找店线索。路线用地图平面估位，不能计算商场内部的步行距离。

## 一样的铺号能算一家店吗？

广州铭丰广场和星河湾中心相距约 340 米。两家都填 101 铺。[前者](https://drivethruindex.com/restaurants/cn/gd/%E5%B9%BF%E5%B7%9E/kfc-GZ3159)在海珠区芳园路 66 号，[后者](https://drivethruindex.com/restaurants/cn/gd/%E5%B9%BF%E5%B7%9E/kfc-GZ3371)在琶洲大道 170 号。两处楼名、街道与编号均不同，保留两站并标待核。星河湾中心的楼宇资料另写 168 号。铭丰广场的麦当劳则写芳园路 76 号地下层。见[证据表](evidence.csv)的第 54、55 案。

有 17 个新编号与 [v1.9.0](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck/) 里的麦当劳共用一个地图坐标。[上海外卡表复核](../dec_shvenues/)还找到松江印象城、南翔印象城与宝山日月光中心的另外三个对应点。每一对都保留独立站号。[这 20 组](../../../web/src/pair-supplement.json)可从互动地球的《零米》图库筛选。

## 一座商场，两个名字

第 4 案的肯德基 FZ1003 使用商场新名「祥禾天地」。[福州市政协转载的报道](https://zx.fuzhou.gov.cn/zz/csfz/tpxw/202406/t20240607_4838801.htm)记载了更名。[闽侯县 7 月许可表](https://www.minhou.gov.cn/xjwz/zwgk/zdlyxxgk/spaq/xzsp/202608/t20260806_5355056.htm)里，`JY23501010022431` 仍写「福州高新万达」，门牌和铺号同为乌龙江南大道 69 号 1015 铺。这两条指向同一站。

路线冻结后又核到一条漏收线索。[9 月许可表](https://www.minhou.gov.cn/xjwz/zwgk/zdlyxxgk/spaq/xzsp/202610/t20261010_5380279.htm)中 `JY23501010023387` 对应同场一层 1029 铺。[麦当劳名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store/)写作「福州高新区万达广场餐厅」，与同一名单中地址为 79 号的得来速店分列。**v1.9.1 尚未计入 1029 铺。** 许可日期和活动名单都不能保证今天仍在营业。

第 5 案的创业大厦餐厅也有新线索。[11 月许可表](https://www.minhou.gov.cn/xjwz/zwgk/zdlyxxgk/spaq/xzsp/202612/t20261208_5400902.htm)中 `JY23501210234522` 对应附属楼西侧 01-B 店面。区域编号 FZ1045 指向 01 店面。两者是否独立尚难判定。主楼轮廓也不能替代附属楼。仍暂缓收录。

## 判断与限制

1. 从[区域目录](../../regional/)的 15,725 个编号中筛出名称像餐厅的 10,954 条。这一层只给出地名、编号与粗网格。按城市、商场别名、区划和道路比对地图，人工选出 [292 案](review.csv)。目录名称可能过时或对应改名店。此轮没有遍历全部中国商户。
2. 283 案取得对应编号的 Drive Thru Index 分店页，另查 [11 个邻店编号](neighbours.csv)。分店页和区域目录可能共用上游。商场及媒体资料常只能证实地名。[110 条补充资料](evidence.csv)分为门店 32 条、场所 50 条和背景 28 条，覆盖 86 案。浦发旧表另按 [11 行](../dec_bank/screen.csv)校对。未核准当天营业、外来顾客准入或永久门店号。
3. [地图文件](places.geojson)保留 516 个原始地物，含楼体、场地和道路。对选定轮廓取面内质心，保留小数点后七位。`radius_m` 是它与最远外环顶点的球面距离向上取整，入选范围 22–240 米，不代表定位误差上限。目录网格与分店页的坐标均不用于生成路线点。
4. [核对结果](checks.csv)逐案记录轮廓、最近的同品牌旧站、粗网格距离和道路距离。已收录的 224 案距 v1.9.0 最近肯德基均超过 606 米，网格距质心不超过 1,211 米。分店页坐标与地图轮廓相距超过 92 米的候选不计。超过 30 米的入选记录至少标待核。第 275 案济源缺同口径行政区边界，暂缓。
5. 通过人工复核且地址与地图一致的 117 案记为 `add`，仍有片区、门牌或近邻疑点的 107 案记为 `check`。另 [68 案](review.csv)为 `hold`，未加入三条路线。阈值用于复核已作出的决定，单独满足距离条件不足以认定两家门店不同。

## 复算

从仓库根目录执行 `python sources/field/dec_host/audit.py`。校验四份输入摘要，重建 [v1.9.0 坐标基准](../base190.py)，逐行比对输出。加 `--write` 可重建 `checks.csv` 和 `extra.csv`。也可用本地保留的同版文件独立核对以下项目。

- `--pages DIR` 逐页核对 `编号.html` 的文件摘要、规范网址、地址摘要和距离线索。
- `--sww FILE` 核验[上海市商务委外卡表](../dec_shanghai/)中的页号与商户信息。需 Poppler 的 pdftotext。
- `--boundaries DIR` 使用[城市核验](../dec_city/)的 314 份行政区数据复核所属城市。
- `--pbf FILE` 使用 [2026-12-29 00:31:38 UTC 的中国地图提取文件](../dec_sites/)及 Python osmium，重放对象版本、时间、标签和坐标序列。

地图 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。分店编号及名称 © 2026 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 筛选、规范化并关联地址。其余资料归各来源权利人所有。此处保留事实核对、链接与摘要，未打包分店网页。
