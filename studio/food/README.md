# 立体餐点

汉堡与炸鸡桶由参数化网格和程序材质构成。两个模型的食材、纸桶、光源和相机都可编辑，文件不依赖外部贴图。打开 `miniatures.blend`，切换到相机视图，按空格即可查看每秒 24 帧、3 秒一圈的双转台。第 73 帧与首帧同位，循环只用第 1 至 72 帧。

## 重建与复核

在本目录运行。使用 Blender 5.3 系列内置 Python、NumPy 与 Cycles。建议用空的输出目录。第一次命令生成两张 1800 像素见方的透明图和一个自包含场景，第二次检查透明边界、双模型取景、关键帧与外部依赖。

```sh
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- /tmp/meal 1800 32
blender -b /tmp/meal/miniatures.blend -t 2 --python-exit-code 1 -P verify.py
```

## 短片素材

短片采用轻微往复转动，方便在讲解中看清食材。以下命令输出 `burger/` 与 `bucket/` 两组直通透明 PNG，每组 72 张，编号从 0000 到 0071。重跑会跳过已存在的非空帧，调整场景后请指定新目录。

```sh
blender -b /tmp/meal/miniatures.blend -t 2 --python-exit-code 1 -P spin.py -- /tmp/meal/frames 900 12
```

构图为原创示意，不对应品牌菜单上的特定商品。
