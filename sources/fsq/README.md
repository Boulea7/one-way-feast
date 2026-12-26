# Foursquare 开放地点

使用 [Foursquare OS Places](https://docs.foursquare.com/data-products/docs/fsq-places-open-source) 的 **2026-08-11** 全球快照。2026-12-19 采集时，[发布者主仓](https://huggingface.co/datasets/foursquare/fsq-os-places) 标有更新版本，下载需单独登记。本次取自[公开分发的 8 月副本](https://huggingface.co/buckets/itenaryFreeplaning/fsq-os-places-bucket/tree/release/dt%3D2026-08-11/places/parquet)。没有代表使用者提交注册信息。副本的 [README](https://huggingface.co/buckets/itenaryFreeplaning/fsq-os-places-bucket/tree/README.md) 和发布者均标明 Apache-2.0。

## 重跑

从仓库根目录执行。使用 Python 3.11 或更新版本、requests、duckdb。复算已冻结的路线无需重新下载全球数据。

```sh
mkdir -p .local/fsq
python sources/fsq/check_manifest.py
python sources/fsq/fetch.py .local/fsq/parquet
python sources/fsq/extract.py .local/fsq/parquet .local/fsq/candidates.csv
python -m pytest -q sources/fsq/test_names.py
```

- [文件清单](files.json) 覆盖所有 100 个 places 分片，列出字节数和 SHA-256。下载程序验证每项，只复用校验通过的文件。若已有相同版本的本地文件，可直接放入同一目录，跳过下载。
- 可选的 `check_manifest.py` 将清单里的 SHA-256 和大小写成标准 Git LFS 指针，再与[发布者公开文件树](https://huggingface.co/api/datasets/foursquare/fsq-os-places/tree/4e05cdc5258fedef5aa33cc4960c7c1d7979c6c9/release/dt=2026-08-11/places/parquet) 比对文件名、大小和 Git 对象 ID。访问失败时，仍能离线校验已有分片。公开副本可能迁移或下线。
- 实际下载 11,527,984,231 字节，全部分片与发布者文件树匹配。原表 109,255,094 行，经坐标、关店日期和名称初筛后为 99,551 行。进一步按分类、名称和问题标记筛选，留下麦当劳 49,826 条、肯德基 30,037 条，共 79,863 个不同的 Foursquare 标识。其中 2 条没有国家代码。
- 用 Python 3.13 和 DuckDB 2.0.1 生成的 `candidates.csv` 在主流程清理前的 SHA-256 为 `d733ac9a46538721dd8a2b4bb49ffe63c601314730b0e88d885bec96afd0c73b`。

## 门店判定

1. 遍历全表，保留带标识与有效经纬度、无关闭日期的记录。剔除已报告重复、停业、不存在、非公开等问题的点。未标记关闭也可能实际已停业。
2. 先以多语种宽松匹配筛查，再要求餐饮分类与品牌名称前缀同时命中。缩写和姓氏要求更具体的快餐或汉堡店分类。接纳可识别的联营店，排除已识别的总部、停车场、纯配送厨房、甜品站等。规则完整见 [extract.py](extract.py)。名称别拼、当地译名、分类有误和品牌冒用仍会造成漏选或误选。
3. 仅输出重建路线和追溯来源所需的字段，规范空格，经纬度取七位小数。保留原始 `fsq_place_id`。原表未给出处于营业状态的可信度，`confidence` 留空。`updated` 取 `date_refreshed`，它记录参考信息刷新，不能证明当天有人到店核验。
4. 各来源复核和合并由仓库主流程处理。同一商场或同一旧址可能有多条记录。旧条目为后续比对保留，不能把来源行数当作在营店数。

## 许可与署名

© 2026 Foursquare Labs, Inc. 原始数据受 [Apache License 2.0](LICENSE-2.0.txt) 许可。此处仅选取和整理部分餐厅记录，并据此参与多源合并及路线计算。分发衍生数据时请同时保留[完整声明和改动说明](NOTICE.txt)及许可证。参见[原发布方声明](https://opensource.foursquare.com/places-notice-txt/)。
