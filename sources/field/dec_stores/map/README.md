# 长滩岛白沙滩三站

[局部图和全岛定位图](boracay.json)的底图来自 [OpenStreetMap](https://www.openstreetmap.org/copyright)，© OpenStreetMap contributors，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。用 [Overpass 查询](boracay.ql)取得海岸线、建筑、道路和部分地表要素。数据时间为 `2026-12-29T04:59:20Z`。海上的平行曲线由海岸线向外偏移生成，仅作装饰，不表示水深、潮位或航线。

主图北向上，中心为北纬 11.9612°、东经 121.92548°。等距圆柱投影以中心纬线为标准纬线，图幅约 1,024 × 592 米。每个坐标单位约为 1 米，100 米标尺占图宽的 9.765625%。路径经裁切、简化和取整，不能用来认定门店入口或指引步行。

两家麦当劳和一家肯德基的点位来自[品牌目录记录](../markers.csv)，[增补表](../extra.csv)保留品牌网址及旁证。依次为主路店、海滨店、半岛酒店店。两段球面距离各约 347 米、100 米。

在仓库根目录运行首行即可离线核对图层、门店来源、投影比例、两幅图的陆地范围和快照指纹。持有原始响应时可运行第二行逐字节比对，追加 `--write` 可重建。在线重查可能得到新版本，换版时应复核位置并更新以下指纹。

```sh
.venv/bin/python -B sources/field/dec_stores/map/island.py
.venv/bin/python -B sources/field/dec_stores/map/island.py /path/to/overpass-response.json
```

- 原始响应 SHA-256 为 `cfb00438b1f5507c1c6c31d5641c455ebb3c2ec21f3f81f6998647a005087a56`
- 发布图 SHA-256 为 `50e1370927ef19fbddf2b5f3335bf2464fd86c54a060f82878d899d0c734166b`
