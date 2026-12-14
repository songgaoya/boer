# Annotation and caption rules

## Axis annotation

- Every axis: variable name **and unit**, e.g. `Age (days)`, `Strength (MPa)`, `log10(concentration)`.
- Ticks: enough to read values; use a clear numeric format; do not let default ticks produce meaningless precision.
- If a variable is transformed, the axis label must say the transform (`log10`, `sqrt`, `z-score`), never present transformed values as raw.

## Legend and series identification

- Every color, line style, and marker maps to exactly one data meaning.
- Prefer direct labels (text near the line/point) when there are ≤4 series; use a legend otherwise.
- Legend order should follow the data order or a stated ordering (e.g. sorted by value); do not reorder without reason.

## Error bars (state the definition, always)

- Use exactly one of: **SD**, **SEM**, **95% CI** (or another stated interval). Write which one in the caption and, when useful, near the bars.
- Keep the same measure across panels that are compared.
- SD: spread of the sample. SEM: precision of the mean estimate (SEM = SD/√n; shrinks with n, so it is not a data-spread descriptor). 95% CI: interval for the mean estimate; for small n use the t-distribution.
- If no error bar is shown for raw data, show the raw points (jittered) so spread is visible.

## Significance markers

- Only add `*`/`**`/`ns` after actually running a test.
- State the test (e.g. two-sided Welch's t-test, Mann–Whitney U, one-way ANOVA + Tukey HSD) and the alpha level.
- For ≥3 pairwise comparisons, apply a correction (Tukey, Bonferroni, Holm) and say so.
- Convention: `* p<0.05`, `** p<0.01`, `*** p<0.001`, `ns` = not significant. Put the convention in the caption.

## Sample size and method

- State n (per group when grouped) in the caption or on the panel.
- State the statistical method and the software/package used.

## Panel labels and order

- Multi-panel: `a`, `b`, `c`, … in reading order (left-to-right, top-to-bottom). Reference them in the caption.

## Caption template (standalone)

A caption must be understandable without the main text. Fill every applicable item:

> **Figure X. [What is plotted].** (a) [panel content]; (b) [panel content]. n = [total / per group]. Values are [mean ± SD / mean ± 95% CI / raw points], computed from [source table, columns]. [Test name] with [alpha / correction]; significance: `* p<0.05, ** p<0.01, *** p<0.001`. Color/scale range: [variable] from [min] to [max] ([unit]). Axis [name] is [linear/log10-transformed]. Source: [file/table].

Example (illustrative only — replace with real values):

> **Figure 1. Compressive strength versus age by mixture class.** Points are individual specimens (n = 1030); lines are LOESS fits with 95% CI. Strength axis is linear (MPa). Spearman ρ = … (p = …). Source: concrete.db, table `concrete`, columns `age_days` and `strength_MPa`.
