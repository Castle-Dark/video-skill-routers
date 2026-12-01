# 角色卡提示词：超写实四视图模板

适用：需要生成角色身份板、四视图角色卡、服装/造型一致性参考时。与 `$short-drama-image-prompts` 配合使用；本文件只定义提示词结构与版式，不生成图片，也不把计划图当成 `REF-*`。

使用前先读 `30-project-spec-and-ownership.md`。下方模板与示例采用横排版式，实际生成时按项目的母版比例调整。提交给视频模型的独立参考图按 `source_aspect_ratio` 适配、审查和登记。

角色卡的目标不是“好看的单张图”，而是**同一人物在四个角度下的可复用身份证据**：脸、发型、妆容、服装、首饰、鞋必须能跨镜对齐。生成后必须审查；审查通过并放进项目，才可能登记为 `REF-*`。

---

## 一、身份板母版示例与适配

- **母版画幅示例**：16:9 横版（不是所有模型的源素材要求）；浅灰或白色无缝影棚背景；干净、无环境、无文字、无水印。
- **左侧约 42%**：同一位角色的大幅面部与上半身特写，正脸端正面对镜头；完整展示头部、面部五官、妆容、发型、耳饰、肩颈、锁骨与上胸部。
- **右侧约 58%**：三张等宽全身视图横向并列，顺序固定为：
  1. 正面全身；
  2. 严格 90 度侧面全身；
  3. 严格 180 度背面全身。
- **四视图同一人**：脸型、五官、肤色、妆容、发型、发色、服装、首饰、手套、鞋完全一致。
- **角度纪律**：侧面不回头、不出现三分之二角度；背面严格 180 度，头部朝后，不露正脸、不回头。
- **光比纪律**：左侧特写允许浅景深与柔和轮廓光；右侧三视图必须低反差、均匀柔光，禁止强光、过曝、刺眼高光，保证服装结构、蕾丝、绑带、鞋型可读。
- **镜头与画质**：85mm 人像镜头质感；左侧 f/2.0 浅景深；右侧三视图整体清晰；8K、超写实商业摄影、高级时装杂志质感。
- **负向调整**：生成角色卡时，可临时从全局负向中移除 `frame, border`，避免模型把四联排版压成单张；用正文里的 `no panel borders, no dividers` 控制版式即可。

---

## 二、通用模板（占位符版）

> 模板仅用于组织字段；写入项目《图片提示词.md》时必须填满，不留 `[...]` 占位符。

```text
Ultra-realistic commercial fashion character reference sheet, landscape 16:9, clean four-view layout on a seamless [light grey / white] studio background, no text, no watermark.

The character is [NAME], a [AGE]-year-old [ETHNICITY] [GENDER], [HEIGHT] cm tall, [PROPORTION] proportions, [BODY DESCRIPTION: slim/graceful/shoulders/waist/legs].

Face: [FACE SHAPE], [EYES], [LASHES], [BROWS], [NOSE], [LIPS + LIP COLOR]. Skin: [SKIN TONE + TEXTURE], [PORES/OILY/PLASTIC constraints]. Makeup: [MAKEUP STYLE + BLUSH + HIGHLIGHT]. Expression: [EXPRESSION], [LIPS OPEN/CLOSED], [GAZE].

Hair: [HAIR COLOR + LENGTH + TEXTURE + PART + UPDO/STYLE + FLYAWAYS].

Outfit: [TOP], [OUTERWEAR], [BOTTOMS], [SHOES], [ACCESSORIES: necklace/collar/earrings/gloves]. All four views show the same person, same face, same hair, same outfit, same accessories, same shoes.

Left panel occupies about 42% of the canvas width: a large waist-up close-up, facing the camera directly, head, face, makeup, hair, neck, collarbone and upper chest fully visible.

Right side: three equal vertical full-body panels side by side, in this order: front full-body view, strict 90-degree side profile full-body view, strict 180-degree back full-body view.

Front view: [POSE]. Side view: [STRICT 90-DEGREE PROFILE, NO LOOKING BACK, NO 3/4 ANGLE]. Back view: [STRICT 180 DEGREES AWAY, HEAD FACING AWAY, NO FACE VISIBLE; show hair back, garment back, shoes].

Lighting: [SOFT KEY + RIM], [LOW CONTRAST FOR THREE FULL-BODY VIEWS], [NO OVEREXPOSURE]. Background: [SEAMLESS BACKGROUND + SUBTLE GRADIENT + FLOOR SHADOW]. Lens/quality: [85mm, f/2.0 left, overall sharp right, 8K, ultra-realistic commercial photography, high-end fashion magazine, realistic fabric/skin/hair].

no text, no labels, no panel borders, no dividers, no watermark, no environment.
```

---

## 三、虚构示例

示例用滑板店店员展示四视图的身份与服装约束。可按实际项目更换角色、材质和母版画幅。

```text
Photorealistic 16:9 character reference sheet on a plain neutral-grey studio background. An adult skateboard-shop clerk with short curly brown hair, a gap between the front teeth, a rust-orange canvas jacket, charcoal trousers and dark green skate shoes. On the left, show a front-facing head-and-shoulders portrait with the jacket collar visible. On the right, show three full-length views of the same person, front, strict 90-degree side and strict 180-degree back. Keep the same facial structure, hairline, jacket pocket stitching, trousers and shoes across all four views. Keep arms relaxed and use soft even light so the profile, seams and footwear are visible. No backdrop props, labels, panel dividers or watermarks.
```
