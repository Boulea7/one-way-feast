# 巴西北部及委内瑞拉的肯德基商场店

[复核表](review.csv) 建议恢复巴西 3 个、委内瑞拉 2 个原餐厅坐标，暂缓马瑙斯另 1 个点。马瑙斯两处建议点相距 1.646 公里，各自距最近旧站都超过 1,113 公里。这里按商场和城市定向核对，未查全两国。2026 年 12 月 26 日 UTC 查阅了公开资料，未实地核实入口和营业状态。

## 哪些点有证据

| 地点 | 公开资料 | 对应原点的依据 |
|---|---|---|
| 马瑙斯 Manauara Shopping | [商场分店页](https://manauarashopping.com.br/alimentacao/kfc.htm)列 Buriti 层，[开业报道](https://amazonashoje.com.br/cultura/kfc-inaugura-primeira-loja-da-regiao-norte-no-manauara-shopping/)记载 2024 年 6 月开业。 | 原点在商场内，距边界仅 1.94 米。距同商场麦当劳 15 米。边界或定位偏差会影响判定。 |
| 马瑙斯 Amazonas Shopping | [亚马孙州消防登记](https://sisgat.cbm.am.gov.br/portal/buscar-edificacoes?page=114) 20358 号与[企业登记汇总](https://casadosdados.com.br/solucao/cnpj/pn-rede-saudavel-restaurantes-ltda-14254829000559)同指二层 228 号铺。 | 原点在商场内，距边界 32 米。消防记录日期为 2024 年 7 月 18 日，网站包含申请中的项目，不能据此判定许可有效或门店仍营业。分页会变，可按 KFC AMAZONAS 核对。 |
| 贝伦 Parque Shopping Belém | [商场店页](https://parqueshoppingbelem.com.br/alimentacao/kfc.htm)与[商场目录](https://parqueshoppingbelem.com.br/lojas/)的检索索引可查，目录列二层。 | 原点在商场内，原地址 Rodovia Augusto Montenegro 4300 与商场一致。 |
| 马拉开波 Sambil | [商场店页](https://sambil.com/maracaibo/tiendas/kfc)列 Feria 层 F-93 号。 | 原地址列 Sambil 及 Feria 层，距同商场麦当劳 46 米。另一个 Foursquare 候选与本点相距约 40 米，只采用该组原 Overture 坐标。 |
| 巴基西梅托 Sambil | [商场店页](https://sambil.com/barquisimeto/tiendas/kfc)列餐饮区 F-17 号。 | 原地址列同名商场，距同商场麦当劳 68 米。Overture 与 Foursquare 共用上游，只取一次。 |

**暂缓** 马瑙斯 Sumaúma Park Shopping。原点写 Avenida Noel Nutels 1762，[州消防登记](https://sisgat.cbm.am.gov.br/portal/consultar-edificacoes?page=97) 21984 号列同街 761 号、铺位 4002 A。没有该商场边界，距同商场麦当劳约 205 米，未解决门牌差异。

## 核对范围和复验

- [人工证据](evidence.csv)按 [待核组](../../../data/review.csv.gz)编号记录。经[来源台账](../../../data/lineage.csv.gz)匹配[全球原点](../../../data/inputs/world.csv.gz)，要求同品牌、国家和经纬度原字符串一致，组内偏移为零。补充显示名称和商场地址，保留原始坐标。
- 巴西沿用[巴西核对](../../br/)同批已缓存的 OSM 商场数据，另选[三个商场面](geometry.csv)。以点为中心作 WGS84 等距方位投影估算到边界的距离。两个马瑙斯原点只有城市和店名，面内关系是关键证据。这批依据商场店页或登记资料独立核对，未要求入选巴西品牌活动。委内瑞拉两点有明确的商场地址，未核商场面。麦当劳只辅助确认商场位置。
- 为与 [record_points.py](../../../tools/record_points.py) 一致，nearest_id 和 nearest_km 对照[影片底表](../../../data/stores.csv)与[第一批补站](../../../data/updates/extra.csv)中的全球肯德基。采用半径 6,371.0088 公里的球面距离。所有建议点距旧点及彼此超过 1 公里。后续合并时仍需与同批建议点一起检查。此目录不更新路线。
- 从项目根目录运行下列命令，默认离线检查来源、距离、商场面和复核表字节。脚本加 `--write` 仅重建本目录的 review.csv。网页内容和营业状态不在离线检查范围。

```sh
python3 sources/field/amazon/audit.py
python3 -m pytest -q sources/field/amazon/test_amazon.py
```

商场面和相关衍生表含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 共享。餐厅点及上游授权见[项目署名](../../../NOTICE.txt)、[Foursquare](../../fsq/NOTICE.txt)、[Overture](../../overture/NOTICE.txt)和[逐条来源](../../overture/upstream.csv.gz)。品牌、商场、登记和报道网页仅作事实核验链接。
