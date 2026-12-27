# 同一个链接，能证明是同一家店吗？

法国 Serris 的两条麦当劳记录曾指向同一页面。官网却分别列出 [1316 店](https://www.mcdonalds.fr/restaurants/mcdonalds-serris-val-d-europe/1316)和 [869 店](https://www.mcdonalds.fr/restaurants/mcdonalds-serris-ccial-val-d-europe-drive/869)，电话、服务都不同。我们把两家都留在路线里。

另一种情况出现在印度马图拉。两条记录把店名写进地址，另一条只写门牌。对照[路牌和分店资料](decisions.csv)，三条记录都指向 2 号公路第 158 公里、炼油厂对面的 A 地块。保留三个来源相互印证的 `m-60756f3b3840e`，其余两条都能查到归并依据。[并排看旧位置](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=addresses&case=m-8bd915ec108fc)

## 这一轮的结果

在 2026 年 12 月 27 日的最后一轮复核中，[56 个旧编号](remove.csv)归到 52 个保留编号，涉及 15 个国家和地区。其中麦当劳 33 条、肯德基 23 条。归并依据包括 25 组不同写法的门牌、8 组商场或楼层铺号和 23 组同店页面。18 组的两点相隔超过 500 米，9 组超过一公里。定位误差和迁址都可能造成这种现象。

- [门牌与铺号](decisions.csv)逐项记录本次判定、两点间的球面距离、原地址、依据和来源网址。`merge` 表示 `id` 并入 `other`，`distinct` 表示有证据支持不同门店。葡萄牙 Palácio do Gelo 与墨西哥 Anillo Periférico 各有一组资料相互冲突或不够完整，列为 `hold`，双方仍在表内。
- [五处修订](corrections.csv)仅更新文字。包括加拿大 Airdrie 的城市拼法、葡萄牙 Setúbal 的门牌、维也纳 Gasometer A 的铺位、法国 Déols 的门牌及 Chamouille 度假村的地址。进入度假村是否需另购凭证待核。保留的坐标仍有误差，特别是英国 Cribbs Causeway 和法国 Buchelay。
- 这批记录已计入[补漏版](../../../data/fieldcheck/)。[标准化地址筛查](../dec_address/)保留归并之前的同址分组，两处名单会有重叠。各批次只按唯一门店编号计入总变更表。分店页与地图并非实时营业证明。

## 如何找出候选

1. 从[复核版](../../../data/revised/)的有效编号出发，用[来源关联表](../../../data/lineage.csv.gz)找到地图对象和定位器条目。通读地址中相近的店名、商场、邮编、铺位和道路写法，再以品牌页、商场目录、商户清单或其他位置资料逐项比对。门牌与铺号为抽查，未覆盖全球所有可能拼法。
2. 在 [QLever 的 OSM 数据](https://qlever.dev/api/osm-planet)运行[店页查询](pages.rq)。当次响应共 53,119 行，原 CSV 的 SHA-256 为 `5ce2a732001e73b8a4985383d280c8f576ca4aeebfe86ed81ce3f406f82b55ca`。另取 [All The Places](../../atp/) 定位器的分店网址。这些网站和地图随时间变化。
3. 主机名去掉 `www.`，路径去两端斜杠、解码百分号并转小写，忽略查询参数和片段。筛选品牌相关域名、至少五字符的路径以及含 2 至 4 个编号的小组，比较同品牌、同国家或地区的编号。相同网页只能提出线索。链接里可能有导向不同店的参数，地图也可能引用了另一家分店。
4. [125 行店页摘录](page-refs.csv)对应 [81 对候选](web-pairs.csv)。23 对归并，1 对有证据支持两店，8 对存在店号或店名冲突，另 49 对共用目录或通用页面。后两类不据此归并。[九处葡萄牙地物摘录](units.csv)保留铺号等线索，包含原点表缺少门牌的 Viana 2.044 铺。

## 离线复算

在仓库根目录运行 `python3 -B sources/field/dec_identity/audit.py`。脚本从随附摘录重建候选对，检查原始编号、距离、地址、店号、保留方向与修订字段，逐字节比对 [remove.csv](remove.csv) 和 [extra.csv](extra.csv)。加 `--write` 可重建这两份表。网站内容、真实营业情况和人工判断需要另外复查。

地图对象 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，适用 ODbL 1.0。定位器摘录来自 [All The Places](https://www.alltheplaces.xyz/)，适用 CC0 1.0。其他来源及合并数据许可见[项目声明](../../../NOTICE.txt)。
