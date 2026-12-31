# 两个编号为什么会落在同一点？

[曼谷暹罗百丽宫](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-711076f5dd1f0)的两家麦当劳隔着楼层。它们在路线里共用一个经纬度，品牌地图给出的点却落在商场外墙线外约 **4.7 米**。图上保留这个偏差。仅靠地图不能判断是门店标记、楼体轮廓还是两者的精度造成的。

[秦皇岛万达](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-265c0e1b6ca4d)则是两个品牌分别占用不同铺位，共用一个商场参考点。点图上的切换按钮可从斜视变为俯视，按正北朝上的比例尺读图。立体视图的高度只帮助辨认轮廓，无法推断楼高、商铺面积、入口或室内动线。

## 哪些站能看到轮廓

[轮廓表](outlines.json)有 **306 幅图，涉及 375 个编号**。其中 69 幅各有两个编号，237 幅各有一个。它覆盖了三线合并后全部共用点，以及本期新增 262 站中的 260 站。这两组有交集。

- [原 49 组](../../../web/src/pair-records.json)和[新增 20 组](../../../web/src/pair-supplement.json)逐站对照[行程表](../../../data/fieldcheck/stops.csv)。中国内地 67 组、波兰 1 组均为不同品牌。泰国 1 组是两家麦当劳。
- 越南 [Lotte Mart Vinh](../dec_centres/vn/) 的 `add-adf60ecec5fac` 与 Vincom Plaza Bắc Từ Liêm 的 `add-44f648551e8bf` 未取得相应闭合轮廓。地图仍保留点位。
- 轮廓可能是楼体、购物中心用地或更大的项目范围。复核时请同时看 `precision`、`radius_m`、`flags` 和门店证据。跨品牌距离为零只描述本表的参考点。

## 几何与复算

在仓库根目录执行 `python sources/field/dec_models/audit.py` 比对全部图形。加 `--write` 可重建。脚本先检查两份同点目录的品牌、经纬度和完整性，再按地图对象编号读取单外环面，并核对转换前后原点是否位于面内或边界上。

每行依次保存 OpenStreetMap 对象编号、关联站点编号数组、原点到面域的最短距离（厘米）、按逆时针排列的外环顶点。最后一边由末点接回首点。以行程表的经纬度为原点，横轴向东、纵轴向北。经差用原点纬度的余弦校正，纬差直接乘以球半径 6,371,008.8 米，角度均使用弧度。两个分量各自取整到厘米。整厘米是编码精度，原始地图和门店点的误差可能大得多。

地图数据 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，遵循 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。[曼谷和弗罗茨瓦夫快照](international.geojson)来自 [Overpass 查询](outline.ql)，数据时间为 2026-12-31 19:46:06 UTC。其余图形复用各核查批次的地图快照，来源与选择顺序见 [audit.py](audit.py) 的 `outlines()`。同一对象在多个批次出现时保留优先批次的一份。查看[绘图计算](https://github.com/Boulea7/one-way-feast/blob/v1.9.1/web/src/venue.ts)和[交互组件](https://github.com/Boulea7/one-way-feast/blob/v1.9.1/web/src/VenueModel.tsx)。
