# Visual encoding and color rules

## Encoding accuracy (best → worst)

1. **Position** along a common scale (most accurate).
2. **Length** (bar height/length).
3. **Angle/slope**.
4. **Area** (bubble area — read as √).
5. **Color intensity** (lightness/opacity).
6. **Color hue** (least accurate for magnitude).

Use position or length for quantitative comparison. Reserve hue for categorical identity, not magnitude. When using area, scale bubble **radius** by `sqrt(value)` so **area ∝ value**, and state it in the caption.

## Categorical palettes (colorblind-safe, grayscale-distinguishable)

Use Okabe–Ito (8 colors). Hex values:

| # | Name | Hex | Grayscale-ok |
|---|---|---|---|
| 1 | black | `#000000` | yes |
| 2 | orange | `#E69F00` | yes |
| 3 | sky blue | `#56B4E9` | yes |
| 4 | bluish green | `#009E73` | yes |
| 5 | yellow | `#F0E442` | borderline |
| 6 | blue | `#0072B2` | yes |
| 7 | vermillion | `#D55E00` | yes |
| 8 | reddish purple | `#CC79A7` | yes |

Prefer the first 6. Avoid red/green as the only distinction. For ≤8 categories use these in order; for >8 categories use facets or group the tail rather than adding more hues.

```python
OKABE_ITO = ["#000000", "#E69F00", "#56B4E9", "#009E73",
             "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
```

## Continuous colormaps

- Perceptually uniform: `viridis`, `inferno`, `cividis`, `magma`, `plasma`.
- Diverging (around a meaningful zero/center): `RdBu_r`, `PiYG`, `coolwarm` (prefer `RdBu_r`/`BrBG` for colorblind).
- **Never** `jet`/rainbow: non-monotonic lightness misleads.
- Always show a colorbar with the mapped variable name and unit, and set its limits to the actual data range (do not let one extreme squeeze the rest).

## Grayscale and color-vision check

- Rule of thumb: convert the figure to grayscale (`colors.gray`) and confirm every series/region is still distinguishable.
- Add shape, line style, or direct labels so identity does not depend on hue alone.
- Do not encode a comparison solely as red vs green.

## Handling scale and categories

- **Large magnitude differences**: log-transform (label `log10`) or use separate panels; do not compress with a broken axis without marking it.
- **Many categories**: small multiples, rank by value, or "Other" for the tail; never 20 hues in one panel.
- **Mixed units**: put different units on different panels; a secondary axis is a last resort and must be labeled.
