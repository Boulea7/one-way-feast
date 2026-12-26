# 单程食旅 · 十二页横版图册

[下载图册](https://github.com/Boulea7/one-way-feast/releases/latest/download/one-way-feast-atlas.pdf) · [转动互动地球](https://boulea7.github.io/one-way-feast/) · [观看 84 秒短片](https://boulea7.github.io/one-way-feast/?view=film)

点封面进入目录。第 5 至 7 页可点起终点查看门店，点地图下载印刷原图，或打开各自的飞行长镜头。第 10 页可进入冰岛八站挑战，第 12 页的二维码通往正片。离线时可阅读全部页面和使用目录、书签与页码跳转。

本版对应 2026 年 12 月 19 日的[门店样本](../../data/)和三条开放路线。[道路限制](../../report/roads.md)、[收录缺口](../../report/coverage.md)、[路线比较](../../report/journey.md)、[冰岛穷举](../../report/iceland.md)和[距离下界](../../solver/bound/)分别给出依据。全球行程只计球面距离，尚未证明最短。

## 重建

以下命令在仓库根目录执行，使用 Python 3.13、Node.js 和 npm。复验需要 Poppler 的 `pdftoppm`。已有相应原片和地图时可直接跳到排版，无需安装 Blender。

从[同版发布文件](https://github.com/Boulea7/one-way-feast/releases/latest)取出 `feast-blender.zip`、`feast-plates.zip` 和 `one-way-feast-poster-4k.png`，放在 `.local/deliverables/`。用空目录展开两个压缩包。只需用 Blender 5.3.1 渲染四帧，保留工程自带的投影坐标文件。

```sh
set -e
out=.local/deliverables
art=.local/book-art
mkdir -p "$art/prints"
unzip "$out/feast-blender.zip" -d "$art"
unzip "$out/feast-plates.zip" '*.png' -d "$art/prints"

render_still() {
    mkdir -p "$art/$1/frames"
    blender -b --factory-startup --disable-autoexec "$art/$1/shot.blend" \
        -t 1 -o "$art/$1/frames/shot_####" -F PNG -f "$2"
}
render_still bridges 226
render_still pacific 108
render_still iceland 233
render_still finale 115
```

排版脚本读取上述四张 `frames/shot_NNNN.png`、前三个场景的 `labels.json`、`prints/` 内三张 6000 × 3600 PNG、4K 封面、仓库里的[餐点图](../food/)和[数据汇总](../../data/summary.json)。若已有渲染目录，修改 `--art` 即可。封面路径可用 `--poster` 指定。脚本从自身位置定位仓库，默认输出到 `.local/deliverables/one-way-feast-atlas.pdf`，可用 `--output` 指定其他路径。

```sh
python3.13 -m venv .local/book-env
py=.local/book-env/bin/python
"$py" -m pip install -r studio/book/requirements.txt
(cd web && npm ci --ignore-scripts)
"$py" studio/book/atlas.py --art .local/book-art
```

字体来自 [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc)、[Noto Serif SC](https://github.com/google/fonts/tree/main/ofl/notoserifsc)和 [Space Grotesk](https://github.com/floriankarsten/space-grotesk)，均使用 SIL OFL 1.1。前两款在首次排版时下载，第三款由网页项目锁定的 Fontsource 5.3.1 提供。脚本校验三款字体的 SHA-256，生成四个静态字重的嵌入子集。离线重建时可先在工作目录放好匹配的 `NotoSansSC.ttf` 和 `NotoSerifSC.ttf`，并备好 npm 依赖。工作目录默认是 `.local/book`，可通过 `--work` 改为其他位置。

## 复验

```sh
py=.local/book-env/bin/python
pdf=.local/deliverables/one-way-feast-atlas.pdf
"$py" tools/journey.py
"$py" studio/book/check.py "$pdf"
mkdir -p .local/book/tmp/pdfs
pdftoppm -r 96 -png "$pdf" .local/book/tmp/pdfs/page
```

第一步从坐标复算三份行程。第二步检查页数、书签、内外跳转目标、链接区域、嵌入字体和关键数字，并从 96 与 192 dpi 的末页渲染解码二维码。检查全程离线。最后逐页查看 PNG，重点看第 3、8、10 页的标注与原片是否对齐。发布后再实测网页和下载地址。更换快照时应同步复核手写图注、分镜、表格与地图。

门店数据含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 内容，合并数据库按 ODbL 1.0 发布。其他门店来源包括 Overture Maps Foundation、Foursquare 和 All The Places。全球底图来自 Natural Earth。冰岛地形经裁剪、重采样、着色与三维改编，源自 Náttúrufræðistofnun 的 ÍslandsDEM v1.0 及 IS 50V，按 CC BY 4.0 使用。完整署名和各数据来源条款见 [NOTICE.txt](../../NOTICE.txt)。
