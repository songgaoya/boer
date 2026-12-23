# 系列图素材复用与风格统一 Skill

面向「科研绘图·系列图的素材与风格统一」的可复用 Skill。把一套科研插图（多张图稿）中的素材复用与视觉风格统一，固化为可执行、可复核、可复用的流水线：读输入 → 盘点素材/图稿 → 冻结风格配置 → 建立素材映射 → 逐张生成 → 逐张/跨图核查 → 交付图稿、样式配置、素材映射与 `result.json`。

## 目录

| 文件 | 说明 |
|-|-|
| `SKILL.md` | 入口：name/description frontmatter + 7 步工作流 + 不可违背原则 + 异常处理 |
| `references/style-sheet.md` | 风格配置与「风格块」构建规则 |
| `references/asset-mapping.md` | 素材对应关系（对象→素材→位置/数量）结构 |
| `references/prompt-templates.md` | 生图模型提示词骨架、参考图工作流、矢量优先 |
| `references/verification-checklist.md` | 逐张 + 跨图 + 保留项 + 交付项核查清单 |
| `references/output-contract.md` | 交付物目录、`result.json` 结构与复用方法 |
| `SUBMISSION.md` | 好任务 / 好作品 / 好效果 |

## 用法

Agent 加载本 Skill 后，按 `SKILL.md` 的顺序执行：先读 `/input/case.json` 与 `task.md` 建立任务契约，再冻结风格、建立素材映射，逐张生成/统一图稿，最后在 `/app/output` 交付 `figures/`（每图 SVG + PNG）、`style.json`、`asset-map.json`、`captions.md` 与 `result.json`。

新增或替换图稿时：读 `style.json` + `asset-map.json`，沿用「风格块」原文，只写新图的内容段，生成后更新映射并核查。

## 边界

不处理数据驱动的统计图；不创造输入未给定的科学内容；素材缺失时如实标注而非近似替代。
