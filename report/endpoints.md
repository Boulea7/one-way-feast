# 第一站、最后一站和最远的一跳

三份行程都从夏威夷出发。搜索时没有指定起点，恰好三条路线各有一端落在夏威夷。因为球面距离双向相同，[发布脚本](../tools/search.py)把这一端放在前面，方便比较。整条倒过来走也一样长。

## 多吃一个品牌，最远一跳反而短了

单独走麦当劳时，最长一段从巴西跨南大西洋到南非，长 **5,918.15 公里**。合并路线把跨洋地点改到了更北的地方，从巴西东北部 [Natal 的麦当劳](https://boulea7.github.io/one-way-feast/?view=stop&stop=m-2578e8bd9d62e)到塞内加尔[达喀尔的肯德基](https://boulea7.github.io/one-way-feast/?view=stop&stop=k-83b40ae44024b)，第 63,845 至 63,846 站相距 **3,001.73 公里**。巴西这一站可与[麦当劳 Natal Norte Shopping 分店](https://www.mcdonalds.com.br/restaurantes/natal/natal-norte-shopping-nns-nns)的门牌 2395 对照。塞内加尔在这批点里只有肯德基。[当地品牌资料](../sources/locators/kfc/locators.csv)不足以单独确认达喀尔这一站。

这样一来，合并路线的最长段就落在太平洋。片中夏威夷到塔希提岛的这段，在麦当劳路线里也有，站次从第 72 → 73 站变成了第 87 → 88 站。两条路线都在尽量缩短**总里程**，没有单独优化最长一段。下面的站号可以点开。

| 路线 | 最长段起站 | 最长段到站 | 球面公里 |
|---|---|---|---:|
| 肯德基 | [15 · Hilo](https://boulea7.github.io/one-way-feast/?route=kfc&view=stop&stop=k-ee4ab8ca5299e) · [夏威夷州分店](https://locations.kfc.com/hi/hilo/111-e-puainako-road) | [16 · Eureka](https://boulea7.github.io/one-way-feast/?route=kfc&view=stop&stop=k-1527186915a3a) · [加州分店](https://locations.kfc.com/ca/eureka/2245-broadway) | 3,747.08 |
| 麦当劳 | [41,255 · Búzios](https://boulea7.github.io/one-way-feast/?route=mcd&view=stop&stop=m-f0f1145754179) · [巴西分店](https://www.mcdonalds.com.br/restaurantes/buzios/buzios-centro-buz-buz) | [41,256 · Vredenburg](https://boulea7.github.io/one-way-feast/?route=mcd&view=stop&stop=m-8f5a5a14c9101) · [南非目录中的 Weskus Mall](https://www.mcdonalds.co.za/templates/_layout/location.php) | 5,918.15 |
| 两家一起 | [87 · Pāhoa](https://boulea7.github.io/one-way-feast/?view=stop&stop=m-3fb1a2bfc73b2) · [夏威夷州分店](https://www.mcdonalds.com/us/en-us/location/hi/pahoa/15-2714-pahoa-village-rd/38997.html) | [88 · Arue](https://boulea7.github.io/one-way-feast/?view=stop&stop=m-f3beeb0a0d2a7) · [市政府资料](https://www.arue.pf/les-elus-visitent-nos-entreprise-de-arue/) | 4,159.88 |

Arue 的证据较弱。市政府 2024 年文章用麦当劳描述邻近建筑的位置，[当地报道](https://www.tahiti-infos.com/Un-deluge-s-abat-sur-Tahiti_a221118.html)提到麦当劳环岛。它们支持地点判断，不能证实当前仍在营业。其余五处最长段端点的地址与表中品牌页面相符。

## 从哪家店出发，最终到哪里？

| 路线 | 首站 | 末站 | 全程球面公里 |
|---|---|---|---:|
| 肯德基 | [Līhuʻe](https://boulea7.github.io/one-way-feast/?route=kfc&view=stop&stop=k-418a5a6e0d056) · [3229 Kuhio Highway](https://locations.kfc.com/hi/lihue/3229-kuhio-highway) | [第 24,126 站 · 新西兰 Kaitaia](https://boulea7.github.io/one-way-feast/?route=kfc&view=stop&stop=k-88a153860b047) · Commerce Street | 486,205.27 |
| 麦当劳 | [ʻEleʻele](https://boulea7.github.io/one-way-feast/?route=mcd&view=stop&stop=m-6b724e518a276) · [4469 Waialo Road](https://www.mcdonalds.com/us/en-us/location/HI/ELEELE/4469-WAIALO-RD/17263.html) | [第 41,717 站 · 毛里求斯 Grand Port](https://boulea7.github.io/one-way-feast/?route=mcd&view=stop&stop=m-5f87092bd554b) · Beau Vallon 附近 | 547,113.70 |
| 两家一起 | [ʻEleʻele](https://boulea7.github.io/one-way-feast/?view=stop&stop=m-6b724e518a276) · 同一家麦当劳 | [第 65,843 站 · 毛里求斯 Rose Belle](https://boulea7.github.io/one-way-feast/?view=stop&stop=k-188f8c34e1b97) · Plaisance Shopping Village 肯德基 | 665,807.24 |

- **Kaitaia** 的样本地址为 239a Commerce St。[当地运营商](https://careers.restaurantbrands.co.nz/team-member/job/D8BFA7E36FFE2265C516E21B97CA509C)招聘页写 237–239，[物业资料](https://www.bayleys.co.nz/listings/commercial/northland/far-north/237-commerce-street-1696316)写 237。五条归组记录与选定点的最大偏差约 78 米，无法确认哪一个点对应入口。
- **Grand Port** 的样本没有街址，地区代码由地图匹配。[毛里求斯麦当劳目录](https://www.mcdonalds.mu/our-location/)中 Beau Vallon 的地图标记与样本相距约 37 米，支持这一分店判断。
- **Rose Belle** 的两条来源记录相距约 97 米。[肯德基分店页](https://order.kfc.mu/en/store-locator/kfc_rose_belle)列出商场 M03 铺位，地图坐标与样本选取的点一致。保留原表的 `check` 标记，因为[筛选程序](../tools/resolve.py)对采用 Overture 或 Foursquare 作为本组代表的点统一提示复核。

2026 年 12 月 19 日核对。以上判断没有改动[门店快照](../data/stores.csv)。从[行程表](../data/routes/)取每份表中 `leg_km` 最大的一行，它和上一行即为最长一段的两个端点。按 `id` 可查[归组记录](../data/lineage.csv.gz)中的 `offset_m`。商场、街道、入口和地图标记可能不同，点间距离不能代替实际航班或道路里程，也不保证能进店。

## 12 月 26 日补查

毛里求斯 [Beau Vallon 的品牌目录](https://www.mcdonalds.mu/our-location/)和 [Bo’Valon 商场名录](https://www.ascenciamalls.com/food-drinks/mcdonald-s)列出的电话号码相同。合并线第 88 站的证据弱一些。[Plan Tahiti](https://plantahiti.neologis.com/entreprise/11423-mcdonald-s) 将该店列在 Arue，当地媒体 [Tahiti Infos 12 月 2 日的报道](https://www.tahiti-infos.com/A-Arue-un-pole-de-sante-au-rond-point-de-Erima-pour-2028_a240294.html)也用这家店描述邻近设施的位置。报道中准备迁走的是医疗服务商 Isis。这里仍没有当天的品牌营业确认。
