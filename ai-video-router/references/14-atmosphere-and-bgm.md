# 环境光影氛围与 BGM 写法

适用：分镜、图片提示词、视频提示词和 H3 六段式阶段。目标不是“每镜加一句氛围词”，而是让**光、空气、色彩、景深、声音**在整集里可追踪、可复用、可审查。

配套：

- H3 六段式与参考规则：`references/13-minimax-h3-prompt-rules.md`
- 六段式分镜模板：`references/12-storyboard-prompt-template.md`
- 统一视频契约：`references/07-unified-video-contract.md`

声音来源按项目和模型能力选择，来源/状态字段见 07。优先检查已选原生音轨，只对缺失、失败或明确替换的轨道创建独立任务；没有原生能力时预先选外部来源，不能声明模型生成。仅在用户要求且工具支持时绑定参考音频。

---

## 一、环境光影氛围：必写六项

每条 `detailed_description` 在风格句之后加一句 `Atmosphere:`，至少包含：

1. **主光方向与高度**：左/右/顶/逆光；高机位还是低机位；硬光还是柔光。
2. **色温与色彩基线**：冷灰、琥珀、青蓝、蓝黑、蓝金、蜜金；主色 + 辅色。
3. **光比与对比**：高对比、低对比、低照度、柔光衰减。
4. **空气介质**：雾、尘、雨、烟、花粉、湿气；可见或不可见。
5. **散景与景深**：浅景深、奶油散景、背景压暗、前景遮挡。
6. **人物与环境的分离**：发丝轮廓光、皮肤高光、肩线、背景降亮；不是“人亮背景也亮”。

禁止：平光、硬闪、无方向柔光、背景与人物同亮度、过曝、无理由的彩色光、与参考图光线打架的补光。

### 场景预设

| 场景 | 主光 | 色温/色彩 | 空气 | 散景/对比 | 情绪 |
|---|---|---|---|---|---|
| 城市出租屋 | 阴天窗光，左上或侧窗 | 冷灰蓝，低饱和 | 雨雾、窗反光 | 浅景深、低对比 | 疲惫、钝感 |
| 长途巴士 | 车窗漫射，侧逆 | 灰绿，雨水的银 | 雨痕、玻璃反射 | 浅景深、柔对比 | 过渡、放空 |
| 林场公路站 | 阴天漫射，低机位 | 雾绿、湿路深灰 | 薄雾、湿气 | 深景深、冷绿 | 进入另一时空 |
| 老屋外景 | 黄昏树冠侧逆，右上 | 深绿 + 琥珀 | 光柱、花粉/尘 | 中高对比、暖轮廓 | 到达、记忆 |
| 老屋内景 | 窗光光柱，画面左侧 | 琥珀 + 深绿褐 | 灰尘、浮尘 | 浅景深、暖暗 | 温度、旧时间 |
| 暮色林间 | 最后一道琥珀侧逆 | 青蓝 + 琥珀边缘 | 薄雾、昆虫 | 浅景深、冷绿散景 | 试探、屏息 |
| 老屋夜 | 2700K 暖灯 + 冷蓝雨窗 | 暖橙 vs 冷蓝 | 雨痕、室内低尘 | 低照度、柔衰减 | 拉扯、决定 |
| 雨夜森林 | 手电暖光锥 + 冷蓝环境 | 蓝黑 + 暖黄 | 大雨、水雾、湿高光 | 高对比、浅景深 | 失控、引路 |
| 黎明 | 蓝灰转淡金，低角度 | 蓝金 + 冷绿 | 贴地雾、雨后的湿 | 低对比、柔光 | 修复、释放 |
| 清晨/黄昏 | 暖金窗光或蜂蜜金逆光 | 暖金 + 深绿 | 灰尘、花粉、炊烟 | 浅景深、奶油散景 | 留下、安定 |

### 写法示例

```text
Atmosphere: teal dusk, a last amber rim on the deer, cool green mist, creamy bokeh and quiet tension; the background falls into soft green shadow while the subject holds a warm edge.
```

```text
Atmosphere: warm 2700K lamp against a cold blue rain window, low-key interior, soft falloff and rain reflections; the face is lit in warm/cool contrast, with deep shadows around the room.
```

---

## 二、BGM：H3 写在 non_diegetic_music，其他工具按其方言

### 分层

- `overall_soundscape`：环境音、物理音、非语言人声；**不写 BGM**。
- `non_diegetic_music`：非画内配乐；写乐器、速度、动态、进入/退出、情绪。
- 对白/VO：画面内对白进 `detailed_description`；电话/信件 VO 默认后期，不混进 BGM。

### 必写

- 乐器/音色：钢琴、弦乐、低频 pad、大提琴、脉冲。
- 速度：BPM 或 slow/medium。
- 动态：进入、渐强、收束、留白、fade out。
- 情绪功能：回忆、疲惫、屏息、压迫、释放。
- 默认纯器乐；歌词只在用户提供或明确批准时写。

### 场景预设

| 场景 | BGM |
|---|---|
| 城市 | 稀疏低音钢琴 + 环境 pad + 雨声纹理；50–60 BPM；疲惫、克制 |
| 出发/巴士 | 钢琴动机 + 暖弦乐 + 轻行进脉冲；60–65 BPM；安静的希望 |
| 老屋 | 独奏钢琴 + 暖弦乐；55–65 BPM；怀旧、亲密、不催 |
| 初见鹿 | 柔钢琴 + 高音持续弦乐；55–60 BPM；屏息感，无打击乐 |
| 老屋夜/决定 | 低音持续弦乐 + 稀疏钢琴 + 低脉冲；50–55 BPM；未解决和声 |
| 雨夜 | 低音大提琴/弦乐 + 心跳式脉冲 + 雨声纹理；50–60 BPM；紧迫但不恐怖，不堆大鼓 |
| 黎明 | 钢琴动机回归 + 暖弦乐；55–60 BPM；释放、修复 |
| 结尾 | 钢琴 + 暖弦乐；60 BPM；安静收束，fade out，不搞大编制 |

### 连续性与特殊写法

- 内容时长 + 尾帧 hold（如 9s+1s、14s+1s、13s+2s、10s+5s）：BGM 不要在内容结尾切断；让和声或尾音覆盖 hold，剪辑时再裁。
- 同一配对跨外景/内景时，`Atmosphere:` 必须按镜头分别写：外景用自然光/森林边缘，内景用窗光/暖灯；不要把内景氛围套到外景镜头上。
- 跨镜/转场配对（默认 Ref2VA；例外才 FL2VA）：BGM 沿用前后场景的同一动机，不要在切点突然换风格，除非剧本要求。
- 有现成音轨且用户明确要求复用：`non_diegetic_music: Use the provided audio reference; no additional music.`，把音轨绑定到音频槽，不要让文本 BGM 和真实音轨打架。
- 无现成音轨：写明由模型自行生成，并给出乐器、BPM、动态、情绪和退出方式。
- 用户明确不要 BGM：`non_diegetic_music: N/A`；不要留空让模型自行补乐。

### 写法示例

```text
non_diegetic_music: A hushed piano motif dissolves into a sparse low piano and ambient city pad; 55–60 BPM; memory into fatigue; no percussion.
```

```text
non_diegetic_music: Low cello and strings with a soft heartbeat-like pulse and rain texture; 50–60 BPM; urgency and grief, not horror; builds gently, no big drums.
```

---

## 三、与 H3 六段式的关系

- `detailed_description` 内：风格句 → `Atmosphere:` → 逐镜动作。
- `overall_soundscape`：只写环境音/物理音/非语言人声。
- `non_diegetic_music`：写 BGM 或 `N/A`。
- 六段仍是一条提示词，一次提交；不要把 BGM 单独拆成第二段或第二次生成。
- 如果项目有 BGM，不要在 `non_diegetic_music` 写 `N/A`；如果没有，才写 `N/A`。

---

## 四、检查清单

- [ ] 每条 `detailed_description` 有 `Atmosphere:`，且包含主光方向、色温、空气介质、散景/对比。
- [ ] 同一段落的主光方向、色彩基线、景深语言没有跳变。
- [ ] 人物有发丝/肩线/皮肤高光与背景分离，不是平光。
- [ ] `overall_soundscape` 没有混入 BGM。
- [ ] `non_diegetic_music` 有场景匹配的 cue，或明确 `N/A`。
- [ ] BGM 没有歌词（除非用户提供/批准）。
- [ ] 9s+1s hold 的条目，BGM 覆盖到 hold，不在 9 秒切断。
- [ ] 有现成音轨时，文本 BGM 已改成引用音轨，不与真实音轨冲突。
- [ ] 夜景没有硬闪、过曝、无方向彩色光；雨夜没有恐怖片式 jump scare 音效。
- [ ] 结尾没有突然升调或大编制，保持“屋子里的音量”。
