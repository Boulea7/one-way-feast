# 登机小票 · Flight of the receipt

《单程食旅》44–56 秒，24 fps，3840 × 2160。本地帧 1–288，正片秒数为 `44 + (f-1)/24`。一张登机小票翻过两对角，露出金色翼面。机腹合拢、机翼展开，纸飞机滑过晚餐旁的桌面，穿过黄铜子午圈。

## 折法和复用

[craft.py](craft.py) 把前后两面和纸边缝成一个封闭网格。两对翻折线相对中轴成 45°、22.5°，机腹两侧各从平面抬起约 76°，最后形成约 10° 上反角的机翼。每条折痕保留有限弯曲半径。弯曲区以外的面片做刚体旋转，重叠的纸层各有厚度，尖端略压薄。折线依次反映射到同一张平纸上，红尾和白纹在展开状态下已经印好。小票左侧采用燕尾裁口，前端中线上有微小的对位缺口。

[press.py](press.py) 用自绘字形、图章和点线绘制票面。01、02、03 代表三条路线，条形纹理取自片名字符。桌上的经度刻线、指示灯和路线节点只表现飞行意象。餐点来自仓库内的[立体餐点](../food/README.md)。

其他 Blender 5 场景可将本目录加入 Python 搜索路径，直接导入折好的飞机。不需要生成票面或加载本镜头文件。

```python
from craft import make_plane

plane = make_plane(collection=None, parent=None, name='Paper dart')
scale = 1.25
plane.scale = (scale,)*3
plane.location.z = .062 * scale
```

返回值是根空物体，一个封闭彩色网格挂在它下面。单位机长，机头沿局部 +X，+Z 为上，X 范围 ±0.5，Y 范围约 ±0.306，Z 范围约 −0.062 至 0.116。水平落桌按上式放置。默认材质无自发光，无外部图像。近景折叠版额外使用内嵌的登机图案、纸纤维着色和下翼烫金细边。

## 镜头与拟音

| 本地帧 | 画面 | 拟音建议 |
|---|---|---|
| 1–48 | 从三色路线拉开，36 和 46 帧两角落下 | 一轻一重两声翻纸 |
| 49–96 | 低机位穿过纸缝，87 和 93 帧内折 | 贴耳的擦纸声，末端清脆 |
| 97–168 | 135 帧合起机腹，153 和 156 帧展翼 | 折脊受力，接一对短弹响 |
| 169–240 | 沿桌面滑行、升起，掠过汉堡和炸鸡 | 短促桌面摩擦，接风声 |
| 241–288 | 从子午圈后接近，翼面掠过镜头 | 风声由远到近，掠镜收尾 |

画面内没有后期字幕、配乐或拟音。下部字幕由正片合成。纸缝跟拍和掠镜时适合短字句。

## 复建与冷开检查

安装 Blender 5.3 和 Pillow，从仓库根目录运行。A 是与其他镜头共用渲染队列的目录。示例只生成静帧检查图，输出路径 `//frames/shot_` 留给统一渲染。

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
A="$HOME/.cache/one-way-feast/art"
O="$A/origami"
origami_blender() {
  .venv/bin/python -B studio/render_queue.py blender -b --factory-startup --offline-mode \
    --disable-autoexec -t 2 --python-exit-code 1 "$@"
}
nice -n 19 .venv/bin/python -B studio/origami/press.py "$O"
origami_blender -P studio/origami/build.py -- "$O" --save
origami_blender "$O/shot.blend" -P studio/origami/verify.py
origami_blender "$O/shot.blend" -P studio/origami/verify.py -- \
  --scale 33 --samples 5 --tag review --preview 24 75 135 209 263
```

冷开检查需要命令行 zstd。它检查内嵌票面、纸张封闭性、各帧离桌高度、穿越子午圈时的净空、相机和关键帧，以及场景文件中是否残留本地路径。掠镜段每帧分八次量取相机净空，并从相机向纸面发射采样射线，检查表面朝向和画面遮盖程度。折叠变形已采样为 Blender 形态键，运镜和焦距也已烘焙。独立渲染不需要 Python 自动执行或脚本回调。

## English

The 12-second shot follows one die-cut ticket through four pairs of folds, a tabletop takeoff and a pass through a brass meridian. The 45° corners and 22.5° leading edges roll around fixed-length arcs, then the keel and wings close. The red tail and three ivory stripes remain registered throughout the motion. The three printed tracks are illustrative.

For a standalone folded prop, import `make_plane` from [craft.py](craft.py). It returns an empty with a single child mesh. The aircraft is one unit long, nose +X, up +Z, with a span of about 0.611. At uniform scale `s`, place its origin `0.062 * s` above the table. The model has no file dependencies.

Use the commands above to generate the print plate, build the scene and audit all 288 frames. Camera motion, depth of field and the physical folds are baked into the saved project. The scene opens with script execution disabled. Audio and captions belong to the final edit.
