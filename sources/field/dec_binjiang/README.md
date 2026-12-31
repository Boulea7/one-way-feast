# 杭州滨江三处补录与十三处未新增记录

2026 年 12 月 29 日，按 v1.8.1 的 66,718 站复核杭州、南京、重庆共 16 处线索。**只补入滨江两家麦当劳和一家肯德基，均带 `check`。** 下表的半径描述建筑或地块范围。政府记录与历史地址能支持门店身份和大致位置，不能证明目前营业、公众准入或入口位置。

[逐店判断](review.csv) · [政府与品牌来源](citations.csv) · [地图](places.geojson) · [邻店核对](checks.csv) · [补入记录](extra.csv)

## 三处如何辨认

三处均由人工核读滨江区 2024 年度量化分级扫描件（杭高新市监〔2024〕20 号，2024 年 12 月 27 日签章）。页码从 PDF 首页起算，行号是表内序号。

|门店|原件与地址|辨别同址记录|地图参考与半径|距最近同牌旧站|
|---|---|---|---|---:|
|麦当劳 · 滨江江陵路鑫都汇得来速|[第 16 页 121](https://zjjcmspublic.oss-cn-hangzhou-zwynet-d01-a.internet.cloud.zj.gov.cn/jcms_files/jcms1/web2945/site/attach/0/4d4ddbdd584741c09c3a8e83e18273fe.pdf#page=16) 江陵路 336 号鑫都汇大厦 2 幢 101-1 室|品牌活动表第 3833 行与礼品卡表第 4359 行都指向滨康路与江陵路口、同一铺号。DT 与得来速合计一次。|[商业地块](https://www.openstreetmap.org/way/653407330) 115 米|2,090.17 米|
|麦当劳 · 滨江金盛嘉悦|[第 30 页 374](https://zjjcmspublic.oss-cn-hangzhou-zwynet-d01-a.internet.cloud.zj.gov.cn/jcms_files/jcms1/web2945/site/attach/0/4d4ddbdd584741c09c3a8e83e18273fe.pdf#page=30) 东冠路 611 号 9 幢一层 102 号|活动表第 3854 行与礼品卡表第 4361 行均写金盛嘉悦广场。旧店名美博生活广场只作地址旁证。|[零售地块](https://www.openstreetmap.org/way/1119501980) 94 米|1,491.76 米|
|肯德基 · 滨江宝龙 HZ1120|[第 31 页 395](https://zjjcmspublic.oss-cn-hangzhou-zwynet-d01-a.internet.cloud.zj.gov.cn/jcms_files/jcms1/web2945/site/attach/0/4d4ddbdd584741c09c3a8e83e18273fe.pdf#page=31) 滨盛路 3867 号宝龙城 3 幢 201-7/201-46 室|[分店页](https://drivethruindex.com/restaurants/cn/zj/%E6%9D%AD%E5%B7%9E/kfc-HZ1120?lang=zh-hans)与[商户表](https://api.jifenfu.net/cmpay/web/common_kfc_address.html)同门牌。两个铺号合计一家。相同粗略坐标的 HZ8816 为肯悦咖啡。|[商场楼体](https://www.openstreetmap.org/way/539975335) 171 米|2,962.40 米|

宝龙城最近的在表肯德基 `k-4a10ae69c01bf` 位于复兴路 103 号。较近的 `k-36b7cb7852b8f` 来自[未采纳记录](../../../data/review.csv.gz)，无门牌，距商场楼体质心 496.02 米，距[整个商业地块](https://www.openstreetmap.org/way/171897005) 286.44 米。同店与否未定，未复用其编号或坐标。鑫都汇附近的未采纳点 `m-11c731880d7d8` 英文地址也写 336 号鑫都汇，同样不单独计数。

## 其余记录

- 六处 `manual` 只保留供人工复核。南京万汇城北区、滨江海威领界、中海国际、中赢星海、智慧之门缺少能按同样流程匹配的商户记录。万汇城三条抽检行按同址合并。双城国际缺少匹配的品牌历史表地址，未定位到 4 幢。
- 六处 `hold` 暂缓。重庆新巴南万达和巴南华熙分别有路名、铺号冲突。杭州滨江星耀与中海国际相隔 475 米，菜单铺号重复，地块期别仍待核实。立业园、天寓只定位到住宅地块。南京侨悦路只有道路中心线。
- 一处 `covered` 已有站点。麦当劳滨江星耀城二期对应 `m-aef559d677ecb`，位置在二期地块内。另将[重庆鱼洞餐厅的注销公示](exclusions.csv)单列，不计入 16 处。

## 证据范围

- [政府文件清单](government-files.csv)记录五份 PDF 的网址、大小、HTTP 修改时间和 SHA-256。重庆公示仅记录必要行号和网址，TR 从表题、表头算起。食品批次日期不能作营业日期，许可证有效期也不能证明未注销。
- [公示索引](../../cn/notice-lookup.csv)中的七处麦当劳名称、城市、页、行和单一证照链接数均与 2026 年 12 月 26 日存档相符。[evidence.csv](evidence.csv)仅关联两处新增站。[历史表索引](documents.csv)取[礼品卡表](https://www.mcdonalds.com.cn/page/giftcard-available-stores/)与[活动表](https://www.mcdonalds.com.cn/news/20230629-LBS-Store)的八行，首条数据为第 1 行。摘要按原店名、换行、原地址的 UTF-8 字节计算。两行 `name_matches=0` 仅核地址。
- 肯德基[区域目录](../../regional/cn-kfc.csv)来自 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 分类整理。坐标只到两位小数，坐标系未知，`regional_m` 仅供粗筛。分店页与目录可能共源。分店摘要取 12 月 29 日摘录的首个结构化 `streetAddress`，展示地址省去促销字样。[商户数据](https://api.jifenfu.net/cmpay/web/js/address.js)的杭州行在第 246 行，行内第 73 项为唯一匹配滨江宝龙或滨盛路 3867 号的记录。摘要取解码后的整条字符串，均按 UTF-8 计算 SHA-256。
- 地图数据 © OpenStreetMap contributors，按 [ODbL 1.0](https://www.openstreetmap.org/copyright) 提供。[sites.ql](sites.ql)列出 66 条 way。GeoJSON 按经度、纬度排列，采用 WGS84。经纬度平面质心保留七位小数，半径取至最远轮廓顶点的球面距离向上取整。道路与地块间距先在平面求最近点，再按地球平均半径 6,371.0088 公里计算。侨悦路的线质心仅用于周边排查。
- `case` 关联各表。`nearest`、`second` 为全球在表同牌最近两站，`history` 为最近未采纳同牌点，`old_nearest` 是离该未采纳点最近的在表同牌站。`history_to_host_m` 量到候选轮廓，宝龙城量到整块商业用地。`batch_peer` 包含本批未新增项。入选点还检查周围 20 公里同牌站名和地址的别称，无法排除错位或无地址旧点。

## 离线复验

在项目根目录运行 `python -B -m sources.field.dec_binjiang.audit`。默认校验七份输入，调用 `sources.field.base181.stops()` 复原基准，核对公示、编号、地物、旧点和距离，逐字节比较 `extra.csv`、`checks.csv`、`evidence.csv`。加 `--write` 只重建这三份输出。

以下参数均可单独使用。原件与完整网页不随包分发，脚本不联网。扫描件核对整份文件摘要，行文仍需人工阅读。另四份文本 PDF 用 `pdftotext` 复核指定页的关键字。

```sh
cache="$HOME/.cache/one-way-feast"
source_dir="$cache/qa/proof181/cn-next"
python -B -m sources.field.dec_binjiang.audit \
  --pdf "$source_dir" --locations "$source_dir" --branches "$source_dir/export/branches.json" \
  --mcd "$cache" --notices "$cache/field/cn-public" --bank "$cache/qa/proof17/bank" \
  --boundaries "$cache/qa/proof16/city"
```
