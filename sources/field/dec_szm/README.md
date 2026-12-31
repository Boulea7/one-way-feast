# 深圳麦当劳 · 13 处复核

以 1.8.1 的 66,718 站为基准，补入六处，移动一处，暂缓六处。**七处均标为建筑参考点，当前营业和公众准入未知。** 这些地点是既有资料的补录或纠偏，不能据此推断门店开业时间。

## 证据和取舍

1. 深圳政府在线发布的[第二批通报](https://www.sz.gov.cn/szzt2010/wgkzl/jcgk/jcygk/zdzcjc/content/post_12297205.html)及[附件](https://www.sz.gov.cn/attachment/1/1611/1611615/12297205.xlsx)用于筛查与旁证。初筛 175 行涉及 174 个不同的品牌公示位置，本次只详核其中 13 处。未转载政府名单或个人资料。
2. [麦当劳深圳市公示](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E6%B7%B1%E5%9C%B3%E5%B8%82)的 11 页于 2026-12-29 UTC 复读。这 13 行均与 12 月 26 日记录同名，每行对应一个证照链接编号。页面可变，以 [公示索引](../../cn/notice-lookup.csv) 的城市、页、行和店名摘要为准。公示未给出可直接采用的经纬度。
3. 结合[礼品卡门店表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)和[吃鸡榜门店表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)还原历史地址。`documents.csv` 中 22 行对应 12 个分店。行号从表头后第一条起算，摘要为原店名、换行、原地址拼接后的 UTF-8 SHA-256。公示页和行也从 1 起算。公开资料仅作辨址补充，例如 [公园路](https://ae.trip.com/restaurant/china/shenzhen/detail/restaurant-20698579/) 和 [科苑地铁站](https://www.trip.com/restaurant/china/shenzhen/detail/restaurant-131077782/)。
4. 在 OpenStreetMap 地块内确认建筑及邻近道路。`review.csv` 的 `site` 是承载地块或同名建筑，`target` 是用于复核的轮廓，`landmarks` 按竖线分隔。建筑质心取七位小数，半径为质心到最远轮廓顶点的球面距离向上取整，范围 26 至 125 米。它不衡量定位误差。地物和坐标来源为 © OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)。`places.geojson` 保留 2026-12-29 的版本和时间，`SZ.ql` 可查询对应的 35 条 way。

|案例|分店|处置与依据|
|---|---|---|
|1–2|松园路、公园路|补入鸿翔花园 2 栋、海尚国际商业楼。两期分别指向 103、118 号铺。历史记录不再另计。|
|3–4|彩田万家、名都大厦|补入福景大厦和名都大厦地块内的零售楼体，后者与 C 座相接。|
|5–6|天鹅湖、天健商务大厦|分别取三期内的欢乐时光商场和同名裙楼。前者铺号待核，后者历史表写红荔西路，地图标红荔路。|
|7|科苑地铁站|旧址含深圳湾创新科技中心、科苑站 C 出口。两期指向 1 栋 B 座。原站在新位置的同牌距离排序中排第二，保留 `m-2ffd9025172c7` 并移动约 729 米。|
|8–11|沙盐路、金田、金鹏路、香梅北|暂缓。仅确认含商业部分的住宅地块，商铺或裙楼尚未定位。|
|12–13|城龙花园、天鹅湖畔|暂缓。前者缺少能独立验证楼号的品牌历史地址，后者邻近两处同名地块。|

## 离线复验

在项目根目录运行 `python -m sources.field.dec_szm.audit`。默认核对四份输入的摘要、品牌索引、地物关系、旧点归属及以下四份输出。加 `--write` 可重建输出。

- `extra.csv` 含六条 add 和一条 move，`remove.csv` 配对移除旧坐标。`evidence.csv` 仅把入选的七条和公示位置关联。
- `checks.csv` 的 `ref` 除第 7 条外均来自 [未采纳记录](../../../data/review.csv.gz)，仅供比对，不能据最近距离推断同店。历史坐标可能跨境错标，第 8 条市场标为 HK。`old_nearest` 是离参考旧点最近的在表同牌。`offset_m` 是旧点到目标质心的距离，`site_gap_m` 是旧点到承载范围的距离。`landmarks_m` 按上表地物顺序记录目标轮廓至地物的间距。
- `nearest`、`second` 取全球 42,033 个旧站同牌中的最近两站。另查 20 公里内地址中的楼名，并比较本批入选点。六个补入点离原站至少 535 米，距离不能排除异名或错位重记。暂缓项仅以地块质心诊断，不导出站点。

四个可选参数分别指向本地缓存目录，不自动下载。`--mcd` 需要 `cn/card.html` 和 `fields/chinam/campaign.html`，`--notices` 需要公示页摘要 JSON，`--locations` 需要对应时间的 `SZ.json`，`--boundaries` 使用 `dec_city` 的市界缓存。原始网页与工作表不随包分发。

## 后续复核

初筛第 8 项的瀚海东岸随后在[跨境核查第 6 项](../dec_cross/)找到独立餐饮节点，并确认位于深圳。保留初筛的暂缓记录，最终只在跨境表计入一次。
