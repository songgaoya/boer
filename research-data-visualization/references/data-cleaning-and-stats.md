# Data cleaning and statistical checks

## Read the data dictionary first

- Column meaning, unit, allowed ranges, and sentinel conventions come from `case.json`, `task.md`, or `resources.yaml` — not from guessing.
- Read the actual schema: `PRAGMA table_info(t)` for SQLite; `df.dtypes`, `df.head()`, `df.describe(include="all")` for tables.

## Missing values (do not collapse distinct cases)

| Source | Typical encoding | Correct handling |
|---|---|---|
| Truly missing / not recorded | empty, `NA`, `NaN`, `None` | count per column; impute only with a stated rule + reason, or keep as missing and report |
| Below detection limit | `-999`, `<LOD`, `ND`, `未检出`, `低于检出限` | keep as censored (≤LOD), never treat as 0 or mean-fill |
| True zero | `0`, `0.0` | keep as 0; do not confuse with missing |
| Code sentinel | `-999`, `999`, `-1` | map to missing/`null` only if the dictionary says so; record the mapping |

Rules:
- Report per-column missing counts before and after handling.
- Imputation is a modeling choice: state the method (mean/median/MICE/last-observation-carried-forward) and the reason. Prefer flagging over silent filling.
- Do not drop rows/columns silently; record how many and why.

## Outliers

- Detect with physical limits (dictionary ranges) first, then distribution (IQR, z-score, robust MAD).
- Never drop silently: keep, winsorize, or drop with an explicit physical/measurement reason and record before/after counts.
- Distinguish a real high value (keep) from a recording error (correct or drop).

## Duplicates

- Deduplicate on true keys (sample id, timestamp, subject id), not only on identical full rows.
- Handle near-duplicates: case, whitespace, and unit-string differences in key columns.
- Record which row is kept and the key used.

## Types and units

- Parse dates with an explicit format/timezone; do not cast to free text.
- Convert units explicitly and keep a mapping; do not silently drop precision (keep enough significant digits).
- Normalize categorical labels (strip, case, synonyms) and record the mapping.

## Statistical checks before choosing a test

1. **Sample size**: report n per group. n < 5 → describe with median/IQR and raw points; avoid t-tests/ANOVA/CI claims.
2. **Normality**: Shapiro–Wilk (n < 5000); inspect histogram/Q–Q. If violated, use a non-parametric test (Mann–Whitney U, Kruskal–Wallis) or a stated transformation.
3. **Variance homogeneity**: Levene (or Bartlett for normal data). If unequal variances, use Welch's t-test instead of Student's t.
4. **Multiple comparisons**: for ≥3 groups use ANOVA + Tukey HSD (or Kruskal–Wallis + Dunn with correction) and apply the correction.

## Recommended tests (state the exact name and alpha)

| Comparison | Parametric | Non-parametric |
|---|---|---|
| 2 independent groups | Welch's t-test (preferred) | Mann–Whitney U |
| 2 paired groups | paired t-test | Wilcoxon signed-rank |
| ≥3 independent groups | one-way ANOVA + Tukey HSD | Kruskal–Wallis + Dunn (corrected) |
| association of 2 continuous | Pearson r (normal) | Spearman ρ |

Report the test statistic, degrees of freedom (if applicable), p-value, and n. Use a fixed random seed for any stochastic procedure (`np.random.seed(42)` / `random_state=42`) and record it.

## Logging every change

Keep a `change_log` entry per action: `{action, reason, before, after}` with counts or example rows. This is what makes the result auditable and is required in `result.json`.
