# 第三方声明

总项目及 6 个随包子项目中由 runzhengzhen 持有版权的部分，统一适用根目录个人非商业许可。子项目版本与哈希见 `projects/components.lock.json`；wheel 中对应目录为 `media_workbench/components/`。

## 随包第三方材料

微信工具箱的 `wechat_local_reader/` 和 `tests/test_reader.py` 保留上游读取器 MIT 许可，全文见该组件的 `licenses/wechat-local-reader.txt`。其中读取核心参考的第三方项目署名和 MIT 文本见该组件的 `licenses/wechat-chatlog-export-mac.txt`。当前总项目许可不限制这些第三方材料已经授予的权利。

## 外部依赖与应用

社科研究台的 GTFlow 及文献阅读派生代码保留各自 MIT 署名与许可，见组件 `THIRD_PARTY_NOTICES.md`、`LICENSES/` 和包内 notices。Blender 工作台包含 MIT BlenderMCP 快照及补丁，见其 `THIRD_PARTY.md` 和 `integrations/blender_mcp/` 的许可与来源清单。PolicyGraphRAG 的第三方声明随包保留；可选服务和模型另行安装，未捆绑其权重。

PaperBanana 是第三方 Apache-2.0 项目的分支，本项目仅提供配置后的外部调用器，不收录其实现，也不将它描述为作者原创工具。其他两个外部分析项目的代码包、数据、字体和参考结果均未装入发行包。

- 各组件的第三方声明、引用署名和素材权利说明随包保留。
- Pillow、lxml 及其他单独安装的依赖遵守各自发行包的许可。
- `@alisaitteke/photoshop-mcp` 使用其 MIT 许可；本项目不打包其实现或 node_modules。
- Photoshop、Illustrator、字体、照片、Logo、秀米与微信服务的权利和使用条件由各权利人决定；本项目不授予这些应用、账号或商业素材的使用权。

本文件仅说明第三方权利边界，不为作者自己的当前代码、模板或示例另设 MIT 例外。
