# 麦当劳中国补站复核

2026-12-31 UTC。对照 [v1.9.1 的 67,458 站](../base191.py)，11 个城市的 29 条线索中补入 **28 站**，其中 25 站标记 `check`，另暂缓 1 条。11 站定位到楼体，17 站只到地块。名单、许可和地图都不能保证今天营业、公众可进入或路线点恰好在店门口。

## 如何辨别同址门店

- 上海金汇天街。上海市商务委[早餐项目第 107 项](https://sww.sh.gov.cn/zwgkgfqtzcwj/20231109/4d8ff3933fff4837b22f3538b4a8444e.html)、[外卡第 15784 项](https://sww.sh.gov.cn/cmsres/ae/ae6658e3f1e646d5b6b5ac8c248309cc/6c5492862a5bd2d562a54410489fd0f2.pdf#page=344)和品牌活动第 2045 项都指向南行港路 388 号。21、22 铺计一家麦当劳，肯德基 SH1173 另计。静安裕通路 89 号采用地块，外卡 11950 只核项目名。徐汇正大乐城保留品牌和外卡的龙华中路 598 号，地图楼体另标中山南二路 699 号，两路都临商场。
- 深圳坂田。麦咖啡表 0 第 31 页第 6 行把两层铺位列为一家。[龙岗区政府的开业报道](https://www.lg.gov.cn/xxgk/xwzx/zwdt/content/post_11594775.html)和地图外层地块把万致天地与坂田万科广场联系起来。保留东坡街与东坡路差异。附近旧点的地图版本早于[商场开业](https://www.lg.gov.cn/zjlg/qwlg/cy/sh/content/post_12860426.html)，旧店身份仍待核。
- 福州闽侯。[9 月食品经营许可](https://www.minhou.gov.cn/xjwz/zwgk/zdlyxxgk/spaq/xzsp/202610/t20261010_5380279.htm) JY23501010023387 与[品牌活动第 854 项](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)均指向 69 号 1F1029。第 776 项是 79 号得来速。与[肯德基 1015 铺](../dec_host/review.csv)共用改名后祥禾天地的地块中心，地图上相距零米不能推算步行距离。
- 上海新梅广场暂缓。早餐项目 60 和麦咖啡组 1181 地址相合，附近旧站 `m-7920a78e541ed` 只写浦东南路。它距另一商场不足 8 米也不足以认定其归属。

## 怎样查证

[判定表](review.csv)的纯数字编号对应[麦咖啡分组](../dec_coffee/)，`coffee_refs` 按表号、页码、格行排列。`23.107`、`24.61` 为上海早餐表年份和序号，`mh` 为闽侯。[公示对照](evidence.csv)只收录 26 个已补入且“麦当劳”加品牌原店名逐字命中的站点。静安仅按项目别名查到上海第 47 页第 5 行，闽侯未命中，两者均不建立精确关联。

[补充资料](documents.csv)中 `22`、`23` 为品牌礼品卡和活动表，从表头后第 1 行起算，摘要取店名、换行和地址。`card` 核对上海外卡地址摘要，`tenant` 只核同址其他商户。`2023`、`2024` 取早餐表各单元格文本，NFKC 归一后去空白，以竖线连接。`permit` 取许可行第 1、2、7、9、10 格，以竖线连接。摘要均为 UTF-8 SHA-256。`site` 记录人工核对的项目资料。

[测算](checks.csv)按[地图轮廓](places.geojson)质心取七位小数，半径为到最远外环顶点的球面距离向上取整。道路距离按判定表顺序，先在经纬度平面求最近点对。广州至泰、徐州铜山万达和保定未来石万达的半径分别为 247、250、258 米，超出此前[商场批次](../dec_sites/)的筛选范围。本次逐项核对品牌两期地址、公示店名和道路后保留地块，均标记待核。地图数据 © OpenStreetMap contributors，[ODbL 1.0](https://www.openstreetmap.org/copyright)。

在仓库根目录运行 `python -B sources/field/dec_counter/audit.py` 只读离线复算。加 `--write` 重建测算、公示对照及[新增站点](extra.csv)。可另给 `--html DIR`（shBk23、shBk、mh09、mhJul 四份 .html，需 BeautifulSoup）、`--history DIR`（giftcard-available-stores.html、20230629-LBS-Store.html）、`--sww FILE`（外卡 PDF，需 pdftotext）、`--pbf FILE`（2026-12-29 中国地图原始提取，需 osmium）。麦咖啡 PDF 复算见[分组说明](../dec_coffee/)。脚本不联网，项目报道仅提供出处供人工复查。

同址对照表中，`same_site_kfc` 只查 v1.9.1 已有的肯德基。23.107 的同楼店 SH1173 在本次[肯德基补录](../dec_shopfront/)时进入路线。两条记录的地图对象、经纬度和铺号由[场地检查](../dec_models/audit.py)跨表复核。早餐表用摘要核对原行，项目名称、楼栋与商铺的对应关系由人工逐条阅读。
