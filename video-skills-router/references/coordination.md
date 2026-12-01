# 三路由共享交接

唯一分工：video-skills-router 分流，ai-video-router 负责模型提示词/生成，code-video-studio 负责代码与渲染。codex-video-studio 解析为代码分支别名，不建立重复技能。

## 一次分流与返回

直接点名分支就由该分支负责，不先跳回总入口。混合任务按镜头或独立制作任务明确一个 owner；例如 SHOT-1 的人物素材由 AI 负责，SHOT-2 的图形动画由代码分支负责。子任务带 return_to，完成后返回素材/状态/未决项，不能重新调用总入口或将整个项目反向交给父路由。

交接链禁止重复路由；已完成任务交付结果，不通过再次 handoff 来“返回”。代码任务需要图片素材时给 AI 一个独立素材任务，素材返回后继续原代码任务；AI 镜头需要代码插段时同理。相互依赖尚未解决时先报告缺口，不循环派单。

## 共享上下文

沿用 workspace_id、actor_id、project_id、已有 shot_id、素材 kind/id、时长/画幅、参考职责与已选工具，不另建项目、不复制镜头、不把素材 ID 换成同名文件猜测。工作台 UUID 保留在 shot_id；需要 Markdown 创作条目时使用明确的一一 creative_id 映射（如 SHOT-加原 UUID），它是同一镜头的条目别名，不是新建镜头。产物始终回填原 shot_id。无已有镜头时保持未分配，待项目 owner 创建；不得伪造数据库镜头 ID。

assets 区分实际输入与 usage=available 的可复用素材。已有可用结果先复用；可用产物增加不应触发重复任务。新增输入、正文、模型、规格或用户新的 request_id 会形成新 dispatch_key。任务指纹仅计当前分支需要的工具选择，另一分支新增选择不使原任务重派。相同任务重试沿用原 request_id，先查询原任务；明确重做才用新的 request_id。项目/工作区隔离仍由宿主权限校验负责，不能信任来历不明的 ID。

## 工具前置

模型提示词之前先确定视频平台及模型；独立生图只要求图片工具。脚本事实/创意规划、剪辑和审查可先做，不冒充最终提示词。代码制作先确定实际渲染路线；只有明确交给 AI 的素材子任务才走模型批准，不让纯代码渲染强行选择视频模型。

已指定工具、项目有效选择和已有批准沿用；变化后只重新检查受影响内容。原生声音、字幕、源/成片画幅分别使用本项目记录，不继承其他项目默认值。

## 剪辑阶段

涉及成片组接、纯剪辑或剪辑包装时，使用 [共用剪辑流程](editing-workflow.md) 和 [剪辑单模板](editing-sheet-template.md)。沿用原项目、镜头和素材 ID，明确一个成片负责方。纯剪辑在工作台走现有「视频导入编辑」入口；需要补镜头或代码包装时，按实际缺口建立独立子任务并回填。

## 可执行交接

scripts/route_video.py 是无网络、无生产副作用的共享规划器，输入上下文并选择唯一 owner；缺工具返回 needs_tool_selection，handoff 检查循环。工作台直接复用同一脚本，不维护另一份分流契约。

工作台使用 /api/video-routing 查看契约、/api/video-routing/plan 生成交接计划。已有分镜和素材从当前项目读取，产物回填原镜头。调用 prompt-drafts 前必须传目标 video_model_profile_id、image_model_profile_id（按需），或明确的 tool_selection；model_profile_id 只代表写提示词的会话模型，不能冒充生成模型。

## 全局与内置同步

全局三技能为维护源，工作台内置为自包含部署副本。scripts/sync_video_skills.py --target <工作台/core/builtin_skills> 只检查，添加 --apply 单向部署；保留目标额外文件，不双向回写。运行依赖及 Muse 案例索引、原文和许可证随包同步，video-skills-sync.json 记录文件摘要。工作台特有执行说明放在 references/workbench-integration.md，不通过分叉核心 SKILL.md 维护。

同步后重新加载工作台服务/技能缓存，并通过相同用例检查；静态文件一致不等于运行服务已经加载新代码。生产任务、参考图批准、费用和验收仍按 AI 分支契约或代码执行器的实际能力进行。
