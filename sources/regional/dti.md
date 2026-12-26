# 同一个省，两份目录差多少家？

[逐省对照](dti.csv) · [复算](dti.py) · [核验摘要](dti.json)

**全国总量较少的目录，在 15 个省级地区反而列得更多。** [Drive Thru Index 的中国肯德基价格页](https://drivethruindex.com/brands/kfc-cn)标注 2026 年 12 月 6 日，共 14,228 家。31 行相加与页面总计一致。[中国餐饮价格总页](https://drivethruindex.com/cn/prices)显示的 18,649 家含必胜客，不能拿来与肯德基单一品牌比较。

本项目另有 [BizLocationDB 的 8 月目录](cn-kfc-regions.csv)，内地 15,725 个编号中也有咖啡、甜品、取餐点和其他待辨别记录。比较时我们保留全部编号，避免按名字漏掉餐厅。价格页中有 15 个地区超过目录编号数，正差合计 324。其余 16 个地区则合计少 1,821。两者抵消后，全国价格页比原目录少 1,497。

| 省级地区 | 价格页 | 区域目录编号 | 前者减后者 |
|---|---:|---:|---:|
| [江西](https://drivethruindex.com/brands/kfc-cn/jiangxi) | 301 | 254 | +47 |
| [广西](https://drivethruindex.com/brands/kfc-cn/guangxi) | 298 | 253 | +45 |
| [河北](https://drivethruindex.com/brands/kfc-cn/hebei) | 524 | 481 | +43 |
| [安徽](https://drivethruindex.com/brands/kfc-cn/anhui) | 527 | 486 | +41 |
| [广东](https://drivethruindex.com/brands/kfc-cn/guangdong) | 2,072 | 2,886 | −814 |

这些差值适合决定下次先核查哪里。两份表的收集日期、分类、分区和采价范围不同，无法据此得出新开、漏收或停业店数。

## 追查一个省的链接

[西藏汇总页](https://drivethruindex.com/brands/kfc-cn/tibet)给出 24 家，和[拉萨城市页](https://drivethruindex.com/prices/tibet/%E6%8B%89%E8%90%A8)合计有 24 个不同的肯德基详情链接编号。我们取链接末尾的编号与内地 15,725 个目录编号原样比对。

- 拉萨页列出的 15 个编号全部匹配。
- 其余城市出现的 9 个编号在内地目录都查不到。
- 反向比对，区域目录 16 个西藏编号中，1 个未在上述 24 条里出现。店数只差 8，实际有 10 个编号只在其中一份表里。

编号一致可以辅助查漏。这里没有证明它是品牌官方永久店号，也没有把目录中的粗坐标当作店址。该抽查结果不能外推全国。

## 为什么没有直接改路线？

[山南样本的单店页](https://drivethruindex.com/restaurants/cn/xz/%E5%B1%B1%E5%8D%97/kfc-XJV018)在取餐价旁标注 2026 年 12 月 25 日，页脚仍标注 12 月 6 日。本文按汇总页日期比较。[西藏市场监管部门 2023 年公开表](https://ee.xizang.gov.cn/xwzx/gsgg/202306/t20230613_360800.html)的第 81、82 行曾分别列出同一机场的出发层和到达层餐厅。因此，哪怕在同一座楼里找到坐标点，也不能直接认定它与菜单里的餐厅一一对应。采价不保证能进店用餐。

价格页允许注明来源引用数字。其数据说明链接指向[引用说明](https://drivethruindex.com/insights#citing)，未找到整库按开放许可再分发的明确授权。此处只引用汇总数字和个别公开链接，不再发布单店地址、菜单或坐标。网页的地图位置未注明坐标参考系。该对照独立于路线数据库。

## 复核

在仓库根目录用 Python 3.10 或更新版本运行以下命令。第一行离线核对输出校验和、基础表和算术。第二行可选，依次打开全国肯德基、西藏、拉萨和一家示例店四个公开页面，复核汇总和链接匹配。网页内容或日期变化时会报差异，不回写表格。网页访问须遵守其[公开访问规则](https://drivethruindex.com/robots.txt)。

```sh
python3 sources/regional/dti.py
python3 sources/regional/dti.py --live
```

价格统计引用自 [Drive Thru Index](https://drivethruindex.com/brands/kfc-cn)，价格页日期 2026-12-06，查阅日期 2026-12-26。区域目录编号计数来自 © 2026 [BizLocationDB 免费版](https://bizlocationdb.com/locations/kfc)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，本项目按内地省级地区汇总、对齐名称并计算差值。
