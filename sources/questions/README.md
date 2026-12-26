# 地图上的这四站，值得一趟绕行吗？

[门店表](../../data/stores.csv)把下面三处都列为 KFC。回查英文原名，三处都值得问一句。2026 年 12 月 26 日复核，保留原行程和编号，另算跳过它们的影响。没有证据说明它们都已关店。

- **中国玉树**。[地图旧点](https://www.openstreetmap.org/node/6787262985/history)在 2019 年只写了快餐和 `Burgers likes KFC`。2020 年一次[涉及 3,865 个对象的编辑](https://www.openstreetmap.org/changeset/88208185)给它加上肯德基品牌，英文名没变。[北京市发改委 2026 年 7 月的报道](https://fgw.beijing.gov.cn/fzggzl/zyhz/gzdt/yq/xggz/202607/t20260730_4799779.htm)称肯德基首次落地玉树。新店有据可查，旧点能否带人到新店仍待核实。
- **越南山罗**。唯一来源是 [2017 年的地图标注](https://www.openstreetmap.org/node/4832662522/history)。`KFC kind` 可能只是在描述快餐的类型。原记录没有品牌标签，也没有门牌可供比对。
- **埃及达哈布**。[地图原名](https://www.openstreetmap.org/node/9608289418/history)是 `KFC (not official)`。[归组表](../../data/lineage.csv.gz)还收了一条相距约 121 米的 Foursquare 记录，在[原始表](../../data/inputs/world.csv.gz)里只叫 `Kfc 2`。两处名字相似，仍缺少品牌确认。

为什么会丢掉括号里的提醒？[采集程序](../osm/collect.py)允许用英文名识别品牌，输出名称却依次采用本地名称、品牌和默认品牌名。山罗和达哈布都只填了英文名，于是限定词消失了。核对时要沿编号查回原始标签。

## 澳门的码头，为什么会落在青海？

麦当劳 `m-54ddd7cce300b` 坐标在青海，原地址却写着 `3/F Macau Ferry Terminal`。在[上游表](../overture/upstream.csv.gz)中，Overture 与 Foursquare 两条线索指向同一个 Foursquare 编号。相距 1,860.305 公里，澳门的 `m-d6609748ed33e` 另有[地图节点](https://www.openstreetmap.org/node/6852443142)和三楼 3006 号铺地址，与[澳门政府名单第 9 页第 45 项](https://www.gov.mo/zh-hans/wp-content/uploads/sites/5/2025/03/2025%E5%B9%B4%E7%A4%BE%E5%8D%80%E6%B6%88%E8%B2%BB%E5%A4%A7%E5%A5%AC%E8%B3%9E_%E9%95%B7%E8%80%85%E5%8D%A1%E6%B6%88%E8%B2%BB%E7%AB%8B%E6%B8%9B%E5%84%AA%E6%83%A0_%E6%8B%8D%E5%8D%A1%E6%9C%8D%E5%8B%99%E9%BB%9E.pdf#page=9)相符。建议仅保留澳门那站。为了能复算原行程，本页的四版仍保留两条记录。[错位及重复筛查](../conflicts/china/)

[试着同时跳过两站](https://boulea7.github.io/one-way-feast/?view=questions)。扩展版联合线路的玉树与青海错点相邻。单独略过分别少走 0.031 和 61.143 公里，一起略过则少走 68.00 公里。新的拉萨至西宁连线不能靠两项直接相加得到。

## 绕得远，值得查，也可能完全合理

逐站试算跳过一站能省多少路，影片混合线排在前两位的恰好都有品牌佐证。[智利 Punta Arenas 开业公告](https://global.kfc.com/press-releases/kfc-punta-arenas-the-end-of-the-world-s-bucket-is-here)点名 Espacio Urbano Pionero 商场（`k-7a6eb6120e41a`），[百慕大 Hamilton 分店页](https://kfc.bm/contact-us/)列出与样本一致的 Queen Street 21 号（`k-cca0f593fa39c`）。这些资料支持地点判断，不能保证到访当天营业。

影片混合线跳过玉树一站能少走约 **552 公里**。如果在同城找到了可信的新店位置，情况就不同了。假设新旧点相距 2 公里，保持站序换址，前后两段各自最多改变 2 公里，全程最多改变 **4 公里**。这只是三角不等式给出的例子，新店与旧点的实际距离尚未查明。

## 自己复算

在仓库根目录运行，使用 Python 3 标准库。第一条离线核对 [四站编号](points.json)、地图来源和编辑日期。第二条还会按站查询 OpenStreetMap 的公开节点历史，核对冻结记录对应日期的 `name:en`。

```sh
python -B sources/questions/check.py
python -B sources/questions/check.py --online
```

[脚本](check.py)读取[影片版](../../data/routes/)、[补站版](../../data/updates/)、[同点重排对照](../../data/records/control/)和[扩展版](../../data/records/)的三条行程。三处品牌疑点属于肯德基，另有一处麦当劳地址错位。

对连续三站 A、B、C，略过 B 少走的球面距离为 `AB + BC − AC`。起终点只扣相邻一段。三站一起略过时重新连接保留的站点，避免相邻删点重复计数。脚本逐表核对总里程并打印站次和结果，其他站顺序不变。若重新寻路，最短里程会变化多少仍是另一个问题。

地图标签 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。
