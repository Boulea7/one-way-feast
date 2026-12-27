# 两张餐券，一根图钉 · Two tickets, one pin

《从零米到月亮》10–22 秒。Blender 5.3.1，EEVEE，3840 × 2160，24 fps，本地帧号 1–288。镜头以小票的两排齿孔开场，以同一规格的纸带公路收尾。屏幕文字和声音单独制作。纸张、老城、商场与食物都由脚本构造，无外部贴图或字体。

| 本地帧 | 动作和拟音 |
| --- | --- |
| 1–24 | 紧贴象牙色小票滑行，左右两侧的立面依次翻起。可接上一镜的送纸声 |
| 25–57 | 广场上的钟面随屋脊立起，铜绿钟楼跟上。适合轻微的折纸回弹和钟声 |
| 58–96 | 蓝色电车从左向右横过广场，在第 71 帧经过街口中心 |
| 97–129 | 切入商场二层，拱顶的纸扇打开，两个柜台的上部各自立起 |
| 120–149 | 炸鸡桶、汉堡先后从餐券上翻起 |
| 150–168 | 两份餐点同框，镜头掠过独立柜台 |
| 169–192 | 折回券面，听得到纸页落下 |
| 179–216 | 两条滑轨向中央送券。下层红券先到，上层金券随后，两个穿孔完全重合 |
| 217–240 | 一根图钉落进两个孔，约在 227 帧触底。镜头靠近金色顶盖 |
| 241–288 | 从顶盖切到纸卷轴端，卷纸沿弧形坡面铺开。金色虚线延伸至海岛 |

## 数据与画面

[门店表](../../data/stores.csv)中的两条记录为 `k-cbf7063415c64` 和 `m-ab687618473bc`，坐标均为北纬 51.0967152°、东经 17.0341503°。两张券共享一个孔，指的是记录中的经纬度相同。商场采用立体书式布景，店面方位、间隔和建筑轮廓是艺术设计，不能用于推算现场步行距离。老城、电车与商场的剪辑也不表示游览路线。门店数据含 © OpenStreetMap contributors，按 ODbL 1.0 使用，来源与许可见 [NOTICE.txt](../../NOTICE.txt)。

`labels.json` 有 288 项，数组下标为本地帧号减一。每个锚点以画面左上角为原点，单位为 UHD 像素。穿过取景边界时可以出现负值或超出画布的值。相机背后的锚点省略。可用 `clock`、`spire`、`tram`、`KFC`、`McDonalds`、`bucket`、`burger`、`bucketEye`、`burgerEye`、`pin`、`axle` 核对投影。底部为字幕区，商场近景保留左右两侧招牌。

## 重建与复验

在仓库根目录运行，使用新的输出目录。构建和验收共用本机的 GPU 队列。输出场景中的帧路径为 `//frames/shot_`。工程存档前会打包资源并保留原生关键帧。无需开启脚本自动执行。

```bash
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
out="$HOME/.cache/one-way-feast/art/poptown-rebuild"
run=(.venv/bin/python -B studio/render_queue.py blender -b --factory-startup --offline-mode --disable-autoexec -t 2 --python-exit-code 1)
"${run[@]}" -P studio/poptown/build.py -- "$out"
"${run[@]}" "$out/shot.blend" -P studio/poptown/verify.py
```

构图抽查只保存 PNG 样张，不写入低分辨率工程。可将以下命令单独用于指定的帧。

```bash
"${run[@]}" -P studio/poptown/build.py -- "$out" --preview 49 71 152 217 231 264 288 --scale 33 --samples 6
```

## In English

The 12-second scene covers 10–22 seconds of the film. A perforated receipt opens into a paper Wrocław. A tram crosses the square, and a second view reveals the two counters. Their miniature meals close onto separate tickets, which slide under a single pin. The pin cap cuts to a turning spindle. As the road unwinds, the coil radius decreases with the area of the remaining paper. The last few metres follow a circular crest.

Both store records carry the same latitude and longitude. The set illustrates that coincidence. The counter arrangement, architecture and travel between scenes are fictional. See the [licence notice](../../NOTICE.txt) for attribution and database terms.

The commands above build a self-contained Blender file, reopen it with automatic Python execution disabled and run checks for all 288 frames. The checks include camera projections, the source coordinates, holes and pin, hinged cards, sampled sightlines, winding geometry, output settings and local paths. Preview mode saves only the requested PNG frames.
