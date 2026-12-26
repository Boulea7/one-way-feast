# 肯德基门店核对入口

[locators.csv](locators.csv) 按[市场基准表](../../../data/markets.csv)的肯德基行逐一列出查询入口。市场名与代码按百胜披露的统计分区保留。分区之间可能共用一个官网，例如瓜德罗普和马提尼克共用[安的列斯门店页](https://kfc-antilles.com/restaurants)。

这是一份查店索引。没有将这些链接推算为坐标、门店数量或当前营业证明，也没有把链接页上的门店数据加入路线。**152 个市场有记录，并不意味着能找到全部 152 个市场的门店清单。**

| type | 行数 | 怎么用 |
|---|---:|---|
| locator | 86 | 从门店搜索、下单选店、地址列表、地区目录或门店网站地图查找。部分仅列分店名、单个运营商或活动参加门店。 |
| brand | 61 | 从品牌官网、运营方资料、App 产品页、当地品牌社交入口或官方机构的单店介绍继续核查。不能据此确认有完整目录。 |
| unverified | 5 | 未能证实可复查的品牌查店入口，url 留空。 |

一行的主键是 country。market 是原表的英文市场名。url 保留一个 HTTPS 地址。checked 是最后检查公开资料的 UTC 日期，不表示当天该链接对所有地区可用。note 说明如何使用、范围或当时发现的限制。

## 资料从哪里来

- 先按百胜披露的分区查找品牌当地网站或运营方，查看网页标题、门店目录内容、导航项和可检索的原站页面摘要。能从品牌系统直接查到门店时优先选这类 URL。例如[美国分州目录](https://locations.kfc.com/)、[日本门店搜索](https://search.kfc.co.jp/)、[加拿大网站地图](https://www.kfc.ca/sitemap)和[菲律宾门店目录](https://www.kfc.com.ph/stores)。海外站点可能要求浏览器执行脚本、选城市或提供地址。
- [AmRest 运营地区](https://www.amrest.eu/en/our-brands/kfc)、[拉美区域品牌站](https://www.infokfc.com/)与[中东及北非站点选择器](https://www.kfc.me/)可帮助辨认当地品牌域名。中东站会先询问语言和市场。若仅能核实区域入口，保留为 brand，不替用户选择位置或提交订单。
- 肯德基内地官网现有[应用下载](https://www.kfc.com.cn/app/index.html)。台湾官网页脚提供[查詢餐廳](https://www.kfcclub.com.tw/searchShop)。[法国优惠条款](https://www.kfc.fr/conditions-offre)提及法属圭亚那及卢森堡，区域活动已经到期，不据此判断当地门店是否营业。[巴西优惠券参加门店](https://www.infokfc.com/regulamento)和[泰国 QSA 门店](https://foa.co.th/brand/kfc/pages/branch_en.php)只是当地子集。
- 不把名字相似的市场或外部地图误当作官网，例如圭亚那与法属圭亚那、圣文森特与美属维尔京群岛。部分品牌社交账号、应用与第三方托管入口的运营身份无法独立验证，均只作线索。没有登录、安装应用、请求定位权限或绕过访问验证。
- 安提瓜、圣基茨、马拉维、莫桑比克、美属维尔京群岛未取得能核实的查店地址。安提瓜的[政府裁判文书](https://industrialcourt.gov.ag/pdf/judgements/2023/2023-REF-59-OF-2016-DEBBY-LOOBY-VS-KFC-ANTIGUA-LIMITED.pdf#page=1)有历史经营记录。另见[肯德基非洲地区资料](https://purpose.kfc.co.za/people/africas-female-firsts/)。这些材料不能代替当地门店名录。

## 复验

在项目根目录运行以下命令。第一条离线核对所有行的市场、顺序、日期、链接格式和分类。第二条示范按代码串行访问公开入口。第三条可选，按 URL 去重后访问全部入口，仅输出状态与 HTML 标题或内容类型，不保存网页。

```sh
python3 sources/locators/kfc/check.py
python3 sources/locators/kfc/check.py --online AM BE US
python3 sources/locators/kfc/check.py --online ALL
```

2026 年 12 月 19 日 UTC，按 URL 去重后对 137 个网址逐一做低频、匿名 HTTP 检查。100 个返回 200，26 个返回 403，另有 451、999 各一个，9 个未完成连接。受限项仍有可核实的公开索引内容或运营方导航依据，已在表内注明。这里统计网址响应，不能作为门店营业率、完整度或页面功能通过率。脚本使用标准库，访问地点、时间、客户端不同都会改变结果。

公开索引中的页面和本机实际访问可能不同。日本官网指向的「店舗検索」有可检索的页面和搜索框说明，但从本机直接访问曾返回 404。可从[日本品牌首页](https://www.kfc.co.jp/)重试。返回 200 也可能是地区选择页、脚本外壳或服务提示。403、超时和脚本验证不表示该市场没有门店。遇到需要登录、位置授权或验证的页面应当暂停，勿将搜索摘要当作实时营业信息。链接失效时先从品牌区域官网重新查找，再按当地餐厅名和地址复核。
