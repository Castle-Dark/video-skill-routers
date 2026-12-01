# MiniMaxH3 API 参考

仅在用户已在 AutoDL 市场选定实例、确认实例并指定浏览器界面后使用。`BASE` 必须从该界面或其 API 响应复制，禁止猜端口、拼接旧地址或写死地址。

## 识别与就绪

- 以当前浏览器界面的实例信息和 API 响应为证据；名称仅作线索。
- 依次检查 `GET /api/health`、`GET /api/gpu/info`、`GET /api/comfy/status`。
- 未运行时才调用 `POST /api/comfy/start`，随后轮询 `GET /api/comfy/queue-status`。
- 记录 `BASE`、实例标识、检查时间、工作流 ID 和返回摘要。

## 工作流与输入

1. `GET /api/workflow/list` 列出工作流。
2. `GET /api/workflow/config/{workflow_id}` 读取真实的 `apiNames`、`enabledParams`、尺寸、时长和输入键。
3. 用 `request-spec.json` 列出本次请求需要的输入键；列表、配置和能力核对全部通过后才算 `workflow_verified`。
4. 参考图/音频用 `POST /api/comfy/upload/file` 上传，保存返回文件名和顺序；上传、提交、查询、下载必须使用同一 `BASE`。
5. 图生视频只提交已核对的 `workflow_id` 与 `input_values`，并记录 `resolved_inputs`。

提交格式：

```json
{
  "workflow_id": "已核对的 ID",
  "input_values": {"按 config 返回的键填值"}
}
```

调用 `POST /api/workflow/generate` 后保存 `prompt_id`。这只代表入队，不代表成片完成。用 `GET /api/workflow/result?prompt_id=...` 轮询；必要时按当前 API 返回使用 `/api/tasks/{prompt_id}` 或同步队列接口。只使用响应中的真实结果 URL 或文件名下载。

## H3 提示词方言

视频提示词固定拆成六段：`subject_definitions`、`summary`、`retention_analysis`、`detailed_description`、`overall_soundscape`、`non_diegetic_music`。镜头动作、参考图职责、时长和音频策略必须落在对应输入键中，不把六段合并成一段泛化文案。多镜/全参考的分镜大模板见 `references/12-storyboard-prompt-template.md`；H3 专用标签、固定多图排除规则与检查清单见 `references/13-minimax-h3-prompt-rules.md`。

## 失败处理

任何就绪、工作流配置或输入键缺失都停止提交并标记 `blocked`；保存原请求、`prompt_id`（如有）和响应。重试前只修正已定位的字段，不更换实例或工作流。
