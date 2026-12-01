---
name: muse-video-prompt-skill
description: 为 Meta Muse Video 编写或修改视频提示词，检索本地 Muse 案例，并整理首帧与手动生成交付包。用户指定 Muse 时使用；不替代现有短剧文档、生产或剪辑技能。
license: MIT
---

# Muse 视频提示词辅助

本技能由 masonmosen/muse-video-prompt-skill 的模板与经验适配而来，结合本地 apimodels/muse-video-prompts 案例库。来源版本与本地调整见 [来源记录](references/local-integration.json)。许可证保留在 `LICENSE`。

## 选择本次工作

- 用户只要图片、提示词，或明确自行拿给 Muse 生成：按 `prompt_only` / `image_generation` 范围交付。完成后停止，不调用 Muse、不检查付费生产 readiness，不索要生产确认。
- 用户明确要求实际生成：先确认实际入口是 Muse 网页、本机工具还是第三方 API；沿用 `$ai-video-router` 与 `$short-drama-produce` 的当前生产边界。模板本身不是运行 adapter 或账号授权。
- 已有剧本、分镜或图片时直接使用，普通修稿不重新访谈。完整短剧仍由 `$short-drama-video-prompts` 维护 `MOTION-*` 正文；本技能提供 Muse 写法与案例辅助，不另建平行创作真相。

## 提示词

读取 [提示词模板](references/prompt-template.md)。关键词、短段落与详细节拍都可按用户要求选择；不宣称 Muse 只接受短词、英文或精确时间轴。

先分清真实首帧与身份/场景参考：首帧规定开始画面，参考图只控制已声明属性。对图生视频写从图中状态发生的变化；没有图片时不写“保持原图”。每个动作有起点、可见变化和终点，细腻表演优先写呼吸、视线、姿态与停顿，不堆情绪形容词。

时长、画幅、对白语言、背景音乐跟随用户和项目。上游的默认口音、10 秒上限、ASCII 上传文件名、`resume_from_snapshot_id`、音频输入限制均是作者当时环境的经验，不自动成为用户当前入口的规则；未验证的能力明确标待确认。不编造工具、参数或账户额度。

原曲配乐要使用真实音频文件或平台实际选曲能力；提示词出现歌名不代表原曲录音已进入视频。用户指定后期配原曲时，画面提示只写必要环境声和发声边界。

## 检索本地案例

案例仓库位于与 `skills/` 同级的 `tools/muse-video-prompts/`。使用标准库脚本，不联网、不提交生成：

```text
<py> -X utf8 <本技能目录>/scripts/search_cases.py --query "列车 转头" --seconds 10 --limit 3
<py> -X utf8 <本技能目录>/scripts/search_cases.py --id MV085 --full
<py> -X utf8 <本技能目录>/scripts/search_cases.py --stats
```

先看元数据，选中后再读取全文。检索结果带作者、原帖、单页、参考需求与视频链接。`有视频链接` 仅表示字段存在，不等于看过视频或本机验证。保留 CC BY 4.0 的资料库署名；个别提示词权利归原作者，避免把整个案例库未经筛选写进模型上下文。

## 手动交付

交付可读的真实图片路径、每张图职责、可独立复制的完整提示词、建议时长与画幅，以及音乐如何加入。用户要求可下载时，将所需图片和提示词复制到项目内。`IMG-*` 文字不冒充已生成图片，`PLAN-*` 不冒充实际输入。未实测的稿件标为待验证，不称其为官方协议或效果验证。

`references/model-notes.md`、`dialogue.md`、`stitch-workflow.md` 和旧案例卡保留为历史来源；只在相关问题出现时阅读，不继承其中与本地整合规则冲突的默认项。源仓库中的抽帧脚本只是备选工具，不代表已完成审片。
