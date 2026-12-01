# MiniMax H3 提示词规则

**触发条件**：只有用户明确确认使用 MiniMax H3 工作流、且当前 provider 已核实为 `minimax-h3` 时使用。不要把这套规则套到 Wan、HunyuanVideo、Seedance 或其他逐镜 I2V 模型上。

**配套文件**：

- API 与工作流就绪：`references/08-minimax-h3-api.md`
- 六段式分镜大模板与示例：`references/12-storyboard-prompt-template.md`
- 环境光影氛围与 BGM：`references/14-atmosphere-and-bgm.md`
- 字段事实源：`references/07-unified-video-contract.md`

---

## 一、先核实，再写 prompt

若镜头包含打斗或攻防，先读取 `references/17-combat-storyboard-prompt-rules.md`。将其中的三阶段和 2–3 式动作链压缩进 H3 六段式，不把备选动作整段复制到 payload。

写提示词前必须从当前实例/工作流确认：

- provider 是 `minimax-h3`；
- `workflow_id`、`apiNames`、`enabledParams`；
- 原生时长范围（常见 4–15 秒）；
- 参考模式：full-reference / first_frame / first_last_frame；
- 图片、视频输入键的真实名称。只有项目要求使用参考音频时，才核实音频输入键。
- 输出分辨率、画幅、音频策略。

确认不了就标 `blocked`，不要按“看起来像 H3”猜字段或猜时长。

---

## 二、Full-reference 固定六段

```text
subject_definitions:
summary:
retention_analysis:
detailed_description:
overall_soundscape:
non_diegetic_music:
```

- 六段是**同一条提示词**，一次整体提交，不是六次生成。
- 字段名和正文用英文；中文对白只在 `<d>[Chinese] ...</d>` 内逐字出现。
- `subject_definitions` 只定义主体与参考绑定；不写动作、构图或剧情。
- `retention_analysis` 逐主体、逐镜写保留强度与出现镜次。
- `detailed_description` 先一句风格开场，再按 `[Shot N]` 写；第一镜不加时间戳，后续切镜用 `At 00:03.000`。
- `overall_soundscape` 只汇总环境音、物理音、非语言人声；不重复对白。
- 无 BGM 写 `non_diegetic_music: N/A`；有 BGM 写场景匹配的 cue，不要留空。对白、环境声和动作声由 H3 按 `overall_soundscape` 自行生成，不上传参考音频；若当前工作流不能原生生成音频，标记 `audio_status=external_job_required`，转独立声音 job。

---

## 三、参考标签规则（最容易错）

### 1. 标签不是 UI 槽位名

最终 payload 用：

- `<Picture N>`：第 N 张**本次绑定**的图片；
- `<Subject N>`：第 N 个主体，在 `subject_definitions` 里定义；
- `[Shot N]`：第 N 个镜头；
- `At 00:03.000`：切镜时间。

不要保留“图1 / 图2 / 参考女子 / 参考男子 / 镜头1”作为最终标签。它们只是规划名。

### 2. 编号顺序 = 本次绑定顺序

- 只绑 3 张：第 1、2、3 张就是 `<Picture 1>`、`<Picture 2>`、`<Picture 3>`。
- 绑满 7 张：第 1–7 张就是 `<Picture 1>`–`<Picture 7>`。
- 顺序必须和 `reference_bindings` / 上传顺序一致，不按文件名或角色重要性排。

### 3. 固定多图素材库（例如 7 图全挂）

如果工作流要求所有素材槽位都挂满，推荐这样写：

1. `subject_definitions` 按固定顺序定义全部素材对应的主体；
2. `retention_analysis` 只给本镜真正可见的主体写 `appears in [Shot N]`；
3. 末尾加一条 **Reference discipline**，列出本镜可见主体和绑定但未使用的主体。

虚构示例的七张图依次是馆员日常装、馆员雨衣装、展厅、门廊、机械展品、导览机器人和信息台。

```text
subject_definitions: <Subject 1> is the attendant in <Picture 1> in everyday clothes. <Subject 2> is the attendant in the raincoat in <Picture 2>. <Subject 3> is the exhibition hall in <Picture 3>. <Subject 4> is the porch in <Picture 4>. <Subject 5> is the kinetic sculpture in <Picture 5>. <Subject 6> is the guide robot in <Picture 6>. <Subject 7> is the information desk in <Picture 7>.

retention_analysis: <Subject 1> (appears in [Shot 1]): fully_preserved - ... <Subject 5> (appears in [Shot 1]): fully_preserved - ... Reference discipline: present in [Shot 1]: <Subject 1>, <Subject 5>. Bound but not used: <Subject 2>, <Subject 3>, <Subject 4>, <Subject 6>, <Subject 7>; do not introduce them in this shot.
```

**优先做法**：能在 UI 里把未使用的图设为“不绑定/不使用”，就优先只绑本镜需要的子集；只有工作流强制全挂时，才使用上面的“全定义 + Reference discipline”写法。

### 4. 主造型与结尾造型不要同框

同一个人物的主造型和结尾造型（如 `<Subject 1>` 与 `<Subject 2>`）不要同时出现在一个镜头里；否则模型容易生成两个同脸人物。用 `Reference discipline` 明确排除另一个。

### 5. 参考图的背景、排版、画幅不继承

角色卡、服装板、地点板常带白底、四视图、边框或影棚光；H3 可能把这些一起带进镜头。必须在 `retention_analysis` 末尾显式排除：

```text
Reference backgrounds and layouts are reference-only: do not copy the white studio background or the four-view layout from the character references; the shot background and framing follow detailed_description.
```

规则：

- 参考图只控制身份、服装、地理、道具状态；**不控制**镜头背景、画幅、构图、排版。
- 角色卡的白底和四视图不能出现在成片里；镜头背景由 `detailed_description` 决定。
- 如果 UI 有单独的“风格”参考槽，另加一张已接受的风格帧；不要让角色卡承担风格参考。
- 如果 UI 没有风格槽，就把风格写进 `detailed_description` 的开场句，并用同一套风格词跨镜复用。

### 6. 画内照片/插图不是参考主体

照片、速写本、手机屏幕、画框里的内容容易和参考图混淆，尤其是同一个人物的童年照。必须写清：

- 它是平面 inset，不是 `<Subject N>`；不要用主造型参考图直接生成照片里的脸。
- 照片里的人物写清年龄、年代、发型和服装（例如“八岁的女孩、黑发、浅灰针织；年轻的外婆、黑发低束、靛蓝外套”）。
- 禁止切到 live-action flashback，禁止把照片里的人物带进现场房间。
- 在 `retention_analysis` 加 `Photo discipline`，在 `detailed_description` 末尾加 `Photo lock`。

### 7. 跨场景/跨时间配对

- 配对级 style 要同时覆盖两个场景，不要只写第一镜的光线；`[Shot 1]` 和 `[Shot 2]` 各自有 `Atmosphere:`。
- 场景/时间跳跃在 `[Shot 2]` 时间戳后写 `match cut` / `time cut` / `hard cut`，或用动作桥、跟焦、镜头拉回在切点前过渡；不要只靠镜头标签。
- 服装、道具、动物状态在切点前后写清转移（外套从纸箱取出、手电关闭挂腕、银坠从手里到脖子）。
- 外景/内景配对用 `Spatial lock`；照片/插图用 `Photo lock`；同一人物两种造型用 `Cut discipline`。

### 8. 真实感层

- 不要只写 `photorealistic`；写可见皮肤毛孔、细纹、眼下阴影、轻微不对称；飞丝/湿发；衣物褶皱、灰尘、雨渍；道具磨损、锈迹、蛛网；真实动机光；轻微手持呼吸；自然调色。
- 负向：`plastic skin, beauty filter, airbrushed skin, CGI look, HDR, over-saturated teal-orange, studio softbox, over-clean surfaces, perfect hair, plastic fabric`。
- 参考图本身过度磨皮时，先重做角色卡/场景图，不要只靠 prompt 补救。

---

## 四、保留强度

视觉素材：

| 值 | 用途 |
|---|---|
| `fully_preserved` | 脸、发型、服装、道具、场景拓扑完整保留 |
| `partially_preserved` | 只保留部分特征；构图/动作由本镜决定 |
| `attribute_transfer` | 只迁移某个属性（如材质、颜色） |
| `weak_reference` | 仅作弱参考，不要求保留 |

音频素材：

项目选择模型原生声音时，通过 `overall_soundscape` 和 `non_diegetic_music` 描述声音。只有用户明确提供并要求复用音频时，才使用 `fully_copy`、`partially_copy`、`reference` 或 `weak_reference`。

每个 `<Subject N>` 必须在 `subject_definitions` 里定义过；`retention_analysis` 里不能出现未定义标签。

---

## 五、时间戳与多镜

- 单镜也写 `[Shot 1]`，但不加时间戳。
- 多镜：`[Shot 1] ... [Shot 2] At 00:04.000, ... [Shot 3] At 00:09.000, ...`
- 时间递增，且落在本次生成时长内。
- 一次生成 10 秒（两镜）或 15 秒（最多三镜）；H3 常见上限 15 秒。
- 动作切点放在动作完成、遮挡经过或反应落点，不在动作中间硬切。
- 防跳帧：每镜每秒只保留一个主要动作，其余写 hold/呼吸/视线/环境微动；运镜用慢推拉，不做快速甩镜；正向上写 `smooth temporally continuous motion, no flicker, no morphing`；负向加 `flicker, jitter, frame skipping, temporal artifacts, warping, twitching`。跳帧主要是采样/时序问题，提示词只能缓解：同一组固定 seed/帧率/分辨率，动作密度过高或切点太满时先拆镜，不要只靠重 roll。
- 跨空间配对（门外 → 室内、室内 → 门外）：在 `retention_analysis` 写 `Spatial progression`，在 `detailed_description` 末尾写 `Spatial lock`，明确 `[Shot 1]` 与 `[Shot 2]` 各自所在空间；不要只靠镜头标签，否则模型容易把两镜放在同一侧。

---

## 六、对白、声音与配乐

- 画面内对白/气声/喊声：写进 `detailed_description` 对应事件，使用 `<d>[Chinese] 逐字台词</d>`。
- 电话 VO、信件 VO：默认后期加入，不写进 H3 prompt；如果工作流明确支持并确认要同轨生成，再按稳定说话人 ID 写入。
- `overall_soundscape` 只写环境音、物理音、非语言人声；不要重复对白，也不要把 BGM 混进去。
- 非画内配乐：无 BGM 写 `non_diegetic_music: N/A`；有 BGM 时写场景匹配的 cue（乐器、速度、动态、进入/退出），不要留空让模型自己补乐。
- BGM 默认纯器乐；歌词只在用户提供或明确批准时写。
- BGM 要与场景情绪匹配：城市段稀疏克制，森林段钢琴/弦乐，雨夜段低频弦乐与心跳脉冲，结尾钢琴回归、不要大编制。
- 环境光影氛围六项（主光方向、色温、光比、空气介质、散景、人物/背景分离）与 BGM 场景预设见 `references/14-atmosphere-and-bgm.md`。
- 字幕、caption、对白文字叠加：默认不生成；画内文字另行声明。

---

## 七、模式选择与多镜合并（默认全 Ref2VA）

### 1. 两种模式怎么选

**默认规则：全部镜头使用 Ref2VA（多图参考）。** 实测 FL2VA 的首帧/尾帧端点容易漂移：首帧本身可能已经偏离参考，尾帧也常出现人物、道具或构图不一致；同时 FL2VA 会失去 7 图身份/场景参考。除非用户明确要求且首尾帧已单独审查，否则不要使用 FL2VA。

| 维度 | Ref2VA（多图参考） | FL2VA（首尾帧，例外） |
|---|---|---|
| 输入 | 多张参考图（最多 9 图）+ 视频/音频 | 0–2 张图：首帧和/或尾帧 |
| 核心用途 | 锁“是什么”：脸、服装、场景、动物、风格 | 控“怎么动”：从 A 画面精确过渡到 B 画面 |
| 模型工作 | 保持参考特征，自由生成动作和镜头 | 把首尾帧当端点，补全中间变化 |
| 最大局限 | 不能精确控制开头/结尾像素 | 端点易漂移；首尾帧质量不稳；丢失 7 图参考 |
| 默认策略 | **全部使用** | 仅在明确要求且首尾帧已审查时使用 |

**硬规则**：

- 一次请求只能选一种模式；首尾帧与全参考不能混用。
- **默认全 Ref2VA**；开门、开盒、揭晓这类需要精确收尾的镜头，也用 Ref2VA，并在 `detailed_description` 末尾写 `Endpoint lock`。
- `Endpoint lock` 要写死最后一帧必须出现的主体、道具、空间位置和构图；例如“the final frame must show the open tin box in <Subject 1>'s lap with the letters and pendant visible”。
- 只有用户明确要求 FL2VA，且首帧和尾帧都已单独生成、审查通过时，才允许切 FL2VA；切之前先确认它值得放弃 7 图参考。
- 如果 ComfyUI 有 `Add Guide for MiniMax H3` 节点，可以用 Ref2VA + 时间轴关键帧做接力；但不要假设 U08 界面一定支持，先在当前工作流确认节点和输入键。

### 2. 10 秒配对

- 5s + 5s = 10s；4s + 5s 或 5s + 4s = 9s 内容 + 1s 尾帧 hold。
- 第二镜时间戳按第一镜实际时长写：`[Shot 2] At 00:05.000` 或 `[Shot 2] At 00:04.000`。
- 只合并动作/视线/因果连贯的相邻镜头；时间跳跃或场景跳变不要硬合，除非你明确要一个切点。
- 9s 内容条目在 `detailed_description` 末尾写 `Hold the final state to 00:10.000.`；最终剪辑裁掉 hold，保证总时长。
- Ref2VA 配对：7 图全挂时定义全部 Subject，`retention_analysis` 用两镜可见并集，末尾写 `Reference discipline`。
- 需要精确收尾的 Ref2VA 配对：在 `detailed_description` 末尾加 `Endpoint lock: the final frame must show ...`，不要改走 FL2VA。
- 例外才用 FL2VA：三段式 `integrated_multimodal_description` / `overall_soundscape` / `non_diegetic_music`；不写六段，也不绑 7 图。

### 3. 15 秒三镜合并

- 一次 15 秒最多合 3 镜（5+5+5=15s）；38 镜的典型分法是 12 个三镜 + 1 个结尾双镜 = 13 次请求，覆盖 180 秒。
- 合并边界只选动作/视线/因果连贯的相邻镜头；跨场景或时间跳跃明确写 `match cut` / `time cut`，并说明跳到哪一天/哪个时段。
- 时间戳按实际累计时长写：`[Shot 2] At 00:05.000`、`[Shot 3] At 00:10.000`；4 秒镜头按 4 秒累计（如 `At 00:09.000`）。
- 每个镜头保留自己的 `Atmosphere:`；组级 style 要覆盖组内所有场景，不要只写第一镜的光线。
- 不足 15s 的组：4+5+5 或 5+5+4 = 14s + 1s hold；4+5+4 = 13s + 2s hold；结尾 5+5 = 10s + 5s hold。
- 尾部顺序：先写 `End-state lock`（最后一帧必须出现的主体、道具、空间与构图），再写 `Hold the final state to 00:15.000.`；最终剪辑裁掉 hold。
- 有 hold 的组，BGM 让尾音覆盖 hold，剪辑时再裁；不要在第 13/14 秒硬切音乐。
- 保留 10 秒配对库作为 fallback；不要在同一镜上混用 10 秒配对与 15 秒组。

### 4. 切点转场写法

- 组内边界优先：动作桥（上一镜末的动作带出下一镜）、跟焦/焦点转移、镜头拉回、match cut（同一元素跨镜延续，如黑暗→眼皮、雾→窗帘光）、time cut（时间跳跃）。
- 转场句写在切点处（上一镜末尾或 `[Shot N] At 00:XX.000` 之后），一句话即可；不要重复下一镜的主动作，也不要写成两镜同时进行；一个转场句里不要塞两个以上动作，否则切点前后动作堆叠容易跳帧。
- 每个 `[Shot N≥2]` 在时间戳/氛围后加 `Continuing the same visual flow, `，并把该镜开头小写，防止模型把每次切镜当成重新构图；组级 style 末尾加一句 `Shot flow: the labeled shots play as one continuous video; ...`。
- 下一镜的景别开场与上一镜的运镜冲突时（如上一镜拉回、下一镜又写“侧面中近景”），改写下一镜开场，让景别承接运镜：“the pull-back settles into a medium close-up: ...”。
- 转场句例：“The camera pulls back from the lock as the door opens.”；“The dappled light spots shift and widen; the afternoon light turns into the next day's golden hour.”；“The sculpture comes to a stop, and the camera cuts to the attendant watching it.”

### 5. 选择速查

| 镜头类型 | 优先模式 |
|---|---|
| 人物特写、对话、微表情 | Ref2VA |
| 角色在场景中自由行走/动作 | Ref2VA |
| 需要锁脸、锁服装、锁场景 | Ref2VA |
| 开门 → 门后景象 | Ref2VA + Endpoint lock |
| 手伸向道具 → 道具打开/揭晓 | Ref2VA + Endpoint lock |
| 尾帧必须精确接下一镜首帧 | 优先 Ref2VA + Endpoint lock；必要时后期剪辑修 |
| 长视频接力 | Ref2VA + Add Guide（若工作流支持） |
| 确需像素级首尾端点且首尾帧已审查 | FL2VA（例外，不默认） |

---

## 八、提交前检查

- [ ] 已确认 provider = `minimax-h3`，`workflow_id` 与输入键已核实。
- [ ] 时长在 4–15 秒内；画幅与项目一致（竖屏项目不要用 16:9 生成后裁切）。
- [ ] 六段齐全，且是**一条**提示词。
- [ ] `<Picture N>` 与本次绑定顺序一致；没有残留“图1/参考女子/镜头1”。
- [ ] 每个 `<Subject N>` 有定义；每个出现的主体有保留强度。
- [ ] 全挂素材时，`Reference discipline` 已列出可见主体与未使用主体。
- [ ] 已声明参考图的背景/四视图排版不继承；镜头背景由 detailed_description 决定。
- [ ] 主造型与结尾造型没有同框。
- [ ] 第一镜无时间戳；后续切镜时间递增且在总时长内。
- [ ] 对白只在 `<d>[Chinese] ...</d>` 内；`overall_soundscape` 不重复对白。
- [ ] 无 BGM 时 `non_diegetic_music: N/A`；有 BGM 时已写场景匹配的 cue，且没有混进 `overall_soundscape`。
- [ ] 没有文字、字幕、水印要求；画内文字另行声明。
- [ ] 默认全部使用 Ref2VA；如确用 FL2VA，已注明例外理由，且没有同时绑 7 图。
- [ ] 10 秒配对：第二镜时间戳正确；9s 内容有 1s hold。
- [ ] 15 秒三镜：时间戳按累计时长递增；不足 15s 有 hold；`End-state lock` 在 hold 句之前。
- [ ] 每镜只有一个主要动作；15 秒组不超过 3 个主动作；没有复杂匹配剪辑。
- [ ] 组内转场句存在，且没有重复下一镜的主动作。
- [ ] 如用 FL2VA，首帧/尾帧已单独生成并审查；否则已用 `Endpoint lock` 锁住最后一帧。

---

## 九、常见错误

| 错误 | 后果 | 修正 |
|---|---|---|
| 用“图1/参考女子”当最终标签 | 模型不知道对应哪张图 | 改成 `<Picture N>` / `<Subject N>` |
| 7 图全挂但不排除未使用图 | 备用造型、机器人或其他场景串进镜头 | 加 `Reference discipline`，或 UI 里不绑定 |
| 主造型和结尾造型同框 | 生成两个同脸人物 | 只绑当前段落造型，另一张明确排除 |
| 只写 `[Shot 1]` 不写时间戳给多镜 | 切点不可控 | 后续镜写 `At 00:03.000` |
| 把电话 VO/信件 VO 写进 H3 | 口型/音色与后期不一致 | 默认后期；只有确认同轨才写 |
| 无 BGM 却不写 `N/A`；有 BGM 却写 `N/A` | 模型自行补乐或缺失配乐 | 按项目音频策略显式写 N/A 或场景 cue |
| 开门/开盒默认切 FL2VA | 首尾帧端点漂移、丢失 7 图参考 | 改用 Ref2VA，并在 `detailed_description` 末尾写 `Endpoint lock` |
| 转场句重复下一镜主动作 | 动作堆叠、切点混乱 | 转场句只写动作桥/运镜/焦点变化；主动作留给下一镜 |
| 15 秒组第二/三镜时间戳写 5 秒整数倍 | 切点与分镜时长不符 | 按镜头实际秒数累计（4s 镜头按 4s 累计） |
| 时长超过工作流上限 | 提交失败或截断 | 拆成 10–15 秒内的两段或三段 |

---

## 十、动作密度与细节预算（防崩坏）

- **每镜只写一个主要动作** + 一个反应/结束状态；10 秒最多 2 个动作，15 秒最多 3 个动作。动作链越长，越容易丢记忆、物体自翻转、手指崩坏。
- **不要写复杂匹配剪辑**（黑暗→眼皮、暖窗→屏幕、雾→窗帘光）；用 `Cut to` / `Fade to black` / `Fade in from black` / `Time cut`。
- **主体定义只写身份/服装/场景拓扑**；不要逐主体写毛孔、眼下阴影、不对称、真实毛质。真实感写一句 style 即可。细节过载会导致 flicker、脸歪、塑料感。
- **不要写 `no flicker` / `no morphing` / `no frame jumps` 等绝对负面**；写 `Steady, natural motion; keep each beat simple.`。负面词只放在 ComfyUI negative 短列表里。
- 动作多的镜头先拆镜，不要靠重 roll；同一组固定 seed/帧率/分辨率。

---

## 来源蒸馏增补：小说漫改分镜脚本通用提示词 → H3

这部分把来源中的通用分镜方法翻译成 MiniMax H3 的六段式请求；它不改变 H3 原有标签、参考模式或工作流事实。

### 保留的通用方法

- 每个生成单元先写完整独立场景，再写连续时间轴、镜头职责、动作因果、声音和终点锁定。
- 规划阶段可有 5–6 个微镜头，但 H3 一次 10–15 秒提交最多压缩为 2–3 个主镜头/主动作；不要把五六个独立大动作塞入一个请求。
- 每个主镜头写景别、机位、主体位置、单一主要动作、可见反应、光色、运镜、环境声和切点。
- 台词按发声窗口预算；来源中的 2 秒约 6 字、3 秒约 9 字、4 秒约 12 字只作保守检查，不是 H3 能力保证。超长台词拆镜，保留原文，不用机械加速。
- 上一段的真实尾状态必须成为下一段的开场；使用 `Ref2VA` 和 `End-state lock`，不把计划帧当真实尾帧。
- 默认不生成字幕、片名、水印和对白文字；画内文字只有在项目明确批准时才写入 `detailed_description`。
- 冲突和危险场景用受力、遮挡、光影、尘雾、粒子、碎片和声音表达，避免血腥、色情和低俗画面。

### H3 转换规则

1. `subject_definitions`：只定义主体、身份、服装、道具和参考图职责；不塞动作、构图或剧情。
2. `summary`：用一句话说清本段目标和因果变化。
3. `retention_analysis`：逐主体列出出现镜次、保留强度和“参考图不控制什么”；明确排除角色卡白底、四视图排版和不在本镜的主体。
4. `detailed_description`：先写统一风格，再用 `[Shot 1]`、`[Shot 2]`、`[Shot 3]` 和递增时间戳承载规划微镜头；每个 `[Shot]` 只保留一个主动作，必要时把 5–6 个微镜头合并成 2–3 个主镜头。
5. `overall_soundscape`：只汇总环境声、动作声、非语言人声；对白只在 `detailed_description` 出现一次。
6. `non_diegetic_music`：无配乐写 `N/A`，有配乐写场景匹配的 cue，不留空。

### H3 专用检查清单（来源增补）

- [ ] 规划微镜头与 H3 主镜头数量已区分；一次请求不超过 3 个主要动作。
- [ ] 每个 `[Shot]` 有景别/机位、主体位置、动作结果、运镜、光色和声音。
- [ ] 后续切点使用递增的 `At 00:XX.000`，并且切在动作完成、遮挡或反应落点。
- [ ] 中文对白只在 `<d>[Chinese] ...</d>` 中逐字出现一次；环境声字段不重复对白。
- [ ] 长对白已拆镜，且总发声窗口大于文本估算长度。
- [ ] 末尾有 `Endpoint lock` 或 `End-state lock`，并写清最后一帧主体、道具、视线和空间位置。
- [ ] 当前 provider、workflow_id、输入键、时长和参考模式已实际核实；不能用来源模板替代 readiness。
