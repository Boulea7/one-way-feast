# 单程食旅 · 全球门店路线图

这组三幅横版地图共用一个视角，适合并排比较。第 01 幅是肯德基，第 02 幅是麦当劳，第 03 幅把两个品牌的样本串成一条单程路线。朱红和金黄分别代表肯德基和麦当劳。双品牌图上，每段颜色取决于下一站。

| 文件后缀 | 尺寸 | 用途 |
| --- | --- | --- |
| `.png` | 6000 × 3600 | 无损原图。作为壁纸时选择适合屏幕，保留图框和页脚。 |
| `.pdf` | 508 × 304.8 毫米，300 ppi | 单页，直接封装 PNG 图像，无需安装字体。打印时等比缩放，保留完整边框。 |
| `.jpg` | 2500 × 1500 | 网页预览。 |

## 读图

主图采用摩尔威德等面积投影，经纬网间隔 15°。相邻门店沿球面大圆的短弧连接，跨过 180° 经线的路径在图框另一侧继续。长弧稍粗，城区短线较细。重合或相邻门店在主图上可能无法逐一分辨。海岸水纹用于区分陆海，不表示水深。

纽约和香港的局部图采用以标注坐标为中心的方位等距投影。圆盘半径都是 12 公里，方格边长 2 公里。数字统计圆内的样本门店，圆外的路径也可能经过视窗。海岸线使用与主图相同的简化数据，近岸的点位可能看起来落在水中。

总里程按半径 6371.0088 公里的球面计算。每家已定位的样本门店只访问一次，末站不折返。没有计入道路、过境、航班和营业时间，也没有证明路线最短。样本不代表品牌的完整门店清单。

## 重建

在项目根目录运行。制图脚本使用 Python 3.13、脚本头部列出的依赖以及本机 macOS 的宋体（SimSong）、苹方、Baskerville、Didot 和 Avenir Next 字体。仓库不分发字体文件。

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
art="$HOME/.cache/one-way-feast/art"
nice -n 17 uv run --python 3.13 studio/prints/plates.py --art "$art"
```

- 先在 `$art/globe/` 准备 Natural Earth 的 [陆地](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip)、[湖泊](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_lakes.zip)和[晕渲图](https://naturalearth.s3.amazonaws.com/10m_raster/SR_HR.zip)三个原始压缩包。已有[地球镜头](../globe/README.md)的底图源文件可直接复用。脚本校验压缩包的 SHA-256，首次运行会在 `$art/prints/` 缓存投影后的底图。
- 读取 `data/stores.csv` 与 `data/routes/{kfc,mcd,both}.csv`，逐条复核顺序、门店覆盖、分段和累计距离。起终点与最长段的标注位置为手工排版。换用其他快照时，先加 `--proof` 检查 2000 像素宽的样张。
- 默认写入 `$art/prints/` 下的 `kfc`、`mcd`、`both` 三组同名文件。可加 `--out 目标目录` 或 `--modes both`。同名文件会被覆盖。

发布时请保留图内署名。门店数据来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)、Overture Maps、Foursquare 和 All The Places。底图来自 Natural Earth。来源与许可详见项目根目录说明。
