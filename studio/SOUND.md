# 《子午线》· 单程食旅原声

建议先听 `music/score.wav`。120 BPM，84 秒。44 秒起，八个玻璃音一秒一个，依次对应冰岛八家肯德基。54 秒是肯德基的钢琴主题，58 秒换成麦当劳的玻璃音，62 秒两个声部交织。最后一个 D 音落在片尾题字上。

| 轨道 | 内容 |
|---|---|
| `music/score.wav` | 立体声配乐，所有音符和音色由代码生成 |
| `music/kfc.wav` | 路线一《赤潮》。鼓点铺底，拨弦和管乐在东京上空交接。 |
| `music/mcd.wav` | 路线二《琥珀》。钢琴与钢片琴在三拍子里一问一答。 |
| `music/both.wav` | 路线三《万家灯火》。双声部在大提琴和电子脉冲之上逐渐交织。 |
| `music/foley.wav` | 立体声拟音干声，含食材、桥缝、翻页和气流 |
| `edit/mandarin.wav` | 含普通话旁白的完整混音 |
| `edit/instrumental.wav` | 无旁白的配乐与拟音混音 |
| `edit/narration.wav` | 已剪辑的单声道旁白，32 位浮点 |
| `portrait/portrait.wav` | 36 秒竖屏预告的独立混音 |
| `voice/selected/` | 七组 24 kHz 普通话合成录音，供重新剪辑 |

除竖版和原始录音外，所有轨道均为 48 kHz，零点对齐，每声道共 4,032,000 个采样。三首路线乐曲对应三部长镜头，各 84 秒，可以单独听。正片的两条完整混音可直接替换，不宜同时播放。合片版含针对旁白的音乐自动化、频段衰减和真峰值控制。直接把三条干声相加无法还原该混音。

旁白由 [Qwen3-TTS](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit) 的预设音色 Serena 合成，未使用真人声音克隆。原始录音末尾有独立尾字，便于剪辑时保留完整的句尾发音。成片已按剪辑表去掉。包内没有模型权重。中英文 WebVTT 字幕供横版影片使用。

[配乐与合成脚本](https://github.com/Boulea7/one-way-feast/tree/main/studio/score) · [台词、剪辑与混音](https://github.com/Boulea7/one-way-feast/tree/main/studio/film) · [观看影片](https://boulea7.github.io/one-way-feast/?view=film)

随附 NOTICE.txt 说明路线数据及地图来源。
