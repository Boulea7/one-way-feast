# 一座商场，两个答案 · One mall, two answers

[播放 44 秒短片](https://boulea7.github.io/one-way-feast/?view=brazil) · [4K 中文字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k-zh.mp4) · [4K 双音轨](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/one-way-feast-brazil-4k.mp4) · [Blender 工程包](https://github.com/Boulea7/one-way-feast/releases/download/v1.1.0/feast-brazil.zip)

在 São José do Rio Preto 的 Shopping Iguatemi，同一家肯德基可以让路线增加 161.68 公里，也可以只增加 8.62 米。第二个数很小，因为合并路线原先已经经过这里的麦当劳。7.91 米是两个参考坐标的距离，8.62 米是改道的代价。两个数都无法说明柜台之间要走几步。

## 打开工程 · Open the kit

完整解压，保留子目录。打开根目录的 `edit.blend` 进行剪辑，操作见压缩包中的 `EDIT.md` 或[在线指南](https://github.com/Boulea7/one-way-feast/tree/v1.1.0/studio/riovse)。要移动摄影机或修改模型，打开下列任一文件夹里的 `shot.blend`。重渲染后要另外合成文字和替换剪辑素材。`brazil.vtt`、`brazil.en.vtt` 是字幕文件。`riopreto` 内有七段合成语音、原始配乐、独立拟音与混音。

Extract the whole archive. Open `edit.blend` in Blender 5.3.1 for the assembled timeline. `EDIT.md` explains how to switch languages and audio. Each of the five folders below also contains a stand-alone `shot.blend` for animation and camera work. Changes to a 3D scene require rendering, adding graphics and replacing the edit media.

| 秒 | 文件夹 | 摄影与声音 |
|---|---|---|
| 0–6 | `receipt` | 纸张被碾过滚筒，收银机吐出一张巴西小票。 |
| 6–18 | `brazilmap` | 巴西全景收至三座城市。先描原路，再点亮绕行的两段弧线。 |
| 18–30 | `mall` | 顺着天窗越过屋顶，降到两个柜台前。天窗和室内布局均为艺术示意。 |
| 30–38 | `ledger` | 23 颗玻璃珠逐一落座。每颗珠旁两盏灯的颜色表示前后站的品牌。 |
| 38–44 | `compass` | 红针西移，摄影机逐渐拉远，露出完整表盘和建筑轮廓。 |

## 数字如何进入镜头

[补站实验](https://github.com/Boulea7/one-way-feast/tree/v1.1.0/data/updates)保持影片快照中 65,843 站的相对次序。巴西的 23 站让肯德基单程多出 405.6385 公里，合并单程多出 1.9181 公里。后者有 22 家恰好接在两家麦当劳之间。这些结论只针对本次补站。

罗盘段取出其中一家，留下原路线与巴西另 22 家构成的 65,865 站。红针每到一个新位置，就在这条路线的 65,866 个位置重新比较插入代价，含首尾。红针以东的黄色标记不动。60 米是人为假设的偏移量，不能解释为测得的坐标误差。这个位置下巴西 23 站合计多出 2.0087 公里。[试着移动红针](https://boulea7.github.io/one-way-feast/?view=rio)

## 复建

在[项目根目录](https://github.com/Boulea7/one-way-feast/tree/v1.1.0)运行。安装 `studio/requirements.txt`、Blender 5.3.1、FFmpeg，字体与 84 秒影片相同。将 `art` 设为解压工程包的绝对路径，或按 `studio` 下与五个场景同名的说明重建它们。每个镜头均可用同目录下的 `verify.py` 单独核验。渲染和导出应留出 20 GB 以上的工作空间。

```sh
art="$HOME/.cache/one-way-feast/art"
py=.venv/bin/python
s=studio/riopreto
b="$art/riopreto"
"$py" "$s/render.py" "$art"
"$py" "$s/render.py" "$art" --check
"$py" studio/score/riopreto.py "$b/audio"
"$py" "$s/audio.py" mix "$b"
"$py" "$s/short.py" clean "$art/one-way-feast-brazil-4k.mp4" --art "$art"
"$py" "$s/short.py" theatrical "$art/one-way-feast-brazil-4k-zh.mp4" --art "$art"
"$py" "$s/short.py" web "$art/brazil.mp4" --art "$art"
"$py" "$s/short.py" extras "$art" --art "$art"
```

`render.py` 记录每个场景的 SHA-256，再渲染对应的 4K 帧序列，完成后可续跑或复查。编辑过场景时，请移至新目录生成画面。`short.py` 导出后还会解码全部 1,056 帧、音轨、章节和内封字幕。

旁白用本地 Qwen3-TTS 预置的 Serena 音色合成。重做配音时，先运行 `"$py" "$s/audio.py" record "$b" --voice alternate --model "$model"`，按实际语速复核 `takes.json` 和字幕后再混音。工程包附原始入选的七段录音，尾部的垫词在混音时已剪除。原创配乐《小票背面》和拟音全由程序合成。

地形来自 [Natural Earth](https://www.naturalearthdata.com/)。商场轮廓采用 [OSM way 529263041](https://www.openstreetmap.org/way/529263041)。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。门店来源和修改记录见 [NOTICE.txt](https://github.com/Boulea7/one-way-feast/blob/v1.1.0/NOTICE.txt)。
