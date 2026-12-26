# 英国餐饮卫生登记坐标核对

[Food Standards Agency 全国数据](https://ratings.food.gov.uk/open-data)按日更新。下载英文全国 CSV，含英格兰、苏格兰、威尔士和北爱尔兰。全国单文件无分页，不叠加地方包和威尔士语副本。[原文件信息](source.json)记录服务器时间、行数和 SHA-256。原始文件只在本机缓存。

- [登记候选](uk.csv)仅含 FHRSID、推定品牌、纬度和经度。用 https://ratings.food.gov.uk/business/ 加 FHRSID 回查官方记录。没有保存经营人、地址、评级或联系资料。
- [双向汇总](summary.json)将有坐标的候选与 [主库](../../data/stores.csv) 中同品牌、国家代码 GB 的点相互查找最近邻。采用半径 6,371,008.8 米的球面距离，阈值按未取整距离严格大于计算，单位为米。多个点可能指向同一记录。共享坐标按同品牌数值完全一致计算。
- [超过一公里的记录](far.csv)按距离从大到小排列。来源 fsa 对应 FHRSID，stores 对应主库 ID。距离仅提示复核，不证明缺店或闭店。坐标可能是邮编或楼宇代表点，登记和地图更新不同步，服务区两侧也可能共用地址。未移动、合并或补录任何主库点。

## 复现

在仓库根目录使用项目 Python 环境。默认离线重算双向统计和远点清单。加 `--extract` 会重新筛选本机缓存原表，加 `--download` 会先从官网更新缓存并重建整组结果。后两种模式会覆盖本目录中的提取文件和元数据。上游不保证提供历史版本。

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 nice -n 19 .venv/bin/python -B sources/fsa/audit.py
```

[筛选代码](audit.py)识别包含 KFC（允许间隔或标点）、Kentucky Fried Chicken 或 McDonald 常见词形的登记名，兼顾加盟商冠名。排除同姓、慈善机构、冰淇淋、烘焙、咖啡店、明确标注配送厨房及炸鱼薯条店等疑似无关记录。未按卫生分数或登记行业筛选。例如 FHRSID 1075399 的行业为进出口商，店名和门牌与 Hounslow High Street 172 号 KFC 相符。缺失坐标或超出纬度 49–61、经度 −9–2 的记录留空，不参加距离计算。只登记经营公司名、拼写不常见的门店可能遗漏。登记身份和实际开放状态仍需逐一核查。

## 署名

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Food Standards Agency, Food Hygiene Ratings, © Crown copyright 2026. [FSA copyright notice](https://ratings.food.gov.uk/crown-copyright). Selected and classified by One Way Feast. The FSA extract is separate from the route database. For project store IDs and comparisons see [NOTICE](../../NOTICE.txt).
