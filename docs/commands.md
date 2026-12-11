# 命令与规则

以下命令都在仓库根目录执行。输出默认是 JSON；报告可能包含你输入的稿件片段、链接与修订内容，应保存在自己的工作目录。仓库不自动上传输入或结果。

## 稿件审计

```bash
uv run media-workbench audit-docx /path/article.docx --rules examples/audit-rules.json
uv run media-workbench inspect-docx /path/article.docx > /path/private-inspection.json
```

`audit-docx` 返回 0 表示所执行的结构规则通过，1 表示发现问题，2 表示输入/规则错误。不指定规则时仍检查未解析的链接关系和待补占位符；报告其他结构，但不自动为稿件选择合格阈值。

支持的规则：

- `counts`：精确数量。键为 `paragraphs`、`hyperlinks`、`external_hyperlinks`、`drawings`、`alt_texts`、`tables`、`floating_images`。
- `required_text`、`forbidden_text`：逐字匹配；不是语义审读。
- `required_urls`：外部关系必须含有指定 URL；`forbidden_domains` 检查域名及其子域名。
- `require_alt_text`：每个图片属性必须有说明；`require_fixed_table_widths`：表格须有 dxa 宽度、网格和单元格宽度。后者是旧交稿格式的特定规则，按需启用。
- `placeholder_pattern`：正则；默认查 TODO / TBD / PLACEHOLDER、待补、待核、模板占位与引用占位。设为空字符串可以关闭。
- `page`：每节纸张和边距属性，单位 twip，例如 `{"w":"11906","h":"16838"}`。不会自动强制某种纸张。
- `styles`：按样式 ID 检查 `size_pt`、`color`、`line`、`line_rule`。这里只检查样式本身的显式属性，不推导继承，不判断文字是否受到局部格式覆盖。
- `style_counts`：指定样式的非空段落数量；`equal_style_counts`：多组样式数量相等且非零。适合粗查中英文是否漏段，不能确认语义对应。
- `max_image_ratio_error`：显示宽高比与内嵌原图宽高比的绝对差容差。不支持的图片格式会报告无法检查，而不会视为通过。

检查对象是正文 OOXML：不是完整 Word 排版引擎，不检查最终页码、孤行、字体是否已安装、图中数据或图片是否真正属于报道。最终仍需渲染/打开后目视复核。

## 来源清单与网页

```bash
uv run media-workbench extract-entries /path/source-list.docx --skip 2 --expected 10
uv run media-workbench extract-page /path/saved.html --url https://example.org/report
uv run media-workbench collect-pages examples/urls.json /tmp/new-source-snapshots
```

来源清单沿用实际使用过的五段式结构：编号与日期、英文标题、中文标题、摘要、URL。`--skip` 跳过正文开头段落，数量按自己的文档配置。残缺块明确报错。

HTML 提取默认 UTF-8；抓取会读取响应声明的编码。它保留页面级元数据与所有候选图片，包括导航等非正文图片；正文容器未找到时退回全页文本，并以 `article_container_found=false` 标记。不会把 `og:image` 或任意候选图自动判为可用配图。

抓取只接受显式 HTTP(S) URL 清单，不发现新页面、不登录、不代发请求表单。输出目录必须不存在；每个 URL 单独记录成功/失败，失败使命令返回 1。快照最大 20 MiB，超限失败。重试使用新的目录。保存成功只说明拿到响应，验证码、重定向和页面内容仍需人工核对。

## 字体副本与部件核对

```bash
uv run media-workbench normalize-fonts /path/source.docx /path/new-copy.docx --font 'Your Licensed Font'
uv run media-workbench compare-docx /path/source.docx /path/new-copy.docx \
  --allow word/document.xml --allow word/styles.xml
```

字体命令沿用旧字体修复方法，但改为强制另存新文件。它统一已存在的 `rPr` 字体声明，移除相应主题字体覆盖；不会给所有未设置属性的段落新增格式，也不验证字体安装。未知 OOXML 命名空间和非修改部件保留。存在输出文件或输出指向原件时拒绝执行。

部件核对始终报告新增/缺失 ZIP 部件为失败，`--allow` 只允许指定现有部件内容改变。它不判定这些修改在视觉或语义上是否正确。
