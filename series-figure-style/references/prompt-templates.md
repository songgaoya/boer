# 生图模型调用规范与提示词骨架

生图模型每次运行结果都有随机性，一致性靠"冻结风格 + 参考图 + 固定骨架 + 只改最小可变段"，不靠运气。

## 1. 提示词骨架（固定顺序）

```
STYLE      —— 逐字粘贴 /app/work/style-block.md，不改一字
OBJECTS    —— 引用素材：每个对象用哪个素材、什么颜色、数量，逐字固定
CONTENT    —— 本图独有：必含对象、必须保留的文字/数量/结构/方向
CONSTRAINTS —— 画幅比例、分辨率、文字逐字拼写、不得改动项、背景
```

规则：相邻两张图只改 `CONTENT`；`STYLE` 与 `OBJECTS` 原文不变。同一对象在不同图里的描述逐字相同。

## 2. 参考图的使用

- 若工具支持参考图/图生图/智能参考/种子：把给定参考图（风格母本）作为**风格参考**，把给定素材图作为**对象参考**，锁定画风与对象画法。
- 关键帧工作流：先生成一张最满意的基准图，后续图都用它作参考；不要每张从零写提示词。
- 固定同系列：同一模型、同一画幅比例、同一分辨率、同一参考强度、同一随机种子（若支持）。

## 3. 矢量优先

素材是 SVG 时，**优先直接编辑 SVG 文本**（改 fill/stroke/字体/字号）拼装成图，而不是让生图模型临摹：

- 对象画法 100% 一致；文字 0 错误；天然可编辑。
- 用 Python 读 SVG 字符串做批量改色/改描边；再导出 PNG（如用 cairosvg / rsvg-convert / matplotlib 光栅化）。
- 只有素材是位图或需要统一质感时才用生图模型。

## 4. 文字处理

生图模型常写错中文、长词、数字：

- 标题、标签、图注等文字一律在矢量阶段排版补齐（SVG `<text>`），不依赖生图模型写字。
- 若必须由生图模型写字，生成后逐字比对输入；不一致即重生成或改由矢量补字。

## 5. 示例（占位）

STYLE（逐字引用 style-block）:

```
flat scientific schematic, thin dark-gray outlines, white background, no shadow,
palette: protein=#2E86C1, membrane=#A6C8E0, signal=#E67E22, sans-serif labels.
```

OBJECTS（逐字引用素材）:

```
cell membrane = asset_membrane.svg (#A6C8E0 outline), receptor = asset_receptor.svg (#2E86C1), 3 receptors.
```

CONTENT（本图独有）:

```
horizontal layout, left-to-right: membrane bilayer at left, receptor dimer at right,
keep labels exactly "受体二聚化" and "信号转导", node count 3, no added arrows.
```

CONSTRAINTS:

```
16:9, high resolution, spell every label exactly as given, do not change colors, fonts or orientation.
```
