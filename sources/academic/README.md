# ChinaTravel 的武汉麦当劳样本

**人信汇店值得优先核查。** 在三种坐标系假设下，它距本次路线中最近的麦当劳均超过 3 公里。把所有带坐标的麦当劳候选都算进去，最近的也相距 1 公里以上。数据集没有说明坐标系、逐店采集日期和最近营业状态，无法确认实际误差小于 500 米。四条记录只供核对，未加入路线。

## 来源与许可

[restaurants.csv](restaurants.csv) 摘自 LAMDA-NeSy、Jie-Jing Shao 等人的 [ChinaTravel Sandbox Environment Database](https://huggingface.co/datasets/LAMDA-NeSy/ChinaTravel-Sandbox/blob/2a59328eccab17df86e5201f2d238ddede7f2b5f/README.md)，版本 2026.08.2，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。2026-12-26 UTC 核查。按名称筛选后仅保留城市、原始编号、名称、菜系及未经变换的经纬度，转为 CSV。此文件单独按同一许可提供。

[论文附录](https://arxiv.org/html/2412.13682v1)介绍了从公开信息构建旅行规划数据库的过程。十城中文餐厅表共 4,655 行，以麦当劳、麥當勞、McDonald、肯德基、KFC 匹配名称，英文忽略大小写。命中 4 家武汉麦当劳，均标为快餐简餐，没有肯德基。12,172 行中文 POI 索引命中同样的城市、店名和坐标，不能重复计数，也不能用它独立确认营业。

## 距最近同品牌点的距离

单位为米。每格依次列出距[路线门店](../../data/stores.csv)和[全量候选](../../data/inputs/world.csv.gz)的最近距离。保持样本原始值，将项目内 WGS84 点分别保持原样、转为 GCJ-02 或转为 BD-09，再以平均地球半径 6,371,008.8 米计算球面距离。各列最近的门店可能不同。

| 武汉麦当劳 | 原样 | GCJ-02 | BD-09 |
| --- | ---: | ---: | ---: |
| 佳丽店 | 375 / 194 | 212 / 186 | 394 / 179 |
| 汉商银座店 | 677 / 677 | 92 / 92 | 401 / 401 |
| 永旺购物中心餐厅 | 692 / 692 | 132 / 132 | 832 / 832 |
| 人信汇店 | 3,344 / 1,261 | 3,841 / 1,165 | 4,529 / 2,068 |

汉商银座店在路线中有同名地址，按 GCJ-02 比对相差 92 米。一个同名参照不足以确定整表坐标系。人信汇店最近的候选均为 Foursquare 编号 `4ff003d8e4b0e1983318ea6b`，没有分店名与地址，[筛选台账](../../data/lineage.csv.gz)标记为 `stale_or_undated`，不能认定为同一家。

对照使用的路线和候选含 © OpenStreetMap contributors 数据，适用 [ODbL 1.0](https://www.openstreetmap.org/copyright)。来源详见[项目许可说明](../../NOTICE.txt)。

## 复算

从仓库根目录执行。第一条需要 PyArrow（核查用 26.0.1），只读下载两份固定版本的小表，在内存中核对 SHA-256、筛选结果和样本。后两条离线计算，需要 [coord-convert 0.2.1](https://pypi.org/project/coord-convert/0.2.1/)。

```sh
python3 -B sources/academic/audit.py --verify-source
python3 -B sources/academic/audit.py
python3 -B sources/academic/audit.py --candidates
```
