# 巴西篇 · 23 个间隙

第 30–38 秒，一台孔雀绿色的机械计数仪从斜侧近景转向俯视。橘红珠代表补入的巴西肯德基。珠子落入独立的短槽时，双位数字鼓逐次前进。等数字鼓转到 23，每条槽两端的小灯才依次亮起。左灯表示上一站，右灯表示下一站。金灯代表麦当劳，红灯代表肯德基。

四排各五格，最后一排三格。前 22 格都是两盏金灯。最后一格的上一站是麦当劳，下一站是肯德基。为了让观众能逐格比较，这一格从联合路线原来的第 62,948 站移到展示末尾，另外 22 格保持访问次序。左右间隔只表示邻接关系，不表示距离。此图只适用于[联合路线](../../data/updates/README.md)，单品牌肯德基路线只涉及 18 个间隙。

| 镜内帧号 | 全片秒数 | 动作 |
| --- | --- | --- |
| 1–7 | 30.00–30.25 | 第一颗红珠从上方进入，数字鼓准备起跳 |
| 8–96 | 30.29–33.96 | 每四帧一颗珠子落槽，带两次衰减回弹 |
| 97–100 | 34.00–34.13 | 数字鼓稳定在 23，所有灯仍熄灭 |
| 101–143 | 34.17–35.92 | 每两帧点亮一对金灯 |
| 145–192 | 36.00–37.96 | 末格点亮一金一红，俯视全盘 |

## 重建和检查

Blender 5.3.1，EEVEE，3840 × 2160，24 fps，192 帧。模型使用网格和程序材质，字符已转成网格。画面不含标题、字幕或声音。打开 `shot.blend` 停在第 173 帧，渲染时从第 1 帧开始。从仓库根目录运行以下命令。若共享 GPU，把 `BLENDER_QUEUE` 设为接收完整命令的 Python 排队脚本路径。

```bash
out="$(mktemp -d)"
queue=()
if [[ -n "${BLENDER_QUEUE:-}" ]]; then
  queue=(python3 "$BLENDER_QUEUE")
fi
"${queue[@]}" blender -b --factory-startup -t 1 --python-exit-code 1 \
  -P studio/ledger/build.py -- "$out"
"${queue[@]}" blender -b --factory-startup --disable-autoexec "$out/shot.blend" \
  -t 1 --python-exit-code 1 -P studio/ledger/verify.py
```

`build.py` 从 [detours.csv](../../data/updates/detours.csv) 中筛选巴西的联合路线记录，对照 [both.csv](../../data/updates/both.csv)、[extra.csv](../../data/updates/extra.csv) 和 [stores.csv](../../data/stores.csv)。每个 `Rail` 物件的自定义属性 `previous`、`inserted`、`next` 和 `seq` 保留原始编号与站号。例如最后一格是 `m-f59b5fea2acfa → add-cfafb8ac86939 → k-fd1e45fbeff9d`。数据署名及许可见 [NOTICE.txt](../../NOTICE.txt)。

`verify.py` 从完整联合路线重新读取相邻站，复核 23 个槽、46 盏灯及每帧的落珠、机械计数、灯色、视野和相机运动。构建命令最后附加 `--preview 24 100 173 --width 1280 --samples 8` 可生成低清试帧并跳过保存工程。保存后，可按下述命令只渲染三个完整分辨率画面。

```bash
"${queue[@]}" blender -b --factory-startup --disable-autoexec "$out/shot.blend" \
  -t 1 --python-exit-code 1 -f 24,100,173
```
