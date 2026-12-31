# 印度麦当劳，七座商场

2026 年 12 月 31 日对照 [v1.9.0 的 67,197 站](https://github.com/Boulea7/one-way-feast/blob/v1.9.0/data/fieldcheck/stops.csv)，复核 61 条线索。**7 条可按商场估位，54 条暂缓**。清单只覆盖本轮候选。七处均缺现场核实，未保证营业、铺位和通行状态。

[逐条证据](review.csv)中 `check` 代表建议纳入且保留疑点，`hold` 不进入路线。`service` 单列营业状态。CPRL 的编号取自[印度北东区品牌页](https://mcdindia.com/)的 HTML 元素，与[餐厅页](https://mcdindia.com/landing-page/)同源。HRPL 的编号来自[历史网站地图](https://mcdelivery.co.in/sitemap.xml)的网址段。暂缓记录里的地名和分店名可仅为检索提示。店号均不能推定为永久编号。多条链接用竖线分隔。

| 商场 | 最近的旧麦当劳 | 判断 |
|---|---:|---|
| [Epicah](https://www.epicah.in/shopdetails-184-mcdonalds) | 1,696 米 | 电话和楼层相同，F-013 和 FF-012 只计一次 |
| [Mall of Dehradun](https://www.pacificmalls.in/mall-of-dehradun/food-flavours/mc-donalds) | 7,620 米 | 取 Haridwar 路三楼，排除 Rajpur 路的同集团商场 |
| [The Mall of Faridabad](https://www.pacificmalls.in/the-mall-of-faridabad/food-flavours/mc-donalds) | 557 米 | NIT 汽车站与商场同址。旧 SRS 站另查 |
| [Unity One Elegante](https://nsearchives.nseindia.com/corporate/PARSVNATH_16102025105541_Press_Release_-_NSP_Opening.pdf#page=2) | 224 米 | 品牌另列 Pacific。开发商公告仅核楼址 |
| [Reliance Mall](https://origin-apac.mastercard.com/mastercard/images/3a046147-ce66-4cc2-9873-da2c9e7da7fd.pdf#page=2) | 1,477 米 | 商户清单将环路店和 Kalawad 店分列 |
| [Chennai Marina Mall](https://origin-apac.mastercard.com/mastercard/images/3a046147-ce66-4cc2-9873-da2c9e7da7fd.pdf#page=11) | 966 米 | 商户清单列 Egattur 的 13/1A。旧 VR Mall 点存疑 |
| [Ashoka One](https://www.ashokaonemall.com/) | 2,049 米 | 官网列麦当劳，商场标记落在无名楼面内 |

[商场轮廓](places.geojson)取自 [Overpass](https://overpass-api.de/api/interpreter)，© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。要复提某面，可将对应的数字代入 `[out:json];way(1494202308);out geom;`。各地物带 OSM 数据时刻，之后的地图会变化。

面内代表点取包围盒纬度中线两侧最近顶点纬度的平均值，中线上的顶点归下方。沿这条纬线取最长内部线段中点，按经纬度各七位小数存储。`radius_m` 为该点至最远顶点的球面距离向上取整，不能表示入口误差上限。地球半径取 6,371,008.8 米。不复用商业地图或邻店坐标。

## 离线复验

用 Python 3.9 以上运行 `python3 verify.py`，仅需标准库。可加 `--stops /path/to/v1.9.0/stops.csv` 重新扫描全部 42,299 个麦当劳编号。持有旧页面时，可加 `--archive DIR` 对照 CP.html、NE.html 和 sw.xml。品牌原址摘要将 HTML 实体解码、转小写，再仅保留 ASCII 字母和数字。未随包分发商户页面。脚本核对本地文件、几何和距离，无法在线确认经营状态。
