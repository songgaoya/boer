# 多步骤数据分析 Skill

Playground 题目 `agent-6aefb2fd`「多步骤数据分析 Agent」的交付物。

## 交付内容

| 文件 | 说明 |
|-|-|
| `SKILL.md` | Skill 本体：五段流水线（导入对齐 → 清洗 → 统计 → 可视化 → 报告）、决策规则、输出契约、异常处置 |
| `SUBMISSION.md` | 好任务 / 好作品 / 好效果 |
| `scripts/analyze.py` | 自包含流水线引擎（字段对齐 → 清洗 → 描述/推断统计 → 效应量/区间 → 图表 → report + result.json） |
| `scripts/requirements.txt` | 依赖（numpy/pandas/scipy/matplotlib） |
| `references/field_mapping_template.md` | 字段对齐记录模板 |
| `references/quality_report_template.md` | 字段级质量报告模板 |
| `GITHUB_URL.txt` | 公开仓库链接与作品位置 |

## 关键设计

- 五段串联：`import → field_alignment → clean → analyze → visualize → report`，每段在 `result.json` 的 `pipeline` 清单里记录输入/规则/结果/状态。
- 数字同源：`report.md` 的数字回填自 `result.json`，可回算、可核对。
- 可复现：seed=42，记录依赖版本、数据/脚本 SHA-256、清洗前后行数可对账。
