# 哈萨克斯坦、蒙古和阿塞拜疆 KFC 复核

2026-12-26 对照三个市场的分店信息与 v1.2.0 三表 66,203 点，建议补入 31 个停靠点。其中哈萨克斯坦还隔离了 5 个旧点，修订版净增 26 站。

|市场|三表 KFC|新增|扣除疑点前|2026 年 9 月 Yum! 数|
|---|---:|---:|---:|---:|
|哈萨克斯坦|79|22|101|98|
|蒙古|14|4|18|30|
|阿塞拜疆|17|5|22|41|

[季度统计](../../../data/markets.csv)和本次查询相隔近三个月。总数可能受开关店、统计口径和原表旧点影响。哈萨克斯坦超出季度数 3 家，仍需核实原表老店是否迁址或停业。未按总量倒推坐标，未核实当日营业或进店条件。

## 逐店依据

[review.csv](review.csv) 的 branch_id 是本次比对键，basis 指向来源中的分店编号或名称，url 和 second_url 记录依据，note 写明地址差异。只以商户页面比对身份和位置，全部输出坐标来自开放数据。

- [哈萨克斯坦官网](https://www.kfc.kz/ru/stores) 的 locations 列表有 102 条。新增店均列有自取时段、开放且未标临时关闭。117、148、152、159 的官网标记在建筑面外，按商场名、门牌或补充报道选择楼面。165 和 170 的楼面无名，按官网标记所在建筑及当地分店资料推断，精度较低。Coming Soon、缺乏可靠建筑匹配的 Семей 和 Косшы 等未采用。
- [蒙古官网](https://www.kfcmongolia.com/outlets) 按 outletname 比对。Darkhan 和 Darkhan International 标记重合，无法据此确定两个独立店址。其余未匹配到可靠开放位置的分店暂缓。
- [巴库 Wolt 分店目录](https://wolt.com/az/aze/baku/brand/kfc) 逐店对照商场名与门牌。Statistika Meydanı 靠近既有点，其他仅有城市或地铁站名的线索证据不足。

## 定位与复验

8 个餐厅点按 [FSQ](../../fsq/README.md) 来源编号匹配 [原始数据](../../../data/inputs/world.csv.gz) 与 [来源链](../../../data/lineage.csv.gz)，review_id 保留原暂缓组编号。其余 22 个点取建筑质心，其中 Nizami Mall 的质心在面外，改取面内代表点。radius_m 为到最远顶点的球面距离向上取整。Megafun 采用商场节点，仅标 block。建筑和商场点均不能精确到柜台。

[geometry.csv](geometry.csv) 保留 Overpass 获取的 OSM 对象编号、版本、部分标签和经纬度 WKT，另含用于核对 4 个 FSQ 点的楼面。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。用 source_id 和 version 可访问对应对象的历史版本。

在仓库根目录运行 `nice -n19 .venv/bin/python -B sources/field/eurasia/audit.py`。脚本离线检查原始坐标、来源链、楼面和半径，重算三表同品牌最近邻，并与其他 field 复核表的新增和更正点比对。所有新增点距其他 KFC 均超过 500 米。离线检查不验证网页实时状态。合并时若默认清单尚未包含本表，使用 `--reviews sources/field/eurasia/review.csv`。

## 哈萨克斯坦旧点

[旧点复核表](conflicts.csv)另核对了 10 条旧记录。按一个商场的同品牌分店只计算一次的保守判断，扣去四个疑似重复点，另隔离一个坐标与地址短码错开 2.05 公里的点。79 + 22 − 5 = 96 个参考点。商场目录不能排除另一柜台，原始记录和配对均保留。

- [Shymkent Plaza](https://www.shymkentplaza.kz/boutique/kfc/) 指向三楼 323。单来源点在楼面外 75 米左右，保留楼内位置。巴甫洛达尔的两点则分属[肯德基独栋](https://www.openstreetmap.org/way/462075855)和[商场主楼](https://www.openstreetmap.org/way/339298150)，两者均写 67/1A。[Batyr Mall](https://batyrmall.kz/project/kfc/) 列出 KFC，品牌标记接近独栋。
- Adem Mall 和 [Keruen Mall](https://keruen.kz/fudkort/fastfud/kfc?language=ru) 的配对证据较弱。两组各保留距离官网标记更近的多来源坐标，保留门牌、楼层差异。
- 阿斯塔纳短码按当地补全为 9J3H5CG2+4W。该单元中心与 98 号分店及已有三源点在十米内。异常点自身距离单元中心超两公里，无法断定是门牌还是坐标填错。
- 官网目录将 75、87、101、139 标注为临时关闭。关联记录全部保留，139 号门牌和 101 号附近的混合品牌点尚存疑问。状态只针对该日的目录编号，不能直接套用到每个疑点。
- [建筑外轮廓](footprints.json) 提取自 2026-12-26 的 Overpass 返回值，只留七个 way 的编号和几何，© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL。按楼缘计算的距离为局部平面近似，点与点之间为球面距离。

仓库根目录运行 `python sources/field/eurasia/check_legacy.py` 复核门牌、轮廓和站间距离。有当日品牌页面存档时，可用 `--registry` 指向含有 locations 数组的原始 HTML，另核对临时关闭标记及官网距离。
