# 三个市场，82 条商场线索

与 [v1.9.0](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck) 对比，新增 21 站，暂时移出 1 个无法确定身份的旧点。以下三份子目录保留初筛和当时的保守建议。最终采用的条目见[新增表](extra.csv)和[移出表](remove.csv)。

| 市场 | 核查 | 新增 | 来源与保留意见 |
| --- | ---: | ---: | --- |
| [印度](india/) | 61 | 麦当劳 7 | 品牌运营方、商业设施和地图三方核对。均按建筑或地块估位并标待核 |
| [阿联酋](ae/) | 12 | 肯德基 5 | 商场官方目录、楼层和地址。另审 3 个 Dalma Mall 麦当劳旧编号 |
| [越南](vn/) | 9 | 肯德基 9 | 8 家通过初筛。第 5 案在补查后带疑点纳入 |

新德里 Netaji Subhash Place 的新增点距 Pacific Mall 旧站约 224 米。[麦当劳运营方](https://mcdindia.com/)分列 Pacific Mall 和 Unity One Elegante 两个门店，商场和联系方式均不同。前者的铺号也可在 [Pacific Mall 租户页](https://www.pacificmalls.in/nsp/food-flavours/mcdonald-s)交叉查询。地铁站名相同，仍保留独立站号。

[Dalma Mall](https://www.dalmamall.ae/stores/mcdonalds/) 和[该商场另一楼层的页面](https://www.dalmamall.ae/stores/mcdonalds-ff/)指向两个铺位。另有一条同名记录 `m-a6ed83b6d1f6f` 距商场轮廓约 12.56 公里，无法判断对应哪一处。保留两个有依据的点，移出第三个，`same_as` 留空，未作闭店判断。

河内 Vincom Mega Mall Smart City 的新店招聘只能证明筹备。补查[品牌招聘列表](https://tuyendung.kfcvietnam.com.vn/danh-sach-tuyen-dung?pagenumber=2&province=376)和[外送菜单](https://shopeefood.vn/ha-noi/ga-ran-kfc-vincom-smart-city)，三层 L3-26 与商场对应。品牌汇总表仍有缺项，保留待核标记。

## 复核方法

在仓库根目录执行 `python sources/field/dec_centres/audit.py`。脚本使用 [base190.py](../base190.py) 恢复三份初筛表使用的相同基准，依次运行各自的地图和距离复算，再复现本轮的编号、表格和补充材料链接。`--write` 生成本层两个 CSV。个别子表的独立工具需要指向当时的 v1.9.0 存档，直接复核新版本请使用本层入口。

21 站中有 13 站带 `check`，含 1 个地图兴趣点。所有地址均为不同日期的公开记录，无法据此确认今日营业、用餐区开放或准确入口。地图 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，采用 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。其余资料权利及变更说明见各市场子表与[总说明](../../../NOTICE.txt)。
