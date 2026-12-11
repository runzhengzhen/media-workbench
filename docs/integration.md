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

服务以 UTF-8 换行 JSON-RPC 运行，工具为 `project_status/workbench_doctor/list_operations/plan_operation/execute_plan/record_review`。同一项目多进程写入需调用方协调，当前锁只在单进程生效。

## Photoshop 与 Illustrator

Photoshop 的外部包是 `@alisaitteke/photoshop-mcp@1.7.38`，不捆绑 node_modules 或 Adobe。使用 `projects/nuclear-record/toolkit/assets/photoshop-config.example.json` 配置实际安装目录和应用路径。`photoshop-tools` 发现标准 MCP 工具；`photoshop-probe` 验证包内执行器；二者分开报告。

`cover-template` 生成横方双版式原生文字 JSX；`photoshop-template` 执行已审阅的本地 JSX；`photoshop-compose` 做明确配置的分层合成。JSX 是受信任本地程序，不是沙箱代码。按子项目手册提供合法素材、字体、未占用的新输出路径。

`illustrator-inspect/import/export` 通过集成 MCP 或 CLI 调用现有 macOS 脚本桥接。用户必须指定真实 `.app`，先预检当前图表作业。不宣称已经附有或连接外部原生 Illustrator MCP。

## 秀米和公众号

本地工作台调用子项目编辑器并返回真实本机地址。在线模板和草稿同步需要当前可用的浏览器工具；本项目不捆绑浏览器运行时或平台私有 API。按照 [排版与同步](../media_workbench/skill/references/layout-and-sync.md) 操作和回看，不能把本地文件保存写成线上成功。

统一 Skill 的安装：`media-workbench install-skill --directory ~/.codex/skills`。已有同名 Skill 时拒绝覆盖。环境中的浏览器权限与接管规则继续适用；微信聊天读取始终走本地代码。
