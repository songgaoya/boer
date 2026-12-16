---
name: multistep-data-analysis
description: 多步骤科研数据分析流水线。把 CSV/Excel/SQLite/JSON 科研数据从原始表推进到可交付报告，五段串联：①数据导入与字段对齐（列名规范化、类型/单位识别、跨表主键对齐）②数据清洗（缺失/异常/重复，全程记录、不静默改动）③统计分析（先假设检验再选方法，效应量与置信区间）④可视化（按数据形态与结论意图选图）⑤报告生成（正文数字回填自 result.json 同源）。每步记录输入、规则、结果与失败状态，可复算、可定位。当任务需要从原始数据完成导入、清洗、分析、作图、报告的多步骤编排时使用。
---

# 多步骤数据分析 Skill

对一份科研数据完成「导入 → 字段对齐 → 清洗 → 统计 → 可视化 → 报告」的完整编排，并把每一步的**输入、规则、结果、失败状态**都写进 `result.json`，使汇总数字能回到计算和数据行。核心不是“算出几个数”，而是让一条分析链能被人复算、核对、找出哪一步改变了结果。

## 适用与不适用

**适用**：表格型科研数据（CSV/TSV/Excel/SQLite/JSON）的端到端分析——组间比较、变量关联/回归、描述统计与分布刻画、以及随后的作图和报告回填。

**不适用**（遇到时明确说明，不硬算）：实验设计与样本量估算、生存分析、纵向/重复测量混合效应模型、贝叶斯建模、无结构化原始数据、组内 n<2 或总样本 n<3。这类场景如实说明限制并停止，而不是套用错误方法。

## 不可违背的核心原则

1. **先读字典再动手**：读 `/input/case.json`、`task.md` 与 `environment/resources.yaml`，弄清字段语义、单位、分组/结局变量、研究问题与 `output_contract`。
2. **不静默改数据**：缺失值绝不当作 0；不删行而不报告删了多少；不去重而让样本量凭空变大；异常值必须识别并说明处理方式。
3. **先验假设再选方法**：正态性（Shapiro-Wilk）、方差齐性（Levene/Bartlett）先检验并记录；三组及以上用 ANOVA/Kruskal-Wallis，不做两样本 t；多重比较必须校正。
4. **p 值、效应量、置信区间三者齐备**：只报 p 值不完整；区分统计显著与实际意义。
5. **数字同源、可回算**：report.md 的每个数字都来自 `result.json`，不改写、不手填；清洗掉多少行、按什么规则筛的，都能对上。
6. **固定随机种子、记录环境**：Bootstrap/重采样固定 seed；记录 Python/numpy/pandas/scipy/matplotlib 版本与数据、脚本哈希。
7. **诚实报告**：缺失、异常、失败查询、无法解释的结果、剩余不确定性全部写明；不编造软件状态或科学数据。

## 执行工作流（五段，按顺序）

### 第 0 段：读输入，建立任务契约

用 read 工具读（不凭文件名猜）：

- `/input/case.json`：取 `case_id`、`id`、任务描述、数据字典（`data_dictionary`/`fields`/`schema`）、`output_contract` 要求的字段。
- `/input/task.md`：本次案例要回答的具体问题。
- `environment/resources.yaml`（若存在）：数据文件路径、单位、字段口径。

动手前先回答：①研究问题是什么（比较/预测/描述）？②分组列、结局列、预测列分别是谁？③`output_contract` 要求哪些字段？

### 第 1 段：导入与字段对齐

定位数据文件（CSV/Excel/SQLite/JSON），先跑 `--mode inspect`：

```bash
python /skills/weekly-skill/scripts/analyze.py --data <文件> --mode inspect --out /app/work
# SQLite：python .../analyze.py --db <db文件> [--table <表名>] --mode inspect --out /app/work
```

读 `/app/work/result.json` 的 `field_mapping` 与 `column_kinds`，核对：字段类型是否误判（整数编码的分类列、带单位的字符串列）、单位是否识别、缺失/重复/离群值分布。发现误判就在后续命令里用 `--group`/`--outcome` 显式指定，或先清洗。字段单位识别不出时记 `unit=None`，**不臆断**，最终解释里写 `unit_unknown`。

### 第 2 段：清洗

清洗规则固化在脚本里（可复核、不静默）：

- **缺失值**：计数并报告；关键变量 listwise 删除并报告删除行数；绝不当作 0；缺失比例过高（>50% 的列或关键变量）时停止说明，不硬补。
- **重复记录**：完整重复行检测并计数；主分析保留全部观测（重复测量可能是合法数据），同时给出去重后敏感性分析；任务明确要求去重时用 `--drop-duplicates`。
- **异常值**：IQR(1.5) 标记、不自动删；报告数量与取值；说明“含/不含异常值结论是否改变”。
- **单位**：以数据字典为准；未提供时标 `unit_unknown`。

清洗的动作全部进 `result.json` 的 `cleaning.log` 与 `change_log`，清洗前后行数可对账。

### 第 3 段：统计分析

按研究问题选 `--analysis`：

```bash
python /skills/weekly-skill/scripts/analyze.py \
  --data <文件> --case /input/case.json \
  --group <分组列> --outcome <结局列> \
  --analysis compare --out /app/output --seed 42
# 关联/预测：--analysis regress 或 correlate；仅描述：--analysis describe
```

脚本一次产出 `/app/output/` 下的 `result.json`、`report.md`、`figures/*.png`、`clean_data.csv`、`reproducibility.json`。

### 第 4 段：可视化

图表由脚本按「结论意图」自动选型：组间分布→箱线图，正态性→直方图+Q-Q，均值不确定→误差条图，两连续变量→散点+回归线，多变量相关→热图。核对图表与底层数据一致（聚合层级、误差表示、坐标轴），不做放大/掩盖差异的图。

### 第 5 段：报告与数字回填

`report.md` 由脚本从 `result.json` 生成（数字同源，不回写、不手填）。提交前逐项自检：

- [ ] 缺失、异常、重复三项都检查并报告了吗？
- [ ] 正态性、方差齐性检验了吗？方法与数据分布/设计匹配吗？
- [ ] 三组及以上用了 ANOVA/Kruskal-Wallis 而非 t 检验吗？多重比较校正了吗？
- [ ] p 值、效应量、置信区间三者都在吗？方向与单位对吗？
- [ ] report.md 的每个数字都能在 result.json 找到出处吗？
- [ ] 随机种子、包版本、数据哈希记录了吗？
- [ ] `output_contract` 声明的字段都进了 result.json 吗（无法计算的置 null 并注明）？
- [ ] 无法判断/不确定的地方如实说明了吗？

## 方法选择决策规则

### 组间差异检验

| 设计 | 条件 | 主方法 | 效应量 |
|-|-|-|-|
| 两组独立 | n≥30 或近似正态 | Welch t（默认，稳健） | Cohen's d / Hedges' g + 95% CI |
| 两组独立 | 非正态且小样本 | Mann-Whitney U | rank-biserial r |
| 两组配对 | 差值正态 | 配对 t | Cohen's d（差值） |
| 两组配对 | 差值非正态 | Wilcoxon 符号秩 | 同上 |
| 三组及以上 | 正态+方差齐 | ANOVA + Tukey HSD | η² / ω² |
| 三组及以上 | 非正态或方差不齐 | Kruskal-Wallis + Dunn(Holm) | ε² / η²_H |

口径：Shapiro-Wilk p<0.05 视为偏离正态；Levene(median) p<0.05 视为方差不齐；n 大时 ANOVA 对轻微违例稳健，主结论仍用 ANOVA 并注明 Kruskal-Wallis 对照。

### 关联与预测

| 情形 | 方法 | 效应量 |
|-|-|-|
| 两连续、双变量正态 | Pearson r | r + 95% CI |
| 两连续、非正态/单调 | Spearman ρ | ρ |
| 连续结局 × 多预测 | OLS 线性回归 | R²、校正 R²、标准化系数、系数 95% CI |
| 两分类 | 卡方（小样本/2×2 用 Fisher） | Cramér's V / 优势比 |

### 图表选择

| 目的 | 图 |
|-|-|
| 比较组间分布 | 箱线图（+抖动点） |
| 检查正态性 | 直方图 + Q-Q |
| 均值与不确定 | 均值 ± 95% CI 误差条 |
| 两连续变量关系 | 散点 + 回归线 |
| 多变量相关结构 | 相关热图 |

## 输出契约

每个案例最终在 `/app/output/` 交付：

- `result.json`：`case_id`、`status`（ok/partial/failed）、`inputs`、`data_dictionary`、`column_kinds`、`field_mapping`（字段对齐：原名/规范化名/类型/单位/缺失/唯一数/示例值）、`cleaning`、`descriptive_statistics`、`group_descriptives`、`inferential_statistics`、`sensitivity_analysis`、`confidence_intervals`、`interpretation`、`figures`、`reproducibility`、`anomalies`、`uncertainty`、`change_log`、`pipeline`（六段：import / field_alignment / clean / analyze / visualize / report，每段含输入/规则/结果/状态）；**并合并 case.json 中 `output_contract` 的全部字段**。
- `report.md`：可读报告，数字回填自 result.json。
- `figures/*.png`：图表。
- `clean_data.csv`：清洗后数据快照。
- `reproducibility.json`：依赖版本、种子、数据/脚本哈希。

`status` 规则：全部成功→`ok`；部分可得但有缺失/失败→`partial` 并写明限制；关键数据不可得→`failed` 并说明。

## 异常与限制处置

- 组内 n<2：不跑检验，`status=insufficient_data`，说明最小样本。
- 组内方差为 0 / 列恒定：说明该组/列无变异。
- 缺失比例过高：说明并停止，不硬补。
- 单位不明：`unit_unknown`，不臆断。
- 数据库连接/查询失败：记入 `anomalies`，不掩盖。
- 假设不成立：换稳健/非参数方法，保留参数法对照。
- 多重比较：Holm（主）+ Bonferroni + Tukey HSD 一并报告。

## 脚本说明

`scripts/analyze.py` 是自包含流水线引擎（仅依赖 numpy/pandas/scipy/matplotlib，sqlite3 标准库，seaborn 可选）。评测环境通常装在 `/skills/weekly-skill/scripts/analyze.py`。参数：

```
--data FILE / --db FILE [--table NAME]   数据源
--case FILE        case.json（读 case_id、字典、output_contract）
--group COL / --outcome COL              分组/结局列（缺省自动检测）
--analysis auto|describe|compare|correlate|regress
--mode run|inspect                         inspect=只做字典与质量检查
--out DIR / --seed INT / --drop-duplicates
```

最小调用示例（示意输出为示例，非正式案例结果）：

```bash
python scripts/analyze.py --data data.csv --case case.json \
  --group species --outcome petal_length --analysis compare --out /app/output
# 示意输出（示例）：
# {"status": "ok", "case_id": "example", "rows": 150, "analysis": "compare",
#  "result": "/app/output/result.json", "report": "/app/output/report.md"}
```

## 维护信息

- 版本：v1（与提交版本一致）
- 依赖：Python 3.8+，numpy、pandas、scipy、matplotlib；seaborn 可选
- 复现：seed=42，Bootstrap 用 `numpy.random.default_rng(seed)`，结果含数据/脚本 SHA-256
- 边界与失败处理见上文；新数据先 `--mode inspect` 核对字段口径再分析
