# 里程表上的三组数字

[看《两处换线》第 54 秒](https://boulea7.github.io/one-way-feast/?view=rail) · [比较站序](https://boulea7.github.io/one-way-feast/?view=editions) · [合成说明](../railway/)

这台里程表有十八个转轮，每组六个。观察左下角的铭牌，整个镜头中它一直显示 **65,878**。新增的 35 站都在，变化的是站序。左侧地球上的两套发光纹理分别由两张真实的联合行程表生成。

| 表盘 | 保留原顺序，公里 | 全部重排，公里 | 少走，公里 | 开始转动 → 停稳帧 |
|---|---:|---:|---:|---:|
| 只吃肯德基 | 486,775.23 | 485,652.93 | 1,122.30 | 37 → 85 |
| 只吃麦当劳 | 547,125.26 | 546,220.23 | 905.04 | 73 → 121 |
| 两家一起吃 | 665,857.85 | 664,214.76 | 1,643.09 | 109 → 169 |

[补站版原表](../../data/updates/)与[重排版](../../data/records/control/)的末行 `total_km` 驱动三个表盘。数字停稳后读整数公里，节省量用相减后再取整的结果。转动中的数字只用于表现换挡。镜头前一幕在美国两地换线节省的 17.06 公里，属于单独的局部实验。不能跟表上的差额相加。

## 打开模型

从[换线篇工程包](https://github.com/Boulea7/one-way-feast/releases/download/v1.2.0/feast-rail.zip)解压 `mileage/shot.blend`。地球、轨迹、数字轮和光源都在文件里。默认停在 182 帧。切换到相机视角，回到第 1 帧后播放。

## 重新建模

在仓库根目录运行。需要 Blender 5.3.1 和 [Python 环境](../requirements.txt)。选择一个新的工作目录，先放入 [地表纹理](https://github.com/Boulea7/one-way-feast/releases/download/v1.0.0/feast-blender.zip) `globe/atlas.png`，也可按[地球制作说明](../globe/)重建。这里用到的是 Natural Earth 公共领域底图和项目生成的轨迹。

```sh
art="$HOME/.cache/one-way-feast/art"
py=.venv/bin/python
"$py" -B studio/mileage/tracks.py "$art/mileage"
blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 \
  -P studio/mileage/build.py -- "$art/mileage"
"$py" -B studio/railway/render.py "$art" --shot mileage
```

`tracks.py` 创建 8192 × 4096 的 `fixed.png` 和 `free.png`。`build.py` 会打包纹理，保存含关键帧的场景。只调整机位时，在建模命令最后加 `--preview 1 85 121 169 240` 可快速看样，预览模式不写工程。

餐厅位置含 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，按 ODbL 1.0 提供。完整数据及署名见 [NOTICE](../../NOTICE.txt)。
