# 零米，要走多久？

[观看短片，翻看 49 对门店](https://boulea7.github.io/one-way-feast/?view=zero) · [4K 文件和 Blender 工程](https://github.com/Boulea7/one-way-feast/releases/tag/v1.9.0)

![汉堡和炸鸡桶上方浮着零米标记](../../report/zero.jpg)

从秦皇岛一楼的三个铺号，到曼谷直达五楼的电梯。用 32 秒回答一个路线问题。**为什么上一站到下一站是 0 米？** 两家店都借用了商场的定位点。在球面上，两点的距离是零。真正去吃，要走多远、能不能穿过楼层、有没有进出限制，还要在现场确认。

| 帧 | 秒 | 镜头 |
| --- | --- | --- |
| 1–96 | 0–4 | 汉堡分层落下，炸鸡入桶，距离标记降到餐盘上 |
| 97–144 | 4–6 | 秦皇岛万达的麦当劳横跨 1025 和 1026 两个铺号 |
| 145–192 | 6–8 | 另一家肯德基的门牌是 1033 |
| 193–288 | 8–12 | 从门头拉远，两家共用一个坐标 |
| 289–360 | 12–15 | 曼谷暹罗百丽宫，首层店 TH231 |
| 361–420 | 15–17.5 | 电梯载着两名顾客上行 |
| 421–480 | 17.5–20 | 五楼影院旁的麦当劳，店号 TH261 |
| 481–552 | 20–23 | 镜头退到楼外，看到上下两个招牌 |
| 553–672 | 23–28 | 49 组按键依次升起，48 组跨品牌，只有 1 组是两家麦当劳 |
| 673–768 | 28–32 | 回到餐盘，地图标记翻成问号 |

模型以店号、楼层及铺号为依据。门头、街道、剖面和电梯行程都是示意，未按室内比例测绘。49 组是 v1.9.0 联合路线中坐标完全相等的记录，涉及中国内地 47 组、波兰 1 组和泰国 1 组。程序保留各自的站号，同坐标的两站相邻访问。

- 秦皇岛的活动名单键为 `23:3044`，肯德基商户表键为 `cm:216:12`。[逐铺核查](https://github.com/Boulea7/one-way-feast/blob/v1.9.0/sources/field/dec_sites/README.md#L13)
- 曼谷两家店可核对[品牌开业公告](https://www.mcdonalds.co.th/news/6882f73dba9df840dd04ab33?lang=th)和[业主商户目录](https://www.siamparagon.co.th/directory?category=dine)。[从电梯这一段开始看](https://boulea7.github.io/one-way-feast/?view=zero&pair=TH261&t=12&lang=th)
- 下载工程中的 `web/src/pair-records.json` 按组列出门店编号、地址、来源表、行号和键。随片只收录 98 家店直接引用的表格和说明。引用的资料保留原始行号。包内说明指向其他文件的链接已接到 [v1.9.0 资料库](https://github.com/Boulea7/one-way-feast/tree/v1.9.0)。需要离线复核门店时，请另下载 `feast-data.zip`。表内坐标来自公开资料和地图参考点。地图数据 © OpenStreetMap contributors，ODbL 1.0。其他资料的归属见 `NOTICE.txt`。

## 直接打开和离线重建

从 v1.9.0 下载并解压 `one-way-feast-zero-studio.zip`。`Zero-metres.blend` 内含全部场景，打开即可从相机视角播放。不需要外链、自动运行脚本或额外贴图。中文剪辑字卡、配乐和可切换字幕在合成阶段加入。原曲由 Sound 为本片生成，`mix.py` 合成餐盘、纸张、升降机和按键音，输出 48 kHz 双声道。

下列命令从解压根目录运行。建议使用 Blender 5.3.1、Python 3.13、带 libx264 的 FFmpeg 和 ffprobe。可先用 Python 标准库核对清单。安装了依赖后，后续步骤均可离线运行。

```sh
python3 studio/zero/package.py --verify
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python studio/zero/prepare.py work/in
blender -b --factory-startup --disable-autoexec -t 2 Zero-metres.blend \
  --python-exit-code 1 -P studio/zero/inspect_scene.py
blender -b --factory-startup --disable-autoexec -t 2 \
  --python-exit-code 1 -P studio/zero/build.py -- work/rebuilt.blend work/in
blender -b --factory-startup --disable-autoexec -t 2 work/rebuilt.blend \
  --python-exit-code 1 -P studio/zero/inspect_scene.py
.venv/bin/python studio/zero/mix.py audio/original.wav work/mix.wav
```

先用低采样看构图。4K 版使用 Cycles、Metal、24 样本和每秒 24 帧。在其他设备上将 `METAL` 换成 `CPU` 或支持的 Cycles 后端。降噪、Blender 内部文件布局和编码会随平台变化。完整合成请留至少 10 GB 空间。

```sh
blender -b --factory-startup --disable-autoexec -t 2 work/rebuilt.blend \
  --python-exit-code 1 -P studio/zero/render.py -- work/look 1280 8 65,134,180,252,339,398,461,527,643,729 CPU
blender -b --factory-startup --disable-autoexec -t 2 work/rebuilt.blend \
  --python-exit-code 1 -P studio/zero/render.py -- work/uhd 3840 24 1-768 METAL
.venv/bin/python studio/zero/finish.py work --mix work/mix.wav \
  --output work/zero-4k.mp4 --web work/zero.mp4
.venv/bin/python studio/zero/verify.py work/zero-4k.mp4 --proof work/uhd.jpg
.venv/bin/python studio/zero/verify.py work/zero.mp4 --web --proof work/web.jpg
```

`inspect_scene.py` 在重开的工程里检查 10 台相机、道具、动画及外部依赖。`verify.py` 解码每一帧与声道，核对时间戳、剪点、画面连续性、响度和峰值。4K 版另校验中、英、泰各 11 条字幕。网页用随附的三份 WebVTT。
