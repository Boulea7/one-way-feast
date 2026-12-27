# 五个市场的 KFC 门店复核

2026-12-27 UTC 按季度表缺口筛查。[14 条建议](extra.csv)包括巴拉圭 6、尼加拉瓜 3、洪都拉斯 2、塔吉克斯坦 2、圭亚那 1。季度表用于选择市场，不限定数量。举例来说，[Grupo NAYI](https://www.gruponayi.com/segments/kfc) 现列 Managua 四店，原路线只有 Carretera Masaya。津巴布韦的部分店名只对应大片园区或道路，暂未增补。

[逐条事实依据](review.csv)保留门店名、网址和判断，未提取商业地图坐标。链接用来核对品牌与地名，无法证明现场仍营业、餐台楼层或能进入。洪都拉斯 City Mall 仅有餐饮目录与原始低置信点落入同名楼内的互证，Foresta 的市政餐饮指南也早于点位更新。两者均未取得实时品牌确认。

- 10 条 building 中 9 条取明确商场建筑的经纬度平面质心。Giftland 质心舍入后会越界，改取 Shapely 内部代表点。半径为该点到外环最远顶点的 WGS84 距离向上取整，单位米，无定位误差保证。Multicentro 与 Giftland 另验同名地块包含代表点。Mariscal 只取商场目录明示的 B 座。
- 4 条 poi 恢复既有待核坐标。洪都拉斯两条来自 [Overture](../../overture/) 的 Meta 记录，另两条来自 [Foursquare](../../fsq/)。context 是用于核验的 OSM way 编号。商业区或楼宇要求点在面内，路名核对要求距所列各道路不足 50 米。Khujand 市政府报道提供建设时的街道原名，在营线索另取自品牌取餐列表。
- 复核版 k-4c3d139cfe13f 标为 BR，但已落入 Pedro Juan Caballero 边境 Shopping China 一带美食广场 way/737433041，未再加店或改动原记录。Shopping China CDE 与 Alejo García 分列，Paseo La Galería 与 Shopping del Sol 为两座不相交的商场。

从仓库根目录运行 `python -B sources/field/dec_small/audit.py` 可离线复核，追加 `--write` 重建本目录的 extra.csv。脚本检查原始点、来源组、建筑几何及同品牌距离，依次与 data/revised/stops.csv、data/fieldcheck/extra.csv 中其他复核及本批前序项比较，不按国别截断。不足 300 米停止并要求重审。网页内容需人工复查。

[几何摘录](osm.csv) © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。通过 [QLever OSM Planet](https://qlever.dev/osm-planet) 与 [OSM API](https://api.openstreetmap.org/api/0.6/) 局部核对。地物永久链接为 https://www.openstreetmap.org/ 后接 id。数据再分发请保留[来源与许可](../../../NOTICE.txt)。
