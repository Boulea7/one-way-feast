# 晨星下的八个音

这首曲子从[冰岛的八家店](../../data/iceland.json)出发。开头独奏弦乐拉出的八个音，正好是车沿[公路最短路线](../../data/iceland-roads/routes.json)依次到达的八站。每站按数据文件中 `nodes` 的次序分配字母，每个字母有自己的音高。

| 站 | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| 音 | E4 | F♯4 | E5 | G4 | F♯5 | B4 | A4 | D5 |

## 三次跟着灯听

在[冰面地图](https://github.com/Boulea7/one-way-feast/tree/v1.3.0/studio/icefield)上，每次点灯都有一声玻璃音，比表里的音高一个八度。乐器接过这些音，按各自的路线演奏。表中时间按全片起点计秒。

| 画面 | 亮灯次序 | 每站发音时间 |
|---|---|---|
| 球面距离 | A D B H G E C F | 13、14.5、15、15.5、16、16.5、17、18.5 |
| 公路基线 | F C E H G B D A | 20、21.5、22、22.5、23、23.5、24、26 |
| 道路边不重 | A B D G H E C F | 50、52、53、54、55、56、57、59 |

第三次从低音 E 出发，前四站逐级上行。把公路基线倒过来，第二站和第三站还须对调，才是这条新路。鼓点也变了方向。每两秒一小节，每小节八个八分音符，原先按 3、3、2 分组，换路后按 2、3、3 分组。

## 两次经过同一段路

第 28 秒，低音短弓和手鼓接管[环岛追车](https://github.com/Boulea7/one-way-feast/tree/v1.3.0/studio/looproad)。第 32 秒起，拨弦随四颗路钉弹出 F♯、G、A、B。十秒后，再过相同的 17.676 米，弦乐和鼓都退开，四颗路钉自己唱一次。每声金属响都夹在两下较轻的轮胎声之间。金属响对准路钉变色的一帧，两次轮胎声按前后轴分别距车身中心 1.31 米，从车辆位移曲线反求。

第 47.75 秒音乐停半拍，留下街上的风。第 48 秒拨弦匆匆回顾一遍原路。第 50 秒才换方向。第 64 秒绕路时，八站次序又和开头相同，第二把弦乐从第 65 秒岔出去，在主旋律的末音下面继续走。

## 门口和天亮

第 76 秒进入[停车场](https://github.com/Boulea7/one-way-feast/tree/v1.3.0/studio/lastmetres)。第 80 秒起，低音托着三套机关。齿轮先快后慢，三块盘在第 80.5、81、81.5 秒依次响起。随后两面小旗弹开，车走进 D 的服务路，掉头时第 89 秒的红叉带出两个相邻的金属音。

第 92 秒回到[海边](https://github.com/Boulea7/one-way-feast/tree/v1.3.0/studio/frostcar)。独奏弦乐和木笛声部重新奏出开头的节奏，把第七个音 G 升高半音。最后一个 E 落下来，拨弦再顺着大三和弦往上走一遍。开场的车轮、海浪和纸袋，片尾的风和远处的鸥鸣，全部由代码合成。

## 复建和复核

使用[制作依赖](../requirements.txt)，在仓库根目录运行下列命令。两条分轨从第零秒对齐，均为 104 秒、48 kHz、24 位 PCM 立体声，每声道 4,992,000 个采样。重建会覆盖输出目录内同名文件。乐器、旋律和拟音均为本片程序化制作，没有外部歌曲、录音或采样库。

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
art="$HOME/.cache/one-way-feast/art"
nice -n 18 .venv/bin/python -B studio/score/ice_score.py --check
nice -n 18 .venv/bin/python -B studio/score/ice_score.py "$art/aurora/audio"
```

`--check` 只核对路线和乐谱。已有场景缓存时，追加 `--motion "$art"`，还会用 `icefield/survey.json`、`icefield/labels.json` 和 `looproad/town.npz` 校验 24 个亮灯时点与声像位置、8 个路钉亮灯时点和 16 次车轴通过时刻。单独重建一轨用 `--only score` 或 `--only foley`。

| 文件 | 源码 | 综合响度 | 四倍过采样真峰值 |
|---|---|---:|---:|
| score.wav | [乐谱与乐器](ice_score.py) | −15.50 LUFS | −2.63 dBTP |
| foley.wav | [拟音与环境](ice_fx.py) | −32.00 LUFS | −12.75 dBTP |

[混音脚本](../film/mix.py)读取这两条分轨，按旁白的实际起伏调整音乐音量和中频。无旁白版用两条分轨直接相加后由同一脚本处理，测得 −15.60 LUFS 和 −2.47 dBTP。
