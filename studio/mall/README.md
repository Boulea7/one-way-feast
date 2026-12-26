# 一座商场，两个答案

12 秒连续镜头，3840 × 2160，24 fps，Blender 5.3.1，EEVEE。镜头绕过微缩街区上方，两扇弧形天窗沿轨道向外滑开。相机从南侧空隙穿过屋顶，降到两家柜台前，两个端着不同托盘的顾客迎面走来、交错而过。整个场景共用同一台相机，镜头中没有剪切、台词、字幕或品牌标志。

| 帧号 | 时间 | 画面 |
| --- | --- | --- |
| 1–72 | 0–3 秒 | 车道和棕榈围绕建筑，镜头抬高并向中庭推进 |
| 73–120 | 3–5 秒 | 天窗分开，先看到桌椅和两排菜单 |
| 121–157 | 5–6.54 秒 | 镜头转入平视，在第 133–141 帧穿过天窗 |
| 158–288 | 6.54–12 秒 | 炸鸡桶和汉堡持续同框，约第 190 帧两只托盘交错 |

开场标题适合放在第 1–60 帧左侧四分之一。第 158 帧以后，两块招牌的投影落在画面宽度 35%–88%、距顶部 16%–46% 的区域，左侧主要是背光的绿植与小桌。在集合 03、08、10 中可以分别调整天窗、人物和相机。

## 数据边界

建筑轮廓取自 [OpenStreetMap way 529263041](https://www.openstreetmap.org/way/529263041)，© OpenStreetMap 贡献者，遵循 [ODbL](https://www.openstreetmap.org/copyright)。脚本直接读取仓库的 [巴西商场表](../../sources/br/malls.csv)，取出 52 个不同顶点，以中心纬度作局部等距近似并旋转到模型坐标系。原始 WKT 和来源链接也保存在基座对象的自定义属性里。

街景、楼高、材质、屋顶结构和美食广场均为原创示意。店内比例特意放大，以便从上方看清。不能据此推断店面朝向、相对位置、实际步行距离或现场装修。

## 复建与检查

从仓库根目录运行。使用 Blender 5.3 和 zstd。指定一个新的输出目录，保留已有场景和序列。

```bash
a="$HOME/.cache/one-way-feast/art"
out="$a/mall-rebuild"
blender -b --factory-startup --disable-autoexec -t 3 \
  --python-exit-code 1 -P studio/mall/build.py -- "$out"
blender -b --factory-startup --disable-autoexec "$out/shot.blend" -t 3 \
  --python-exit-code 1 -P studio/mall/verify.py
```

第一步输出可编辑的 `shot.blend`，第二步重新打开场景，检查 288 帧相机和天窗动作、穿越时的净空、两块招牌的取景及抽样视线、外部依赖和本机目录残留。内置输出路径为 `//frames/shot_`，默认 16 采样，RGB PNG。4K 场景使用 1024 MB 阴影缓存。所有食物、树叶、桌椅、人物、灯箱和菜单均由程序网格和内嵌材质生成。

只看构图可以单独执行以下命令，预览文件写入 `preview_帧号.png`，不会保存低分辨率场景。

```bash
blender -b --factory-startup --disable-autoexec -t 3 \
  --python-exit-code 1 -P studio/mall/build.py -- "$out" \
  --preview 1 73 100 122 137 140 152 182 212 288 --scale 33 --samples 8
```
