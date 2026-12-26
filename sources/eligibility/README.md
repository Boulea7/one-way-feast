# 哪些旧门店不再算一站？

[排除表](excludes.csv) 的每行只针对一个国家或地区的一个品牌。以 ISO 两位代码和品牌代码同时匹配。`as_of` 是这次复核的日期，退出、关店和报道发生的日期见各行来源。运营方改用当地新品牌后，同一个地址即使仍卖汉堡或炸鸡，也不再纳入原品牌路线。

## 证据和边界

- 麦当劳在[报告尾注 1、2](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/McDonalds_PurposeImpact_ProgressSummary_2024_2025.pdf#page=34)确认退出俄罗斯、白俄罗斯、波黑、哈萨克斯坦。冰岛、北马其顿、斯里兰卡另有全市场停业报道，见表内链接。用[年末市场表及其合并说明](https://corporate.mcdonalds.com/content/dam/sites/corp/nfl/pdf/Restaurants%20by%20Market%202025.pdf#page=4)和[全球加盟市场目录](https://corporate.mcdonalds.com/corpmcd/franchising-overview/global-franchising.html)交叉检查。
- 百胜于 2023 年[出售俄罗斯业务](https://www.yum.com/wps/portal/yumbrands/Yumbrands/news/press-releases/yum%2Bbrands%2Bexit%2Bfrom%2Brussia%2Bcomplete)。到 2026 年 1 月，[当地运营方确认所有原肯德基均已改名](https://www.kommersant.ru/doc/8341718)。
- 伊朗要特别区分当地仿牌和获授权的品牌店。[肯德基发言人](https://www.tasnimnews.ir/en/news/2015/11/09/911811/kfc-says-in-talks-with-iran-to-shutter-unlicensed-restaurants)曾明确否认发放当地特许权。[2026 年的报道第 7 节](https://www.thetakeout.com/2253579/mcdonalds-no-locations-countries/)仍记录两个品牌的仿牌现象。结合[品牌市场统计](../brand/markets.csv)，本次将两者列入排除表。这里的判断依赖报道和汇总表，复核强度低于企业正式退出公告。
- 土耳其 2025 年初的[大规模关店](https://www.sec.gov/Archives/edgar/data/1041061/000119312526142145/ars_2026.pdf#page=174)没有成为永久的排除条件。[肯德基当地官网](https://www.kfcturkiye.com/restoranlar)仍列有门店，[百胜 2026 年第三季度分市场表](https://s2.q4cdn.com/890585342/files/content_files/Q3-26-Website-Data_IR-Website-Copy.xlsx)也列出土耳其。早期坐标仍可能过期。

未在某份市场表中单列、短暂停业、离线地图找不到门店，均不足以单独触发排除。例如关岛门店在麦当劳统计中并入美国。不能把某一品牌的退出推广到另一品牌。复用时应重查重新开业、新授权、边界附近的国家代码和未填代码的记录。表外的点位也可能已关闭或标错品牌，尤其要核实能明显改变路线的偏远门店。
