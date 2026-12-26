# 四处存疑点的立体地形图

[选择一站](https://boulea7.github.io/one-way-feast/?view=questions)，切换俯视和立体视角。琥珀色线依次访问三个点，青绿色线跳过中间一点。切换品牌或版本时，邻居和里程都来自对应的路线文件。略过相邻两站时，计算器会重新连接两端。

## 地形从哪里来

三幅地图共使用 271 个 [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) 的公开数值高程格网。玉树与青海共用一幅。来源含美国地质调查局发布的 SRTM 和 GMTED2010，以及美国国家海洋和大气管理局的 ETOPO1。[数据源和分辨率](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md) · [署名](../../NOTICE.txt)

1. 按 [Terrarium 格式](https://github.com/tilezen/joerd/blob/master/docs/formats.md)解码海拔米数 `256R + G + B/256 − 32768`。按瓦片编号拼成 Web Mercator 高程矩阵。
2. 在三个空间尺度上计算朝向西北的光照，再分区设定色带。暗蓝、青绿和铜色帮助勾勒地形。颜色不描述植被，海平面附近的水陆分界只是近似。
3. 将山体高度降采样到每个瓦片 32 个格间，截去海底部分并量化到 8 位。浏览器把它展开为三角网格，叠上高分辨率的自绘晕渲。高度为展示而放大，每张地图的放大倍数不同。弧线沿地形贴合，距离按球面计算，不含起伏。
4. 每张图独立延迟加载，未能开启 WebGL 2 的设备显示正射俯视图。所有里程和节点标记均可离线使用。[渲染器](../../web/src/relief.ts) · [投影与绕行试算](../../web/src/geography.ts) · [原始地点证据](../../sources/questions/)

## 重建

使用仓库根目录、Python 3.13、Pillow 13.0.0（含 WebP）、NumPy 2.5.5、SciPy 1.18.1、Requests 2.34.2。网页目录须已完成 `npm ci`。

```sh
python studio/questions/terrain.py .local/terrain --fetch
python studio/questions/terrain.py .local/terrain --check
npm --prefix web test
npm --prefix web run build
```

`--fetch` 只获取缺失瓦片。若已有原始高程缓存，可省去该参数。[清单](manifest.json)中每块都要通过 SHA-256 才会使用。上游更新产生不匹配时会停止。不同的 WebP 编码器版本可能产生不同字节。

地图里的道路、过境与通行没有经过验证。请勿把线条用作导航。
