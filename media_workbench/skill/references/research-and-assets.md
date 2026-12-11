# 研究、图解与素材复用

先用 `paths` 定位随包项目，`integrations` 查看公开目录和接入方式。随包 6 个独立子项目固定版本；配置型外部工具和作品链接分开标明，不假定已安装或已运行。

社科研究台的 `research-ingest` 导入本地 TXT/Markdown/DOCX/PDF；PDF 需 pdf extra，不含 OCR。来源清单给出 id/path/title/kind/date，path 相对当前私人项目。`source-snapshot/source-verify` 比较哈希，只证明文件是否变化，不证明内容真实。

`word-footnotes` 将当前 Word 的 `[[cite:id]]` 与 notes JSON 对应，写出原生脚注副本；引用必须由真实来源支持。不要按猜测补造页码。代码验证不替代 Word 渲染与脚注视觉检查。

PolicyGraphRAG 的 `policy-build/query/figures` 默认离线，JSONL 每行 id/title/date/text。检索结果必须回看原文、主体、日期和关系类型；共现不等于明确政策关系。专业分析继续沿用子项目手册。

外部 `topic-prepare` 只整理本人提供的评论 JSONL，不下载历史语料或调用主题模型。`ai-policy-analyze` 只用当前 corpus/mapping 与匹配的 AMR 缓存，不运行 full 或模型下载。均需本人准备可信 checkout 和其 Python 环境；入口 SHA-256 不等于整个环境校验。

PaperBanana 是第三方 Apache-2.0 分支；仅当用户本轮授权上传指定说明和调用模型时使用 `paperbanana-diagram` 并填 allow_network=yes。先确认其已有配置与参考数据；不自动安装或下载，不把模型生成图当作已核验统计图。本次项目整理没有执行付费模型生成。

`collect-assets` 仅复制用户指定的文件，项目放在原素材目录之外。私人作品库、IP 原图、甲方稿件和字体始终本地保留；公开文章或个人网站只提供查阅链接。聊天词频使用 chat extra 和工具箱导出格式，统计不能替代原话，也不能据此确认甲方意见。
