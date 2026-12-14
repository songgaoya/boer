# 统计分析与结果解读 Skill — 提交说明

本目录为 Playground 题目 `challenge-c0e1e220`「统计分析与结果解读」的交付物。

## 交付内容

| 文件 | 说明 |
|-|-|
| `outputs/SKILL.md` | Skill 本体：决策规则、执行工作流、输出契约、异常处置 |
| `outputs/scripts/analyze.py` | 自包含分析引擎（清洗 → 描述统计 → 假设检验 → 推断统计 → 效应量/区间 → 图表 → result.json） |
| `outputs/scripts/requirements.txt` | 依赖声明（numpy/pandas/scipy/matplotlib） |
| `outputs/SUBMISSION.md` | 好任务 / 好作品 / 好效果 |
| `trace.jsonl` | 提交轨迹（方案设计与正确性验证过程） |

## 提交状态

- attempt_id: **162280**
- 状态: `submitted`，评分队列 `queued`（位置 456）
- 查询: `playground status --attempt-id 162280 --bundle`

## 本地验证过的关键数值（标准 UCI 数据，非正式答案）

- Iris(150)：petal_length 三组 ANOVA F=1179.03，η²=0.941；去重 n=147 敏感性 F=1132.39
- Wine(178)：alcohol 三组 ANOVA F=135.08，η²=0.607
- Concrete(1030)：8 特征 OLS 回归 R²=0.6155（校正 0.6125），F=204.27
