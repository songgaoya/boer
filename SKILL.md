---
name: statistical-analysis-interpretation
description: 科研数据统计分析与结果解读工作流。对 CSV/Excel/SQLite 科研数据执行数据清洗（缺失值、异常值、重复记录）、描述统计、统计假设检验（正态性、方差齐性）、推断统计（按设计与数据分布自动选择 t/Welch/Mann-Whitney/ANOVA/Kruskal-Wallis/卡方/Fisher/相关/回归）、效应量与置信区间，并输出可复核的结构化结果（result.json）与科研可读解释。当任务涉及组间差异比较、变量关联、回归预测、描述统计或统计结果解读时使用。
---

# 统计分析与结果解读 Skill

对科研数据做「可复核」的描述统计、推断统计、效应量与置信区间，并把结论翻译成科研人员能判断的表述。本 Skill 的核心不是“算出几个数”，而是**给出结果的同时保留计算依据**：原始值、清洗规则、方法选择理由、效应量与区间、运行环境与随机种子，让任何人能复算同一组数字。

## 适用与不适用

**适用**：组间差异比较（两样本、多样本、配对）、连续变量的关联与回归、分类变量关联、描述统计与分布刻画、对已有统计结果的解读与复核。数据形式为表格（CSV/TSV/Excel/SQLite/JSON）。

**不适用**（遇到时明确说明，不硬算）：实验方案设计与样本量估算、生存分析、纵向/重复测量混合效应模型、贝叶斯建模、无结构化原始数据、样本量过小（组内 n<2 或总计 n<3）。这些场景下应说明限制并停止，而不是套用错误方法。

## 不可违背的核心原则

1. **先读数据字典与字段语义**：读 `/input/case.json`、`task.md` 与 `environment/resources.yaml`，弄清每个字段的含义、单位（μg 还是 mg、字符串还是数值）、分组/结局变量、研究问题与 `output_contract` 要求。
2. **不静默修改数据**：缺失值绝不当作 0；不整行删除而不报告删了多少；不去重而让样本量凭空变大；异常值必须识别并说明如何处理。
3. **先做假设检验再选方法**：正态性（Shapiro-Wilk）、方差齐性（Levene/Bartlett）必须先检验并记录；三组及以上用方差分析或 Kruskal-Wallis，不得塞进两样本 t 检验；多重比较必须校正。
4. **报告 p 值、效应量、置信区间三者**：只报 p 值不完整；区分「统计显著」与「实际意义」；p=0.04 不等于“证明有效”。
5. **固定随机种子、记录环境**：任何重采样/Bootstrap 用固定种子；记录 Python、numpy、pandas、scipy、matplotlib 版本与数据哈希，保证可复算。
6. **诚实报告**：缺失、异常、失败查询、无法解释的结果、剩余不确定性全部写明；能说的说到位，不能说的标注需要人工确认。

## 执行工作流（按顺序执行）

### 第 0 步：读输入，建立任务契约

读以下文件（用 read 工具，不要凭文件名猜内容）：

- `/input/case.json`：提取 `case_id`、`id`、任务描述、数据字典（`data_dictionary`/`fields`/`schema`）、`output_contract` 要求的输出字段。
- `/input/task.md`（或 case.json 指定的 task 文件）：本次案例要回答的具体研究问题。
- `environment/resources.yaml`（若存在）：数据文件路径、单位、字段口径。

先回答三个问题，再动手：
1. **研究问题**是什么（比较差异 / 预测关系 / 描述分布）？
2. **分组变量 / 结局变量 / 预测变量**分别是哪列？
3. **输出契约**要求 result.json 里有哪些字段？

### 第 1 步：定位并检查数据

数据可能是 CSV、Excel 或 SQLite 数据库（题目明确含“数据库字段”情形，可能是 `.db`/`.sqlite`）。定位到实际文件路径后，先跑一次质量检查：

```bash
python /skills/weekly-skill/scripts/analyze.py --data <数据文件> --mode inspect --out /app/work
# 或 SQLite：
python /skills/weekly-skill/scripts/analyze.py --db <db文件> --table <表名> --mode inspect --out /app/work
```

读 `/app/work/result.json`，确认：字段类型是否正确（数值/分类/常量/ID）、缺失值分布、重复行数量、离群值、单位。若发现字段类型误判（例如数值编码的分类列、带单位的字符串列），在后续命令中用 `--group`/`--outcome` 显式指定，或先清洗。

### 第 2 步：执行分析

根据研究问题选择 `--analysis`，并把数据字典中的单位写进最终解释：

- 组间比较：`--analysis compare --group <分组列> [--outcome <结局列>]`
- 关联/预测：`--analysis regress`（含相关矩阵 + OLS 回归）或 `--analysis correlate`
- 仅描述：`--analysis describe`

```bash
python /skills/weekly-skill/scripts/analyze.py \
  --data <数据文件> --case /input/case.json \
  --group <分组列> --outcome <结局列> \
  --analysis compare --out /app/output --seed 42
```

脚本会一次性产出 `/app/output/result.json`、`report.md`、`figures/*.png`、`clean_data.csv`、`reproducibility.json`。这些就是交付物。

### 第 3 步：核对与最终化 result.json

1. 读脚本生成的 `/app/output/result.json`，核对关键数字是否与 report.md 一致、量级是否合理（例如 F 值、p 值、效应量方向）。
2. 对照第 0 步读到的 `output_contract`：若 case.json 要求额外的输出字段，把它们补进 result.json（保留脚本已有的全部字段，不要覆盖数值）。
3. 确保 `case_id` 正确填写（来自 case.json）。
4. 用第 0 步确认的单位，把「结果解释」改写成针对本次研究问题的、科研人员能直接判断的一段话（不要照抄模板）。

### 第 4 步：自检（提交前逐项过一遍）

- [ ] 缺失值、异常值、重复记录三项都检查并报告了吗？
- [ ] 正态性、方差齐性检验了吗？方法选择与数据分布/设计匹配吗？
- [ ] 三组及以上用了 ANOVA/Kruskal-Wallis 而不是 t 检验吗？多重比较校正了吗？
- [ ] p 值、效应量、置信区间三者都在吗？方向与单位对吗？
- [ ] 随机种子、包版本、数据哈希记录了吗？他人能复算吗？
- [ ] 无法判断/不确定的地方如实说明了吗？

## 方法选择决策规则（脚本未运行时手工执行也用这套）

### 组间差异检验

| 设计 | 条件 | 主方法 | 效应量 |
|-|-|-|-|
| 两组独立 | n≥30 或正态近似 | Welch t 检验（默认，稳健） | Cohen's d / Hedges' g + 95% CI |
| 两组独立 | 非正态且小样本 | Mann-Whitney U | rank-biserial r 或 Cliff's delta |
| 两组配对 | 差值正态 | 配对 t 检验 | Cohen's d（差值） |
| 两组配对 | 差值非正态 | Wilcoxon 符号秩 | 同上（基于差值） |
| 三组及以上独立 | 正态 + 方差齐 | 单因素 ANOVA + Tukey HSD | η² / ω² |
| 三组及以上独立 | 非正态或方差不齐 | Kruskal-Wallis + Dunn（Holm） | ε² 或 η²_H |

判定口径：Shapiro-Wilk p<0.05 视为偏离正态；Levene(median) p<0.05 视为方差不齐；但 n 充分大时 ANOVA 对轻微违例稳健，主结论仍用 ANOVA 并在解释中注明稳健性对照（Kruskal-Wallis）。

### 关联与预测

| 情形 | 方法 | 效应量 |
|-|-|-|
| 两连续变量，双变量正态 | Pearson r | r 本身 + 95% CI |
| 两连续变量，非正态/单调 | Spearman ρ | ρ 本身 |
| 一个连续结局 × 多个预测变量 | OLS 线性回归 | R²、校正 R²、标准化系数、各系数 95% CI |
| 两分类变量 | 卡方检验（小样本/2×2 用 Fisher） | Cramér's V / 优势比 |

### 图表选择

| 目的 | 图 |
|-|-|
| 比较组间分布 | 箱线图（或箱线图 + 抖动点） |
| 检查正态性 | 直方图 + Q-Q 图 |
| 展示均值与不确定 | 均值 ± 95% CI 误差条图 |
| 展示两连续变量关系 | 散点图 + 回归线 |
| 展示多变量相关结构 | 相关性热图 |

### 数据清洗规则（脚本默认，可复核）

- **缺失值**：计数并报告每列缺失数与缺失比例；关键变量按分析做 listwise 删除并报告删了多少行；**绝不当作 0**；缺失比例过高（>50% 的列或关键变量）时停止并说明，不硬补。
- **重复记录**：检测完整重复行与近似重复；主分析保留全部观测（重复测量可能是合法数据，如混凝土同配方的多次试验），同时给出**去重后的敏感性分析**；若任务明确要求去重，用 `--drop-duplicates` 或在解释中说明去重口径。
- **异常值**：用 IQR(1.5) 规则标记（不自动删除）；报告异常值数量与取值；主分析保留并说明“含/不含异常值结论是否改变”。
- **单位**：以数据字典为准并在每个统计量旁标注；未提供单位时标注 `unit_unknown`，不在解释中臆断。

## 输出契约

每个案例最终在 `/app/output/` 下交付：

- `result.json`：结构化结果，字段包含 `case_id`、`status`（ok/partial/failed）、`inputs`（数据来源、行/列数）、`data_dictionary`、`cleaning`（规则/缺失/重复/异常）、`descriptive_statistics`、`group_descriptives`、`inferential_statistics`、`sensitivity_analysis`、`confidence_intervals`、`interpretation`、`figures`、`reproducibility`、`anomalies`、`uncertainty`、`change_log`；**并合并 case.json 中 `output_contract` 声明的全部字段**。
- `report.md`：面向研究人员的可读报告（清洗、描述统计表、推断统计与效应量、解释、复现信息）。
- `figures/*.png`：图表。
- `clean_data.csv`：清洗后的数据快照。
- `reproducibility.json`：依赖版本、随机种子、数据哈希、脚本哈希。

`status` 规则：全部步骤成功 → `ok`；部分结果可得但有缺失/失败 → `partial` 并写明限制；关键数据不可得 → `failed` 并说明原因。**禁止**编造不存在的软件状态或科学数据。

## 异常与限制的处置

- 样本量不足（组内 n<2）：不跑检验，`status=insufficient_data`，说明需要的最小样本。
- 组内方差为 0 或某列恒定：说明该组/该列无变异，不能用于方差类检验。
- 缺失比例过高：说明并停止，不硬补。
- 字段单位不明：标注 `unit_unknown`，不臆断。
- 数据库连接失败 / 查询失败：在 result.json 的 `anomalies` 里如实记录错误，不掩盖。
- 假设不成立（非正态/方差不齐）：改用稳健或非参数方法，并保留参数方法作为对照说明。
- 多重比较：Holm（主）、Bonferroni 与 Tukey HSD 一并报告。

## 脚本说明

`scripts/analyze.py` 是自包含分析引擎（仅依赖 numpy/pandas/scipy/matplotlib，sqlite3 为标准库，seaborn 可选）。脚本路径在 Skill 目录下 `scripts/analyze.py`；评测环境通常装在 `/skills/weekly-skill/scripts/analyze.py`。完整参数：

```
--data FILE       CSV/TSV/Excel/JSON
--db FILE         SQLite 数据库
--table NAME      SQLite 表名（多表时指定）
--case FILE       case.json（读取 case_id 与数据字典）
--group COL       分组列（缺省自动检测）
--outcome COL     结局/因变量列
--analysis auto|describe|compare|correlate|regress
--mode run|inspect
--out DIR         输出目录
--seed INT        随机种子（默认 42）
--drop-duplicates 主分析去重（默认不去重，仅报告+敏感性分析）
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
- 复现：固定 `seed=42`，Bootstrap 使用 `numpy.random.default_rng(seed)`，结果含数据与脚本 SHA-256
- 适用边界与失败处理见上文；新增数据时先跑 `--mode inspect` 核对字段口径再分析
