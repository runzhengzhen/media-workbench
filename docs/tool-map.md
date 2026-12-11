# 已有项目地图

这里是媒体工作台的相邻工具入口。它们是既有项目，不计入本仓库新编写的功能，也不代表所有本地代码已经发布。

| 环节 | 已有项目 | 使用边界 |
|---|---|---|
| 数据新闻、图表、视觉与协作 | [nuclear-record](https://github.com/runzhengzhen/nuclear-record) | 遵循当前选题口径与实际素材授权 |
| 证据卡、研究资料、引用与 Word 脚注 | [social-science-autoresearch](https://github.com/runzhengzhen/social-science-autoresearch) | 部分功能已公开；未把全部研究档案收入本项目 |
| 政策材料检索与实体关系 | [PolicyGraphRAG](https://github.com/runzhengzhen/PolicyGraphRAG) | 检索与共现结果必须回原文核实 |
| 本地微信资料读取与导出 | [wechat-toolbox](https://github.com/runzhengzhen/wechat-toolbox) | 只读本地资料；聊天及附件不随方法公开 |
| 网页排版 | [xiumi-typesetter](https://github.com/runzhengzhen/xiumi-typesetter) | 当前作者原创部分统一允许个人非商业使用；商用和再分发需授权 |

本项目不恢复已经撤回的仓库历史，不变更其他项目许可证，也不公开私有内容库。

## v0.4.0 新接入操作

全部字段由 `media-workbench operations` 返回，并由本地界面生成表单；源项目和方式见 `integrations`。

| 制作阶段 | 操作 | 既有来源 |
| --- | --- | --- |
| 研究 | research-ingest / source-snapshot / source-verify | 社科研究台资料与证据 CLI |
| 稿件 | word-footnotes | 社科研究台原生脚注 |
| 政策研究/图表 | policy-build / policy-query / policy-figures | PolicyGraphRAG |
| 三维配图 | blender-render / blender-inspect / blender-mcp-config | Blender 工作台公开示例和配置工具 |
| 意见与词频 | chat-words / chat-report | 微信工具箱 |
| 来源/素材 | article-offline / collect-assets | 微信工具箱 |
| 图片拼版 | photo-panels / photo-scrapbook | 微信工具箱 |
| 外部配置 | topic-prepare / ai-policy-analyze / paperbanana-diagram | 对应公开项目指定版本入口 |
