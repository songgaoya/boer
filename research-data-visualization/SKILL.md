---
name: scientific-data-visualization
description: Turn raw scientific and experimental data (CSV, TSV, Excel, SQLite tables) into publication-grade, reproducible figures with code and captions. Use whenever a task requires inspecting a data dictionary, cleaning data, running statistical checks, choosing a chart type, encoding, annotating, and exporting data-driven figures for a report or journal (e.g. "科研数据可视化", "plot", "figure", "chart", "可视化", "绘图"). Do not use for non-data illustration, image beautification, photo editing, or text-only statistics with no figure deliverable.
---

# Scientific Data Visualization

Turn raw tabular scientific data into figures that can be independently reproduced and audited. A figure is correct only if every visual element (position, length, color, error bar, significance marker, axis tick, unit) maps one-to-one to the source data, and the whole chain from raw table to exported file can be re-run by another person.

## When to apply

Apply when the case asks for any of: data cleaning + statistics + visualization, chart/figure production, "科研数据可视化", "plot/figure/chart", or asks the agent to "make a publication figure". Do **not** apply to non-data illustration, photo retouching, or pure prose.

## Non-negotiable workflow (follow in order; never skip a step)

1. Read the input contract first (`/input/case.json` and `task.md`): locate data files, the data dictionary, units, constraints, and the exact `output_contract` field names.
2. Load and profile the data (shape, dtypes, missing, duplicates, value ranges, category counts, units).
3. Clean data with explicit, recorded rules (missing ≠ below-detection-limit ≠ true 0; never silently impute or drop).
4. Run statistical checks (normality, variance, sample size) and state which test and error-bar measure you use.
5. Choose the chart type from the decision matrix (data type × analysis goal).
6. Encode using accurate channels (position > length > angle/area/color).
7. Annotate (axis label + unit, legend, error-bar definition, significance, sample size, panel labels).
8. Style for readability at final printed size.
9. Export at publication spec (vector PDF/SVG + ≥300 dpi PNG; embedded fonts).
10. Verify every visual element against the source data and the caption against computed numbers.
11. Write `result.json` with every `output_contract` field plus `case_id`, the plotting/analysis code, cleaned tables, captions, and an honest log.

Work under `/app/work`; put final, editable artifacts under `/app/output`. Never fabricate data, tool outputs, or scores. Report what you cannot verify.

## Step 1 — Read the contract

- Read `/input/case.json` and `task.md` completely. Do not trust labels or titles; read the actual files and data.
- Identify: input file paths, table names, column meanings and units, the analysis question, and the list of required output fields (usually under `output_contract`).
- If a data dictionary or `resources.yaml` exists, read it before touching data.
- If the contract is missing or ambiguous, record that and infer the minimal safe contract (see Step 11), then proceed.

## Step 2 — Locate and profile the data

Locate the actual data before assuming anything from labels:
- **SQLite** (`.db`/`.sqlite`): list tables (`SELECT name FROM sqlite_master WHERE type='table'`), inspect schema (`PRAGMA table_info(t)`), then read with `pandas.read_sql_query("SELECT … FROM t", conn)`.
- **CSV/TSV/Excel**: read with `pandas.read_csv`/`read_excel`; note the delimiter, encoding, and whether the table is wide or long format.
- **PDF** (a paper or report): extract the actual text/tables with `pdftotext`/`pdftoppm` or `camelot`/`pdfplumber` if available, and read the extracted content — never reconstruct data from a filename or a label.

Before any figure, print and record: number of rows/columns, column names, dtypes, per-column missing counts, distinct values (for categorical), min/median/max (for numeric), and obvious sentinels (`-999`, `999`, empty strings, `"NA"`, `"未检出"`, `"<LOD"`).

## Step 3 — Cleaning (see `references/data-cleaning-and-stats.md`)

- Treat missing, below-detection-limit, and true zero as different categories; record each.
- Do not impute without a stated rule and reason; prefer explicit flags over silent mean/median fill.
- Outliers: flag, never silently drop; decide keep/winsorize/drop with a physical or distributional reason and record the before/after counts.
- Duplicates: deduplicate on true keys (sample id, timestamp, subject id), not only on identical full rows.
- Units/types: convert explicitly, keep a mapping, never silently drop precision.

## Step 4 — Statistical checks (see `references/data-cleaning-and-stats.md`)

- State sample size n; if n < 5 per group, report the limitation and avoid hypothesis tests/CI.
- Test normality (Shapiro–Wilk) and variance homogeneity (Levene) before choosing parametric vs non-parametric.
- Define every error bar as **standard deviation (SD)**, **standard error (SEM)**, or **95% confidence interval (CI)** and state it in the caption. Prefer SD or 95% CI for group comparison; do not use SEM as if it were spread.
- Log-transform only when justified (multiplicative effects, heavy positive skew); label the axis as `log10(x)` and say so in the caption.

## Step 5 — Chart selection (full matrix in `references/chart-selection.md`)

Quick rules:
- **Distribution of one continuous variable** → histogram + density, or box/violin; not a bar chart.
- **Compare one continuous variable across unordered categories** → box/violin + jittered points, or ordered bar with error bars; not a pie chart.
- **Trend over time/ordered x** → line chart with points (connect where order matters); not grouped bars.
- **Two continuous variables (association)** → scatter + fitted line + CI band, with r or R² reported; not a pie or bar.
- **Many continuous variables (correlation structure)** → correlation heatmap or scatter matrix.
- **Composition of a whole** → stacked bar or 100% stacked bar for ≤6 categories; pie only for ≤4 categories and no small slices; never pie for multi-category comparison.
- **Grouped comparison (1 categorical × 1 continuous, ≥2 groups)** → box/violin, or mean±CI bar; keep the same error measure across groups.

Anti-patterns to avoid (they change the reader's conclusion):
- Pie/donut for >4 categories or for comparing magnitudes.
- Bar chart for a time series.
- Truncated y-axis baseline (if unavoidable, mark the break explicitly and state it).
- Log axis drawn or interpreted as linear.
- Area or angle to encode a quantity that position/length can encode.
- Dual y-axis unless necessary, justified, and clearly labeled.

## Step 6 — Encoding (see `references/encoding-and-color.md`)

- Accuracy order: position > length > angle > area > color intensity > color hue.
- Quantitative values → length/position, never area, angle, or hue alone.
- Categorical (≤8 levels) → colorblind-safe palette (Okabe–Ito); do not rely on color alone — add shape/line style or direct labels.
- Continuous → perceptually uniform colormap (`viridis`, `inferno`, `cividis`); **never** `jet`/rainbow.
- Every figure must remain distinguishable in grayscale print.
- Many categories (>8) → small multiples (facets), or aggregate the tail into "Other", or rank; do not cram 20 colors into one panel.
- Different magnitudes → normalize, log-transform, or separate panels; do not mislead with an unlabeled secondary axis.

## Step 7 — Annotation & caption (see `references/annotation-and-caption.md`)

Every figure must have:
- Axis labels with units, e.g. `Compressive strength (MPa)`.
- A legend or direct labels mapping every series/color to its data meaning.
- Error bars with their definition stated (SD/SEM/95% CI) and the same measure used across panels.
- Significance markers only when backed by a real test; state the test, p-value convention, and correction for multiple comparisons.
- Sample size n and the statistical method in the caption.
- Panel labels (a, b, c, …) in reading order.

A caption must be readable standalone: what is plotted, n, groups, error-bar meaning, test, significance convention.

## Step 8 — Style & readability

- Base font ≥ 8 pt at final size; after scaling to a single column, no text smaller than 7 pt.
- Line width ≥ 0.5 pt; light gridlines only; no 3D, no chartjunk, no unnecessary borders.
- Colors must survive grayscale and common color-vision deficiencies (see references).
- Keep the aspect ratio honest; do not stretch axes to exaggerate slope or spread.

## Step 9 — Publication export (see `references/export-and-readability.md`)

Export two classes and keep both:
1. **Vector**: PDF with embedded fonts (`pdf.fonttype=42`) and/or SVG.
2. **Raster**: PNG at ≥300 dpi (≥600 dpi for line-only art).

Set Matplotlib so the figure is the target size at export time:
```python
import matplotlib
matplotlib.rcParams.update({
    "font.size": 9, "font.family": "sans-serif",
    "axes.linewidth": 0.6, "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "lines.linewidth": 1.2,
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "svg.fonttype": "none",
})
# single column ~89 mm (3.5 in); double column ~183 mm (7.2 in)
fig, ax = plt.subplots(figsize=(3.5, 2.6), dpi=100)
...
fig.savefig("figure.pdf", bbox_inches="tight")
fig.savefig("figure.png", dpi=300, bbox_inches="tight")
```
- Check fonts with `fc-list`; for Chinese labels prefer a CJK font (e.g. Noto Sans CJK SC) if present, otherwise use English labels and note the fallback.
- Verify the export: file exists, non-zero size, expected dimensions and dpi, and fonts embedded (inspect the PDF for `FontFile`/`Type1`/`TrueType` embedding).

## Step 10 — Verify before finalizing (run this checklist on every figure)

1. Every axis has a label and unit.
2. Legend/series/labels map exactly to the data columns used.
3. Error bars are defined and consistently measured.
4. Significance markers correspond to an actual computed test.
5. Caption states n, test, error-bar meaning, and significance convention.
6. Color scale and legend range match the data range.
7. Numbers quoted in the caption equal the computed values.
8. The figure is legible at single-column width.
9. The figure is grayscale- and colorblind-distinguishable.
10. Exports have correct format, size, and dpi, with fonts embedded.
11. The saved script re-runs to the same figure.
12. `result.json` is valid JSON with every contract field and `case_id`.

## Step 11 — Outputs and `result.json`

Produce under `/app/output`:
- `result.json` (required; see schema below).
- `figures/` with one vector + one raster per figure.
- `code/` with the analysis and plotting scripts that reproduce the figures.
- `data/` with cleaned tables (CSV) and a `cleaning_rules.md` mapping of every change (what, why, before→after counts).
- `captions.md` with a standalone caption per figure.
- `run.log` with versions, seed, timestamps, warnings, and any failures.

`result.json` must include `case_id` (from `case.json`) and **every field named in the case's `output_contract`**, using the exact field names given. When the contract is absent or ambiguous, use this minimal safe schema and clearly mark inferred fields:

```json
{
  "case_id": "from case.json",
  "input_id": "identifier of the input dataset/table",
  "status": "success | partial | failed",
  "main_result": { "summary": "…", "key_values": {}, "figures": ["figures/f1.png", "…"] },
  "evidence": [ { "claim": "…", "source": "file/table/column/rows" } ],
  "uncertainty": ["limitations and caveats"],
  "change_log": [ { "action": "…", "reason": "…", "before": "…", "after": "…" } ],
  "artifacts": [ "figures/…", "code/…", "data/…", "captions.md", "run.log" ]
}
```

Rules:
- Valid JSON only; replace `NaN`/`Inf` with `null` or `"NA"`.
- Every reported number must be traceable to a source location in `evidence`.
- A partial result must state its limits; a failed step must be recorded, not hidden.

## Honest status and exceptions

- Missing values, outliers, duplicated rows: report counts and handling; never silently fix.
- Insufficient sample, too many categories, failed query, missing font, or permission error: state the limitation and continue with what is safe, marking `status: "partial"`.
- If a step cannot be completed, say so explicitly; do not fabricate software state or scientific data.

## Tabular dataset quick guidance (applies to typical fixed cases)

- Read the schema from the SQLite/CSV itself (`PRAGMA table_info`, `df.dtypes`, head/tail), not from labels.
- **Regression table (one continuous target, several numeric predictors)** → profile distributions, correlation heatmap of all numeric columns, scatter of each predictor vs target with fitted line; watch for non-linearity and outliers; report R²/r and n.
- **Classification table (a few continuous features + one categorical label, small n)** → group summary statistics (mean±SD per group), box/violin per feature per group with jittered points, and a scatter matrix colored by group; avoid p-values on tiny groups.
- **Multivariate table with a class label** → same as classification; consider a correlation heatmap and per-group distributions.
- Always name the exact columns in every figure and caption; never hard-code numbers from memory — read them from the data.

## Usage

The evaluator loads this `SKILL.md` and its `references/` as the working instructions. When a step needs detail, read the corresponding reference file:
- chart type and anti-patterns → `references/chart-selection.md`
- encoding, palettes, grayscale → `references/encoding-and-color.md`
- annotations and caption template → `references/annotation-and-caption.md`
- export specs and font handling → `references/export-and-readability.md`
- cleaning, missing/anomaly rules, statistical tests → `references/data-cleaning-and-stats.md`

### Minimal invocation example

Input: a CSV/table with a continuous target and a categorical group column, and the task "produce a publication figure comparing the target across groups."

Expected outputs (illustrative, marked as example — do not copy numbers):
- `result.json` with `case_id`, `status`, `main_result` (group means/SD, n, chosen test, figure list), `evidence`, `change_log`, `artifacts`.
- `figures/group_comparison.pdf` + `.png` (300 dpi): box/violin + jittered points, axis "… (unit)", caption stating n, SD or 95% CI, and the test used.
- `code/plot.py` that reproduces the figure, `data/cleaned.csv`, `captions.md`, `run.log`.
