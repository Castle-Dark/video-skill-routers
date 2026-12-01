---
name: ai-video-router
description: "Plan and coordinate AI video projects from scripts and visual references through model-specific prompts, approved production, editing and delivery; also route tool/model/prompt-plugin extensions."
metadata:
  short-description: "AI 视频路由：先选工具，再写提示词与生产"
---

# AI 视频模型制作路由

先读 [三路由共享交接](../video-skills-router/references/coordination.md)。本技能只负责模型生成分支；用户直接调用时沿用已指定的 AI 路线，不先跳回总入口。代码插段建立独立任务交给 code-video-studio，完成后返回原任务，不重新分流。

固定主线：**需求/脚本事实 → 确定视频生成工具与模型 → 图片工具（按需）→ 分镜与图片提示词 → 真实参考图 → 视频提示词 → 验证镜头 → 批量生产 → 剪辑验收**。已有合格输入时从对应阶段继续，不重做已确认内容。`references/...`、`scripts/...` 相对本技能根目录，不是项目目录。

先区分 `script_only`、`prompt_only`、`image_generation`、`video_generation`、`edit_only`、`review_only`。实际视频生产才建立 07 契约和生产任务；其他请求不调用生产端点。独立生图且无下游视频时只需确定图片工具。

## 提示词之前先选工具

读取 [工具与工作流预选](references/00-workflow-selection.md)。面向视频项目的图片、冻结关键帧和视频提示词，均须先确定视频工具、具体模型/模式及手工交付或代执行；需要新图片时同时确定图片工具。只写故事、审查和剪辑不强制进入此闸门。

- 用户已经指定或项目已有有效选择时沿用；明确授权代选时可选定并说明依据。否则先提出合适选项，等待选择后再写提示词。
- 将选择记入项目现有 `production_profile` 或状态文档；核实本次模型的时长、画幅、参考模式/槽位、声音和格式。平台名称、安装记录或历史版本不是能力证据。
- 只交付提示词无需登录生产账号、启动 AutoDL 或运行 readiness；影响正文的能力未知时先核实。实际生成前另做当前环境就绪检查。
- 模型、参数、提示词、参考文件或选中的提示词插件变化后，重查受影响内容，旧批准失效。不重复询问已有授权。
- 只加载已选模型的专用方言；提示词插件提供候选正文，不能修改项目事实、越过批准或自行提交任务。扩展方式见 [工具、模型和提示词插件登记](references/29-tool-model-plugin-registry.md)。

## 阶段与唯一负责方

| 阶段 | 负责技能 | 交接条件 |
|---|---|---|
| 项目与故事 | `short-drama`、`short-drama-develop`、`short-drama-write` | 来源、目标时长、语言、画幅及声音策略明确；脚本获接受 |
| 视觉与分镜 | `short-drama-assets`、`short-drama-storyboard` | 工具已选；人物、空间、道具、起止状态和镜头职责一致 |
| 图片提示词 | `short-drama-image-prompts` | 图片工具已定；按 27 逐张交付、审批并留档 |
| 图片生产 | `short-drama-produce` | 只执行已批准内容；生成后目视检查并登记真实 `REF-*` |
| 视频提示词 | `short-drama-video-prompts` | 参考图真实可读；文生视频可无图；正文按所选模型编译并复审 |
| 视频生产 | `short-drama-produce` 或登记的外部执行方 | 通过 07 的契约、就绪、范围和费用检查；当前预览获明确确认 |
| 剪辑和验收 | `short-drama-edit`、`short-drama-review` | 真实媒体、声音与字幕齐备，切点连续，实际参数符合交付要求 |

脚本/台词、视觉设定、分镜和可复制提示词分别由各自文档拥有；同一正文不多处维护。新项目使用 `脚本.md`，历史项目沿用实际脚本路径并记录映射，不创建第二份 `剧本.md`。细则见 [项目规格与文档职责](references/30-project-spec-and-ownership.md)。

## 创作不变量

- `IMG-*` 是图片提示词，`PLAN-*` 是计划，只有真实存在、检查通过的文件才是 `REF-*`。参考槽位明确实体、控制范围和禁止控制范围；复杂多人镜头另备布局证据，不用身份图推断站位。
- 画幅来自本项目：源素材比例与成片比例分开。旧项目的“9:16 源素材 → 16:9 成片”需迁入该项目并继续沿用，新项目不自动继承；裁切、留边或延展要登记并重新目视检查。
- 内部镜头事实与用户复制正文分开；详尽时间轴的状态格只在 [25](references/25-one-second-state-grid-and-frame-bridge.md) 定义。Muse 简版不强制复制每秒格，H3 不套 Seedance 正文。
- 首尾帧输入取决于模型模式：目标尾帧可为已生成、检查通过的静态图；实际尾帧从完成视频中提取，用于结果审查或后续接力。两者分开登记，不要求从尚未生成的视频获取输入。
- 字幕策略、字幕语言和剧情画内文字分开。后期字幕模式禁止生成字幕叠层，但保留脚本确认的标牌/屏幕文字；不强制双语。
- 声音来源与准备/混音状态分开记录。先检查模型原生音轨，只对缺失、不合格或明确替换的轨道创建外部声音任务，避免重复配音或音乐。

叙事短片按需读 [叙事短片的连续性与剪辑交接](../video-skills-router/references/cinematic-continuity.md)。把三段式作为草稿，正式正文按已选工具编译。按职责分配角色、空间、道具及状态参考，实测后记录可剪区间。做同一动作的补机位或续写时，先核实当前接口支持及已批准的真实视频绑定，回填原镜头。Seedance 2.5 默认按镜头或叙事节拍切段，逐秒格按用户要求或当前模式启用。

需要可填写模板时读 [三路由共用视频提示词模板](../video-skills-router/references/video-prompt-template.md)，用其中的三段式整理创作事实。交付正文时沿用所选模型和模式的现有格式、术语及参考槽位。

## 批准、生产与恢复

图片提示词遵守 [逐张审批](references/27-image-prompt-approval-gate.md)：先展示完整正文、模型、规格、参考职责和输出位置再生成；批准后改词或换模型需重新审批。只有本次对话明确授权“不用逐张审批，直接生成”才可跳过逐张内容审批；具体任务仍受现有生产授权约束。

视频提交前展示完整正文、参考、参数、镜头范围和费用；内容批准与生产确认分别留档。若用户已看到同一份完整预览并明确批准该任务，不重复索要同一授权。不能从“继续”、旧版本批准或工具安装推断新的计费授权。

生产字段、状态和唯一执行顺序只在 [07 统一契约](references/07-unified-video-contract.md) 维护。先验证一个请求单元，再在绑定当前输入的 QA、费用与并发范围内批量；一次请求可含多个创作镜头，编译时保存入出点映射。任务中断先 `audit`，已有任务 ID 先 `collect`，不直接重投。

使用 `production_bundle.py` 管理 adapter 批次：每次 prepare/run 前重查清单和证据；run 不自动 confirm，并执行并发上限。外部工具交接包不是已确认的生产 job，由已选执行方展示当前预览、取得确认、提交并回填任务 ID。

交接到剪辑时，按 [共用剪辑流程](../video-skills-router/references/editing-workflow.md) 整理真实素材、可用区间、声音和连续性要求，并用 [剪辑单模板](../video-skills-router/references/editing-sheet-template.md) 对照已有剪辑单。工作台内的纯剪辑请求直接走既有「视频导入编辑」入口。

短剧素材齐备后按 `short-drama-edit` 的 `check → render → verify` 剪辑；复核每个切点的身份、持物手、空间方向、动作、光影和声音。缺真实媒体、实际任务记录或媒体参数时，只能报告准备状态，不能声称交付。

## 工具分工与扩展

任务已带 owner 或交接链时不再调用 video-skills-router；只有尚未分流的新请求由总入口选择一次。Muse 读 [28](references/28-muse-workflow.md)，正文仍归视频提示词 owner；`prompt-optimizer` 只辅助修订；`bibi`/`bibi-vision` 分析参考素材；`comfy` 执行核实的节点工作流。程序动画、素材混剪、数学动画、影视解说与数字人口播按目标选择相应技能，不强行套短剧图生视频链。SEO 技能只负责搜索和发布文案。

新生图/视频工具、具体模型与提示词插件按 [29](references/29-tool-model-plugin-registry.md) 登记，不必改核心 route 枚举；登记、账号就绪、适配器支持和真实结果是不同证据。声音可按需用 `speech`，转写可用 `transcribe`；先核实账号和来源，字幕仍须与脚本原文校对。

## 本地六工具联动

仅涉及 `project-vault`、`prompt-vault`、`shot-desk`、`gen-log`、`media-tools`、`skill-desk` 时读 [26](references/26-local-creation-tools.md)。桥接只镜像已落盘事实：`doctor → preview → 展示范围并获授权 → apply`；保留稳定 ID，不覆盖冲突、不删除、不双向反写。同步失败不抹去原创作成果，也不代表生产批准。

## 按需资料

- 剧本与镜头意图：[01](references/01-script-planning.md)、[05](references/05-script-polish-and-prompt-pipeline.md)；风格：[04](references/04-cinematic-style-catalog.md)。
- 图片：[02](references/02-text-to-image.md)、角色身份板 [11](references/11-character-card-prompt.md)、审批 [27](references/27-image-prompt-approval-gate.md)。
- 视频与合镜：[03](references/03-image-to-video.md)、H3 六段模板 [12](references/12-storyboard-prompt-template.md)、声音/BGM [14](references/14-atmosphere-and-bgm.md)。
- 模型：H3 [13](references/13-minimax-h3-prompt-rules.md)、Seedance 2.0 [16](references/16-seedance-2-0-prompt-rules.md)、Seedance 2.5 [专用规则](references/seedance-2-5.md)、Muse [28](references/28-muse-workflow.md)。
- API：双镜像 [06](references/06-two-image-workflow-paths.md)、H3 [08](references/08-minimax-h3-api.md)、ComfyUI [09](references/09-zealman-comfyui-api.md)。
- 通用分镜 [15](references/15-general-storyboard-prompt-rules.md)、打斗 [17](references/17-combat-storyboard-prompt-rules.md)、爆发力 [18](references/18-combat-explosiveness-prompt-rules.md)、情绪 [19](references/19-emotion-punctuation-prompt-rules.md)。
- 特效 [20](references/20-special-effects-prompt-rules.md)、巨大实体 [21](references/21-divine-arrival-scale-rhythm-rules.md)、电影光影 [22](references/22-cinematic-lighting-rules.md)、多人连续性 [23](references/23-multicharacter-action-continuity.md)、动作资产 [24](references/24-verified-combat-action-library.md)。只在剧情和项目风格需要时使用，不自动添加法天象地或其他新剧情。
- 状态格与帧桥 [25](references/25-one-second-state-grid-and-frame-bridge.md)、交付审查 [10](references/10-static-audit.md)。

日常审查输出 `BLOCKED`、`RISK`、`PASS`，突出最多 5 项；用户要求完整审计时可展开。阻断项写来源、负责方与下一步。

