# 双镜像工作流路径

仅在已按 `00-workflow-selection.md` 选定 AutoDL 双镜像路径且需要实际生成时使用。Muse、其他生成工具及手工提示词交付不进入本文件的实例选择流程。

当前用户有两套 v9.46 镜像：

- `MINIMAX-H3提速500高画质 v9.46`：MiniMax H3 / ZEALMAN-H3 面板路径。
- `zealman-ComfyUI v9.46`：普通 Zealman-ComfyUI 图工作流路径。

图片中的镜像名称是环境线索，不是生产参数。实际端点、工作流 ID、节点键名、显存和模型状态必须以当前面板/API 返回为准。

## 选择闸门

图生视频先打开 <https://autodl.art/app/market>。用户选定实例并确认后，再由用户指定浏览器界面；Codex 只依据该界面判断 `MiniMaxH3` 或 `zealman-ComfyUI`，然后只加载对应 API reference。确认前不调用实例 API，也不从镜像名称推断能力。

- MiniMaxH3：`references/08-minimax-h3-api.md`
- zealman-ComfyUI：`references/09-zealman-comfyui-api.md`

## 自动选择

| 用户目标 | 默认路径 | 原因 |
|---|---|---|
| 多参考图、可选音频、音生视频、人物/场景/动作一起锁定、快速验证成片 | `h3` | H3 面板提供统一的多参考、声音策略、六段式提示词和结果轮询 |
| 文生图、角色/场景资产、ControlNet、局部重绘、首尾帧、节点级调参 | `comfyui` | ComfyUI 更适合图像资产和可视化节点工作流 |
| 既要生成参考图，又要 H3 成片 | `comfyui → h3` | 先在 ComfyUI 准备并核验图片，再上传到 H3 生成视频 |
| 用户明确点名镜像 | 按用户点名 | 不自动改道；只检查该镜像是否就绪 |

若用户只说“做一个 AI 视频”，先根据参考数量、是否有音频和是否需要节点级图像编辑选择；不因镜像名字猜模型能力。

## 路径 A：MINIMAX-H3

适合：已有角色/场景参考，需要多参考图、音频或直接生成连续视频。

调用 owner：`$minimax-h3-workflow`。

执行顺序和接口细节见 `references/08-minimax-h3-api.md`。本文件只保留路径判断：提交前核对参考编号、音频能力、时长和同一 `BASE`；提交成功不等于成片完成。

## 路径 B：zealman-ComfyUI

适合：先做角色图、场景图、分镜关键帧、局部编辑、ControlNet 或需要节点级控制的任务。

执行顺序和接口细节见 `references/09-zealman-comfyui-api.md`。本文件只保留路径判断：节点输入、模型/LoRA/ControlNet、输出归属和 `REF-*` 必须通过检查；只有存在已核验的视频节点工作流时才在该实例生成视频。

## 统一计划字段

完整字段以 `07-unified-video-contract.md` 为准；本节只保留双镜像特有的选择说明。

双镜像不另建 schema；07 的 route 使用 `h3`、`comfyui`、`comfyui_to_h3`。混合路径在 `readiness_targets` 分别登记两个工作流的 ID/配置摘要，并提交两份当前就绪回执。模型、参数和正文语言以当前已选配置为准。

## 切换规则

- H3 未就绪、工作流缺失或接口参数不匹配：暂停提交，重新读取当前面板配置；不要自动改用另一镜像而不告知用户。
- ComfyUI 只负责图片而 H3 负责视频时，切换点是“参考图通过视觉检查并登记为 `REF-...`”之后。
- 任一镜像重启后，重新获取端点并重新探测；不复用旧 `BASE`、旧队列状态或猜测文件名。
- 两套镜像同时运行时，按任务阶段分工，不共享未经核验的模型、节点或工作流 ID。
