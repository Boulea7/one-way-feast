# 单程食旅 · 两处换线｜The Switches

[看 88 秒短片](https://boulea7.github.io/one-way-feast/?view=rail) · [亲手扳动道岔](https://boulea7.github.io/one-way-feast/?view=interlocking) · [4K 双音轨](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/one-way-feast-rail-4k.mp4) · [4K 中文字幕](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/one-way-feast-rail-4k-zh.mp4) · [Blender 工程包](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-rail.zip)

夜车出站，道岔在车轮下合拢。假如要把地图上的肯德基各走一遍，为什么在俄克拉何马州改了四段路，还得去九百多公里外的五大湖边再改五段？

戴上耳机听第 28 秒。左耳的单簧管沿主线前进，右耳的钢片琴却带着 211 站绕起了圈。到第 44 秒，两件乐器终于按同一个顺序往前走。调度台上的每块磁片都有自己的音，翻到小写字母的一面，就要倒着走完这一段。

## 五座布景，十一章

全片 3840 × 2160，24 帧／秒，共 2,112 帧。表中帧号从各自的 `shot.blend` 第 1 帧算起。点击场景名可看布景、运镜和复验方法。

| 片中时间 | 章节 | 场景与镜内帧 | 看哪里 |
|---|---|---|---|
| 00:00–00:08 | 两处换线 | [nighttrain](https://github.com/Boulea7/one-way-feast/tree/main/studio/nighttrain) 1–192 | 尖轨先锁定，十二根轮轴依次驶过辙叉。 |
| 00:08–00:16 | 相隔九百三十公里 | [switchmap](https://github.com/Boulea7/one-way-feast/tree/main/studio/switchmap) 1–192 | 17 盏站灯亮起，金尺量出两组门店之间最近的一对。 |
| 00:16–00:24 | 八块磁片 | [signalbox](https://github.com/Boulea7/one-way-feast/tree/main/studio/signalbox) 1–192 | 把连续 796 站分成 A 到 H 八段，沿下方主线从左往右读。 |
| 00:24–00:32 | 左边的开关 | signalbox 193–384 | 只扳左柄，F、G、H 共 211 站在上方围成独立环。 |
| 00:32–00:40 | 右边的开关 | signalbox 385–576 | 只扳右柄，环里有了 714 站，主线上只看得见 B、A、H。 |
| 00:40–00:48 | 两个一起扳 | signalbox 577–768 | 顺着灯光读出 `BAHFgCeD`，全程 24,159 站重新接通。 |
| 00:48–00:54 | 换九段线 | switchmap 193–336 | 对照两座表盘，左边换四段，右边换五段。 |
| 00:54–01:04 | 全球重排 | [mileage](https://github.com/Boulea7/one-way-feast/tree/main/studio/mileage) 1–240 | 三组数字轮依次停稳，左下角的站数始终没变。 |
| 01:04–01:10 | 伊基托斯 | [iquitos](https://github.com/Boulea7/one-way-feast/tree/main/studio/iquitos) 1–144 | 从普卡尔帕拉出一条虚线，越过秘鲁雨林。 |
| 01:10–01:20 | 河上的清晨 | iquitos 145–384 | 镜头降到河面，金刚鹦鹉和水上飞机朝相反方向飞过。 |
| 01:20–01:28 | 晨行 | nighttrain 193–384 | 两份早餐驶过拱桥，钢琴又奏起两处换线后的音序。 |

## v1.2.0 里的三笔账

**两地换线。** [补站版](https://github.com/Boulea7/one-way-feast/tree/main/data/updates)在原有 65,843 站上加了 35 站。调度台只取其中的肯德基路线，首尾未动的长段藏在台面外。两组门店最近相隔 929.69 公里，金尺没有给行程加上一条跨州连线。九段局部连接一起换掉，省下 **17.06 公里**。可在仓库根目录运行 `python3 solver/path/two_regions.py`，逐一核对[四种开关状态](https://github.com/Boulea7/one-way-feast/blob/main/solver/path/RELAY.md)。

**全球重排。** 里程表把同一批 **65,878 站**的补站版与[自由重排版](https://github.com/Boulea7/one-way-feast/tree/main/data/records/control)对照。肯德基少走 1,122.30 公里，麦当劳少走 905.04 公里。把两家放在一起重新排，联合行程从 665,857.85 缩到 664,214.76 公里，少走 **1,643.09 公里**。三条路线各自求解，局部示例的 17.06 公里不能再加上去。全球最短路线仍未得到证明。

**伊基托斯。** 第 64 秒换到又补了 325 站的 [66,203 站扩展版](https://github.com/Boulea7/one-way-feast/tree/main/data/records)。[安第斯核查记录](https://github.com/Boulea7/one-way-feast/tree/main/sources/field/andes)用历史名录核对 Mall Aventura 的 FC-10 铺位，沿用商场内的 Foursquare 参考点 `add-5be4f7b9443a0`。**533.136 公里**量到的是原表 24,126 个肯德基点中最近的普卡尔帕旧点。这个距离不能直接算作加站代价，也无法说明今天是否营业。当地与全国公路网隔离，实际出发还得另查船班或航班。

全片按半径 6,371.0088 公里的球面计算两点间短弧。铁路表现访问顺序，车站、桥梁和河岸小城均为微缩布景，不能用于导航。

## 打开工程与换轨

完整解压 `feast-rail.zip`，保留 `media/` 和 `signal/` 的相对位置。用 Blender 5.3.1 打开根目录的 **`edit.blend`**，鼠标放在时间线上，按 **Shift + ←** 回片头，按空格播放。离线剪辑无需运行脚本。

- **换声音**　默认 05 轨含普通话合成旁白。关掉 05，打开 04，只听配乐和拟音。想单听《灯阵》就只留 02 音轨。压缩包内的 `SCORE.md` 和[配乐说明](https://github.com/Boulea7/one-way-feast/blob/main/studio/score/SIGNAL.md)逐段标出声音与动作的对应关系。
- **换字幕**　关闭 07 中文原画，打开 08 英文原画。需要改字时只开 09 中文或 10 英文字幕轨。另附 `rail.vtt` 和 `rail.en.vtt`。两份 4K 成片单独下载，双音轨版可切换中英文字幕，中文放映版已把字幕印在画面上。
- **改镜头**　06 轨的七段画面共用 `media/picture.mp4`，已经合入地名、里程和图表。修改独立的 `shot.blend` 后需重渲染、合成并替换画面。详见包内 `EDIT.md` 或[中英文剪辑指南](https://github.com/Boulea7/one-way-feast/blob/main/studio/railvse/EDIT.md)。

## 从工程包复建成片

在 v1.2.0 源码根目录运行。使用 Python 3.13、Blender 5.3.1、Node.js、FFmpeg（含 libx264）和 ffprobe。安装[制作依赖](https://github.com/Boulea7/one-way-feast/blob/main/studio/requirements.txt)，运行 `(cd web && npm ci)` 取得英数字体。原片在 macOS 上使用宋体和苹方，字体与 GPU 差异可能影响画面。

把工程包解压到新的 `.local/rail-art/`，确保该目录直接包含 `edit.blend`。以下命令沿用随包的混音，生成帧序列并导出两个版本。

```sh
set -e
art="$PWD/.local/rail-art"
py=.venv/bin/python
s=studio/railway
"$py" "$s/render.py" "$art"
"$py" "$s/render.py" "$art" --check
"$py" "$s/short.py" clean "$art/one-way-feast-rail-4k.mp4" --art "$art"
"$py" "$s/short.py" theatrical "$art/one-way-feast-rail-4k-zh.mp4" --art "$art"
```

渲染可以续跑。改过模型后请用新目录，避免混入旧帧。导出后程序会核对章节并解码画面、音轨和内封字幕。想重做声音，可在副本中按 `SCORE.md` 生成配乐与拟音，再用 `"$py" "$s/audio.py" mix "$art/signal"` 混入随包的 11 段合成语音。重建剪辑时间线见 `EDIT.md`。

## 署名与使用

地形和河流取自 Natural Earth 公共领域资料。门店与路线含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，[合并数据库与路线表](https://github.com/Boulea7/one-way-feast/tree/main/data)按 ODbL 1.0 发布。公开展示地图请保留可见署名及数据获取途径，转发数据请附上 [NOTICE.txt](https://github.com/Boulea7/one-way-feast/blob/main/NOTICE.txt)。数据库许可不涵盖影片、美术、声音、代码或第三方网页。品牌名称仅用于识别研究对象，项目与所列品牌无隶属或赞助关系。
