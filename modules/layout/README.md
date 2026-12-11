# 秀米排版与公众号草稿

子项目：[秀米排版机](https://github.com/runzhengzhen/xiumi-typesetter)，本地 [引用](../../projects/xiumi-typesetter)。

父项目调用真实 `layout-import/check/build` 和本地编辑器。原生模板则使用当前浏览器工具，在原组件中保留混合格式、动图和装饰。

层级：本地稿 → 秀米图文 → 保存后重开 → 同步公众号草稿 → 后台复核。没有免登录同步 API，不把草稿同步当群发。完整 [排版与同步方法](../../media_workbench/skill/references/layout-and-sync.md) 包含缺少接口时应停止的位置。
