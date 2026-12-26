# 单程食旅 · 九个 Blender 工程

[看正片](https://boulea7.github.io/one-way-feast/?view=film) · [完整生成脚本和核验](https://github.com/Boulea7/one-way-feast/tree/main/studio) · [下载原声和剪辑工程](https://github.com/Boulea7/one-way-feast/releases/latest)

先打开 `prologue/shot.blend`，在镜头视图中按空格。芝麻、面包、芝士、肉饼和炸鸡都是立体网格。想看城市线路，打开 `orbit/one-way-feast.blend`，选中弧线对象查看路径。渲染效果可在 Blender 的渲染菜单里查看。工程在 Blender 5.3.1 制作，贴图内嵌，1920 × 1080 以上屏幕预览更方便。

| 文件 | 画面 | 片中位置 |
|---|---|---|
| `food/miniatures.blend` | 汉堡和炸鸡双转台，附两张透明 PNG | 7 秒、竖版路线对比 |
| `prologue/shot.blend` | 芝麻微距、食材落下和回弹 | 0–7 秒 |
| `bridges/shot.blend` | 三条支路、桥梁、转向和车轮行程 | 14–24 秒 |
| `orbit/one-way-feast.blend` | 两个品牌的开放路线 | 32–44 秒、62–66 秒 |
| `iceland/shot.blend` | ÍslandsDEM 高程和八家肯德基 | 44–54 秒 |
| `orbit/kfc/one-way-feast.blend` | 肯德基路线 | 54–58 秒 |
| `orbit/mcd/one-way-feast.blend` | 麦当劳路线 | 58–62 秒 |
| `pacific/shot.blend` | 从夏威夷向塔希提岛推进 | 66–74 秒 |
| `finale/shot.blend` | 地平线拉远，地球落在瓷盘上 | 74–80 秒 |

三组路线对比采用独立的透视相机动画，重新取景的脚本是 [cut.py](https://github.com/Boulea7/one-way-feast/blob/main/studio/globe/cut.py)。`labels.json` 保存桥、冰岛各站和太平洋端点逐帧投影的像素坐标。保留这三个文件以重排图注。相机改变后应从对应的建模脚本重新生成标签。`globe/` 是地球合成所需的 Natural Earth 底图。

若要从九个文件重建全部 3D 镜头，在仓库根目录执行 `python3 studio/render.py 解压目录 --check` 确认文件齐全，再去掉 `--check` 开始渲染。仅重做一段可追加 `--shot bridges` 等选项。重建会写入解压目录下的子目录，请用新目录。后期图形、4K 合成、字幕及声音的说明在[短片手册](https://github.com/Boulea7/one-way-feast/tree/main/studio/film)。

门店按公开数据快照中的编号计算，点位可能缺漏或重叠。弧线向外抬高以显示跨洋段，冰岛地形的高度放大 5.8 倍。路网动画抽象了三个地区的连接关系，非等比例地图。路线不供导航。

含 © OpenStreetMap contributors 地图数据，合并数据库使用 ODbL 1.0。冰岛地形含 Náttúrufræðistofnun 的 ÍslandsDEM v1.0 与 IS 50V，改编、裁剪和着色，CC BY 4.0。完整署名与许可见 NOTICE.txt。
