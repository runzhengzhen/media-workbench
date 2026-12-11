# 统一 CLI、MCP 与应用接入

源码克隆后执行 `git submodule update --init --recursive`。`media-workbench doctor` 检查固定组件及系统命令；`paths` 返回组件与 Skill 位置，不会启动 Adobe 或读取微信。

`new <目录> --title <标题>` 创建私人项目；`serve <目录>` 启动本地界面；`status <目录>` 查看状态；`operations` 列出字段。将例如 `{"source":"inputs/article.md","theme":"editorial"}` 存为私人字段 JSON，然后：

```sh
media-workbench plan /path/to/article layout-import --fields /path/to/fields.json
media-workbench run /path/to/article PLAN_ID --digest PLAN_DIGEST --confirm
```

`--confirm` 只确认这份计划；不授权其他聊天读取、发布或发送。已尝试的计划不自动重试。后台正文或素材变化会使旧计划失效。

## MCP

使用安装本项目的 Python 和已创建的私人项目配置客户端：

```json
{"mcpServers":{"public-account-workbench":{"command":"/absolute/path/to/python","args":["-m","media_workbench","mcp","/absolute/path/to/article"]}}}
```

服务以 UTF-8 换行 JSON-RPC 运行，工具为 `project_status/workbench_doctor/list_operations/list_integrations/plan_operation/execute_plan/record_review`。同一项目多进程写入需调用方协调，当前锁只在单进程生效。

## Photoshop 与 Illustrator

Photoshop 的外部包是 `@alisaitteke/photoshop-mcp@1.7.38`，不捆绑 node_modules 或 Adobe。使用 `projects/nuclear-record/toolkit/assets/photoshop-config.example.json` 配置实际安装目录和应用路径。`photoshop-tools` 发现标准 MCP 工具；`photoshop-probe` 验证包内执行器；二者分开报告。

`cover-template` 生成横方双版式原生文字 JSX；`photoshop-template` 执行已审阅的本地 JSX；`photoshop-compose` 做明确配置的分层合成。JSX 是受信任本地程序，不是沙箱代码。按子项目手册提供合法素材、字体、未占用的新输出路径。

`illustrator-inspect/import/export` 通过集成 MCP 或 CLI 调用现有 macOS 脚本桥接。用户必须指定真实 `.app`，先预检当前图表作业。不宣称已经附有或连接外部原生 Illustrator MCP。

## 秀米和公众号

本地工作台调用子项目编辑器并返回真实本机地址。在线模板和草稿同步需要当前可用的浏览器工具；本项目不捆绑浏览器运行时或平台私有 API。按照 [排版与同步](../media_workbench/skill/references/layout-and-sync.md) 操作和回看，不能把本地文件保存写成线上成功。

统一 Skill 的安装：`media-workbench install-skill --directory ~/.codex/skills`。已有同名 Skill 时拒绝覆盖。环境中的浏览器权限与接管规则继续适用；微信聊天读取始终走本地代码。

## 研究、配图与本地素材

`research-ingest` 导入指定资料文件；`source-snapshot/source-verify` 按来源清单检测文件变化，不自动抓取网页。`word-footnotes` 读取 Word 中的 `[[cite:id]]` 标记与 `{"notes":[{"id":"id","text":"来源"}]}`，写出原生脚注副本。详见社科研究台手册。

来源清单例：`{"sources":[{"id":"demo","path":"inputs/source.txt","title":"来源标题","kind":"text","date":"2026-01-01"}]}`。PDF 导入需 pdf extra，不含 OCR。政策 JSONL 每行提供 `id/title/date/text`；`policy-build/query/figures` 在本机建立图谱、返回证据和生成 SVG。默认采用连通分量社区，不调用模型。

`blender-render` 只调用公开 `demo/lathe`，生成可编辑的旋转曲面示例及预览；它不是任意题材的自动封面生成器。`blender-inspect` 复制指定 `.blend` 后检查。二者使用本人指定的 Blender 可执行文件，输出到新的项目工作区。`blender-mcp-config` 只打印配置，不修改客户端、不启动连接。

`photo-panels/photo-scrapbook` 将两幅本地图片生成拼版；前者须自备合法字体。`chat-words` 接受微信工具箱 `items` 导出格式，需 chat extra；`chat-report` 支持工具箱导出。`article-offline` 处理已保存 HTML，不自动下载图片。`collect-assets` 收集本人明确选择的文件副本，保留哈希与原路径；项目须位于原素材目录之外，不扫描私人仓库、聊天或整台电脑。

## 外部工具：先准备，再调用

三项适配在本地界面、CLI 和 MCP 使用相同操作。都要求明确指定工具 checkout 和其 Python 环境，不自动安装工具、模型或历史数据。入口脚本按 `integrations.json` 的 SHA-256 核对；这是入口版本检查，不是对整个外部环境的完整性认证。外部工具及其配置需为本人信任的本地环境。

| 操作 | 本地准备 | 行为 |
| --- | --- | --- |
| `topic-prepare` | 众筹出版项目完整 checkout，含 analysis/config | `prepare --source` 仅整理自有 JSONL（每行 record_type=review、content、可选 record_key）；不执行 embedding/fit 或下载历史数据 |
| `ai-policy-analyze` | 已解压的 AI 政策工具包及其依赖 | `analyze` 使用指定的 corpus/mapping/AMR CSV；AMR 缓存须匹配当前句子哈希；不执行 full/fetch-models |
| `paperbanana-diagram` | PaperBanana checkout、模型配置、已有 diagram 参考数据和模型服务凭据 | 上传所选说明并调用付费模型；本轮已授权时填 allow_network=yes；一次一个候选，不自动准备数据 |

私人作品与 IP 只通过 `collect-assets` 或单文件导入复用。公开作品网站作为查阅与交付链接，不在软件包内复制其文章和图片。各操作结果均需内容或视觉复核；子进程成功不代表新闻事实正确。
