# 视频三路由

| 路由 | 负责的工作 |
| --- | --- |
| [视频技能路由](video-skills-router/SKILL.md) | 识别视频需求，选择制作、分析或剪辑工作流 |
| [AI 视频路由](ai-video-router/SKILL.md) | 选择模型，整理分镜与提示词，协调模型生成和成片验收 |
| [代码视频路由](code-video-studio/SKILL.md) | 选择 HTML/Canvas、HyperFrames、Remotion 等代码制作和渲染方案 |

三个技能目录并列存放。AI 视频路由附有提示词模板、传输示例和测试。

## 共用资料

- [三路由交接规则](video-skills-router/references/coordination.md)
- [三路由共用视频提示词模板](video-skills-router/references/video-prompt-template.md)
- [叙事短片的连续性与剪辑交接](video-skills-router/references/cinematic-continuity.md)
- [共用剪辑流程](video-skills-router/references/editing-workflow.md)和[剪辑单模板](video-skills-router/references/editing-sheet-template.md)
- [代码视频的工作台执行约定](code-video-studio/references/workbench-integration.md)

## 使用范围

阅读说明和模板可直接从上面的三个入口开始。[相关技能和来源](相关技能与来源.md)列出随仓库提供的技能、许可证和外部入口。

`short-drama-produce` 和 `muse-video-prompt-skill` 与主路由并列。运行 AI 路由的校验、任务编译或完整回归时，还需要将可用的本地 `prompt-optimizer` Skill 安装到同一父目录。其上游服务是单独的项目，详情见[相关技能和来源](相关技能与来源.md)。工作台同步脚本使用同一组[路由依赖](video-skills-router/assets/routing-contract.json)。实际生成或渲染还需要配置所选模型和执行器。

[本地工具说明](ai-video-router/references/26-local-creation-tools.md)提供桌面工具的配置与交接示例。

## 第三方许可

Seedance 2.5 专用参考中的部分内容改编自 liyue-aigc 的 Seedance 2.5 Video Director。 [上游原文](https://github.com/liyue-aigc/seedance-2-5-video-director/blob/main/SKILL.md) · [上游 MIT 许可](THIRD_PARTY_LICENSES/liyue-aigc-seedance-2-5-video-director-MIT.txt)
