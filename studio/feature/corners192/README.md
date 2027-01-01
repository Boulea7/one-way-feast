# 迁址篇 · Blender preview

这是一支 v1.9.2 街区样本的 8 秒审片预览。五张卡片来自 `sources/field/dec_corners/` 的 L256、L243、L4029、L225 和 R004，路网、建筑和品牌点采用局部米制几何。画面是证据对照，不是入口、室内动线或交通路线测量。

- `迁址篇.blend` 是 Blender 5.3.1 场景。
- `src/scene.py` 生成卡片、建筑、道路、品牌点和镜头动画。
- `src/render_preview.py` 在 Blender 中渲染 192 帧。
- `src/make_preview.sh` 用 ffmpeg 合成 H.264 + AAC 预览和原声。
- `render/preview.mp4` 为 640×360、24 fps、8 秒版本。
- `source/score.wav` 与 `source/score.dat` 是配套原声文件。

Blender 5.3 的 SequenceEditor 接口在当前版本不提供稳定的 `sequences`/`strips.new_sound` 兼容层，因此音频由可复现的 ffmpeg 步骤合成，场景文件仍保留无音频的可重建结构。
