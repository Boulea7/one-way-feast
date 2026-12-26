# 单程食旅的交互地图

首页先回答「吃遍全球，要走多远？」。点汉堡或炸鸡桶切换路线，再从地图、站序或门店搜索进入其中一站。额外的证据、数据版本、实验和影片按需展开，给地球留出空间。

## 读图

- 麦当劳用金圆和实线，肯德基用红方和虚线。一段线按抵达门店着色。两家合走时保留两套形状，选中项在浅色下用墨黑底，深色下用暖白底。
- 暖白纸面用深红问句，夜间用金色。品牌色 `#ffbc0d` 和 `#e4002b` 集中在地图、标签与操作，正文按明暗主题分级。亮面地球保留纸张般的浅色地形，暗面提高海岸亮度。
- 首页问题和字标使用两份[本地字体子集](src/type/README.md)。西文数字用 Space Grotesk，编号和进度刻度用 IBM Plex Mono。其余中文回退到本机字体。
- 食物小图来自本项目的三维模型。图标沿用 Lucide，站序、距离与速度都有文字或可访问名称。浏览器图标和字标旁的叉子取自同一个图形。
- 底部刻度按站序等分，高度反映各段路程。点播放键环游，拖动刻度或用左右键逐站走。搜索支持站号、品牌、城市、地址和编号，结果按匹配程度及路线次序排列。打开详情后可回到之前的分页、滚动位置和所选行。

- 行程条按可见宽度聚合里程，保留每组最长的一段。悬停预览站次、地名和距离，移出或按 Esc 收起。原生滑杆允许方向键微调，Home 和 End 到达首末站。点击站号打开跳转框，输入全角或半角数字预览品牌、城市和累计里程，按 Enter 前往，按 Esc 取消。
- 自选起点时按原始经纬度成组。两向各试一次断开入边，再枚举第二个断点。只在新接边附近做三轮以内的局部改进。里程、站次、链接和导出的 CSV 使用同一条重排结果。预设路线的最优性差距与几何检查只适用于发布文件。

## 组件与来源

沿用 React、TypeScript、Base UI 和 CSS。排版研究参考 [Kaze](https://kaze.build/) 的留白与信息层级。下表所列 coss/ui 源码来自 [30e2d2b 版本的组件库](https://github.com/cosscom/ui/tree/30e2d2bc4fdfa71087dd9d14cb309323023e7fd2/apps/ui/public/r)，保留 [MIT 许可](licenses/coss.txt)。用本站样式和本地资源替换通用主题及演示数据。

| 上游组件 | 位置 | 适配 |
| --- | --- | --- |
| toggle-group | [RoutePicker](src/RoutePicker.tsx) | 单选三条路线，保留键盘焦点，重复点选不清空进度，主界面显示模型小图，研究页显示标记 |
| menu | [NavMenu](src/NavMenu.tsx) | 小屏导航和速度选单共享定位、键盘与关闭机制，当前速度加对勾 |
| tooltip | [HintButton](src/HintButton.tsx) | 操作按钮支持悬停与键盘提示，位置随地图工具或底栏变化 |
| input、button、collapsible | [StopFinder](src/StopFinder.tsx) | 搜索与分页、站点详情、坐标和证据展开，保留输入法组合状态 |
| tabs、input、collapsible | [Experiments](src/Experiments.tsx) | 分页查看算法、数据和市场差异，支持市场筛选和来源查询 |
| table、spinner | [opening.mjs](opening.mjs)、[index.html](index.html) | 构建时输出静态语义表格和 LoaderCircle，脚本加载前即可比较三条预设路线 |

弹窗和切换开关使用项目已有的 Base UI Dialog、Switch。可转动的地球、航线投影、跨海段、前后坐标对比和站序刻度都直接用路线数据绘制，通用组件无法处理球面遮挡、反子午线和数万站的几何计算。可见性、数据口径和控件分离，程序化读取不需要从屏幕颜色反推站序。

## 构建和复查

```sh
cd web
npm ci
npm run check
npm run build
npm test
python3 preview.py --port 8764
```

从 [本地预览](http://127.0.0.1:8764/) 打开。构建时从 [复核版统计](../data/revised/summary.json) 生成首屏答案。完整的数据包由 [package_web.py](../tools/package_web.py) 生成。冰岛挑战的底图、三处地形和道路实验各自按需加载。随应用分发的第三方许可会合并至 [web-licenses.txt](../docs/web-licenses.txt)。

建议在 1440 × 900 和 390 × 844 各检查一次浅、深主题，再检查 320 像素窄屏、平板、手机横屏。依次切换三条路线、查看最长一段、旋转和缩放、定位当前站、播放与调速、跨页搜索和自选起点。保存 CSV 后比对站数、唯一编号与球面总长。另用 `?render=2d` 检查无 WebGL 的渲染分支。相机按经过的毫秒数推进，系统开启减弱动态效果时直接到位。
