# 巴西篇 · 收银机

6 秒单镜头，3840 × 2160，24 fps。画面右侧的黄铜滚轮送出一张热敏小票。票面先给出巴西联合路线补入的 23 家 KFC，里程屏在第四秒显示这次调整增加的距离。原始增量为 1.918127 公里，按葡萄牙语小数逗号和两位小数显示为 **+1,92 km**。票底是装饰条码，机器不显示金额。

| 帧 | 时间 | 画面 |
| --- | --- | --- |
| 1–8 | 0–0.33 秒 | 从切纸齿和胶辊的斜侧近景起镜 |
| 9–44 | 0.33–1.79 秒 | 进纸键压下，齿轮带动纸卷，镜头后退并逐渐放低 |
| 45 | 1.83 秒 | 第一声提示音附近，纸端回弹，红灯闪亮 |
| 81–100 | 3.33–4.13 秒 | 焦点从票面移向烟色玻璃 |
| 97 | 4 秒 | 红色等号键压下，里程屏与键盘上的暖色反光一起亮起 |
| 144 | 5.96 秒 | 保留纸票和数字的同框画面 |

左侧约三分之一留作标题，底端预留字幕位置。工程只含镜内文字和光学柔光效果。字幕、标题、音效和音乐由剪辑工程添加。

## 从源码重建

使用 Blender 5.3.1 的 EEVEE。Python 环境需包含 [studio/requirements.txt](../requirements.txt) 的 Pillow、NumPy、fontTools 和 Brotli。先在 `web` 目录按项目锁文件安装 npm 依赖，以便读取 Space Grotesk 和 IBM Plex Mono。汉堡从 [miniatures.blend](../food/miniatures.blend) 的第一个集合复制，场景保存后无需再链接该文件。

从仓库根目录执行以下命令，输出到一个新目录。共享 GPU 时把 `BLENDER_QUEUE` 设为本机接收完整命令的 Python 排队脚本路径。

```bash
out="$(mktemp -d)"
python3 studio/receipt/print_ticket.py "$out"
queue=()
if [[ -n "${BLENDER_QUEUE:-}" ]]; then
  queue=(python3 "$BLENDER_QUEUE")
fi
"${queue[@]}" blender -b --factory-startup -t 1 --python-exit-code 1 \
  -P studio/receipt/build.py -- "$out"
"${queue[@]}" blender -b --factory-startup --disable-autoexec "$out/shot.blend" \
  -t 1 --python-exit-code 1 -P studio/receipt/verify.py
```

`print_ticket.py` 把文字、锯齿下方的星标、条码和断续的热敏点阵印到 `ticket.png`。建模脚本把这张贴图嵌入工程，铭牌与键盘字符转为网格。纸张在收银机内绕过导轮，从刀口上方展开，UV 坐标沿纸面保持不变。绝对形态键记录进纸、抖动及停纸后的衰减回弹。打开工程会停在第 118 帧，渲染时从第 1 帧起算。

`verify.py` 复核每帧的机位、进纸轮、形态键进度和显示器灯段，并检查票面范围、贴图打包与相对路径。只看构图时，可在构建命令最后追加 `--preview 1 20 45 97 144 --width 1280 --samples 12`，直接生成试帧并跳过保存工程。完整序列的文件名为 `frames/shot_0001.png` 至 `frames/shot_0144.png`。

```bash
"${queue[@]}" blender -b --factory-startup --disable-autoexec "$out/shot.blend" \
  -t 1 --python-exit-code 1 -s 1 -e 144 -a
```
