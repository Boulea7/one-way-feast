# 复核版离线行程

复核版用 [requirements.txt](../requirements.txt) 中的 Shapely 读入核查轮廓。在仓库根目录运行。用独立的输出目录保留旧版压缩包。

```sh
out="$HOME/.cache/one-way-feast/trips-revised"
.venv/bin/python tools/export_trips.py --revised --output "$out"
.venv/bin/python tools/check_trips.py --revised --output "$out"
```

两个脚本的参数相同。省略 `--revised` 生成或检查原有四版，`--legacy` 仅处理影片版和补站版。五版模式默认读 `data/revised/`，也可以用 `--folder <原数据目录> --revised <复核目录>` 指定两处输入。三个压缩包分别为 `feast-kfc.zip`、`feast-mcd.zip` 和 `feast-both.zip`。

## 输入

复核目录中放入以下文件。

- `remove.csv` 和 `extra.csv` 由 [revised_points.py](revised_points.py) 生成。允许只有一张变动表。先从扩展版撤下旧行，再按相同编号替换或按新编号补站。撤下表至少含 `id`。缺少理由和链接时，可从此前的四条待复核记录补全对应信息。
- `kfc.csv`、`mcd.csv`、`both.csv` 来自 [路线求解器](../solver/revised_path/run.py)，列为 `seq,id,leg_km,total_km`。
- `bounds.json` 取自[界限复验](../solver/refine_bound/refine.py)带 `--routes` 的 JSON 输出。导出及读回时检查原始路线 CSV 的 SHA-256、站数、总里程和差距上限。下界证明由求解器单独复验。

## 读图与对照

解压后打开 `revised/overview.kmz`，点击起终点或变动站查看资料。在 `revised/itinerary.csv` 按 `chapter` 打开对应分卷，每卷最多 500 站。图标、点线和引用的轮廓都在包内。影像底图与外部资料链接可能需要联网。

- `record_seq` 对应扩展版站次。请按 `id` 跨版本对照，相同编号的坐标或名称可能已经变更。
- `extra.csv` 列出保留的往期补站和本次新增、移位、修订的依据。后三类分别标记 `add`、`move`、`edit`。地址、坐标、精度和标记与行程表逐站对应。`review_file` 是仓库内的核查表路径。
- `remove.csv` 按扩展版站次列出旧坐标和来源。撤下项用 `omit`，合并时 `same_as` 指向对应保留编号。替换项的 `revised_seq` 可查新站次。
- 每包的 `revised/bounds.json` 仅含该路线的界限，哈希对应原始路线 CSV。重新分发请保留包内 `NOTICE.txt`、各项许可及地图署名。

## 定位精度

行程表和地图站点保留来源坐标的全部小数位。线路和轮廓顶点保留七位小数。`precision` 区分餐厅参考点（`poi`）、楼宇参考点（`building`）和街区或服务区参考点（`block`）。三类位置均未核实入口。

`chapters.csv` 的 `buildings` 统计楼宇参考点。只有门牌坐标的站也计入，例如[韩国商户登记](../sources/field/krfood/README.md)。这些站只画点。分卷中的轮廓取自对应核查批次的 OSM 面，`radius_m` 表示到最远顶点的近似米数。街区和服务区面另标为街区参考点。

[朴里服务区](../sources/field/highway/README.md)的 A、B 区共用一栋跨线楼，各自显示该侧服务区与楼面的交集。[Nizami Mall](../sources/field/eurasia/README.md) 的质心在楼外，沿用核查表的面内代表点。
