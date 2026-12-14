# Chart selection matrix and anti-patterns

Choose the figure by crossing the **data structure** with the **analysis goal**. State the chosen type and why in the run log; state rejected types and why in `change_log` when a non-obvious choice is made.

## Data structure types

- **1C continuous**: one quantitative variable.
- **1C categorical**: one categorical variable with counts.
- **2C (x ordered, y continuous)**: time series or dose/ordered x.
- **2C (x, y continuous)**: association/correlation.
- **many continuous**: correlation structure across several numeric columns.
- **grouped (categorical × continuous)**: compare a continuous variable across ≥2 groups.

## Decision matrix

| Data structure | Analysis goal | Recommended | Acceptable alternative | Avoid |
|---|---|---|---|---|
| 1C continuous | distribution | histogram + density curve | box plot; violin | bar chart; pie |
| 1C categorical | composition / count | bar chart ordered by value | dot plot | pie (>4 categories); donut |
| 2C ordered x, continuous y | trend | line chart with points | step line | grouped/parallel bars |
| 2C continuous | association | scatter + fitted line + CI band | scatter with color for 3rd var | pie; bar |
| many continuous | correlation structure | correlation heatmap (annotated) | scatter matrix | rainbow heatmap; bar grid |
| grouped cat × continuous | group comparison | box/violin + jittered points | mean±CI bar | pie; 3D bar |
| 2 categorical × 1 continuous | grouped comparison | grouped box/violin | faceted bar with error | stacked bar for means |

## Anti-patterns (each changes the conclusion)

1. **Pie for comparison or >4 slices.** Angles are read poorly; small differences are invisible. Use an ordered bar or dot plot. Pie is acceptable only for a whole-part story with ≤4 slices and no tiny slices.
2. **Bar chart for a time series.** Bars imply discrete categories and hide the order; use a line chart and connect points in true order.
3. **Truncated y-axis baseline.** Magnifies differences and breaks the length-encoding metaphor. If a break is unavoidable, draw an explicit axis break and state it in the caption. Prefer log scale or small multiples instead.
4. **Log axis treated as linear.** A log axis changes the perceived relationship; label it `log10(x)`/`log10(y)` and state the transform in the caption.
5. **Area/angle encoding a magnitude.** Prefer length/position. Area (bubble size) should scale by radius ∝ √value or area ∝ value, and be stated.
6. **Dual y-axis.** Only as a last resort, with clearly different line styles/markers, both axes labeled with units, and an explicit note that the two scales are independent.
7. **Rainbow/`jet` colormap.** Non-monotonic lightness hides structure and fails grayscale; use `viridis`/`inferno`/`cividis`.

## Choosing error-bar encodings by goal

- Comparing **groups' central tendency** → mean ± 95% CI (or mean ± SD when showing spread).
- Showing **spread of the raw sample** → SD, or box/violin of raw points.
- SEM is a precision measure of the mean estimate, not a description of the data; if used, label it explicitly and state n.

## Panel layout

- Multiple panels: label `a`, `b`, `c` in reading order; share axes when scales match; state shared vs independent scales in the caption.
- More than ~8 groups/conditions: use facets (small multiples) or aggregate the tail into "Other"; never force all colors into one panel.
