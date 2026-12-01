---
name: video-skills-router
description: 根据用户的视频目标，在素材分析、脚本辅助、自动成片、程序动画、ComfyUI、配音和剪辑 Skills 中选择合适的工作流。用于制作、改编或剪辑视频，以及用户不确定该用哪个视频 Skill 时。
---

# 视频 Skills 入口

这是三个路由的唯一分流入口，先读 [共享交接规则](references/coordination.md)。确定每个任务唯一负责方后停止重复分流；子路由完成后返回结果，不再递归调用本入口。`codex-video-studio` 是 `code-video-studio` 的调用别名，不创建第二份技能。

先识别交付物：成片、片段、动画、字幕、剪辑方案或仅需推荐工具。根据素材和目标选择一个主工作流；只在任务确实需要时叠加声音、字幕、组件或预览 Skill。模型执行器（含 comfy）由 ai-video-router 分派；代码渲染器（含 HyperFrames、Remotion、Manim）由 code-video-studio 分派。表内专项工具是子执行器或素材/剪辑路线，不再充当第三个总路由。读取所选 Skill 的说明后执行。

进入剪辑阶段时，读 [共用剪辑流程](references/editing-workflow.md) 和 [剪辑单模板](references/editing-sheet-template.md)。工作台里只剪已有素材时，走既有「视频导入编辑」入口；其他环境按下表和实际可用剪辑工具选择。

提示词需要优化或定向迭代时，可叠加 `$prompt-optimizer`。先按主工作流写清镜头和模型约束，再比较优化前后的提示词；采用的修改仍须通过主 Skill 的参考、时长、声音和成片验证。该辅助 Skill 不改变下表的主工作流选择。

涉及跨镜角色或场景一致性、动作补机位，或模型素材与代码插段混合时，按需读取 [叙事短片的连续性与剪辑交接](references/cinematic-continuity.md)。用现有资产、分镜和时间线记录参考职责、连续性锚点与可剪选段，按具体产物交给相应分支。

用户要视频提示词模板或需要同一份创作草稿交接多个分支时，使用 [三路由共用视频提示词模板](references/video-prompt-template.md)。从当前阶段填写，转交的草稿沿用已有素材与镜头 ID。

混合请求先识别当前交付物与后续任务。已点名的当前分支优先。先生成实片、后加代码标题的请求，当前模型提示词由 AI 分支负责，代码标题作为独立子任务接收已确认的选段。

| 需求 | 首选 Skill | 按需叠加 |
| --- | --- | --- |
| 模型生图、生视频、短剧/漫剧素材与模型提示词 | `ai-video-router` | 先定视频工具再写提示词；独立生图先定图片工具 |
| 代码动画、HTML/Canvas、MG、界面运镜、HyperFrames/Remotion | `code-video-studio` | 再选择具体渲染技能；模型素材显式交接 AI 子任务 |
| Muse Video 图片/提示词交付、Muse 案例与短片 | `ai-video-router` → `muse-video-prompt-skill` | 正式短剧正文由 `short-drama-video-prompts` 维护；用户自行生成时只交付 |
| 类型不明确、需要规划完整视频 | 本入口先明确模型生成、代码制作或混合任务 | 未明确路线时先问一次，不默选 HyperFrames |
| 分析参考视频、提取字幕或章节 | `bibi` | 需要看画面时用 `bibi-vision`；已保存资料用 `bibi-library` |
| 跟踪已订阅的视频频道 | `bibi-feed` | — |
| 按关键词写搜索优化文章或视频配套文案 | `seo-content-writer` | 视频脚本仍由制作 Skill 编写 |
| 从主题或文案自动生成素材混剪成片 | `moneyprinterturbo-video` | — |
| 文章、主题、知识点做不露脸讲解 | `hyperframes` | `media-use` |
| 产品或网站链接做宣传片 | `hyperframes` | `media-use` |
| 长片、多场景、混剪、品牌片 | `hyperframes` | `media-use` |
| 音乐驱动的卡点视频 | `hyperframes` | `media-use` |
| 短标题、图形、数字或 Logo 动效 | `hyperframes` | `hyperframes-registry` |
| PR 内容讲解 | `hyperframes` | — |
| 图文幻灯视频 | `slideshow` | `media-use` |
| 数学公式、算法或技术原理动画 | `manim-skill` | 需要配音时按其 TTS 流程 |
| ComfyUI 节点工作流生成画面或片段 | `comfy` | 多镜叙事用 `comfy-director`；失败用 `comfy-debug`；交付用 `comfy-relay` |
| 影视或短剧素材做 AI 解说视频 | `narrator-ai-cli` | 需账号和可用 CLI |
| 静态人像随语音说话 | `sadtalker-avatar` | 文字输入可先用 `edge-tts`；运行前检查模型权重 |
| 油画、水彩、水墨等风格短片 | `lemo-opuscar` | — |
| 艺术风格解说动画 | `huashu-art-motion` | — |
| 墨线、铅笔、沙画等手绘短片 | `hand-drawn-canvas-animation` | — |
| 按参考制作或改编视频 | `hypit` | — |
| 已有口播素材，按文字稿剪辑 | `pireel` | — |
| 已有访谈或出镜素材重新包装 | `pireel` 或 `hyperframes` | — |
| 给现有视频加字幕 | `hyperframes` 或 `pireel` | 按素材与项目选择 |
| 配乐、音效、配音素材 | `media-use` | — |
| React / Remotion 视频开发 | `remotion-best-practices` | 所需的 Remotion 专项 Skill |
| Remotion 内容迁往 HyperFrames | `remotion-to-hyperframes` | `hyperframes` |
| 说不清动画效果名称 | `animation-vocabulary` | 再选择制作 Skill |

`hyperframes-cli` 用于项目初始化、检查、预览和渲染；`hyperframes-registry` 用于查找可复用特效。FFmpeg 是切片、转码、拼接和输出工具。SadTalker 已下载源码，但模型和专用环境尚未配置，`sadtalker-avatar` 会在使用前检查并补齐。一般 TTS 先使用所选工作流已有的配音能力。根据实际任务加载辅助工具。

使用 `bibi` 前检查 BibiGPT 桌面登录、CLI 或 MCP 连接，只有 Skill 文件不代表账号已连通。使用 `comfy` 前检查本地 ComfyUI 或 Comfy Cloud 后端；CLI 安装不代表已具备模型和工作流。

选择前检查目标 Skill 在当前会话是否可用。独立 Skill 通常位于 `$CODEX_HOME/skills/<name>/SKILL.md`，插件 Skill 以当前技能目录为准。图片中的名称可能是旧版 HyperFrames 工作流；缺失时先查看 HyperFrames 当前的安装说明。若官方当前版本不再提供该名称，使用已安装的 `hyperframes` 完成同类任务，并向用户说明替代关系。不要把名称列表当作已安装证明。

向用户说明选用的主 Skill 和必要的辅助 Skill。交付前按所选 Skill 的验证方式检查成片或产物；不要仅凭脚本退出码声称画面和声音正确。
