# 唯一生产契约（1.1）

本文件定义字段、状态和执行交接；方法不在其他文件复制 schema。只交付提示词不需要生产清单。旧 1.0 可只读校验，生产前补齐 1.1；不偷偷填写未知模型或能力。下游 short-drama-produce 的 job schema 仍为 1.0，与本路由契约版本不是同一概念。

## 来源与顺序

`脚本事实 → 先确定视频工具/模型与图片工具 → 分镜/图片提示词 → 真实参考图（图生按需）→ 视频提示词 → 请求单元 → 生产 → 实际媒体/QA → 剪辑`。

脚本、分镜、IMG、MOTION 的 owner 和历史脚本路径见 30。参考图职责见 02，状态格与目标/实际尾帧见 25。生产清单引用项目相对路径与精确标题 ID，不复制一份新的创作事实。source 不得越出项目，包括符号链接。

## workflow_plan

必填字段如下；所有能力值来自本次选定模型/工作流，不把示例值当默认。

| 字段 | 含义 |
|---|---|
| `contract_version` | `1.1` |
| `route`, `provider`, `model_id` | 29 登记表中的工具 ID、相符 provider、明确模型/版本；可选 model_key 引用登记模型 |
| `execution_mode`, `adapter_profile` | 登记工具支持的 adapter 或 external；adapter 路径必须绑定已配置的 profile，与编译参数一致 |
| `tool_selection` | `tool`, `model_id`, `confirmed_at`, `prompt_started_at`；时间带时区，先选工具再写提示词 |
| `image_workflow`, `video_workflow` | 已选图片/视频工作流名称；不需要图片时为 none |
| `workflow_id`, `workflow_config_hash` | 当前工作流/配置摘要；无传统工作流的工具使用真实模型配置身份及其摘要，不虚构接口 |
| `provider_reference`, `prompt_dialect`, `prompt_language` | 只选择对应工具的规则、格式与正文语言 |
| `prompt_plugins` | 已登记、适用本工具的视频或通用提示词插件 ID 列表；无插件为空 |
| `generation_mode` | text_to_video 或 image_to_video |
| `frame_mode` | text_only、single_reference、multi_reference、first_to_last、reference_video，且须在模型能力中 |
| `duration_policy` | `source_of_truth=分镜.md`, `unit=per_request`, 数值 model_min_seconds/model_max_seconds；限制施加到 GEN 总时长，非强迫每个微镜头满足最短生成时长 |
| `aspect_ratio`, `source_aspect_ratio` | 均为本次生成源比例，如 9:16；二者须相等 |
| `delivery_aspect_ratio`, `aspect_adaptation` | 最终成片比例；比例不同时用 crop/pad/extend，具体构图记录在剪辑单 |
| `capabilities` | frame_modes、source_aspect_ratios、max_references、reference_roles、native_audio（布尔）、multi_shot（布尔） |
| `timeline_policy` | standard 或 detailed；detailed 要求每镜内部 per_second_state_grid，复制正文仍按工具格式 |
| `subtitle_policy`, `subtitle_languages` | none/post_edit/video_native 与实际语言列表；none 时列表为空，不默认双语 |
| `audio_policy` | dialogue、soundscape、music 的来源，以及 loudness_target |
| `references_policy`, `postprocess` | 参考职责与后处理要求，无则明确 none |
| `request_spec` | 本次模型工作流实际输入键/节点需求：非空 required_inputs 或 required_nodes；checker 的输入文件须与此对象一致。混合路径可在各 readiness_targets 内分别写 request_spec |
| `validation_shot`, `concurrency_limit` | 先验证的 SHOT 与正整数并发上限 |
| `status` | draft / approved / validation_passed / blocked |
| `parameters`（可选） | adapter 实际接受的公开参数，如 resolution；编译器按工具 parameter_map 绑定 duration、源比例、prompt_language；冲突时拒绝，不猜参数 |

混合路径可写 `readiness_targets={provider:{workflow_id,workflow_config_hash}}`，分别绑定两个端点。`readiness_max_age_seconds` 默认 1800；项目可明确更短或更长的检查窗口，不得把未来时间当当前就绪。

## shot_manifest

每个条目必有：shot_id、motion_id、duration_seconds（正整数）、duration_source、prompt_source、video_prompt、reference_bindings、start_state、end_state、audio_bindings、audio_status、validation_status、production_status。

- source 格式为 `剧集/EP001/分镜.md:SHOT-001` 或 `剧集/EP001/视频提示词.md:MOTION-001`。ID 在来源中精确存在，时长与正文必须一致。
- 可复制正文使用 creator-first `## MOTION-... · 名称`、`- 分镜：SHOT-...`、`- 输入参考图：...`、`### 可复制提示词` 与逐行 `>` 正文。正文后其他三级标题不是提示词的一部分。
- `validation_status=pending|passed|blocked`；`production_status=unprepared|prepared|confirmed|submitted|complete|failed`。已完成验证镜头可留在清单中作证据，但不能再次出现在当前提交范围。
- detailed 时 `per_second_state_grid` 为 `{start,end,state}` 列表，或指向分镜逐秒段落的相对来源；正文无需重复一份状态格。
- `transition_plan` 仅在受支持首尾帧模式使用，字段为 mode、bridge_action、intermediate_beats、camera_continuity、environment_continuity、last_frame_lock、end_hold_seconds、end_hold_source；首尾差异须能由过程解释。

## reference_bindings

每个参考槽位记录 `slot`（从 1 连续）、`name=REF-*`、中文 `label`、项目相对 `path`、`role`、`purpose`、`controls`、`must_not_control`、`review_status=approved|passed`。名称、标签、顺序与控制范围须匹配 MOTION 的声明；不能用 REF 编号替代中文 label。角色/声音参考可加 character。文件必须真实存在且职责符合内容；sha256 如有必须相符。

输入图片另写 source_aspect_ratio、adapted_aspect_ratio 与适配记录；实际像素须符合本次源比例。first_frame/last_frame 可标 frame_origin=target_image 或 extracted_video，后者另留来源视频和抽帧时间。实际输出尾帧登记在结果记录，不能冒充尚未存在的输入。

single_reference 恰好一张；multi_reference 按真实槽位绑定；first_to_last 恰好一张 first_frame 和 last_frame，并有 transition_plan。reference_video 只有执行方的来源接口实际支持时才能提交；当前 canonical creator-first selector 尚不支持视频引用，adapter 预检会拒绝，不能通过省略 source_entry 绕过。

## 声音

声音来源允许 none、model_generated、tts、generated、uploaded、uploaded_reference；按 track=dialogue/soundscape/music 分开。每个启用轨道在相关镜头恰好一条 audio_binding，写 source、timecode、sync_status；外部轨道补 job 或真实文件来源。可在镜头 audio_policy 覆盖全局，例如某镜无对白。

`audio_status=none|pending|bound|mixed` 只表示进度；model_generated、external_job_required 不是 1.1 的状态。旧 1.0 保留只读兼容，迁移时把来源移到 binding，把未就绪状态设 pending。模型不支持原生音频就明确选外部来源。原生音轨先验收，只有缺失、失败或替换才新建声音 job，不重复生成。

## generation_units：一次请求与多个镜头

单镜也建立一个 GEN。每个单元含 unit_id=GEN-*、members、duration_seconds、prompt_source、video_prompt、reference_bindings、estimated_cost，可选 parameters、tail_hold_seconds、transition_plan。

```json
{"unit_id":"GEN-001","members":[{"shot_id":"SHOT-001","start_seconds":0,"end_seconds":5},{"shot_id":"SHOT-002","start_seconds":5,"end_seconds":10}],"duration_seconds":10,"prompt_source":"剧集/EP001/视频提示词.md:MOTION-UNIT-001","video_prompt":"与合并 MOTION 完全相同的正文","reference_bindings":[],"estimated_cost":2}
```

成员从 0 连续、无重叠、各自区间等于 SHOT 时长；每个 SHOT 恰好归属一个 GEN。成员总时长加显式尾部 hold 等于请求时长。多镜需要模型 multi_shot=true；合并 MOTION 明确链接全部成员，声明本单元真实参考顺序与完整正文。不得静默合并、丢弃成员参考职责。

## 请求指纹、就绪与验证证据

`request_hash` 由脚本计算：绑定计划、模型、选中插件及其文件字节、创作清单、GEN、来源文档和参考文件字节。状态、当前批次范围和回执不参与，避免完成验证后循环失效；其余改变会使就绪与验证证据失效。`manifest_hash` 绑定整个当前清单，编译包在 prepare/run 前再次核对。

`provider_readiness_evidence` 是回执列表，每个必要 provider 恰好一份，包含 checked_at、request_hash、request_spec_hash、provider、model_id、workflow_id、workflow_config_hash、status=pass，以及 endpoint_reachable/workflow_verified/request_supported=true。配置摘要为 canonical JSON 的 SHA-256（tool_registry.digest）；完整 BASE 不保存。

内置 H3/ComfyUI 检查真实端点与请求能力；ComfyUI 工作流不能把不存在的节点当作已安装。其他工具使用外部检查记录，含相同身份、时间和能力标志，以及 available_inputs、实际检查来源；checker 保存 evidence_path/evidence_sha256 并核对当前请求，不能只写“已装插件”。导入外部证据不等于替用户登录或提交生成。

批量另需 `validation_evidence`：status=passed、shot_id、provider_job_id、request_hash、result_path/result_sha256、qa_source/qa_sha256。真实视频可读、时长/源比例正确，声明的原生声音存在；QA 文件记录身份、动作、衔接和声音审查结论。计划 status=validation_passed，验证镜头 validation_status=passed。字符串 PASS 或空文件不能替代实片。

## production_scope 与任务输出

`production_scope={phase:validation|batch,unit_ids:[GEN-*],max_concurrency:正整数,cost_limit:有限非负数,currency:币种}`。验证只提交含 validation_shot 的一个 GEN；批量须有当前实片/QA。范围不得含 submitted/complete 的镜头。各 GEN 的费用估算在同一币种下合计不得超上限；估算不是最终扣费保证，实际费用由执行方回填。并发不能超过计划上限，bundle runner 实际限制线程数。

编译器只输出 short-drama-produce 认可的 job schema 1.0：source 为路径，source_entry 为纯 MOTION ID，公开模型参数放 parameters；不把路由元数据伪装成下游顶层字段。编译前调用真实下游只读预检。`routing-map.json` 另存请求/清单/任务哈希、费用、范围与 SHOT 入出点；一份 GEN 对应一个媒体文件，剪辑按映射建立 CUT。

external 模式输出交接包，不伪装成已准备的 adapter job；由已选工具的执行方展示当前内容和费用、获得确认后提交，记录实际任务 ID、文件、媒体参数和 QA。新增工具是否可执行取决于实际适配器/MCP/网页能力，登记本身不安装或绑定账号。

## 唯一执行顺序和命令

`先选工具 → 来源/提示词与批准 → validate → readiness → compile → prepare → 展示当前预览并获确认 → confirm → run → collect/QA`。先验证、后批准批量；内容审批不替代具体当前任务确认。若同一完整预览已明确授权本任务，不重复问。任何输入变化重新预览确认；中断先 audit、有任务先 collect。

所有路径替换为实际路径；Python 选本机可用解释器，脚本位于本技能 scripts/：

```text
python scripts/tool_registry.py --registry <可选项目扩展.json>
python scripts/validate_video_contract.py <项目> --manifest <清单.json>
python scripts/check_provider_readiness.py h3 <当前BASE> --project <项目> --manifest <清单.json> --workflow-id <ID> --request-spec <能力需求.json> --out <回执.json>
python scripts/check_provider_readiness.py comfyui <当前BASE> --project <项目> --manifest <清单.json> --workflow-id <ID> --request-spec <能力需求.json> --workflow-json <API工作流.json> --out <回执.json>
python scripts/check_provider_readiness.py external --project <项目> --manifest <清单.json> --workflow-id <配置ID> --request-spec <能力需求.json> --evidence <项目相对检查记录.json> --out <回执.json>
python scripts/compile_production_jobs.py --project <项目> --manifest <清单.json> --out <新编译包目录> --adapter <已配置profile>
python scripts/production_bundle.py prepare --project <项目> --manifest <清单.json> --bundle <编译包目录>
```

将 checker 的回执列表写入清单后编译。prepare 返回逐任务预览与确认语句；用户明确批准后按 short-drama-produce 的 confirm 执行，最后用 `production_bundle.py run --project ... --manifest ... --bundle ... --adapter-config <项目外配置>`。runner 从清单重新构建预期任务，检查包未改动、stored job 指纹一致，并在项目锁内再次绑定期望指纹；不自动 confirm，先检查整批当前确认，再按并发运行；一个失败就停止尚未开始的任务，不自动重投。external 由其 owner 执行确认和收集。

完成后回填实际任务、文件/哈希、媒体参数、原生/外部声音、字幕及 QA；剪辑 owner 执行 check/render/verify。没有真实结果不能推进 delivered。
