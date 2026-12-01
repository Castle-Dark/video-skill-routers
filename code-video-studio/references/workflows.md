# 路线与来源

视频来源为 Hit 的 AI 进化论 发布的[《不会剪辑做 AI 视频｜7 个免费 skill 工具直接用》](https://www.douyin.com/video/7696547892042960182)。播放器标注 10 月 15 日，时间点按章节定位。每条列明了可用于当前任务的做法和入口。

## 定位本机上游

下载目录为 Windows 的 `$env:USERPROFILE/Downloads/Douyin-Code-Video-Sources`。迁移到其他机器时，从下列仓库获取相应文件，也可用当前会话中同名的官方 Skill。用前确认入口、资源文件和依赖存在。下面相对路径均以对应仓库目录为根。

| 视频 | 主路线 | 入口和可执行做法 |
| --- | --- | --- |
| 00:21 | 通用创意或参考片，先看三案 | [xilo-opus-video](https://github.com/Kianzzz/xilo-opus-video) 的 `skills/xilo-opus-video/SKILL.md`。从同一信息点做三种方向的图或视频。用 `scripts/check_env.py` 检查环境，`scripts/render.py` 渲染暴露 `window.render(t)` 的原创网页，按需要混入现有音轨。 |
| 00:37 | 有明确画风的原创短片 | [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) 的 `styles/README.md`、对应 `STYLE.md` 和 `DIRECTOR.md`。从候选画风提取构图、材质和动作原则，结合自己的故事。完整工具链按 `TECHNIQUE.md` 检查依赖。文档及风格提示词按[上游许可](https://github.com/lemomo-ai/lemo-opuscar#license)使用。 |
| 00:54 | MG、文字动效或几何动画 | [mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15) 的 `prompts/<id>.md`、`demos/<id>/` 与 `harness/`。从一个样例选择运动轨迹、字体节奏或节拍安排，为新内容做原创镜头。使用自己的画面、文案和声音，核查引用资产许可。 |
| 01:12 | 中文口播配图、字幕 | [dashi-animationstyle](https://github.com/chuspeeism/dashi-animationstyle) 的 `SKILL.md`。用一小段实际旁白试画风和字幕，按实际发音时间安排画面，完整渲染时核对字幕与音频。上游注明 Windows 未实测。先测试本机的字体和浏览器路径，失败可保留风格与字幕流程，换用已验证的本地渲染器。回剪映统一加字幕时，输出无烧录字幕的 MP4 和 SRT。 |
| 01:30 | 艺术史风格和解说动画 | [huashu-art-motion](https://github.com/alchaincyf/huashu-art-motion) 的 `SKILL.md`。分别选择画面风格和信息讲法，如粉笔画配逐步演示。先做一镜核对风格和信息表达，再扩展全片。 |
| 01:49 | 从剧本、分镜到带声动画 | [Wattter_openSkills](https://github.com/WaterDJiang/Wattter_openSkills) 的 `wattter_skills/wtt-code-video-studio/SKILL.md`。用其含时码的 `film.json` 统一画面、对白与声音，具体字段从当前 starter 读取。视频展示的旧版位于 `wtt-code-animation-studio-2026-10-08/wattter_skills/wtt-code-animation-studio/`，可用于比对历史流程。使用或分发其原始文件前核查授权。 |
| 02:13 | 网站、前端和产品功能宣传 | [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) 的 `SKILL.md` 和 `references/shots/`。从真实界面提取关键状态，按镜头职责匹配运镜卡和可用样例，再按其 Remotion 工作流渲染。剪映草稿可参考仓库的 `jianying-export/`，可编辑源工程和可导入草稿分别验证。 |

## Windows 上的 HTML/Canvas 路线

Node 或 Python 工具按上游各自需要检查。若 `python` 指向 Windows Store 的别名，可用已安装的 `uv` 和 Python 3.11。Xilo 可用已安装的 Edge，无须额外安装 Chrome。以下命令分别验证环境、导出关键帧、渲染一个 4 秒本地网页动画，参数按项目规格调整。

```powershell
$xilo = "$env:USERPROFILE/Downloads/Douyin-Code-Video-Sources/xilo-opus-video/skills/xilo-opus-video"
uv run --no-project --python 3.11 --with playwright --with numpy python "$xilo/scripts/check_env.py"
uv run --no-project --python 3.11 --with playwright --with numpy python "$xilo/scripts/render.py" index.html preview.png --size 640x360 --still 1.25
uv run --no-project --python 3.11 --with playwright --with numpy python "$xilo/scripts/render.py" index.html final.mp4 --size 640x360 --duration 4 --fps 24
```

已有配好的声音时使用 `--audio mix.wav`。若要求中文口播且使用现成音频，先根据音频实长设置画面和字幕时码，导出后再检查实际音画同步。

## 从 GitHub 同类项目借鉴的验收方法

- [HyperFrames](https://github.com/heygen-com/hyperframes) 把预览、结构检查、页面检查、抽帧和输出作为独立环节。选用它时读取已安装的 `hyperframes` 和 `hyperframes-cli`。依次运行当前 CLI 的 `lint`、`check`、`snapshot`，看图后再 `render`。本地文件和本地渲染优先。
- [Remotion Skills](https://github.com/remotion-dev/skills) 用按帧计算的组件表达动画。在已有 React 项目、需编辑组件或采用 Shotcraft 时，读取 `remotion-best-practices` 中相应规则，用帧号和 fps 驱动镜头，预览时检查关键帧与最终输出是否一致。
- [Motion Canvas](https://github.com/motion-canvas/motion-canvas) 的时间线、场景和提示点适合借鉴给解说片。先标出要对齐的口播词或音乐重拍，再移动动作起止点。已有 Motion Canvas 项目时沿用其场景，其他项目只应用这条做法。

渲染使用对应引擎自己的入口。以画面能逐帧重现、声音与字幕对齐、工程可复跑为验收依据。

## 下载版本

下列提交对应本次下载。部分较大的仓库采用源码检出，画廊原视频和 Git LFS 大文件可在上游获取。

| 本机目录 | 提交 | 首读文件 |
| --- | --- | --- |
| xilo-opus-video | `f2cd828e2692` | `skills/xilo-opus-video/SKILL.md` |
| lemo-opuscar | `00a7f9ec99c8` | `plugin/skills/lemo-opuscar/SKILL.md` |
| mg-styles-15 | `c1ef3af848f2` | `harness/render.mjs` |
| dashi-animationstyle | `aa620f3b859a` | `SKILL.md` |
| huashu-art-motion | `a97c45018d46` | `SKILL.md` |
| Wattter_openSkills | `da61616a1af6` | `wattter_skills/wtt-code-video-studio/SKILL.md` |
| wtt-code-animation-studio-2026-10-08 | `c91aa786755a` | `wattter_skills/wtt-code-animation-studio/SKILL.md` |
| video-shotcraft | `55eb60d155d7` | `SKILL.md` |
