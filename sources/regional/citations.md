# 按店号查，和按距离查，会到同一家肯德基吗？

[打开广州案例](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=GZ3159) · [下载对照表](citations.csv) · [复算脚本](citations.py)

补漏版有 **600 个中国内地肯德基站**在核查依据中明确写出区域目录编号，涉及 591 个目录格点。按编号找到 A 站，再从该编号的格点找最近的肯德基站。545 次找到 A 站，另 **55 次**找到其他站，涉及 54 个不同的最近站。两种查法有分歧，不能据此认定漏店、重记或应当改坐标。

## 三个例子

- [广州 · GZ3159](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=GZ3159)　两家都写着 101 铺。引用 GZ3159 的是芳园路 66 号铭丰广场，距格点约 612 米。最近的是琶洲大道 170 号星河湾中心，距格点约 367 米，自身引用 GZ3371。两站相距约 340 米，均保留待核标记。[两处地址的依据](../field/dec_host/README.md)
- [晋江 · MAI007](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=MAI007)　朴里服务区跨线大楼二层有 [A 区一店](https://www.jinjiang.gov.cn/xxgk/zfxxgkzl/bmzfxxgk/scjdglj/zfxxgkml/202402/P020240229602016387249.pdf#page=85)和 [B 区二店](https://www.jinjiang.gov.cn/xxgk/zfxxgkzl/bmzfxxgk/scjdglj/zfxxgkml/202402/P020240229602016387249.pdf#page=86)。两站参考点相距约 97 米。MAI007 对应一店，格点却离二店 MAI008 近约 19 米。
- [深圳 · SZ1173](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=SZ1173)　信义领御与 TCL 国际 E 城的参考点相距约 1,111 米，到格点的计算距离分别为 632.559 米和 631.574 米。后者只近 0.985 米。目录经纬度仅保留两位小数，坐标系未注明。这个不足一米的差值无法判定实际店址。

## 名单边界

只取[补漏版门店表](../../data/fieldcheck/stops.csv)中品牌为 `kfc`、地区代码为 `CN`、`basis` 栏明写[内地目录](cn-kfc.csv)编号的记录。每个入选编号只对应一个引用站。主链接、补充链接或文字说明可能同时提到邻店，均不据此自动配对。例如[深圳名骏豪庭](../field/dec_cross/README.md)的材料同时涉及 SZ1298 与 SZ1075，依据栏没有明写店号，此表未收录。

目录共有 15,725 个编号，含非餐厅业态。不能把其余编号都视作遗漏，也不能据此确认在营。600 条中有 331 条引用站带待核标记，55 条分歧中有 33 条带此标记。对照不增减站点，也不把目录格点用作路线坐标。

## 字段

| 字段 | 含义 |
| --- | --- |
| `code`、`region` | 目录编号和省级地区。编号按文本读取 |
| `station_id`、`kfc_seq`、`both_seq` | 引用站 ID、肯德基单品牌站号、联合路线站号，均取自补漏版预设路线 |
| `precision`、`check` | 引用站的定位层级和待核标记。餐厅参考点 `poi` 66 站、建筑 `building` 256 站、地块或设施 `block` 278 站。`check=1` 表示原站标记包含 `check`，0 仅表示无此标记 |
| `nearest_id`、`nearest_kfc_seq` | 距格点最近的肯德基站 ID 及其单品牌站号 |
| `cited_m`、`nearest_m`、`between_m` | 格点到引用站、格点到最近站、两站之间的球面距离。单位为米，小数位用于复算，不代表实际定位精度 |
| `different` | 两个站的 ID 不同记 1，相同记 0 |
| `station_line`、`directory_line` | 引用站在 `data/fieldcheck/stops.csv`、编号在 `sources/regional/cn-kfc.csv` 的原始记录行号。两表均从 1 起算，表头占第 1 行，排序或筛选后请按 ID 查找 |

## 复算

在仓库根目录运行 `python -B sources/regional/citations.py`。脚本离线重算并逐字节比对 CSV。用 `--write` 可重新生成。

取地球平均半径 6,371,008.8 米，按球面短弧计算距离。先用格点至引用站的距离限定纬度范围，另留 1 厘米余量，再求最近站，等距时取肯德基站号较小者。候选范围包括全球 25,141 个肯德基站。独立复核将坐标转为三维单位向量，逐条遍历全部候选，按弦长选最近站，再用向量叉积和点积求圆心角。600 条的最近站 ID 全部一致，三类距离与 CSV 的偏差均小于 0.0005 米。

目录位置数据 © 2026 [BizLocationDB](https://bizlocationdb.com/locations/kfc)，2026 年 8 月 13 日列表，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。此表提取编号、地区并计算距离。见[目录来源与修改](README.md)、[项目署名与数据许可](../../NOTICE.txt)。地图 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)。
