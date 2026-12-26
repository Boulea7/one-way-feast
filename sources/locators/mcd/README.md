# 麦当劳门店核对入口

[入口表](locators.csv)对应[市场表](../../../data/markets.csv)中麦当劳的 97 个报告市场。2026 年 12 月 19 日查到 91 个品牌或区域运营方的餐厅入口、1 个政府持牌实体查询、5 个品牌主页。每个市场保留一个主链接，部分分区另列在下方。

这是**查证门店的线索**。一个网址有时只列部分门店，餐厅名单也可能因时段、地理位置或外送范围而变化。未逐店验证营业情况，未据此新增路线点或转发页面中的餐厅明细。

## 怎样读表

用 `country` 连接麦当劳市场，`market` 保留[品牌统计表](../../brand/README.md)的英文名称。`checked` 为核对入口的 UTC 日期，和报告年度、索引采集时间、门店更新时间分开。`note` 记录使用方式或已知限制。

| type | 行数 | 核对到的内容 |
| --- | ---: | --- |
| locator | 92 | 餐厅查询表单、地址列表、分店链接、门店检索页或主管机关查询入口。含下述澳门例外。 |
| brand | 5 | 仅能确认品牌官网或集团指向的当地社交主页。 |
| unverified | 0 | 没有可信入口时预留，网址应为空。 |

先用[集团市场导航](https://corporate.mcdonalds.com/corpmcd/our-company/where-we-operate.html)和各地公开页面核对运营地区，再查看餐厅页标题、搜索框、列表、站内导航及公开搜索索引。没有登录、提交真实定位或绕过人机验证。脚本页只核到标题、导航或搜索索引时，不能断言地图实际加载或返回了多少个点。例如，印度尼西亚和萨尔瓦多的公开索引显示餐厅检索控件，直接访问时遇到验证页。

## 分区入口和限制

- 中国内地的[餐厅信息公示](https://www.mcdonalds.com.cn/index/Services/publicinfo/deliveryinfo)可按城市查询。将名称和完整地址一起核对。[内地数据说明](../../cn/README.md)列出坐标及再发布限制。
- 澳门使用[政府旅游局持牌实体查询](https://www.dst.gov.mo/zh-hant/public-services/licensing/licensed-entities.html)。餐厅、简便餐饮场所等类别需要启用网页脚本。运营主体、牌照与品牌门店不一定一一对应。未确认麦当劳的独立全澳门目录。
- 沙特阿拉伯可分别查[利雅得](https://www.mcdonalds.com/sa/en-sa/riyadh/restaurant-locator.html)和[吉达](https://www.mcdonalds.com/sa/en-sa/jeddah/restaurant-locator.html)。
- 印度的 [McDelivery 餐厅链接](https://mcdelivery.co.in/restaurant-links)核到公开索引。[外送服务说明](https://mcdelivery.co.in/faq)列出的配送范围为西部和南部。另查[北部和东部运营方](https://mcdindia.com/)。
- 美国除[邮编或城市搜索](https://www.mcdonalds.com/us/en-us/restaurant-locator.html)外还有[分区目录](https://www.mcdonalds.com/us/en-us/restaurant-directory.html)。[新加坡客服页](https://custcare.mcdonalds.com.sg/hc/en-us/articles/11875954072857-McDonald-s-Store-Addresses-and-Contact-Details)可转到当地门店搜索。
- [多米尼加共和国官网](https://www.mcdonalds.com.do/)的菜单链接通往[区域门店地图](https://www.mcdonaldsrd.com/)。[苏里南](https://mcdonalds.sr/en/services/)的地址在服务页下方。[危地马拉客服中心](https://mcdonaldsguatemalahelp.zendesk.com/hc/es-gt/articles/36756365926043-Descubre-nuestros-horarios-y-ubicaciones-en-McDonald-s-Guatemala)列地址和每日营业时间。
- 阿根廷和南非保留集团列出的官网，访问受限。黎巴嫩官网的定位菜单指向[联系页](https://mcdonalds.com.lb/en/contact)。文莱和荷属圣马丁保留集团列出的 Facebook 主页，可能需要登录。五地均未核到可确认的公开门店检索结果。

## 复核

从项目根目录运行 `python3 sources/locators/mcd/verify.py`。程序只读本地文件，检查逐市场对应、链接格式、日期与类型，并输出数量。重新核实页面需要打开各链接，核对目标市场、跳转目的地与门店搜索功能。只返回 HTTP 200 的空页面不代表查询成功。
