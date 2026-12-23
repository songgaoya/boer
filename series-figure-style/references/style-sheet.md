# 风格配置（Style Sheet）构建规则

风格统一不是"每张图都提示要统一"，而是先把规则冻结成一份配置，再逐字复用。本文件说明如何从输入中提取并冻结风格。

## 1. 风格母本（style source）

按优先级确定风格母本：

1. case.json 中明确给出的样式规则（文字规则 > 参考图取色）。
2. 给定的参考图（reference figure）：从中提取配色、字体、描边、图标画法、光影。
3. 若两者都无：采用保守学术默认，并在 result.json 的 evidence 标注"风格为推断"。

从参考图取色时，用取色/读图确定主色，记录为十六进制（如 `#2E86C1`），不要写成"蓝色"。

## 2. 风格配置字段

`/app/work/style.json`（或 `.yaml`）至少包含：

```json
{
  "palette": {
    "semantic_key": "#RRGGBB"
  },
  "font": { "family": "...", "title_size": 16, "label_size": 11, "weight": "normal", "fallback_cjk": "Noto Sans SC" },
  "stroke": { "width": 1.5, "cap": "round", "join": "round", "arrow": "solid-triangle" },
  "icon_style": { "rendering": "outline", "stroke_width": 1.5, "corner_radius": 4 },
  "material": { "shading": "flat", "light": "none" },
  "composition": { "canvas": "1920x1080", "margin": 40, "panel_label_position": "top-left", "caption_alignment": "left" }
}
```

## 3. 配色规则

- 语义色：每种对象/类别固定一种颜色，全系列不变。例如 `protein=#2E86C1`、`membrane=#A6C8E0`、`signal=#E67E22`。
- 全图主色相不超过 3 种；黑、白、灰等中性色不计入。
- 定量数据不用色相区分类别（那是数据图规则）；此处是示意图，可用色相区分语义，但同类对象必须同色。
- 若参考图已有配色，直接沿用；禁止为"好看"随机换色。

## 4. 字体规则

- 全系列同一字体族、同一字号层级（标题 / 标签 / 图注各一档）。
- 中文内容指定 CJK 回退族；英文用无衬线体。
- 字号在最终显示尺寸下可读：标签不小于 11–12 px 量级；不出现 10 px 以下小字。
- 同一对象在不同图中的标签字体、字号、粗细一致。

## 5. 描边与图标画法

- 统一描边宽、线帽、转角、箭头样式；箭头不混用（不要一张实心三角、一张直线）。
- 图标画法统一：线性（outline）或填充（filled）二选一，全系列一致；圆角半径统一。
- 图标视觉重量一致：同一图内、跨图之间，图标粗细观感相同。

## 6. 材质与构图

- 光影/材质统一：扁平无阴影，或统一左侧受光；不一张扁平、一张 3D。
- 画布尺寸、页边距、面板编号位置、图注/标题位置与对齐方式全系列一致。
- 方向（横/竖/方）由输入给定，不得擅自改变。

## 7. 风格块（STYLE block）

把上述配置压缩成一段**逐字复用的提示词前缀**，写进 `/app/work/style-block.md`。示例（占位，实际按输入替换）：

> STYLE: flat scientific schematic illustration, clean thin dark-gray outlines, minimal white background, no shadows, three semantic colors only (#2E86C1 protein, #A6C8E0 membrane, #E67E22 signal), Arial-like sans-serif labels, panel label top-left, consistent 1.5px stroke weight.

之后每次生图，把这段原文放在提示词最前面，**一个字不改**。
