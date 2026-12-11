# 组件许可与既有授权

本文件随源码、wheel 和完整源码发行包保留。总项目许可不覆盖子项目的原许可。

| 范围 | 固定版本 | 许可 |
|---|---|---|
| Media Workbench v0.1.0 既有材料 | `614e563c026bcf07dcc8789edeb1ffb31c5c6ae1` | MIT；见 `LICENSES/MIT-v0.1.0.txt` 和文件哈希清单 |
| `projects/nuclear-record` | `c4facd81a972e0ddc26b8a36b6ae022417040d1c` | 原 MIT 及该项目内单独标识的素材说明 |
| `projects/wechat-toolbox` | `ce5ce7459aef98eac74623cfcc3debe95f4284fa` | 原 MIT 及第三方声明 |
| `projects/xiumi-typesetter` | `5fa83e0b9a7399b4acab56f66b2d24ca13eb2b82` | Xiumi Source-Visible 1.0、其 MIT 例外及下列补充授权 |

安装 wheel 后，上述 `projects/` 对应 `media_workbench/components/`。原组件许可证与声明均随组件保留。组件记录见 `projects/components.lock.json`。

## 秀米组件补充授权

版权人 runzhengzhen 在此允许：对以上固定版本秀米组件中由 runzhengzhen 持有版权的材料，适用本项目 `LICENSE` 第 2 条的个人非商业使用、运行和私人修改授权，以及该许可的条件、保留权利和免责声明。商用、再分发或对外提供服务需另外书面授权，既有独立许可另有允许的除外。

这项授权随本集成发行包提供，不修改秀米独立仓库内的许可文件，不适用于其他贡献者或第三方拥有版权的部分，不限制原有 MIT 授权。总项目发行包的发布由版权人授权；接收发行包本身不等于获得继续分发的授权。

## 外部依赖与应用

- Python 依赖 Pillow、lxml 分别遵守其发行包中的许可；构建工具的许可不因本项目而改变。
- 可选的 `@alisaitteke/photoshop-mcp` 保留其 MIT 许可；本项目不打包该 npm 包。
- Photoshop、Illustrator、字体、照片、Logo、秀米与微信服务的权利和使用条件由各自权利人决定。本项目不提供这些应用、账号凭据或商业素材的授权。
- 核真录、秀米、微信工具箱内部第三方声明和独立许可优先适用于对应材料。
