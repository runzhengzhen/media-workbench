# 公众号媒体工作台

一个面向微信公众号制作的总项目：统一甲方意见、核真录研究、数据图、封面头图、秀米排版、后台草稿复核与交付。总项目负责流程、工作区、界面和 MCP 接口；各子项目保留独立仓库、版本与许可。

**允许个人非商业使用；商用、再分发需授权。** 新增集成部分是源码可见软件，不是 OSI 开源软件。旧版 MIT 内容、核真录和微信工具箱的原许可继续有效，详见 [授权范围](docs/licensing.md)。

## 总项目 → 模块 → 子项目 → 工具

```text
公众号媒体工作台
├─ 需求与甲方意见 → 微信工具箱 → 快照、导出、溯源、意见候选
├─ 研究与数据新闻 → 核真录 → 选题、来源、口径、审阅、协作
├─ 数据可视化 → 核真录 → Illustrator 检查、导入、导出、图表规范
├─ 封面与头图 → 秀米模板 + 核真录 PS 接口 → 原生文字、分层、横方版式
├─ 排版与同步 → 秀米排版机 → 本地编辑、原生模板、保存、后台草稿复核
└─ 稿件质检与交付 → v0.1 工具 → Word、来源、版本和交接记录
```

[甲方意见模块](modules/feedback/README.md) · [研究与图表模块](modules/research/README.md) · [封面模块](modules/cover/README.md) · [排版同步模块](modules/layout/README.md) · [交付模块](modules/delivery/README.md)

GitHub 的 [projects](projects) 以固定提交引用 [核真录](https://github.com/runzhengzhen/nuclear-record)、[秀米排版机](https://github.com/runzhengzhen/xiumi-typesetter)、[微信工具箱](https://github.com/runzhengzhen/wechat-toolbox)。子项目在原仓库维护，父项目更新版本引用，不复制成另一套维护源。发行包包含对应快照，安装后可直接调用。[架构与版本](docs/architecture.md)

## 安装与试用

Python 3.10+，建议使用 [uv](https://docs.astral.sh/uv/)。

```bash
git clone --recurse-submodules https://github.com/runzhengzhen/media-workbench.git
cd media-workbench
uv sync --locked
uv run media-workbench new ../my-article --title '这次公众号的标题'
uv run media-workbench serve ../my-article
```

打开终端显示的本机地址。私人项目必须放在 Git 仓库外；本地工作台可以导入素材副本、调用各阶段工具、打开秀米编辑器、查看文件并记录复核。执行前显示计划；内容变化后旧复核提示重查。

没有 uv 时可 `python -m pip install .`，或安装发行页 wheel。已克隆但没有子模块时运行 `git submodule update --init --recursive`。

## AI 与应用接入

`media-workbench install-skill --directory ~/.codex/skills` 安装统一 Skill；`media-workbench mcp ../my-article` 启动项目 MCP；`media-workbench operations` 列出所有适配器。配置见 [接入说明](docs/integration.md)。

- 微信读取只用本地代码或只读快照，不使用可视化微信界面。
- Photoshop 提供标准 MCP 发现、包内执行器、分层合成和原生文字封面脚本。高质量成品仍需实际素材、字体、构图和视觉复核；占位模板不是完成品。
- Illustrator 经统一 MCP 调用既有 macOS 脚本桥接。外部原生 Illustrator MCP 需实际发现；不假定已连接。
- 秀米本地编辑器可直接调用。原生在线模板、保存、公众号草稿同步由实际已登录界面完成；**本版没有免登录同步 API 或自动群发接口**。扫码、验证码由本人处理。
- HTML 导出、秀米已保存、公众号草稿已核验、正式群发是不同状态。统一工具只记录有依据的人工声明，不伪造平台回执。

## 稿件质检（沿用 v0.1.0）

以下七类工具仍可独立使用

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

测试覆盖原有稿件工具、组件完整性、真实子项目调用、工作区保护、计划确认、证据变更后的复核失效、MCP 和本地 HTTP 接口。网页抓取使用模拟响应，聊天使用虚构数据；未将 Adobe 实际作图或线上同步列为本轮验收。详见 [验证范围](docs/verification.md)。

新增集成部分采用 [个人非商业源码可见许可](LICENSE)，适用范围与历史 MIT 例外见 [授权说明](docs/licensing.md)。子项目、第三方依赖分别遵循原许可，不授予报道、字体、照片或品牌的额外权利。
