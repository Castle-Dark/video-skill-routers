# 本地六工具交接

用于用户将六个桌面项目与本路由关联、查看工具状态，或把已经落盘的创作/运行记录送入工具。先读直接输入；不为同步补造剧本、参考图、任务结果或成片。

## 工具分工与时点

| 时点 | 工具 / 默认端口 | 同步内容 | 事实 owner |
|---|---|---|---|
| 建项目、剧本更新 | project-vault / 8868 | 项目、剧本、角色；后续镜头进度及成片登记 | `$short-drama` 与对应创作 Markdown |
| 图片/视频提示词更新 | prompt-vault / 8867 | 提示词、版本、真实图片副本；保留源路径、职责和审查结论 | 图片提示词、视频提示词、真实参考图登记 |
| 分镜完成或修改 | shot-desk / 8869 | 镜号、描述、运镜、时长、角色、提示词和状态镜像 | `分镜.md` 的 `SHOT-*` |
| 生产任务有事实记录 | gen-log / 8872 | 模型、提示词、任务引用、成本、状态和实际结果路径 | production job / 运行记录 |
| 素材入库或交付 | media-tools / 8870 | 指定项目子目录的文件扫描清单 | 实际文件；媒体质量由原生产/剪辑 owner 验证 |
| 维护项目内 Skill 或复盘 | skill-desk / 8871 | 扫描项目内技能包，界面保存实际测试结果 | Skill 正文和真实测试证据 |

可按安装位置填写应用目录，例如 `%USERPROFILE%/Desktop/<工具名称>/`。入口均为 `server.py`，默认仅监听本机。用户改过目录或端口时用实际配置，不猜测其他端口。六工具不是必填流水线：当前阶段只同步已有且相关的记录；没有项目内 Skill 就跳过技能扫描。

## 唯一事实与身份

- 五份 creator-first Markdown 和实际 production job/运行记录继续承担原来的职责。工具是单向镜像；不得从工具记录静默反写 Markdown 或另建结构化创作真相。
- `project_key` 是稳定项目编号；记录 `key` 使用带集数的源标识，例如 `EP001/SHOT-001/project-vault`、`EP001/SHOT-001/shot-desk`、`EP001/MOTION-001/attempt-01`。不同集的同号镜头不能共用 key。失败重试另建任务 key，不覆盖历史尝试。
- `.ai-video/local-tools.json` 只保存工具 ID、上次管理字段和中断状态；它不是 `workflow_plan`、`shot_manifest` 或生产批准。备份项目时保留映射；不要删除后重跑，否则可能重复创建。
- `gen-log.shot_id` 绑定 **project-vault** 的镜头 ID，`ref_asset_id` 绑定 prompt-vault 的资产 ID。角色 `prompt_ref` 同样绑定资产 ID；用 `$id` 引用桥接记录 key，不手抄新建 UUID。
- 传输字段使用实际 API 名称：契约的 `duration_seconds` 映射为工具的 `duration_sec`；`video_prompt` 映射为分镜的 `prompt` 或任务的 `prompt_positive`；实际结果分别写 `gen_result_path` / `result_path`。不把 workflow_plan、参考职责或批准字段直接塞进工具字段，保留在来源登记中。
- project-vault 的 `character_ids` 是角色 ID；shot-desk 的 `characters` 是角色名称。桥接会处理前者 HTTP 接口返回 JSON 字符串的差异。
- 工具中的 `done` 仅镜像来源事实，不推进本路由状态。`delivered` 仍要求真实媒体、QA、实际参数与最终 verify。`IMG-*`/`PLAN-*` 不因上传到素材库而升级为 `REF-*`；图片副本不获得自动批准。
- 镜头生产记录可映射为：`unprepared → todo`，`prepared/confirmed → queued`，`submitted → generating`，`failed → failed`，只有真实结果落盘的 `complete → done`。gen-log 的对应状态为 `pending/running/failed/done`。验证状态和 QA 独立保留在原记录，不因这些镜像值改变。
- 保持本路由既定的源素材 9:16、交付 16:9 和适配/审查记录。桥接不裁切、转码、拉伸或判定画面质量。

## 操作：doctor → preview → apply

`<router-root>` 是当前这份 Skill 的根目录；PowerShell 路径含空格时加引号。示例命令中的项目和临时包路径换成实际值。

```powershell
python -X utf8 "<router-root>/scripts/local_tools_bridge.py" doctor
python -X utf8 "<router-root>/scripts/local_tools_bridge.py" preview --project "<项目>" --packet "<同步包.json>" --out "<项目>/.ai-video/sync-preview.json"
python -X utf8 "<router-root>/scripts/local_tools_bridge.py" apply --project "<项目>" --packet "<同步包.json>" --preview "<项目>/.ai-video/sync-preview.json"
```

`doctor` 仅 GET 六个工具的 `/api/stats`，不会启动应用或写个人数据。工具未运行时，先检查对应目录的 README 与启动命令；需要后台启动 Windows 服务时使用隐藏窗口，保留 PID/日志，不重复占用端口。仅同步部分工具时，只需这些工具可用；doctor 的其他工具不可用不阻断无关阶段。

`preview` 只读工具和来源，生成包含目标、完整差异、来源哈希和预览哈希的 JSON。向用户展示将创建/更新/上传/扫描的记录、目标工具和冲突；取得本次范围的同步授权后运行 `apply`。已有授权覆盖同一具体同步时沿用，不额外重复询问。输入或工具记录变化会使预览失效，必须重建并展示差异。

`apply` 逐项保存 ID 映射，返回实际写入结果；原样重跑可跳过已同步记录。它不会删除、执行批量重命名、请求生成模型或改动生产批准。六应用之间没有事务：后续步骤失败时保留前面已完成记录，不声称全部成功。

默认端口变化时提供 `--config <本地配置.json>`，格式为 `{"endpoints":{"project-vault":"http://127.0.0.1:8868", ...六工具...}}`。仅允许带端口的 loopback HTTP 根地址。这些是本机管理工具地址，与不应落盘的云实例 `BASE` 无关；不要把实例 URL、token 或凭据放进本地配置、同步包或日志。

## 同步包（Codex 根据当前来源生成）

包是一次性传输数据，来源变化后重建，不让用户维护第二份创作稿。完整传输样例见 [packet.json](../assets/local-tools-example/packet.json)，对应项目位于同目录的 `project/`；样例是未批准的传输测试，不是生产输入。

```json
{
  "schema_version": 1,
  "project_key": "MYFILM-001",
  "source_files": ["剧集/EP001/脚本.md"],
  "records": [
    {"key":"project","app":"project-vault","kind":"project","data":{"title":"我的短片"}},
    {"key":"EP001/script","app":"project-vault","kind":"script","parent":"project",
     "data":{"title":"EP001","content":{"$text":"剧集/EP001/脚本.md"}}}
  ]
}
```

- `source_files` 列出此次数据的真实 Markdown、job、运行记录和相关媒体文件；预览绑定这些文件的 SHA-256。
- `records` 按依赖顺序排列。`data` 字段沿用现有应用 API；只填本次应管理的字段，更新时保留工具内其他字段。`$text` 读取项目内 UTF-8 文件全文；提取单条提示词时由 Codex 读取正确条目，将正文原样放入 `prompt`，不把整个多条目文档当一条提示词。`$path` 解析现存项目内路径；`$id` 引用前面记录的工具 ID。
- 已有工具记录使用 `existing_id` 显式绑定；不按标题或文件名相似度认领。父项目不一致会阻断。先预览，不能把用户已有内容默认为可覆盖。
- 支持 `project-vault` 的 `project/script/character/shot/video`，`prompt-vault` 的 `asset/image`，`shot-desk` 的 `project/shot`，`gen-log` 的 `task`，以及 media-tools/skill-desk 的 `scan`。script/character/shot/video 需要同工具 project 作为 parent；image 需要 asset 作为 parent。
- 图片记录格式：`{"key":"EP001/REF-001/v1","app":"prompt-vault","kind":"image","parent":"资产key","data":{"file":{"$path":"真实图片相对路径.png"}}}`。只复制当前图片；同 key 图片内容改变会阻断，先审查新版本并用新 key，保留旧版本。实际审查结论仍写原登记，不由上传动作生成。
- 扫描记录格式：`{"key":"media","app":"media-tools","kind":"scan","data":{"directory":{"$path":"剧集/EP001/制作成果"}}}`。优先扫描媒体子目录，不扫描整个项目或凭据目录。扫描每次 apply 都执行，预览记录本地文件清单摘要。skill-desk 同格式，目标为项目内包含技能包的目录；扫描不自动宣称测试通过。
- 登记素材或成片时路径必须真实存在。任务 `done`、成本和错误信息从实际运行记录提取，不能为补齐界面伪造。一个 generation_unit 对多个 SHOT 时保留源任务及所含 SHOT 清单，不为了适配 gen-log 的单个 shot_id 而把费用重复计入多个任务。

## 冲突与中断

1. 工具内受管理字段变化：停止覆盖，展示差异，让相应文档 owner 在来源中合并；未管理的备注等字段会保留。重新预览后再同步。
2. `pending` 表示写入响应丢失或结果未知：先按 key/app/action 检查远端记录。若已创建，记录真实 ID 并保存已核对的字段；若确认未创建，才清除 pending 后重试。不能直接删除整个映射或自动重复 POST。
3. `local-tools.lock` 保护并发同步；仅在确认没有活动进程、并核对 pending 后清理遗留锁。
4. 映射中的记录消失、端口改变或项目移动：先核对新环境与已有 ID，不自动认领或重新创建。

本地镜像同步和视频生产是两条独立操作链；本地接入不打开 AutoDL、不要求选云实例、不执行 readiness。真正请求生成时仍执行原来的 `validate → readiness → compile → prepare → 用户确认 → confirm → run`，批准仅对应当前 production job 指纹。
