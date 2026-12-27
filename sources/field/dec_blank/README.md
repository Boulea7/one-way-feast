# 从麦当劳公示里找回 18 个空白地区

上两轮筛查后，[品牌公示](../../cn/disclosures.csv)还有 70 个地区在地图上找不到一家麦当劳。2026 年 12 月 27 日 UTC 复查其中的商场、超市、道路交叉口及餐厅名称。先从历史名单、商场和地方资料整理出 68 个地区的 142 条线索，其中 128 条能在本次公示里按地区和完整名称唯一匹配。它们只用于缩小检索范围。对照门牌、楼宇、同名异店和历史站点后，仅采用 [20 处麦当劳](cases.csv)。

在 7 个地标还分别核到了肯德基。两个品牌各自计一站，保留相同参考坐标，不给任一家虚构入口或错开位置。这 27 个编号来自 18 个地区，其中亳州和萍乡各有两家麦当劳。[完整分区统计](../dec_city/fieldcheck.csv)仍列 52 个空白地区，共 117 行公示。

## 核对过程

- **麦当劳。** 在[店名索引](../../cn/notice-lookup.csv)中核对地区、页码、行号与完整店名摘要。保留 20 个不同名称，要求每行证照链接只涉及一个数字目录。有公示只证明该行存在，还须找到能支持位置的公开地标和地址。
- **肯德基。** [BizLocationDB](../../regional/) 中的 7 个编号均被归为餐厅名。6 个再与 Drive Thru Index 同编号的价目页及地址比对，`KHN054` 用独立商户资料核实。未另计同址的肯悦咖啡。两位小数的目录格点仅用于查错，路线坐标取自地图轮廓。
- **位置。** 9 个编号使用建筑中心，16 个使用商业地块中心，另 2 个使用商场内的超市地图点。地块与超市均标 `block`。每个面中心都落在轮廓内，`radius_m` 是从参考点量到最远轮廓顶点的球面距离向上取整。景德镇和奎屯的超市节点没有半径。所有新增点距复核版最近同品牌点均超过 1.5 公里。另用 314 个行政区域的陆地面核对每个完整轮廓。
- **地址。** 盘锦保留品牌店名中的「渤海南路」，街道按[市规划](https://www.panjin.gov.cn/html/2527/2021-05-21/content-130923.html)和[文旅局说明](https://wlgdj.panjin.gov.cn/2022_04/19_09/content-369301.html)填写渤海路。潜江两店的商场门牌取自[同楼餐饮公示](https://www.hbqj.gov.cn/xxgk/xxgkml/szfxxgkml/gysyjs/spypaq/ggfw/202606/t20260626_5965839.html)。宿州银河三路与拂晓大道交口东北侧的楼宇未标名称，用路口方位、万达公交站、规划和分店地址共同定位，没有采用另一家 CBD 万达。

## 暂缓的线索

哈密的[天山东路](https://www.yizhou.gov.cn/xjhm/qzwjw/202301/493341fe2bb84f3d864cf8cfa6df7125.shtml)与[广场南路](https://www.yizhou.gov.cn/xjhm/ylws/202011/4d4646b06be24b839d6076e7ca23e976.shtml)记录不足以确认同名场所。凯里南站的[铁路用地](https://www.openstreetmap.org/way/1574085926)横跨两公里以上，无法代表餐厅所在站房。盘锦兴隆大厦与兴隆二百[分处不同地段](https://www.panjin.gov.cn/html/2535/2026-10-24/content-153843.html)。萍乡天空里与天虹也未按相似名称并作一个位置。

## 复算与许可

运行 `python3 -B sources/field/dec_blank/audit.py` 核对 [补点表](extra.csv) 和 [证据表](evidence.csv)。`--write` 可重建两表。加 `--boundaries 路径` 从[已校验的边界缓存](../dec_city/)复测整个几何的归属。证据表的 `road_m`、`grid_km`、`nearest_km` 分别是到所列道路的最近距离、与目录格点的距离、到上版最近同品牌站的距离。前者做局部平面近似，后两者使用球面距离。

[地图摘录](geometry.json)及[带日期的查询](places.ql)对应 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。目录位置数据 © 2026 [BizLocationDB](https://bizlocationdb.com/)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供，选取公开编号并计算距离。原品牌页、媒体和政府资料的链接见输入表，未转载证照与价目表。
