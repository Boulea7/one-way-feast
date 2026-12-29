# 两个品牌怎样共用一张地图

这是独立的旅行研究。网页不代表任何品牌。下列色值记录 2026 年 12 月 27 日可见的站点样式，分别用于单品牌画面和两家联合的视图。

| 来源 | 页面使用的颜色和字体 | 在单程食旅里的位置 |
| --- | --- | --- |
| [麦当劳中国](https://www.mcdonalds.com.cn/) · [样式表](https://www.mcdonalds.com.cn/files/css/base.min.css?v=2026-01-12) | 金黄 `#ffbc0d`、红 `#db0007`、深灰 `#2d2d2d`。Speedee 与苹果系统字体、苹方等搭配 | 白底，深灰正文，金色启程按钮和实线，红色问题。西文优先匹配本机 Speedee |
| [肯德基中国](https://www.kfc.com.cn/) · [样式表](https://www.kfc.com.cn/_next/static/css/b839393f88251f48.css) | 红 `#ed1c18`、黑 `#101111`、暖白 `#f7f4ef`。Arial、微软雅黑、苹方 | 暖白底、黑字、红色条纹。西文优先匹配本机 Kentucky，回退到随包的 DM Sans 和系统 Arial。中文随系统 |
| [肯德基全球站](https://global.kfc.com/) · [字体设计案例](https://studio-drama.com/projects/kfc) | `#e4002b`、Kentucky 系列和窄体 Kentucky Fried Stripes | 肯德基的按钮、虚线、方形站点，里程采用窄体粗字 |

联合线使用白色底和深色选中态。麦当劳用圆点，肯德基用方块。金色实线配红色虚线，两条线重叠时仍可依形状区分。小字链接和暗色模式采用对比度更高的颜色。

## 字体怎样交付

品牌专用字体只列为本机候选。随包提供 [DM Sans](https://github.com/google/fonts/tree/main/ofl/dmsans) 和 [Barlow Condensed](https://github.com/google/fonts/tree/main/ofl/barlowcondensed) 供西文及数字使用。中文招牌标题采用 [Noto Sans SC 字形子集](https://github.com/Boulea7/one-way-feast/blob/v1.8.0/web/src/type/README.md)。长地址和多语言地名回退到系统字体。编号和时间码用 IBM Plex Mono。授权随网页放在 [web-licenses.txt](https://github.com/Boulea7/one-way-feast/blob/v1.8.0/docs/web-licenses.txt)。

样式表地址随品牌站改版可能变化。核对时从主页的样式链接查找色值和 `font-family` 即可，无须提取或重新分发品牌字库。具体实现见[主题变量](https://github.com/Boulea7/one-way-feast/blob/v1.8.0/web/src/style.css)、[首页排版](https://github.com/Boulea7/one-way-feast/blob/v1.8.0/web/src/journey.css)和[路线票](https://github.com/Boulea7/one-way-feast/blob/v1.8.0/web/src/postcard.ts)。
