# 媒体工作台 · Media Workbench

把实际报道、编辑和交稿过程中用过的工具整理成可复用项目。核心是：**留下出处，保留判断，检查交付。**

这不是一个新设计的自动写稿系统。功能来自既有工程中的稿件审计、来源提取、网页存档与配图核对脚本；此次把具体稿件、个人路径和固定数量移出代码，补上命令行、测试和虚构示例。哪些是旧方法、哪些是这次适配，见 [来源与改编记录](docs/provenance.md)。

## 安装与试用

Python 3.10+，建议使用 [uv](https://docs.astral.sh/uv/)。

```bash
git clone https://github.com/runzhengzhen/media-workbench.git
cd media-workbench
uv sync --locked
uv run python examples/make_demo.py /tmp/media-demo
uv run media-workbench audit-docx /tmp/media-demo/article.docx --rules examples/audit-rules.json
uv run media-workbench extract-page examples/source.html --url https://example.org/report
```

没有 uv 时可以使用 `python -m pip install .`，然后运行 `media-workbench --help`。

## 已实现

| 工作中遇到的问题 | 命令 | 实际检查范围 |
|---|---|---|
| Word 里是否还有待核内容、漏链、变形图片或样式问题 | `audit-docx` | OOXML 结构、用户给定规则、图片比例、双语样式数量 |
| 修订稿的段落、链接、增删文字藏在哪里 | `inspect-docx` | 正文顶层段落、表格、修订标记与字段；不接受/拒绝修订 |
| 五段式来源清单需要结构化 | `extract-entries` | 编号日期、英文标题、中文标题、摘要、URL |
| 网页原图和出处需要回查 | `extract-page` | 已保存 HTML 的元数据、候选图片、正文容器和规范 URL |
| 指定报道需要留存本地副本 | `collect-pages` | 显式 URL 清单、快照、提取结果、哈希与失败记录 |
| 跨机器缺字体，需要单独生成替换副本 | `normalize-fonts` | 只处理 document/styles 的已有文字属性，不覆盖原文件 |
| 改完格式要确认图片等其他部件没有变 | `compare-docx` | ZIP 部件哈希差异和显式允许修改的清单 |

[命令与规则](docs/commands.md)包含完整调用示例及限制。结构通过不等于事实核验通过；双语段落数量一致也不等于翻译正确。

## 采编方法和已有工具

- [采编判断与交稿流程](docs/editorial-practice.md)：来源层级、日期、样本限制、原图、双语对应与交接。
- [数据新闻与制图](docs/data-journalism.md)：核真录已有的校验、图表、Illustrator / Photoshop、版本与协作入口。
- [已有工具地图](docs/tool-map.md)：研究证据、政策检索、微信资料与排版的现有项目。既有能力保留原项目，不复制成“新成果”。

机构内部指南、真实稿件、采访信息、商业字体、品牌母版和他人图片不在仓库中。示例均为虚构数据。没有收入“自动事实判定”“自动采访”或没有既有使用依据的功能。

## 验证

```bash
uv run python -m unittest discover -s tests -v
uv run python tools/check_release.py
```

测试覆盖结构检查、图片比例、修订读取、来源提取、字体副本保护、部件差异、HTML 元数据和抓取失败记录。网页抓取测试使用模拟响应，不宣称已对任意网站或 Word 客户端完成验收。

原创工具和整理说明采用 [MIT](LICENSE)。第三方依赖遵循各自许可；本项目不会赋予使用者对报道、图片、字体或品牌的额外权利。
