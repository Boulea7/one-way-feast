# 《子午线》原声配乐

全曲 84 秒，120 BPM。旋律从 A 到 D 的上行四度起步，32 秒时由弦乐接过。44 秒起，八个玻璃音依次从左到右穿过声场。54、58、62 秒依次由钢琴、玻璃音和两者的对位呼应三条路线。80 秒最后一次落到 D，尾音渐隐。

`score.py` 写有全部音符和分镜时间。`synth.py` 用振荡器、噪声、滤波器和固定随机种子生成乐器与立体声混响，无外部录音、音源或采样依赖。

在项目根目录使用带 NumPy 和 SciPy 的 Python 环境重建。命令会覆盖本机缓存中的同名 WAV。

```sh
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  nice -n 15 .venv/bin/python -B studio/score/score.py
```

输出为 `~/.cache/one-way-feast/art/music/score.wav`，48 kHz、24 位 PCM 立体声，每声道 4,032,000 个采样。合片时从第 0 帧对齐。可用 FFmpeg 复核响度和真峰值。

```sh
nice -n 15 ffmpeg -hide_banner -nostats -threads 1 -filter_threads 1 \
  -i ~/.cache/one-way-feast/art/music/score.wav -af ebur128=peak=true -f null -
```

## 同步拟音

`foley.py` 独立生成干声，使用同一 Python 环境。食物下落时叠加细碎摩擦，前后车轮依次碾过桥缝。翻页声串联几次转场，冰岛八处落点与配乐同音，跨洋段的气流由左向右移动。没有旁白、混响或外部素材。

```sh
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  nice -n 15 .venv/bin/python -B studio/score/foley.py
```

只覆盖 `~/.cache/one-way-feast/art/music/foley.wav`。规格与配乐一致，从第 0 帧对齐。干声实测 −32.0 LUFS，真峰值 −12.2 dBTP。若旁白约 −16 LUFS、配乐在说话期间衰减 10 dB，建议拟音先用 −2 dB 增益，间隙可回到 0 dB。保留轨道中的自然留白。

## 三首长镜头配乐

三部[长镜头](../journeys/)各有一首 84 秒的独立原声，均由同一套合成器制作。《赤潮》用 12/8 拍在鼓、拨弦和管乐之间传递节奏。《琥珀》以三拍子的钢琴和钢片琴呼应。《万家灯火》让两条旋律在大提琴、电子脉冲和玻璃音之间交错。发行文件均为 48 kHz 24 位立体声，目标响度 −15.5 LUFS。

```sh
for b in kfc mcd both
do
  .venv/bin/python studio/score/variations.py "$b" "$HOME/.cache/one-way-feast/art/music/$b.wav"
done
```

## 《小票背面》

[巴西篇](../riopreto/)用一首独立的 44 秒短曲。120 BPM，22 小节。尼龙弦和电钢琴一问一答，木质打击乐接住收银机的脉动。转到柜台前时把空间让给旁白。最后八秒听见的是计数盘与罗盘，两种器械在同一段画面交接。

执行 `.venv/bin/python studio/score/riopreto.py "$art/riopreto/audio"`。配乐和拟音分开输出，均为 48 kHz、24 位立体声。`studio/riopreto/audio.py` 再生成普通话与无旁白两个混音。
