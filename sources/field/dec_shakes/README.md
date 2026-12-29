# 从奶昔活动名单找可能漏掉的餐厅

[麦当劳中国 2026 年 5 月 1 日公告](https://www.mcdonalds.com.cn/news/20260501-MCD-Milk-Shake/)列出 15 城 44 家餐厅。按原表顺序与 [12 月 26 日公示索引](../../cn/)及 v1.6.1 内地麦当劳 3,070 个站点交叉检查，得到 **5 处有建筑或街区证据的候选、6 条可能已有站点的地址线索、33 条待查记录**。活动只覆盖部分分店，不能据此估算全国漏店率或确认今天仍在营业。经[场所复核](../dec_venues/)，v1.7.0 采用了第 10、15、32、39、43 项，四处定位到建筑，杭州第 39 项只定位到地块。其余 39 项未据此新增。下表仍按采纳前的旧站计算距离。

## 如何读表

[screen.csv](screen.csv) 的 `item` 从表头后第一行开始计数。城市去末尾“市”，接 `branch` 再接“餐厅”即可还原活动店名。第 34 项保留地铁出口后缀，不再加“餐厅”。地址单元格去 HTML 标签、还原实体并去掉首尾空白后，取 UTF-8 文本的 SHA-256，供逐项校对。

先查 [disclosures.csv](../../cn/disclosures.csv) 中同城的公开页面，再查 [notice-lookup.csv](../../cn/notice-lookup.csv) 的同城店名指纹。仅允许补上“麦当劳”前缀。**37 项完全匹配**，其中 7 项的公示链接有多个候选号，含第 10 项。页、行和 `link_codes` 都沿用公示索引，后者只表示候选号数量。第 3、11、16、21、27、31、44 项没有同名命中，不能由此推断已关店。

- `text` 的 `possible_stop` 是同城可能对应的旧站。脚本核查旧站地址中指定的连续字串仅有一处命中。如第 16 项嘉禾路 SM 商业城与城市广场可能为异名，第 42 项南京新百仍需核实铺位。
- `open` 保留未定情况。如第 28 项江门“湾区之眼”不能套用深圳同名点，第 40 项南京弘阳广场尚未确定馆别。
- `site` 是人工逐项挑出的 [5 处候选](candidates.csv)。均有同城公示、活动地址和同名场所轮廓。距离按下文规则计算。即便最近旧点在轮廓之外，仍可能存在坐标偏移、迁店或同店别名。

## 五处候选的复核依据

| 项 | 场所与旁证 | 最近旧站 | 尚需注意 |
|---|---|---:|---|
| 10 | [天津吉利大厦](https://www.openstreetmap.org/way/891163369) · [当地运营方](https://www.tjscim.com/news/id/403)及[品牌开业公告](https://www.mcdonalds.com.cn/news/20251124-TianJin-CUBE-Restaurant) | 443 m | 最近旧站是滨江道 270 号二店。南京路 108 号原始记录可能指同店，未另设一站。 |
| 15 | [上海华旭国际大厦](https://www.openstreetmap.org/way/1156317673) · [澎湃新闻刊载的开业报道](https://m.thepaper.cn/newsDetail_forward_32463653) | 210 m | 西藏中路 336 号，与旧站南京东路 720 号门牌不同。 |
| 32 | [成都万象城 C 馆](https://www.openstreetmap.org/way/903393920) · [另一份品牌名单](https://www.mcdonalds.com.cn/page/20250723-McDonaldLand) | 1,016 m | 取 C 馆，铺位线索为 C-B118。 |
| 39 | [杭州星耀中心](https://www.openstreetmap.org/way/606110914) · [开业公告](https://www.mcdonalds.com.cn/news/20220627-new-restaurant-opening-Zhejiang-CUBE)与[早期名单](https://www.mcdonalds.com.cn/news/20230629-LBS-Store/) | 1,195 m | 两表分别写“滨河路”和“滨和路”，同指 598 号 5 号楼，仅定位至地块。 |
| 43 | [南京鹏欣·水游城](https://www.openstreetmap.org/way/155905068) · [10 月品牌名单](https://www.mcdonalds.com.cn/news/20261008-McCrispy/)及[商场资料](https://nj.bendibao.com/wangdian/dian/4030944.shtm) | 290 m | 建康路 1 号 B1。旧站在[夫子庙片区](https://www.openstreetmap.org/way/590937998)，另有两条约 80 m 的原始记录，需防重。 |

[场所轮廓](footprints.geojson) 取自 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 ODbL 1.0 提供，快照时间 2026-12-29 05:27:48 UTC。保留 way ID、版本和 WGS84 经纬度顶点。按经纬度平面求多边形质心，保留七位小数并验证在内部。以质心至最远顶点的球面距离向上取整得到 `radius_m`，仅反映场所大小。坐标不代表门店入口，半径也不能保证定位误差上限。最近旧站只在上述 3,070 点中查找，未入选的原始记录不参与计算。

## 离线复算

在仓库根目录运行以下命令，无需私有缓存。

```sh
.venv/bin/python -B sources/field/dec_shakes/audit.py
```

脚本从 `data/revised/stops.csv` 重放 `tools.field_sources.december_27()`，校验旧站摘要、名单指纹和公示页行，复算旧站地址线索、场所质心、半径及最近旧站。历史基线不随之后的采纳结果变化。

另可传 `--cache DIR`，将公告 HTML 保存为 `DIR/may.html`，将 [Overpass](https://overpass-api.de/) 同一时间点的查询结果保存为 `DIR/site.json`，复对公告原文和轮廓顶点。可用以下查询选取五个对象。另传 `--boundaries DIR` 可调用 [dec_city](../dec_city/) 的本地行政区缓存验证质心落在对应城市。离线默认模式不独立验证原网页、边界和人工判读。

```overpass
[out:json][date:"2026-12-29T05:27:48Z"];
way(id:891163369,1156317673,903393920,606110914,155905068);
out meta geom;
```
