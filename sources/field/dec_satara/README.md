# 萨塔拉的下一家麦当劳有多远？

在 [v1.7.1](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck) 的印度麦当劳点表中，离新参考点最近的是 65.15 公里外的 Bhor 店。把品牌限制去掉，隔壁就有一家肯德基。

[看两站测距图](https://boulea7.github.io/one-way-feast/?view=satara) · [看 20 秒短片](https://boulea7.github.io/one-way-feast/?view=satara&clip=1) · [对照原始线索](review.csv) · [逐一复算](checks.csv)

## 同一个地号，两个村名

[肯德基的门店页](https://restaurants.kfc.co.in/kfc-kfc-satara-highway-dt-restaurants-wadhe-satara-470979/Home)给出 Wade、02 号铺、Survey 313/4 和 4 号国道。[麦当劳运营方 Westlife 的开店公告](https://www.linkedin.com/posts/westlife-foodworld-ltd_networkexpansion-mcdonaldsindia-westlifefoodworld-activity-7181575387905200129-yVqb)佐证了萨塔拉门店。[商户地址](https://www.swiggy.com/city/satara/mcdonalds-mauje-khed-satara-rest856778)列出 Mauje Khed 和相同的 313/4。[两向](https://www.openstreetmap.org/way/211854787)[道路](https://www.openstreetmap.org/way/211854786)都有现编号 NH48 和旧编号 NH4，两个参考点落在这段公路的同一侧。

| 参考点 | 站点编号 | 纬度 | 经度 |
|---|---|---:|---:|
| 肯德基 · Wade | [k-f3ca6c8666228](https://boulea7.github.io/one-way-feast/?view=stop&edition=fieldcheck&stop=k-f3ca6c8666228) | 17.729405 | 74.017601 |
| 麦当劳 · Mauje Khed | [add-596af33db984c](https://boulea7.github.io/one-way-feast/?view=stop&edition=fieldcheck&stop=add-596af33db984c) | 17.729799 | 74.017502 |

用半径 6,371,008.8 米的球体计算短弧，结果为 **45.048158 米**。这个精度用于复算。第二站借用 Foursquare 开放数据的参考点，只能定位到这一带。两家店的入口、是否连通、能否直接步行及开业状态仍待核实。地号相同不表示两家店在同一栋楼。

网页从[公路截段](highway.json)提取两条车道中心线，按局部切平面旋转，左侧是肯德基，右侧是麦当劳。Blender [重新从地物算方向和距离](../../../studio/satara/measure.py)。片中的建筑、景观、停车位、支路、车辆和路宽都属示意。卷尺平移至前景，两端对应门店参考点在量尺轴上的位置。

## 19 条线索，13 处纳入，6 处暂缓

2026 年 12 月 29 日复查西部和南部的分店。由[历史网站地图的地址路径](../dec_india_followup/pages.csv)、分店名和既有开放地图记录挑选少量候选，再检查运营方、商场、街道或商户资料。目录路径只说明该名称曾被列出。此处的编号为网址中的路径段，不能推断当前营业。与[州页筛查](../dec_india_followup/)是不同样本。保留各条依据的链接，不在此分发站点页面。

| 采用的坐标 | 数量 | 判断依据 |
|---|---:|---|
| 餐厅参考点 | 1 | Overture 记录的门牌及道路与商户相合。附近学院仅作地标，不采用学院的轮廓半径。 |
| 建筑 | 6 | 用 OSM 商场或楼宇轮廓内的点，半径为到最远外轮廓顶点的球面距离向上取整。 |
| 地块或街区 | 6 | 4 个沿用 Foursquare 参考点，2 个采用 OSM 地标点。保留较粗的定位等级。 |

13 个[新增编号](extra.csv)中有 9 个标有 `check`，距旧表同品牌最近的约 566 米。新点之间相距均大于一公里，距离筛查仍不能排除迁址和同名误配。印度麦当劳从 666 个编号增至 679 个，比[品牌 2026 年第三季度披露](../../brand/quarter/fieldcheck.csv)少 131 个。两表的统计时间与店型可能不同。

- 416、469 和 511 的门牌或地块尚未落到可信位置。416 的参考点接近道路中心线。
- 505 的链接将海得拉巴的上级目录与班加罗尔的分店名放在了一起，附近又有第二个旧点。
- 535 只能定位到多楼园区，563 的地物名称与目标商铺不符。
- 485 可定位到 LuLu Mall。铺号中的字母 O 和数字 0 仍有歧义，地址只写到所在楼层。

## 离线复验

在仓库根目录执行以下命令。默认使用公开的小份[地物快照](places.geojson)、原有站表及开源餐厅点。可选参数只在持有同版存档时使用。

```sh
python3 sources/field/dec_satara/audit.py
python3 sources/field/dec_satara/audit.py --archive /path/to/responses --sitemap /path/to/sw.xml
python3 studio/satara/measure.py
```

`offsets_m` 按 `places` 的顺序，列出原参考点到相应地物的距离。有原始餐厅点时使用它，否则从所选地物中心出发。先在经纬度平面上求最近点，再算球面距离。`nearest_id` 和 `nearest_m` 对应采用点或暂缓点在上版印度麦当劳中的最近邻。`neighbour_id` 仅用于萨塔拉相邻的肯德基。

[合并查询](places.ql)列出 33 个地物。审计可选的两份 Overpass 响应命名为 `primary.json`、`second.json`，地图数据时间为 2026-12-29 08:03:43 及 08:06:46 UTC。© OpenStreetMap contributors，ODbL 1.0。[来源和许可](../../../NOTICE.txt)
