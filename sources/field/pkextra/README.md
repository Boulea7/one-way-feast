# 巴基斯坦肯德基的三个补点

2026 年 12 月 26 日 UTC，从 [Soneri Bank 商户表](https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/2026/12/18090004/Active-Merchants.pdf#page=3)和 [KFC Pakistan 公开分店目录](https://stg.kfcpakistan.com/store-locator)的搜索索引交叉核对店名及场所。目录位于品牌的 stg 子域，未确认与正式版同步。银行优惠项目和订餐网站也可能使用共同上游。以下三处均有 OSM 面可用于定位，[复核表](review.csv)仅建议加入参考点。未验证当天营业、柜台位置、出入口或实际行车路线。

- **M-1 Hakla 北区。** 银行第 41 行和[商户优惠页](https://www.golootlo.pk/kfc-37545)列北区，银行[第 46 行](https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/2026/12/18090004/Active-Merchants.pdf#page=4)和[另一优惠页](https://www.golootlo.pk/kfc-35505)列南区。品牌目录也分别列出两个方向。沿伊斯兰堡往白沙瓦的单向主线，[北区](https://www.openstreetmap.org/way/235097451)在行车方向左侧。反方向的[南区](https://www.openstreetmap.org/way/235097445)包含[南亚复核](../southasia/)已采用的旧点。两点相距 726.4 米，各取一店。
- **伊斯兰堡 Giga Mall。** 银行[第 75 行](https://soneri-bank.nyc3.cdn.digitaloceanspaces.com/wp-content/uploads/2026/12/18090004/Active-Merchants.pdf#page=6)和品牌目录都指向 WTC 美食广场。取[商场主楼](https://www.openstreetmap.org/way/230432958)，距 Central Park 旧点 1.238 公里。
- **拉瓦尔品第 Mall of Pindi。** 银行第 37 行、品牌目录和[订餐页](https://www.foodpanda.pk/restaurant/gfhc/kfc-committee-chowk)均列 Committee Chowk 的[商场](https://www.openstreetmap.org/way/993878019)，距最近旧点 2.240 公里。

未能为机场航站楼核到同样的证据。Mirpurkhas 等地只有附近地标，未用相邻商户代替店址。

## 离线复核

安装[项目依赖](../../../requirements.txt)后在仓库根目录运行 `python3 -B sources/field/pkextra/audit.py`。脚本从[人工记录](evidence.csv)及[几何](geometry.csv)重建复核表并按字节比较，附加 `--write` 可重写。脚本不重新核对外部网页。银行表 SHA-256 为 `50795c0e75d9750dbcd96bb568a4ad8cc37a7ebce39b6bc911fd1c7001084225`。

商场取建筑面质心，服务区取单侧区域质心，均在经纬度平面计算，保留七位小数。`radius_m` 为参考点至最远轮廓顶点的球面米数。`nearest_km` 为至 v1.2.0 三表 24,375 个肯德基旧点的最近球面公里数，半径 6,371.0088 公里。另查本批内部、其他 field 复核队列及原始输入中北纬 32–35 度、东经 71–75 度的肯德基，500 米内无重合候选。

几何由 [Overpass](https://overpass-api.de/) 提取，保留对象编号和数据时刻，转换为 WKT。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。其他网页仅用于核对事实，保留各自权利。详见[项目署名](../../../NOTICE.txt)。
