# 临平插站地图

两张图均朝北。按观察中心的纬度对经度方向作余弦校正，投到 480 × 264 的局部等距圆柱图上。联合线图宽约 7.8 公里，麦当劳线图宽约 130 公里。麦当劳线将临平附近两点放大 10 倍展示，局部图复用同一份区域数据，以图宽 13 公里的投影截取其中约 5.2 公里的区域。道路线条、水系和绿地仅作方位参照。路线两端和候选点取自[模拟结果](../result.json)，里程直接用经纬度算球面短弧。

- [街区图查询](both.ql)取出部分道路、水体与公园。[区域图查询](mcd.ql)只画干道、铁路和水系。查询内含几何裁切范围。
- [处理脚本](plates.py)按图层合并和裁切线段，跳过微小要素，简化后取整。未保留商家、联系人或门牌字段。
- [输出](plates.json)含视窗中心、图宽、SVG 路径、两份原始响应的 SHA-256 与数据时间。图形供屏幕阅读，不能据底图判断餐厅所在楼栋。

两份数据均来自 [Overpass](https://overpass-api.de/)，OSM 数据时间为 2026-12-27 23:10:09 UTC。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。

持有相同响应时，分别保存为 `both.json` 和 `mcd.json`，在仓库根目录执行以下命令。默认离线逐字节复验，`--write` 可从响应重建，重新查询时要留意底图版本。

```sh
.venv/bin/python -B sources/field/dec_linping/map/plates.py --cache "$HOME/.cache/one-way-feast/qa/proof16/lin-map"
```
