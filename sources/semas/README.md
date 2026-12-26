# 韩国商铺登记与路线主库对照

韩国小商户市场振兴公团（소상공인시장진흥공단，SEMAS）发布的[全国营业商铺资料](https://www.data.go.kr/data/15083033/fileData.do)为 2026-09-30 版。[官方目录](https://www.data.go.kr/catalog/15083033/fileData.json)列明 2026-10-30 发布，许可范围不限（이용허락범위 제한 없음），见[门户政策](https://www.data.go.kr/ugs/selectPortalPolicyView.do)。2026-12-26 获取。[来源记录](source.json)含原包 SHA-256 和分区行数。所用品牌判断和分组由 One Way Feast 完成。此提取表独立于路线主库，主库 ID 及对照结果的使用见 [NOTICE](../../NOTICE.txt)。

原包共 2,753,778 行。16 份 CSV 按上游划分为江原、京畿、庆南、庆北、大邱、大田、釜山、首尔、世宗、蔚山、仁川、全南光州、全北、济州、忠南、忠北。全南光州同属一份文件，字段为 전남광주통합특별시。世宗文件有 15,637 行，名称规则只找到 2 个 KFC 坐标，麦当劳为零。主库有世宗 DT 店 m-2fc82f58270d3。文件齐全也可能有门店缺口。

| 品牌 | 登记号数 | 登记坐标数 | 主库 KR 点数 | 登记距主库 >1 km | 主库距登记 >1 km |
|---|---:|---:|---:|---:|---:|
| KFC | 280 | 278 | 230 | 85 | 33 |
| 麦当劳 | 1,166 | 407 | 414 | 17 | 38 |

[kr.csv](kr.csv) 按同品牌经纬度数值完全相同分组，保留全部 상가업소번호，以竖线连接。可用编号在对应地区原表查回。编号属于登记系统，不能代替连锁店店号。同楼门店可能共享坐标，同一店也可能出现多个地址。[同名异址表](same_name.csv) 对规范化全名相同的 named 记录列出各坐标组最小编号与间距，供复查搬迁、同名、错址及微小偏移。未按距离强行合并。

[双向最近邻](nearest.csv) 的 origin 表示出发数据集，ids 是该侧编号，nearest_ids 为另一侧编号。对 [stores.csv](../../data/stores.csv) 中 KR 同品牌点按球面距离计算，半径 6,371,008.8 米，允许多对一。[汇总](summary.json) 的 gt_m 及明细 gt_1000m 都按未取整距离严格大于阈值计数。距离只提示复核，不能直接当作新增或闭店数。没有改动主库或路线。

## 名称筛选与复核

合并 상호명 和 지점명，统一全半角、大小写、空格及标点。识别 맥도날드、McDonald、MacDonald、KFC、케이에프씨、케이에프시 及完整炸鸡品牌写法，包含加盟商冠名与中溪站 한국맥도날중계역점 缺字特例。单独的 켄터키 或 맥도날 不足以识别品牌。剔除 모트맥도날드、足球培训等非餐饮误匹配，排除坡州 MA0101202311A0103900 的孤立音译，以及首尔两处与[公司地址](https://insc.kisc.org/motie/cor2/cor_view.jsp?corp_id=K0315405)和[总部资料](https://www.changupdo.com/franchise/10103)重合的登记。

signals 为名称证据，不能反映当前营业概率。named 表示餐饮业且品牌外有其他名称成分，generic 表示仅品牌或公司通称。other_sector 仅含两例行业冲突但分店名与门牌有旁证的记录。[木浦和平招聘](https://www.alba.co.kr/job/Detail?adid=148581726)对应 MA0101202505A0004761（咨询业），[昌原 Unicity 餐厅目录](https://www.diningcode.com/profile.php?rid=ZcyaGed0Y0Q7)对应 MA0101202506A0014369（便利店）。外部链接仅作核对线索，未导入其坐标。

- 龟尾玉溪 KFC 的 MA0106202201A0521566 距主库最近同品牌点 32.30 km。[114 目录](https://www.114.co.kr/search/detail?comp_id=931673&comp_tp_cd=INT&upjong_cd=851601)的分店名与门牌相符，值得优先核查。
- 反向最远的东海 KFC k-b4ee99aa06573 距登记候选 87.53 km。原表同地号有其他餐饮记录，未见明确 KFC 名称，营业状态待核。
- 原州阶段 DT 麦当劳 m-6d172d939b726 距最近候选 26.82 km。原表同门牌有 MA0101202209A0069941，名称 케이엘그룹단계 仅含疑似经营方和地名，未纳入。仅凭品牌名会漏掉这类记录。

## 复现

在仓库根目录运行。第一条仅用现有提取表重算最近邻及汇总。第二条从指定原包重建全组文件。官网按季度更新，历史包可能不再提供，程序会核对哈希。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 19 python3 -B sources/semas/audit.py
nice -n 19 python3 -B sources/semas/audit.py --extract ~/.cache/one-way-feast/field/Korea-Sep26.zip
```
