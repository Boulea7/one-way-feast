# 12 月 26 日的 OSM 增量复核

在 66,415 站的[复核版](../../../data/revised/)之外找到 **21 个可补入的餐厅参考点**，肯德基 13 个，麦当劳 8 个，分布在 10 个国家和地区。10 个点位于中国内地。[补点表](extra.csv)使用 OSM 餐厅点或餐厅面内参考点，不使用区域目录格点。时间是地物最后一次编辑时间，不能据此推算新开店数或确认在营。

**合并批次时要去重。** 德国 Wiesbaden 的 Marktstraße 20 也出现在[定位器更新](../dec_atp/review.csv)中，OSM 的 `node/2408025033` 与定位器的 `k-fe741890ab78d` 相隔约 89 米，品牌、城市和门牌相同。[合并时](../../../tools/field_sources.py)采用定位器坐标，只计一站。

**法国 Saint-Romain-de-Colbosc 后来补入。** [初查表](review.csv)中 [OSM 节点 14513137211](https://www.openstreetmap.org/node/14513137211)因仅有招聘线索记为 `hold`，未列入上述 21 个点。[定位器第二轮复查](../dec_locator/)结合 12 月 22 日的开业消息、店号 1858 和门牌，采用约 32 米外的定位器点。[66,640 站的补漏版](../../../data/fieldcheck/stops.csv)仅计 `add-291b2b9887d85` 一站。

## 能单独核实的例子

- **两家店都没上图的商场**。烟台万科广场和湛江银地上悦城各有两条分属不同品牌的餐厅记录。四个点都落在对应的[商场面](malls.csv)内。同一商场两点的球面距离分别约 65 米、155 米，不表示楼内步行距离。按 12 月 26 日留存的[麦当劳地区公示](../../cn/)核对，[烟台第 2 页](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E7%83%9F%E5%8F%B0%E5%B8%82&page=2)第 2 条和[湛江第 2 页](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E6%B9%9B%E6%B1%9F%E5%B8%82&page=2)第 5 条的店名摘要各唯一，公示会随时间翻页。烟台麦当劳与前版最近的同品牌餐厅相距约 8.42 千米。
- **同店不同图形**。意大利 [Grosseto Aurelia Antica](https://www.mcdonalds.it/ristorante/toscana/grosseto/grosseto-aurelia-antica) 的[餐厅点](https://www.openstreetmap.org/node/14514296613)与[建筑面](https://www.openstreetmap.org/way/1557437861)相邻，只加一站。前版该市的麦当劳在另一条街。
- **旧输入有记录，路线里没收**。美国奥兰多 [Beth Road 的 40691 号餐厅](https://www.mcdonalds.com/us/en-us/location/fl/orlando/6015-beth-rd/40691.html)离一条旧输入约 40 米，门牌与官方餐厅页相符。旧表最近的已收录麦当劳距新点约 5.11 千米。
- **其他品牌记录**。日本[阪急淡路駅前店](https://search.kfc.co.jp/points/5144)按店名核对，葡萄牙 [Santos 店](https://www.kfc.pt/encontra-a-tua-kfc/kfc-santos/)按街道核对，旧候选门牌与官网不同，未重复计入。巴西萨尔瓦多的 Joana Angélica 153 号见[品牌活动目录](https://cupons.mcdonalds.com.br/menu-grinch-2026)。其余各点的资料类型、链接和疑点见[逐项记录](review.csv)。

## 550 次地物更新如何筛选

使用 [QLever OSM Planet](https://qlever.dev/osm-planet) 12 月 26 日 23:00 UTC 的索引。[时间窗](recent.rq)从前次快照的 12 月 18 日 23:00 UTC 起，不含起点，含终点。限标为餐厅或快餐店的对象。[明确品牌编号](recent.rq)取得 526 个，另有 24 个没有品牌编号、带名称且[名称或品牌匹配](other.rq)的地物。并未遍历全部语言、历史记录、无名称条目和临时设施。在线索引会滚动，无法靠旧时间窗复原后来又被修改过的地物。

1. 沿用[既有规则](../../osm/collect.py)排除 4 条已标其他品牌的记录，再按旧输入和来源链的 OSM 编号排除 433 条。未以这份增量认定旧店关门。
2. 余下 113 条按品牌与前版全部门店比较，最近距离取整到米。67 条在 350 米以内，暂不计入。保守阈值会错过密集地区和相邻柜台。
3. 对 46 条远点另查[闭店、施工、出入限制与开业时间等标记](status.rq)，[返回表](status.csv)只有表头。没有这些标记也不意味着可到店用餐。对照地址、店号、轮廓、候选近邻和分店资料后，暂缓 24 条，同地物点面合一条，采用 21 条。
4. 21 条中证据强度不同。品牌店页、品牌公示、活动信息、地方目录、媒体和周边位置旁证分别标在 `basis` 与 `reason`。Kevelaer 的街道和门牌与报道相符，快餐店标注晚于报道计划的开业日，营业状态仍未实地核实。两处湖南偏远点虽距旧店约 20 到 26 千米，因缺少旁证未收录。波兰 Opoczno 在核对时仍见预告，招聘地址不能证明开业。
5. 内地 8 条肯德基用[区域目录](../../regional/cn-kfc.csv)核实周边是否有餐厅线索。每条 OSM 餐厅点距对照格点不到 850 米，旧版最近肯德基距这些格点都超过 1.3 千米。格点只到两位小数且坐标系未知，不能按编号确定同店或入口。青岛四处的“一带”仅标明搜索范围。商场轮廓也来自 OSM，无法替代其他来源。

## 重算

在仓库根目录安装 [requirements.txt](../../../requirements.txt) 中的依赖后运行。

```sh
python3 sources/field/dec_osm/audit.py
# 持有当次麦当劳公示页摘要缓存时，可再按 1,039 页的地区摘要复核
python3 sources/field/dec_osm/audit.py --notices /path/to/cn-public
```

脚本只读本地文件。它校验[输入摘要](snapshot.json)、[精简 OSM 快照](delta.csv.gz)、旧来源编号、同品牌球面距离、状态查询的对象集合、商场面、地区目录、店名摘要及最终补点表。普通运行不重新访问外站，人工判定仍需按链接查证。加 `--write` 仅重建本目录的 `extra.csv`。复核表的 `nearest_id` 和 `nearest_m` 指向复核版，`input_id` 和 `input_m` 面向含未采用点的旧[输入表](../../../data/inputs/)。结果以坐标计算，不以店名字面去重。

[查询接口](https://qlever.dev/api/osm-planet)以 CSV 返回数据。按 recent、other、status 顺序查询，避免并发并遵守服务端等待提示。原响应字节摘要见 snapshot.json。精简快照按各自的地物网址排序，保留页面编号、版本、时间、品牌、类型、地名、地址和几何，去掉网站、地区与内部参考字段。三个商场面从 12 月 26 日另行提取的 OSM 商场和零售地物中按编号选出，仅协助核对位置。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。区域核对使用 © 2026 [BizLocationDB](https://bizlocationdb.com/) 免费数据，许可 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。对照编号及距离仅用于核查，独立目录的坐标未写入餐厅路线。详见 [NOTICE.txt](../../../NOTICE.txt)。
