# 总项目、模块与子项目

总项目维护 `media_workbench/` 的流程、UI、MCP 和适配器；`modules/` 是面向制作环节的入口；`projects/` 是指向独立仓库的 Git 子模块。一个模块可以跨子项目：例如封面模块同时使用秀米模板和核真录 Photoshop 工具。

`projects/components.lock.json` 保存来源、固定提交、许可证与文件哈希。父项目审阅后更新引用，不自动追随远端。GitHub 可点击子模块进入相应仓库；构建 wheel 时把同一提交的快照装入 `media_workbench/components/`。它是安装产物，不是另一份维护源。

每篇公众号在仓库外创建项目，含 `inputs/feedback/research/manuscript/charts/covers/layout/delivery/runs/reviews`。输入复制不覆盖；执行计划、结果和人工复核分开。账号 Cookie 和密码不进入项目。

阶段状态：`pending` 未记录；`recorded` 当前内容下有人工复核声明；`stale` 内容变动后需重查。它们不是平台认证或自动事实判断。任一正文、素材变化会保守地让此前复核全部变为 stale。

固定操作先生成带输入指纹的计划，明确确认后运行。失败不自动重试；统一 MCP 不提供任意 shell。应用版本、字体、模板、平台登录和最终视觉效果必须在实际环境核验。
