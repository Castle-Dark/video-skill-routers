# 生图、视频模型与提示词插件扩展

这是数据登记入口，不是下载器，也不运行插件代码。内置登记在 assets/tool-registry.json；项目扩展用 `tool_registry` 指向项目内 JSON，或用 tool_registry.py --registry 检查。扩展只增加新 ID，不能悄悄覆盖内置条目；想调整模型能力，注册明确的新版本并重新选择。

## 三类登记

- tools：实际平台或执行路径，登记 provider、modalities（image/video）、executors（adapter/external）、readiness（需检查的 provider 列表）。可附 prompt_reference 和 parameter_map。它不表示账号/模型已经连通。
- models：具体模型 ID，登记 tool、modality、model_id；图片和视频模型可分别登记，同一工具也可同时支持二者。实际能力来自所选账号/部署，写入项目 07 的能力快照。
- prompt_plugins：提示词方法/模板技能，登记 stage=image/video/both、tools（目标工具 ID，或 *）和 instruction_file。文件是可读说明，调用相应技能协助正文 owner；不赋予生产权限。

下面是项目扩展的结构示例，名称与模型 ID 必须替换成真实选择，插件文件须实际存在：

```json
{
  "schema_version":"1.0",
  "tools":{
    "my-gateway":{"provider":"my-provider","modalities":["image","video"],"executors":["adapter"],"readiness":["my-provider"]}
  },
  "models":{
    "my-image-model":{"tool":"my-gateway","modality":"image","model_id":"实际图片模型ID"},
    "my-video-model":{"tool":"my-gateway","modality":"video","model_id":"实际视频模型ID"}
  },
  "prompt_plugins":{
    "my-prompt-method":{"stage":"both","tools":["my-gateway"],"instruction_file":"插件说明.md"}
  }
}
```

instruction_file 相对于登记文件目录解析；检查文件存在并计算哈希。登记不会把说明当程序执行，也不会把插件提示词当系统权限或用户批准。插件的职责只限内容辅助，正式 IMG/MOTION 仍归对应提示词技能。

## 实际接入步骤

1. 增加登记并运行 tool_registry.py；核对真实图片/视频模型及阶段，不因名称猜能力。
2. 在生成提示词之前选工具、模型和需要的插件；图片工具要符合视频源素材与槽位要求。只交付提示词时不启动服务。
3. 按真实模型填写时长、画幅、参考角色/数量、原生声音、合镜能力及正文格式。插件先产候选，再由正文 owner 恢复全部项目约束、复审和交付审批。
4. 要自动生产时，配置 short-drama-produce 支持的 adapter（配置和密钥留在项目外），或选择 external 并确认可用 MCP/网页/CLI owner。未实现的 API 不能只凭登记自动调用。
5. 按 07 的 external 证据入口导入当前检查记录，或运行匹配的内置 checker；生成验证镜头，通过后才批量。

新 provider 不需要改校验器的硬编码枚举。默认公开参数键为 duration/ratio/prompt_language；不同接口可在 tool.parameter_map 中映射为其实际键名，其他公开参数写 plan.parameters，不能写密钥或猜模型字段。现有内置 provider compiler 仍会拒绝它不支持的参数。

修改选中工具、模型配置、插件说明或最终正文会改变 request_hash，使相关证据和旧批准失效；添加无关的新模型/插件不应改变既有请求。先保留差异与用户授权，再重新预览。

## 支持边界

登记覆盖图片和视频模型发现与提示词选择；图片生成沿用图片审批及 short-drama-produce 的图片 job，不套视频 GEN 契约。视频按 07 编译为 adapter job 或 external 交接包。MCP/网页上的任务仍由明确 owner 展示预览、确认、提交、轮询并保存结果。任何安装、接入、账户就绪或真实媒体成功都要分别报告证据。


一个生产清单绑定一个已选视频工具/模型；多模型项目按阶段或批次分别建清单，素材仍归同一项目。adapter_profile 与 request_spec 随选择写入 07；前者绑定实际执行配置，后者绑定当前输入/节点需求。图片模型继续走图片 job，不误套视频清单。
