# 来源与改编记录

## 整套视觉与素材生成方法补充

新增 `media_workbench/skill/references/visual-series.md`，连接既有横方封面、双图底板、拼贴与 Photoshop 制作流程，记录风格确认、生成素材、原生文字排版、匿名宣传示例和交付复核方法。本次仅新增方法与入口，未新增模型服务、未调用图像模型、未上传真实参考图或私人设计资产，不扩大原工具的自动化与验收范围。

本仓库整理已有媒体工程中的方法。旧源码与相关产物在本地核对，原件不上传。SHA-256 用于标识提取时的源码版本；不代表旧程序所有分支均执行过，也不代替作品事实或视觉验收。

## 本次完成与历史实践的区别

- 旧工程已有：审计、修订读取、来源提取、网页存档、字体处理、保留部件检查，以及相应采编方法。
- 本次新增：统一 CLI、参数化规则、错误返回、输出保护、虚构示例和隔离测试。这些是发布适配，不声称是用户历史中用过的接口。
- 未收入：自动事实判断、自动采访、自动生成可信证据、没有既有依据的能力；机构指南、真实稿件、图片与私有数据也未收入。
- 核真录和已有研究工具保持原项目权威入口；v0.2.0 以固定 Git 子模块接入，不扩大它们的验收结论。

## v0.2.0 集成来源

`projects/components.lock.json` 记录三个已公开子项目的固定提交和完整受版本控制文件哈希：核真录、秀米排版机、微信工具箱。具体历史方法沿用各项目手册与来源记录。

本次新增的是父项目、制作阶段入口、本地工作区、适配器、界面、统一 MCP、统一 Skill 和集成测试。这些属于新整理的连接层，不表述成过去已经使用过的工作台。封面模板、Photoshop 执行器、Illustrator 脚本桥、微信意见提取和秀米本地排版来自原组件。在线同步仍依靠已有登录界面工作流，本次没有实现新平台 API。

## 逐项去向

### E01 · document structure
去向：`documents.audit_document`。

结构计数、链接关系、占位、替代文字、页面与表格宽度。固定31条、具体正文和日期不带出。

原件 SHA-256：`bcb725058b5c0d2125ef64a9c2f6c54ccb1e506c9b10cd3e684acc6ff50adeb5`

### E02 · bilingual and image review
去向：`documents.audit_document`。

双语样式计数、图片宽高比、来源域名检查。具体案例和生成器依赖不带出。

原件 SHA-256：`d950f2e9cfabbc3448e6cf28215d6f49c5b778f84351f30701a778e7f6075806`

### E03 · revision inspection
去向：`documents.inspect_document`。

段落样式、链接、字段和修订文本。固定输入改为显式参数。

原件 SHA-256：`36ed8cc8d990dd6de8461d35291cd3f2a5fac62d4763820e20bacf026510bee1`

### E04 · font repair
去向：`documents.normalize_fonts`。

已有rPr字体替换。改为另存新文件，保留命名空间，字体由调用者指定。

原件 SHA-256：`3d37a2413e6befaa8c6cbc3ff81aee3c6eaa6406c24f1c2a4756f69820179008`

### E05 · source entry extraction
去向：`documents.extract_entries`。

五段式来源条目。去掉31条常量；数量可指定，残缺条目报错。

原件 SHA-256：`f4a4bcc79b87862bd53c86cb8051820177ee68f2064de8ad6f49fd499f0a1b2e`

### E06 · style and source review
去向：`documents.audit_document`。

样式属性、来源URL、图像检查。去掉机构配色、真实案例及已被修订的统一裁切要求。

原件 SHA-256：`187ccf724e704266448733f3b39ec18d10825e5f838742aef2945385d6b69af1`

### E07 · page/image provenance
去向：`pages.PageParser / pages.extract_page`。

页面meta、图片候选、canonical和来源哈希。移除固定案例清单与30张上限。

原件 SHA-256：`2a35d5fa293f7ece3eada9eef9e57d6ad9cbdba3c43d5cb8a9551f84acdbbf4c`

### E08 · preservation checks
去向：`documents.compare_packages / documents.audit_document`。

非目标包部件哈希、样式数量和链接检查。移除真实词句；不移植针对特定字体的等价判定。

原件 SHA-256：`658c4bcadb8ebd7c49b5b5c9fcba993df1ee8ffaaa290d606fcf15a9f7af606a`

### E09 · explicit source snapshots
去向：`pages.collect_pages / pages.parse_page`。

显式URL、快照、页面元数据、正文容器和失败记录。取消固定索引选择；不从真实URL清单采集。

原件 SHA-256：`3eeb43c177ce3c60b18e44b2a88148184bbadfacfcb5d8f951d21191326958a3`

### M01 · editorial practice
去向：`docs/editorial-practice.md`。

仅重述通用核验与编辑方法。不复制机构工作指南、固定栏目规格、品牌或模板。

原件 SHA-256：`1278c45152b3742f538b13374c2686c8be8cd45568ba4f9f326fffb6b809182d`

### M02 · reporting decisions
去向：`docs/editorial-practice.md`。

仅提炼时间/机制组织、诉讼限定语和原图溯源。去掉真实案例数量和专题记忆。

原件 SHA-256：`e7bbcfaf8e0be10f53bde70408ea9b4f1203da1ad27bad303a725057c2c01461`

## 复核范围

9 份具体作业源码完整阅读并按方法提取，2 份既有 Skill 仅用于通用方法出处。相关来源条目、页面元数据与排版核验产物只作为本地存在依据，不发布其正文。没有重跑真实选题采集、改稿或旧字体覆盖脚本。

本次测试使用虚构材料和模拟网页响应；不宣称对所有 Word 客户端或新闻网站完成兼容验收。核真录剩余历史源码仍按原台账维护，没有将待审文件改记为完成。

## v0.4.0 公开仓库集成

本次核对全部 13 个公开项目，目录与来源提交保存在 `media_workbench/integrations.json`，见 [项目去向](repositories.md)。新增 3 个固定子模块：social-science-autoresearch 的资料/来源/脚注、PolicyGraphRAG 的离线图谱/检索/SVG、blender-agent-workshop 的公开示例/检查器/MCP 配置。微信工具箱已有的词频、报告、离线文章、拼版和素材复制也接入统一计划。

三项外部适配分别来自众筹出版项目 `analysis/analyze.py prepare`、AI 政策工具包 `run.py analyze` 和 PaperBanana `skill/run.py`。前两项只使用明确指定的自有输入；后者是第三方分支，显式授权后上传说明调用模型，未在本次验收中调用付费模型。文章和个人网站只保留链接。

19 个新增适配、统一目录与 Blender 工作区连接器为本次整理，不是用户过去已使用过这些新接口的声明。全部合成测试不读取真实稿件、聊天、照片、字体或模型。
