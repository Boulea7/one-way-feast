# Wikidata 全球品牌关系核查

2026 年 12 月 26 日 UTC 核对。建议恢复 3 个印尼麦当劳参考点，另有 17 个远点待核。[逐点表](review.csv)保留全部 20 条。建议点均取自原 Foursquare 输入，没有复制品牌网站坐标。

| 分店 | 对应的 Wikidata 实体 | Foursquare 点到该实体 | Foursquare 点到最近旧站 |
| --- | --- | ---: | ---: |
| Citra Grand City Palembang | [Q111404875](https://www.wikidata.org/wiki/Q111404875) | 94.53 m | 9.247 km |
| Pancing Medan | [Q111754948](https://www.wikidata.org/wiki/Q111754948) | 72.06 m | 4.644 km |
| Meruya Ilir | [Q111754957](https://www.wikidata.org/wiki/Q111754957) | 135.52 m | 1.526 km |

## 怎样查到这三家

在 [Wikidata Query Service](https://query.wikidata.org/) 运行[查询](brand.rq)，按品牌、运营方、所有者、所属整体、实例和母公司六种关系检索直连 Q38076 或 Q524757、有地理坐标且未声明解散日期的实体。不限制国家，不要求有英文名。仅查直接关系会漏店，也会收到培训机构等非餐厅实体。未声明解散日期无法证明在营。

[原表](brand.csv)有 292 行、276 个实体。按实体、品牌和坐标合并关系后有 290 组，麦当劳 288 组，肯德基 2 组。以半径 6,371.0088 公里的球面距离比对[扩展版](../../../data/records/)的 66,203 站，270 组距最近同牌点不超过 1 公里，不能据此断定同店。20 组超过 1 公里，均为麦当劳，印尼 18 组、马来西亚 2 组。国家按最近旧站初分，人工对照店名。

[印尼官网目录](https://www.mcdonalds.co.id/locations)的 GeoJSON 共 309 项。跳过无法解析为数值的坐标，与 20 组远点比较。有 10 项英文名称完全一致且坐标相距不到半米，其中 6 项距离为零，另 4 项仅差约 1–6 厘米。两份资料可能同源。表中距离反映数值接近程度，不能当作定位精度。[Bluebird 门店表](https://www.bluebirdgroup.com/outlet-outlet-mcdonalds)用于核对分店和街道，也可能沿用品牌资料。[核对记录](facts.csv)仅保留这 10 项的官网编号、距离、地址要点和人工判断。

三处建议点均有唯一一条距 Wikidata 坐标不超过 150 米的原始同牌候选，复核了地址或地区，并核对 Foursquare 编号、[原筛选结果](../../../data/lineage.csv.gz)和[待核组](../../../data/review.csv.gz)。Pancing 只有区级地址佐证，定位仍有误差。其余 7 项缺独立坐标证据或有重复风险。例如 Sedayu City 的 Bigbox 30–32 号已经对应旧站 `m-c55a6bbcddadd`，即使相差超过一公里也暂不补入。另有 8 项未匹配印尼目录、2 项在马来西亚，均暂缓。

## 复算

从仓库根目录运行，需要 NumPy 和 SciPy。默认离线，从原表和人工核对记录重算距离、检查原始候选并逐字节比对逐点表。`--live` 另查 WDQS 和印尼官网，校验原表、命中编号和距离。在线数据可能变化。Bluebird 地址由人工核读。`--write` 可重建逐点表。

```sh
python3 -B sources/field/wdbrand/audit.py
python3 -B sources/field/wdbrand/audit.py --live
```

[Wikidata 结构化数据](https://www.wikidata.org/wiki/Wikidata:Licensing)按 CC0 提供。原表仅缩短实体和属性 URI，保留查询所得经纬度及英文标签，按行排序。品牌官网和 Bluebird 只作事实核对。逐点表使用 Foursquare 数据，见[署名与许可](../../fsq/NOTICE.txt)。与旧站比对的衍生表按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享，含 © OpenStreetMap contributors 数据，详见[项目说明](../../../NOTICE.txt)。
