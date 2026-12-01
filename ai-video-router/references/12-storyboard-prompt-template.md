# 分镜提示大模板：六段式全参考 / 多镜

适用：**一次生成包含多个镜头**（`[Shot 1]`、`[Shot 2]`…），并且用参考图锁定人物、动物、场景或道具时。典型目标是 MiniMax H3 full-reference；也可作为其他支持“单条提示词多镜切分”的模型的结构参考。

> 如果已确认 provider = MiniMax H3，先读 `references/13-minimax-h3-prompt-rules.md` 的 H3 专用标签、固定多图排除规则与检查清单；本文件提供通用模板与示例。

不适用：目标模型只接受逐镜 I2V、每条提示词只能生成一个镜头时，不要用本模板硬拼。那种情况继续用逐镜 `MOTION-*`，每镜一条完整正文。

---

## 一、先分清“规划名”和“payload 标签”

用户口语里的“参考女子 / 参考男子 / 图1 / 图2 / 镜头1”是规划名，不是最终 payload 的字段值。最终六段必须绑定到本次 job 的真实素材顺序：

| 规划名 | 最终 payload |
|---|---|
| 参考女子 | `<Subject 1>`，绑定 `<Picture 1>` |
| 参考男子 | `<Subject 2>`，绑定 `<Picture 2>` |
| 图1 / 图2 | `<Picture 1>` / `<Picture 2>` |
| 镜头1 / 镜头2 | `[Shot 1]` / `[Shot 2]` |
| 00:03.000 的切点 | `[Shot 2] At 00:03.000, ...` |

`<Picture N>` 的编号必须与本次 `reference_bindings` 的 `顺序` 一致；第 1 张图就是 `<Picture 1>`，不按文件名、不按角色重要性。图片、视频、音频各自从 1 开始编号。

---

## 二、六段结构

```text
subject_definitions:
summary:
retention_analysis:
detailed_description:
overall_soundscape:
non_diegetic_music:
```

此六段字段和英文正文仅属于已选 H3 方言；其他模型只借用镜头意图，不照搬标签。H3 六段是同一请求的完整正文，不是六次生成；提交前按当前工作流实际输入键映射。中文对白依所选 H3 配置逐字写入。

### 1. subject_definitions

把每个可复用主体绑定到它的图片标签，写清必须跟随的外观特征：

```text
<Subject 1> is the woman in <Picture 1>, with long straight black hair, a beige trench coat over a black knit top, and silver hoop earrings.
<Subject 2> is the man in <Picture 2>, with short black hair, a dark grey suit, a white shirt, and black leather shoes.
```

只写“身份 / 外观 / 服装 / 配饰”，不在这里写动作、构图或剧情。主体在画面里出现但不需要跨镜保持时，不必强行建 Subject。

### 2. summary

一句话说明目标视频和参考关系，英文：

```text
summary: A woman waits at a rain-lit station; a man approaches; they recognize each other without speaking.
```

### 3. retention_analysis

逐主体、逐镜写保留强度和出现镜次：

```text
<Subject 1> (appears in [Shot 1], [Shot 3]): fully_preserved - face shape, long black hair, beige trench coat and silver hoops stay identical.
<Subject 2> (appears in [Shot 2]): partially_preserved - suit color and silhouette are kept; the angle and pose are set by this shot, not by <Picture 2>.
```

可用保留强度：

- 视觉：`fully_preserved`、`partially_preserved`、`attribute_transfer`、`weak_reference`
- 音频：`fully_copy`、`partially_copy`、`reference`、`weak_reference`

每个 `<Subject N>` 必须在 `subject_definitions` 里定义过；不要留下未定义标签。参考图只负责它 `用途` 声明的范围，不要让角色板顺带决定构图，也不要让场景板顺带决定人物长相。

### 4. detailed_description

先一句风格开场，再按镜头写。第一镜不加时间戳；后续切镜用 `[Shot N] At 00:03.000, ...`，时间递增且落在本次生成时长内。

每一镜至少写：

- 构图 / 景别 / 机位；
- 主体外观与画面位置；
- 环境与光线；
- 唯一主要动作与反应；
- 运镜方向与速度；
- 当前声音或对白事件。

```text
detailed_description: The target video is photorealistic with cool rain light and warm station lamps. [Shot 1] <Subject 1> waits on the right under the station canopy and looks down the platform. The camera holds as rain strikes the roof. [Shot 2] At 00:03.000, <Subject 2> steps into the light from the left and stops when he sees her. The camera tracks briefly and settles. [Shot 3] At 00:06.500, a slow push-in catches <Subject 1> lifting her eyes and taking a quiet breath.
```

### 5. overall_soundscape

只汇总环境音、物理音效、非语言人声；不要把对白再抄一遍。无对白镜写清底声或静默。

```text
overall_soundscape: Rain hitting the station canopy, water dripping at its edge, a distant train, footsteps on wet concrete, and a quiet breath.
```

### 6. non_diegetic_music

无非画内配乐写 `N/A`，不要留空让模型自己补乐。

```text
non_diegetic_music: N/A
```

---

## 三、通用双人 / 三镜模板（占位符）

```text
subject_definitions: <Subject 1> is the woman in <Picture 1>, with [HAIR], [OUTFIT], [ACCESSORIES]. <Subject 2> is the man in <Picture 2>, with [HAIR], [OUTFIT], [ACCESSORIES].
summary: [ONE SENTENCE: target video + reference relationship].
retention_analysis: <Subject 1> (appears in [Shot 1]): fully_preserved - [FEATURES]. <Subject 2> (appears in [Shot 2]): fully_preserved - [FEATURES].
detailed_description: The target video is in a [STYLE] style. [Shot 1] [COMPOSITION, SUBJECT POSITION, LIGHT, ACTION, CAMERA, SOUND]. [Shot 2] At 00:03.000, [CUT, NEW FRAMING, ACTION, CAMERA, SOUND]. [Shot 3] At 00:06.500, [CUT, NEW FRAMING, ACTION, CAMERA, SOUND].
overall_soundscape: [AMBIENCE + PHYSICAL SOUNDS + NON-VERBAL VOICE; no dialogue repeat].
non_diegetic_music: N/A
```

模板只用于组织字段；写进项目《视频提示词.md》时必须填满，不留 `[...]` 占位符。

---

## 四、通用双人 / 三镜填好示例

```text
subject_definitions: <Subject 1> is the woman in <Picture 1>, with long straight black hair, a beige trench coat over a black knit top, and silver hoop earrings. <Subject 2> is the man in <Picture 2>, with short black hair, a dark grey suit, a white shirt, and black leather shoes.

summary: A woman waits at a rain-lit station; a man approaches; they recognize each other without speaking.

retention_analysis: <Subject 1> (appears in [Shot 1], [Shot 3]): fully_preserved - face shape, long black hair, beige trench coat and silver hoops stay identical. <Subject 2> (appears in [Shot 2]): fully_preserved - short black hair, dark grey suit, white shirt and black shoes stay identical.

detailed_description: The target video is in a photorealistic cinematic style with cool blue rain light, warm station lamps and shallow depth of field. [Shot 1] A medium wide shot of <Subject 1> standing under the station canopy on the right, rain streaking behind her; she looks down the empty platform; the camera holds; rain, a low train hum and distant footsteps. [Shot 2] At 00:03.000, a medium shot of <Subject 2> stepping out of the rain into the canopy on the left; water drips from his coat; he stops when he sees her; the camera tracks him slightly, then settles; footsteps, rain and the train hum. [Shot 3] At 00:06.500, a close-up of <Subject 1>'s face; her eyes lift, her lips part slightly, and she exhales; the camera slowly pushes in; rain, breath and the distant train.

overall_soundscape: Steady rain on the canopy, water dripping from the roof, a low train hum, footsteps on wet concrete, and two quiet breaths.

non_diegetic_music: N/A
```

---

## 五、提交前检查

- [ ] 六段齐全：subject_definitions / summary / retention_analysis / detailed_description / overall_soundscape / non_diegetic_music。
- [ ] 这是**一条**提示词，不是六次生成。
- [ ] 每个 `<Subject N>` 都有定义；每个 `<Picture N>` 的顺序与 job 的 `reference_bindings` 一致。
- [ ] 每个主体在 `retention_analysis` 里写了出现镜次和保留强度。
- [ ] 第一镜没有时间戳；后续切镜时间递增，且不超过总时长。
- [ ] 每镜都有构图、主体位置、环境光、动作、运镜、当前声音。
- [ ] 对白只在 `<d>[Chinese] ...</d>` 内；`overall_soundscape` 不重复对白。
- [ ] 无非画内配乐时写 `N/A`，不留空。
- [ ] 没有把“参考女子 / 参考男子 / 图1 / 图2 / 镜头1”直接留在最终 payload 里。
- [ ] 没有文字、字幕、水印要求；画内文字另行声明。
- [ ] 总时长落在目标模型原生区间内（H3 常见 4–15 秒）。
