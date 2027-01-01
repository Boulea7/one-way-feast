# 单程食旅 · One Way Feast

**从一家店出发，一路不折返，能吃遍全球的麦当劳和肯德基吗？**　[English](README.en.md)

[![从零米到月亮，播放三分钟正片](docs/moon.jpg)](https://boulea7.github.io/one-way-feast/?view=moon)

**[看三分钟正片](https://boulea7.github.io/one-way-feast/?view=moon)**　·　[转动 3D 地球](https://boulea7.github.io/one-way-feast/)　·　[下载 4K 中文字幕版](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-4k-zh.mp4)　·　[Blender 工程](studio/feature/)　·　[十三部影片](https://boulea7.github.io/one-way-feast/?view=watch)　·　[所有成品](https://github.com/Boulea7/one-way-feast/releases)

[地图数据 © OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [数据来源与许可](NOTICE.txt)

沿公路走，三条路线都无解。夏威夷与美国本土没有公路相连。即使只走加拿大，三条各有一个出口的支路也容不下只有两个端点的行程。影片把这道题摆成了一座[可以看见回头路的微缩路网](report/roads.md)。

如果允许沿地球表面两点间的最短弧跨海，就可以排出一条单程路线。我们分别求解三次，起点、终点自由，每个门店编号恰好访问一次。**这是一份仍有缺口的地理研究，实际交通不能照图走。**

## 选一条路线

地球上按下一家店的品牌给路线着色。麦当劳是金黄实线和圆点，肯德基是红色虚线和方点。点「起点」查看第一站。也可以搜索地址，选一家店重新出发。

[场地版 v1.9.2](data/fieldcheck/) 共收录 **67,666 个编号**，对应 **67,594 个地图位置**。针对这些固定坐标，三条预设路线的长度都比各自的理论最短长度多不到 1%。点路线名称逐站查看，或点路线票保存带有二维码的地球图片。

| 路线 | 起点 → 终点 | 站数 | 球面里程 | 与最短路的差距上限 | 保存 |
|---|---|---:|---:|---:|---|
| [只吃肯德基](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=kfc) | 夏威夷 Līhuʻe → 新西兰 Kaitaia | 25,185 | 495,840.70 km | 0.46% | [路线票](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=kfc&view=postcard) |
| [只吃麦当劳](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=mcd) | 夏威夷 ʻEleʻele → 毛里求斯 Port Louis | 42,481 | 555,406.07 km | 0.96% | [路线票](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=mcd&view=postcard) |
| [两家一起吃](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=both) | 夏威夷 ʻEleʻele → 毛里求斯 Rose Belle | 67,666 | 670,487.86 km | 0.63% | [路线票](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&route=both&view=postcard) |

联合路线比两趟分开吃少走约 **380,758.91 公里**，缩短 36.22%。途中换了 30,802 次品牌。[最长一段](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=leg)从夏威夷到塔希提岛，约 4,160 公里。即使赶路不占时间，每天吃三家，也要 **61.6 年**。

<p>
  <a href="https://boulea7.github.io/one-way-feast/?edition=fieldcheck&amp;route=both&amp;view=postcard"><img src="report/cards/both.png" width="32%" alt="两家一起吃"></a>
  <a href="https://boulea7.github.io/one-way-feast/?edition=fieldcheck&amp;route=mcd&amp;view=postcard"><img src="report/cards/mcd.png" width="32%" alt="只吃麦当劳"></a>
  <a href="https://boulea7.github.io/one-way-feast/?edition=fieldcheck&amp;route=kfc&amp;view=postcard"><img src="report/cards/kfc.png" width="32%" alt="只吃肯德基"></a>
</p>

[打印三张双面路线票](https://boulea7.github.io/one-way-feast/one-way-feast-tickets.pdf)　正面扫码打开路线，背面点地图查看最长跨海段。选 A4 横向、实际大小、双面短边翻转，沿角标裁切。[制图与核验](studio/tickets/)

[下载三条路线 · CSV、KML、GPX](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-routes.zip)　·　[数据和证明](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-data.zip)　·　[比较六版行程](https://boulea7.github.io/one-way-feast/?view=editions)　·　[解压说明](report/exports.md)

### 零米，要走多久？

[![点击播放零米篇。一个汉堡、一桶炸鸡，共用同一个地图定位点。](report/zero.jpg)](https://boulea7.github.io/one-way-feast/?view=zero)

[秦皇岛万达广场](https://boulea7.github.io/one-way-feast/?view=zero&t=4)一楼，麦当劳占了 1025 和 1026 两个铺号，肯德基在 1033。三个门牌、两家店，地图上只有一个点。到了[曼谷暹罗百丽宫](https://boulea7.github.io/one-way-feast/?view=zero&pair=TH261&t=12)，两家麦当劳分别在首层和五楼，店号是 TH231 和 TH261。两站之间表上记 **0 米**，人还得走。

[看 32 秒微缩动画，查 69 对门店](https://boulea7.github.io/one-way-feast/?view=zero) · [泰语字幕](https://boulea7.github.io/one-way-feast/?view=zero&lang=th) · [4K 三语字幕版](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-4k.mp4) · [Blender 工程与原声](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.0/one-way-feast-zero-studio.zip) · [十个镜头的制作与复验](studio/zero/)

影片保留拍摄时的 49 对门店。新版图库补入 20 对，并为[全部 69 对](sources/field/dec_models/)绘制场地轮廓。[打开曼谷门店详情](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-711076f5dd1f0)，选择「俯视」，会发现品牌坐标落在商场轮廓外约 **4.7 米**。我们保留了这个差异。


### 迁址与街区对照

[五组街区样本](sources/field/dec_corners/)把建筑、道路和门店点放在同一张局部图上。印度 Bareilly 展示同一商场两层的两家肯德基，意大利 Genova 和日本 Tokyo 展示迁址，乌拉圭 Montevideo 展示同一商场的独栋店与美食广场。法国 Lannilis 的点由公开许可和地籍线索推定，入口仍待核验。

本版新增定位器复查记录在 [dec_locator26](sources/field/dec_locator26/)。266 条变动包含 227 条新增、12 条迁址、8 条编辑和 19 条移出。
街区篇的 Blender 场景、原声和 8 秒审片预览放在 [studio/feature/corners192](studio/feature/corners192/)。它沿用这五组真实样本，画面用于证据对照，不替代现场入口或室内步行测量。

### 广州的两个 101 铺

[铭丰广场与星河湾中心](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory&case=GZ3159)各有一家肯德基，都写 101 铺。按编号 GZ3159 查是前一家，按粗略坐标找最近站却是后者。两站相距约 **340 米**。在能追溯到编号的 [621 个案例](sources/regional/citations.md)中，有 **64 个**会因查法不同而指向另一站。切换 A、B 可核对两处门牌。

这轮[补入 262 站](data/fieldcheck/)，其中 [中国内地](sources/field/dec_host/) 241 站，[越南、印度和阿联酋](sources/field/dec_centres/) 21 站，另暂移一个身份不明的旧点。与 [v1.9.0](https://github.com/Boulea7/one-way-feast/tree/v1.9.0/data/fieldcheck) 比，肯德基线多走 **1,047.79 公里**，麦当劳线多走 **15.21 公里**，联合线多走 **705.53 公里**。差值包含重新安排站序的影响。

### 广州南站，六条公示能对上几个点？

[打开站房图](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=m-9cb00632c895a)。金色圆点是麦当劳，红色方点是肯德基。在双品牌路线上，六个图号可逐一切换。两个标成「南站店」的地图点隔了 221 米，夹在中间的 M2 地址还提到配送站。麦当劳公示写了四个检票口和两个快捷小站。没有证据把公示逐行配到图钉，所以把[公示和地图](sources/field/dec_labels/)并排留给读者核对。

也可以在「搜索门店」试试“常州市 泰富餐厅”“上海 浦东”或“Yanji”。新版增加 253 条分店名和 2,870 个行政区标签。按坐标推定的地区和原始城市分开显示。

### 316 米算两家，99 米为什么只算一家？

[![播放墨西哥微缩短片，两家，还是一家？](report/mx.jpg)](https://boulea7.github.io/one-way-feast/?view=mexico)

[梅里达的两站](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-a2fa8a247793f)分处 67 街和 65 街，店号分别是 1129 和 1397，球面相距 **316.34 米**。拍片时它们是第 61,300 和 61,301 站。新版路线把一家麦当劳排在中间，从第 62,040 站经过第 62,041 站到第 62,042 站，两段合计 **653.48 米**。[韦拉克鲁斯的两点](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-9a83db287d504)相距 **99.04 米**，却来自同一街区、同一经营者的两条名录记录。只有一条列出 A15 和 A16 两个铺号，也只查到一个独立店号 1439。暂计一家。前一段是行程，后一段只量名录点距。

[24 秒短片](https://boulea7.github.io/one-way-feast/?view=mexico) · [西语字幕](https://boulea7.github.io/one-way-feast/?view=mexico&lang=es) · [下载 4K 三语字幕版](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-4k.mp4) · [Blender 场景、配乐与源码](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.1/one-way-feast-mexico-studio.zip) · [重建说明](studio/mx/) · [墨西哥核查原表](sources/field/dec_mexico/)

v1.8.1 用[墨西哥国家统计与地理研究所的企业名录](https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/denue/DENUE2026_05.pdf)交叉核对品牌、商场和订餐目录。新增 **16** 个编号，校正 **2** 处坐标，归并 **17** 个疑似重复编号，另移出 **2** 个，净减 3 站。相对 [v1.8.0](https://github.com/Boulea7/one-way-feast/releases/tag/v1.8.0)，肯德基路线增加 **2.31 公里**，麦当劳路线缩短 **23.91 公里**，联合路线增加 **36.57 公里**。站数减少也可能走得更远。

### 45 米外的下一站

[![一把卷尺量过印度萨塔拉公路旁的两家店，观看 20 秒动画](report/satara.jpg)](https://boulea7.github.io/one-way-feast/?view=satara&clip=1)

在印度，v1.8.0 补入的萨塔拉麦当劳，离旧表里最近的麦当劳有 **65.15 公里**。肯德基却就在隔壁。沿联合路线从第 **19,352 站** 到第 **19,353 站**，两点只差 **45 米**。下一站则是 63.52 公里外 Khed Shivapur 的肯德基。

两份地址写着不同的村名，却有相同的地号 **313/4**。打开[测距图](https://boulea7.github.io/one-way-feast/?view=satara)，看两家店和公路的位置。片中的卷尺量的是两个地图参考点之间的球面距离。店面外观为示意，实际从一个柜台走到另一个柜台的距离仍然未知。

[20 秒短片](https://boulea7.github.io/one-way-feast/?view=satara&clip=1) · [下载 4K 双语字幕版](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-4k.mp4) · [Blender 工程与原声](https://github.com/Boulea7/one-way-feast/releases/download/v1.8.0/one-way-feast-satara-studio.zip) · [地址和坐标](sources/field/dec_satara/) · [制作过程](studio/satara/)

### v1.8.0 补进 81 家，三条线各多走多远？

和 [v1.7.1](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck) 对比，[印度](sources/field/dec_satara/)补入 13 家麦当劳，[巴西](sources/field/dec_brazil/)补入 26 家肯德基，中国内地补入 [23 家麦当劳](sources/field/dec_gallery_m/)和 [19 家肯德基](sources/field/dec_gallery_k/)。肯德基线增加 **893.56 公里**，麦当劳线增加 **148.14 公里**，联合线只增加 **65.89 公里**。这比较的是两次优化后的整条路线，包含校位和重排的影响。

[伊瓜苏的商场](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-dc7faa8cc4326)里，两家品牌的参考点相隔 7.43 米。[特雷西纳的 Rio Poty](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-ea4346bb7f30d)离上一版最近的肯德基却有 329 公里。[珠海拱北](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=m-3828bbfff262b)的一家店则保留原编号，按铺号把位置改了约 528 米。这一版共 81 处新增、1 次校位和 [2 次地名更正](sources/field/dec_zhuhai/)。

### v1.7.1 加了 17 站，为什么只多走 8.20 公里？

[v1.7.1](https://github.com/Boulea7/one-way-feast/tree/v1.7.1/data/fieldcheck) 从 63 条历史地址中补进了 7 处肯德基和 10 处麦当劳。和[上一版](https://github.com/Boulea7/one-way-feast/tree/v1.7.0/data/fieldcheck)相比，肯德基线长了 6.19 公里，麦当劳线长了 9.40 公里。联合线可以把新站接在另一品牌的站点旁，重排后只多了 **8.20 公里**。这三个增量比较的是两版求出的行程。

[南宁 · 中越路](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-f6d6eaed83ce9)的旧图钉落在 7 号，商户资料和地块门牌指向 8 号。[石家庄 · 北国商城](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-04f96e4ae10a8)的两个旧图钉相距 2.53 公里，只对上一条公示。这批 17 处新增点中，8 处可定位到建筑，9 处到地块。[查阅取舍和来源](sources/field/dec_recheck/)

### 白沙滩上，447 米连起三家店

[![从海面俯瞰长滩岛的三家店，点击观看 16 秒微缩动画](docs/boracay.jpg)](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay&clip=1)

旧海岸线把长滩岛的三家店划到了海里。现在从联合路线第 3,678 站出发，先到相距 **347 米** 的另一家麦当劳，再走 **100 米** 的球面短弧到半岛酒店的肯德基。打开地图，点选三家店，核对店号、地址与来源。动画依据公开海岸线、路网和建筑轮廓建模，高度为示意。地面步行距离可能更长。

[看 16 秒动画](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay&clip=1) · [逐店查地图](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=boracay) · [下载 4K](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/one-way-feast-boracay-4k.mp4) · [Blender 工程](https://github.com/Boulea7/one-way-feast/releases/download/v1.7.0/feast-boracay.zip) · [制作与底图来源](studio/boracay/)

**[多加一家麦当劳，会多走多少？](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=sources)** 在新版路线的 109,777 个位置试插临平的一家待核门店。把它排在两家肯德基之间，联合线只多走 **36.745 米**。单走麦当劳则多 **221.80 米**。保留原站序，模拟结果不计入正式路线。[重庆两区公示](sources/field/dec_cq/) · [内地旧址](sources/field/dec_leads/) · [印度州页](sources/field/dec_india_followup/) · [复算临平](sources/field/dec_linping/)

三分钟正片沿用 [66,415 站复核版](data/revised/)。[84 秒原版](https://boulea7.github.io/one-way-feast/?view=film)、三条长镜头和[印刷地图](https://boulea7.github.io/one-way-feast/?view=plates)保留 12 月 19 日的 65,843 站。[原起终点核对](report/endpoints.md) · [原版里程拆解](report/journey.md)

### 可以自己试的几个问题

- **两站之间能是零米吗？** 打开补漏版联合路线的[第 31,556 站](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=k-cbf7063415c64)，再前进一站。两家店都在波兰弗罗茨瓦夫的同一座商场，坐标重合。里程表没动，去两个柜台仍要走路。
- **同一门牌只能算一家吗？** [对比米兰、广州和株洲](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=addresses)。最初筛出的 134 组同址线索里，有的只是记录重复，有的指向不同楼层，也有的门牌被贴到相隔十多公里的坐标上。

- **从我家旁边那家出发呢？** 在[地球](https://boulea7.github.io/one-way-feast/)上按 `/` 搜城市、地址、编号或 `#站号`，点「从这家出发」。网页会重排行程并更新里程，可直接导出。自选起点的结果没有最短保证。
- **能不能只换一次品牌？** [拖动换店次数](https://boulea7.github.io/one-way-feast/?view=changes)，看少换品牌的代价。要走得和 84 秒原版的联合路线一样短，至少要换 12,742 次。[证明](solver/switch/)
- **最短到底能不能证明？** [冰岛八站挑战](https://boulea7.github.io/one-way-feast/?view=game)可以亲手连线。八家肯德基只有 40,320 种排列，全部算完最短是 94.23 公里。[穷举记录](report/iceland.md)
- **加 23 家店只绕 1.92 公里？** [巴西商场实验](https://boulea7.github.io/one-way-feast/?view=rio)里，把一个点向西挪 60 米，访问顺序就会改变。[检查这个例子](data/updates/)
- **地图写着 KFC，能信吗？** 试着[跳过山罗、玉树、达哈布和青海的存疑点](https://boulea7.github.io/one-way-feast/?view=questions)。其中有条地址写着澳门，坐标却在青海。复算时不改变其他站的相对顺序。

## 还有多少店没有上图？

截至 2026 年 9 月 30 日，[麦当劳](https://www.sec.gov/Archives/edgar/data/63908/000006390826000083/mcd-20260930.htm)披露 46,554 家，[百胜集团](https://www.sec.gov/Archives/edgar/data/1041061/000104106126000210/yum-20260930.htm)披露肯德基 35,421 家，合计 **81,975 家**。本次公开点表收录 67,666 个编号，少 14,517 条，数量相当于披露总数的 82.29%。两边统计时间、独立门店定义不同。漏店和重记会互相抵消，无法从总数推算逐店覆盖率。

**缺口主要在中国内地。** 同一季度，[麦当劳](https://www.sec.gov/Archives/edgar/data/63908/000006390826000080/exhibit992-9302026.htm)和[百胜中国](https://www.sec.gov/Archives/edgar/data/1673358/000119312526448295/yumc-20260930.htm)合计披露 22,702 家。[内地地图有 7,135 个编号，少 15,567 条](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&scope=mainland)。[内地以外](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&scope=outside_mainland)的记录合计多 1,050 条。[内地披露原表](sources/brand/mainland.csv) · [逐市场对照](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=markets) · [覆盖与误差](report/coverage.md)

**查得到的店，能进去吃吗？** [麦当劳北京第 49 页首行](https://www.mcdonalds.com.cn/index/Quality/publicinfo/deliveryinfo?data%5BSearch%5D%5Bcity%5D=%E5%8C%97%E4%BA%AC%E5%B8%82&page=49)在店名里注明京东 1 号园区餐厅仅限内部员工。点[公示查询](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=notices&scope=lookup)里的「员工餐厅」可核对。这行公示没有关联路线点。

我们逐页核对了[麦当劳全部 314 个地区的 8,620 行公示](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=notices&scope=lookup)。476 行能追溯到地图编号，372 个为补漏版新增，其余 104 个沿用原编号。公示地区中，地图上找不到任何一家麦当劳的地区从 103 个降至 [52 个](sources/field/dec_city/)，涉及 117 行公示。[肯德基粗定位目录](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=directory)单独展示。无法可靠定位的记录不进路线。

**相距 232 米的两家麦当劳，该不该合并？** 在[毛里求斯 Tribeca 商场](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes&case=add-6832341395909)，一家在独栋餐厅，一家在美食广场。点「场地轮廓」看两栋建筑，再切到「周边示意」看它们怎么接入路线。对照[两家品牌的当地目录](sources/field/dec_mu/)，49 个标记中有 35 个与旧站对应，13 个有证据支持补入。Goodlands 肯德基的一个标记可能对应两个旧点，暂不添第三站。

**v1.7.0 相比 v1.6.1 净增 120 个编号。** [26 份品牌目录](sources/field/dec_stores/)和[中国内地场地复核](sources/field/dec_venues/)共补入 205 个，校正 8 个位置，暂时移出 85 个。另查了[菲律宾肯德基](sources/field/dec_ph/)、[活动名单](sources/field/dec_bank/)与[内地目录的一对一配对](sources/field/dec_assignment/)。一个商场可以有多家店，一个历史旧点也可能同时靠近多条目录记录。

**补漏版相对三分钟正片的复核版**累计新增 1,335 条，修订资料 38 条，校正位置 33 条，移出 292 条。移出的记录中有 176 条并入其他编号，余下 116 条因停业、业态或身份等原因暂不纳入。可逐条查阅 [1,698 项变更的证据](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=fieldnotes)，可[把自动归并半径调到 500 米](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=coverage&topic=radius&metres=500)，看布宜诺斯艾利斯同一商场的第三家麦当劳怎样被误删。也能[试算地标误差](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=research&topic=distance)。

<details>
<summary>此前各版怎样增补门店？</summary>

影片版从 Overture、Foursquare、All The Places 和 OpenStreetMap 的 265,246 条带坐标候选中归并筛出 65,843 个门店编号。[追溯任一站](data/)

**12 月 26 日补站版**在巴西、韩国、英国和日本补入 35 个有独立佐证的参考点。[只吃肯德基](https://boulea7.github.io/one-way-feast/?edition=plus&route=kfc) 24,159 站、486,775.23 公里。[只吃麦当劳](https://boulea7.github.io/one-way-feast/?edition=plus&route=mcd) 41,719 站、547,125.26 公里。[联合路线](https://boulea7.github.io/one-way-feast/?edition=plus) 65,878 站、665,857.85 公里。保留旧站相对顺序时，三套[新增站的插入方法](solver/insert/)都已证明唯一最短。[逐店证据与试加一站](https://boulea7.github.io/one-way-feast/?view=updates)

**扩展版**再补入 325 个编号，其中 26 个取建筑轮廓的中心。这一版在内地有 6,189 个点，仍有很大缺口。[单独查询内地粗定位目录](https://boulea7.github.io/one-way-feast/?view=directory) · [查看坐标证据](data/records/review.csv) · [复核删点和漏点](report/coverage.md)

**复核版**在扩展版上新增 271 个编号、移出 59 个，另有 80 个位置校正和 11 个资料更新。[421 条复核手记](https://boulea7.github.io/one-way-feast/?view=review)可按品牌和地区筛选，查看变动前后的站次、坐标与来源。

</details>

## 怎么判断还能短多少？

半径为 6,371.0088 公里的球面上，给定点集、首尾自由的最短哈密顿路径是一个开放旅行商问题。我们用[逐站插入与重排](solver/revised_path/)和[局部重排](solver/refine_path/)找出可行上界 `U`，另用[完整图下界证书](solver/followup/)给出 `L`。表中百分比将 `U / L − 1` 向上取整到 0.01 个百分点。即使把三条路线都优化到各自的最短长度，联合行程相比分开去两趟的节省比例也会落在 **35.81% 至 36.62%** 之间。我们尚未证明精确最短。

[独立核验](data/fieldcheck/audit.jsonl)检查了编号无重复、无漏访、无重复无向边。按 2 × 10⁻¹⁰ 弧度容差检查，未发现球面短弧的正长度重叠、内部交叉或途中穿过第三个站点。三条路线都不能通过反转一段连续站序来缩短。联合线共 67,457 段，其中 69 段零距离。中国内地 67 处和波兰 1 处由两个品牌共用坐标。另一处在[曼谷暹罗百丽宫](https://boulea7.github.io/one-way-feast/?edition=fieldcheck&view=stop&stop=add-711076f5dd1f0)，两家麦当劳分别位于首层和五楼。上述检验针对三条预设路线。自选起点会快速重排，未经同样的几何核验。坐标精度有限，也没有核实通关、航班、道路、营业状态或公众准入。

## 从零米到月亮

在波兰一座商场，从肯德基走到麦当劳，为什么里程表停在零？[从开头看](https://boulea7.github.io/one-way-feast/?view=moon)，或直接飞一趟 [肯德基 0:56](https://boulea7.github.io/one-way-feast/?view=moon&t=56)、[麦当劳 1:10](https://boulea7.github.io/one-way-feast/?view=moon&t=70) 和 [两家一起 1:24](https://boulea7.github.io/one-way-feast/?view=moon&t=84)。飞行时点「定位第几站」进入地图，查看这帧对应的门店，再从原处续播。

按片中的复核版路线，两趟合并后省下的路相当于[地月平均距离](https://science.nasa.gov/moon/facts/)的 **96.63%**。[2:12 看机械尺停在哪儿](https://boulea7.github.io/one-way-feast/?view=moon&t=132)。主片用复核版 66,415 个编号，保留巴西早期补站实验。原创配乐《月亮邮差》与纸张、海浪和钟表声都可以在[剪辑台](studio/feature/EDIT.md)里单独听。

## 两处换线

[![点开 88 秒换线篇](docs/rail.jpg)](https://boulea7.github.io/one-way-feast/?view=rail)

只改俄克拉何马州四条连接，211 个点会单独围成一个圈。再改九百多公里外的五条连接，整条路线重新接通，一共少走 17.06 公里。[自己扳一下开关](https://boulea7.github.io/one-way-feast/?view=interlocking) · [核对九条连线](solver/path/RELAY.md)

第 54 秒的里程表比较同一批 65,878 个点重排前后的距离。第 64 秒的秘鲁伊基托斯来自扩展版。[画面与声音](studio/railway/) · [原创配乐《灯阵》](studio/score/SIGNAL.md)

## 只差三十九米

[![点开 104 秒冰岛篇](docs/ice.jpg)](https://boulea7.github.io/one-way-feast/?view=ice)

从雷克雅未克附近的八家肯德基里选一家出发。允许重走时，最短路线会在同一座环岛上重复行驶 17.676 米。如果要求同一段路只过一次，该从另一家店出发，还是绕开环岛？

[按五种规则试走](https://boulea7.github.io/one-way-feast/?view=roads) · [放大那座环岛](https://boulea7.github.io/one-way-feast/?view=roads&rule=baseline) · [听八站组成的旋律](studio/score/ICE.md) · [看四个 Blender 场景](studio/aurora/)

点「听八站」后，地图会按站序播放八个音符。试着切换「允许重走」与「路段不重」，注意第一声和最后一声怎样变化。

在[冰岛八站街道模型](solver/iceland/)里，允许重走时最短 122.012 公里。禁止重复路段就要换起点，多走 39.158 米。连路口都不许重复时又换回原起点，多走 106.035 米。把接入点换到更近的停车场道路，三处单出口就让无重复路径无解。结论只限截取路网与选定接入点。[独立验证](solver/iceland/INDEPENDENT.md)

## 一座商场，两个答案

[![点开 44 秒巴西篇](docs/brazil.jpg)](https://boulea7.github.io/one-way-feast/?view=brazil)

在巴西圣若泽杜里奥普雷图，一家肯德基让单品牌路线绕出 **161.68 公里**。两家一起吃，绕路只剩 **8.62 米**。联合路线本来就要去这座商场的麦当劳。这两个数衡量的是保留旧站序时新增的球面里程，店铺之间实际要走多远仍然未知。

在[巴西篇](https://boulea7.github.io/one-way-feast/?view=brazil)第 11 秒和第 18 秒分别点画面下的地点按钮，可以找到同一家店在两条路线里的位置。到第 38 秒，试试[把坐标往西挪动 60 米](https://boulea7.github.io/one-way-feast/?view=rio)。[镜头与数据](studio/riopreto/) · [剪辑台](studio/riovse/)

## 成片与工程

| 想看什么 | 入口 |
|---|---|
| 三分钟正片 | [4K 中文字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-4k-zh.mp4) · [4K 双音轨与可切换中英字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-4k.mp4) · [1080p](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-web.mp4) |
| 《从零米到月亮》制作包 | [12 个场景、剪辑工程、五路原声与路线表](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/feast-moon.zip) · [4K 海报](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-poster.jpg) · [十二幅分镜](https://github.com/Boulea7/one-way-feast/releases/download/v1.5.0/one-way-feast-moon-contact.jpg) |
| 《零米，要走多久？》 | [查 69 组门店](https://boulea7.github.io/one-way-feast/?view=zero) · [4K 与工程](https://github.com/Boulea7/one-way-feast/releases/tag/v1.9.0) |
| 84 秒原版 | [中文字幕版](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-4k.mp4) · [双音轨及可切换中英字幕版](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-4k-clean.mp4) · [36 秒竖版](https://boulea7.github.io/one-way-feast/?view=vertical) |
| 三部 4K 长镜头 | [肯德基](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-kfc-4k.mp4) · [麦当劳](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-mcd-4k.mp4) · [两个品牌](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-both-4k.mp4) · [摄影方法](studio/journeys/) |
| 原版 Blender 5.3 | [九个场景](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-blender.zip) · [可重剪时间线](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-studio.zip) · [制作手记与灵感来源](studio/film/) |
| 原版音乐与声音 | [配乐、拟音、合成普通话旁白分轨](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-soundtrack.zip) · [合成器与曲谱](studio/score/) |
| 巴西篇 | [4K 中文字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k-zh.mp4) · [4K 双音轨及中英字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k.mp4) · [五个场景、剪辑时间线和原声](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip) |
| 换线篇 | [4K 中文字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/one-way-feast-rail-4k-zh.mp4) · [4K 双音轨及中英字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/one-way-feast-rail-4k.mp4) · [五个场景、双语剪辑时间线和原声](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-rail.zip) |
| 冰岛篇 | [4K 中文字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/one-way-feast-ice-4k-zh.mp4) · [4K 双音轨及中英字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/one-way-feast-ice-4k.mp4) · [四个场景、双语剪辑时间线和原声](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-ice.zip) |
| 桌上的地球 | [自包含 Blender 地球仪与三张 4K 封面](https://github.com/Boulea7/one-way-feast/releases/download/v1.3.0/feast-tabletop.zip) · [建模过程与图钉](studio/dispatch/) |
| 地图与资料 | [离线网页](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-offline.zip) · [印刷地图](https://github.com/Boulea7/one-way-feast/releases/latest/download/feast-plates.zip) · [数据与证明](https://github.com/Boulea7/one-way-feast/releases/download/v1.9.2/feast-data.zip) · [行程说明](report/exports.md) |

## 本地复核

离线包解压后打开 `index.html`，使用源码时打开 `docs/index.html`。若浏览器限制本地脚本，在离线包目录运行 `python3 preview.py`，或在仓库根目录运行 `python3 web/preview.py`。复核发布数字需要 Python 3.13、支持 C++17 的 GCC 或 Clang、Node.js 和 npm。以下命令在仓库根目录执行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-deps coord-convert==0.2.1
npm --prefix web ci
make PYTHON=.venv/bin/python check rebuild-data
make PYTHON=.venv/bin/python web
```

`check` 验证路线、证明、插入算法、来源和网页。`rebuild-data` 在 `.local/replay` 离线重建六张底表并逐字节比较。`make check` 中的[学术样本复核](sources/academic/)需要 `coord-convert`，[坐标系对照实验](sources/regional/)也用到它。重做影片还需另行准备 Blender、FFmpeg 和[制作依赖](studio/requirements.txt)。本次使用 Apple Silicon、Metal 和 macOS 中文字体，其他平台可能有排版或渲染差异。

合并数据库和派生路线按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布，含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。其他输入和素材的许可、来源及改动见 [NOTICE.txt](NOTICE.txt)。品牌名称仅用于识别研究对象。本项目独立制作，与所列品牌没有隶属或赞助关系。
