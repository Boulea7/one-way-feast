# 黄铜罗盘 · Iguatemi

第 38 至 44 秒。镜头贴着两枚图钉的帽沿掠过，随后拉远。红针向西移动，黄针始终停在麦当劳的公开坐标。仪表背面的表冠、滚花、螺钉、玻璃珠与刻线均为三维几何。六秒包含 144 个摄影机位，跨越第 20 至 82 帧的红针运动采用缓入缓出。

底图来自 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 的 [way 529263041](https://www.openstreetmap.org/way/529263041)，按 ODbL 1.0 提供。[坐标记录](../../data/updates/iguatemi.json)含 52 个角点和一个闭合点。图盘每个 Blender 单位对应 50 米。图钉高度和轮廓厚度用于拍摄，水平位置以针脚为准。盘内蓝宝石色轮廓仅表示建筑外缘，刻度和针脚都不表示入口或通道。

从仓库根目录执行，选择新的输出文件夹。

```sh
out="$HOME/.cache/one-way-feast/art/compass"
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P studio/compass/build.py -- "$out"
blender -b --factory-startup --disable-autoexec "$out/shot.blend" -t 2 \
  --python-exit-code 1 -P studio/compass/verify.py
```

第一条命令建模并写出 `shot.blend` 和 `labels.json`。若只想试拍，在文件夹参数后面加 `--proof 1 43 89 139`。第二条重开场景，逐帧核验参考点、投影、建筑轮廓和西移量。片里的距离数字由[合成程序](../riopreto/artwork.py)另行计算。
