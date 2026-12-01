# zealman-ComfyUI API 参考

仅在用户已在 AutoDL 市场选定实例、确认实例并指定浏览器界面，且 Codex 从界面证据判定为 zealman-ComfyUI 后使用。`BASE` 必须从当前界面/API 复制，禁止猜端口或复用 H3 地址。

## 标准接口

先读取当前实例实际响应，再按需使用标准 ComfyUI 路由：

- `GET /system_stats`：运行状态和设备信息；
- `GET /queue`：队列；
- `GET /object_info`：节点输入定义（实例支持时）；
- `POST /upload/image`：上传参考图；
- `POST /prompt`：提交 API 工作流 JSON，返回 `prompt_id`；
- `GET /history/{prompt_id}`：轮询完成状态并取得输出文件信息；
- `GET /view?...`：按响应中的真实文件名读取输出；
- `POST /interrupt`、`POST /free`：仅按用户确认或故障恢复规则使用。

Zealman 包装层若改变路径，以当前浏览器的 API/队列响应为准，并把实际路径写入 `provider_readiness_evidence`。不要调用 MiniMaxH3 专用的 `/api/workflow/generate`。

## 工作流调用

读取用户当前浏览器中导出的 API 工作流 JSON，确认节点 ID、输入键、模型/LoRA/ControlNet 和输出节点；不得按工作流文件名推断。提交体通常为：

就绪检查必须同时提供 `workflow_id`、`request-spec.json` 和该 API 工作流 JSON；只检查 `/system_stats`、`/queue` 或 `/object_info` 不算目标工作流已核验。

```json
{"prompt": {"节点ID": {"inputs": {"按 API 工作流填写"}}}, "client_id": "可选"}
```

保存 `prompt_id`，轮询 `/history/{prompt_id}`，只按响应中的文件名和节点输出收集结果。图片生成完成并通过视觉检查后，才可登记为 `REF-*`；若实例包含已核验的视频节点，才允许继续图生视频。

## 失败处理

就绪检查、节点输入或输出记录缺失时停止提交并标记 `blocked`。保存原始 workflow JSON、`prompt_id` 和响应；重试只修改已定位字段，不猜测节点或文件名。
