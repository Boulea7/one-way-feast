# 单程食旅的标题与字标

| 文件 | 字体家族 | 静态字重 | 原始可变字体 |
| --- | --- | --- | --- |
| `headline.woff2` | Feast Headline | 800 | [Noto Serif SC 2.003](https://github.com/google/fonts/tree/main/ofl/notoserifsc) |
| `wordmark.woff2` | Feast Wordmark | 850 | [Noto Sans SC 2.004](https://github.com/google/fonts/tree/main/ofl/notosanssc) |

两款字体只覆盖首页标题、跨洋标题、站名字标、部分路线名，以及数字和常用标点。完整字符集见 [build.py](build.py) 的 `TEXT`。改标题时同步补字。正文和动态地名请使用完整的中文字体。

横排保留 OpenType `halt`。使用 `font-feature-settings: "halt"` 时，标题「吃遍全球，要走多远？」中的逗号和问号各占半个汉字宽。

## 离线复现

原始文件与 [画册排版脚本](../../../studio/book/atlas.py) 使用同一组 SHA-256。将 Google Fonts 的 `NotoSerifSC[wght].ttf` 和 `NotoSansSC[wght].ttf` 分别以 `NotoSerifSC.ttf` 和 `NotoSansSC.ttf` 放在同一目录。脚本只读取本地字体，校验不一致时停止。

在本目录使用 Python 3.13、fonttools 4.69.1 和 Brotli 1.2.1 运行以下命令，将路径替换为原始字体目录。

```sh
python3 build.py /path/to/book
python3 build.py /path/to/book --check
```

脚本先裁取字符，再固定字重、移除可变字体的样式名、重命名并编码为 WOFF2。`--check` 在内存中重建并按字节比对，不写入文件。

两款衍生字体沿用 SIL Open Font License 1.1。原字体版权声明摘自各自的 OpenType `name` 表，作者、商标和许可信息保留在字体内。发布时请一并保留 [OFL.txt](OFL.txt) 的版权声明和完整许可文本。
