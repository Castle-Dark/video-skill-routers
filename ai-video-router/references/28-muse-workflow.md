# Muse 模板与案例接入

只在用户选择 Meta Muse Video、要求 Muse 提示词或案例时加载。不影响其他视频模型的路由。

## 本地资源

- 提示词辅助需另行安装 `muse-video-prompt-skill`。
- 简洁动画与详细镜头模板位于该 Skill 的 `references/prompt-template.md`。
- 离线案例：与 `skills/` 同级的 `tools/muse-video-prompts/`，来源 apimodels/muse-video-prompts，保留原帖和许可证。
- 检索：`<py> -X utf8 <skills>/muse-video-prompt-skill/scripts/search_cases.py --query "列车 转头" --seconds 10 --limit 3`；选中后用 `--id MV085 --full` 读取。

## 路由

1. 在编写任何提示词前，按 `00-workflow-selection.md` 记录 Muse 为已选视频工具，核实影响提示词的实际模型/模式与能力；需要新图片时先确定图片工具。继承当前用户的时长、画幅、语言、图片模型和声音选择。确定是手工交付还是实际生成；用户已经说自行拿给 Muse 时，不重复询问。
2. 只要图片与提示词时，按 `prompt_only` 加必要的 `image_generation` 处理；视频生产闸门 `not_applicable`。新图片仍遵从本次用户授权和现有图片工作流，已有图则先目视核对。实际视频调用只有用户要求后才进入生产路径。
3. 让 `$short-drama-video-prompts` 继续拥有正式 `MOTION-*` 正文，加载 Muse 辅助模板，按题材和动作检索少量相似案例。案例不是替代剧本，不改变用户已确认的人物、机位或参考职责。
4. 图生视频分清首帧与身份/场景参考。把真实可读图登记成 `REF-*`；`IMG-*`、`PLAN-*` 与模板中的占位符不得当作真实文件。
5. 按用户要的简洁关键词或详细镜头写完整、独立可复制的提示词。分镜内部状态格和用户复制正文分开：保留必要的动作起止、物理、声音与参考约束，不把“每秒状态”强制展开成所有 Muse 文本的固定格式。
6. 手工交付包含实际图片、参考职责、完整提示词和音乐加入方式；说明尚未在用户 Muse 中验证。不得悄悄提交视频、自动切换付费 API 或声称导入即有模型额度。

## 能力与证据

不将原仓库的默认口音、10 秒硬上限、ASCII 文件名要求、`media.generate_video` 或 `resume_from_snapshot_id` 当成本机当前能力。以用户实际使用的网页、MCP 或 API 为准；未知字段留待确认。原曲音频要有真实文件或实际选曲，不把提示词中的歌名当成已经配好。

案例保留作者、原帖、视频链接和实际核验状态。脚本的 `with-video-link` 只筛选链接字段；没有视频观察和实片证据就不写“成功案例已经验证”。社区作者与资料库权利分别保留。

## 安装来源与维护

如安装版本提供 `references/local-integration.json`，可在其中查看整合来源和版本。更新上游时先比较原文与本地适配，不用上游 `SKILL.md` 覆盖当前手动交付、能力边界和职责分工。
