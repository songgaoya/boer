# Publication export and readability

## Sizes

- **Single column**: ~89 mm (3.5 in) wide; height 2–3 in typical.
- **Double column**: ~183 mm (7.2 in).
- Set the figure size at creation time (`figsize`), do not rely on post-hoc resizing; then export at the target dpi.
- After export, verify the actual pixel dimensions and dpi (e.g. with PIL: `Image.open(p).info['dpi']`, `size`).

## Matplotlib baseline rcParams

```python
import matplotlib
matplotlib.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 9,
    "axes.titlesize": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "lines.linewidth": 1.2,
    "lines.markersize": 4,
    "figure.dpi": 100,
    "savefig.dpi": 300,
    "pdf.fonttype": 42,   # TrueType embedded, not Type 3
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})
```

## Export every figure twice

1. Vector: `fig.savefig("f1.pdf", bbox_inches="tight")` and/or `"f1.svg"`.
2. Raster: `fig.savefig("f1.png", dpi=300, bbox_inches="tight")` (use 600 dpi for line-only art).

## Fonts and Chinese/special characters

- Check availability first: `fc-list :lang=zh | head` or `fc-list | grep -i noto`.
- If CJK is needed and available, set `font.family` to a CJK family (e.g. `Noto Sans CJK SC`) **and** rebuild the font cache or pass the family by name; test with a minimal Chinese string.
- If no CJK font is available, use English labels and note the fallback in `run.log`/`result.json` — do not ship tofu boxes (□□□).
- Ensure fonts are embedded in PDF: save with `pdf.fonttype=42`; inspect with `pdffonts f1.pdf` and confirm every font shows `emb` (embedded), no `Type 3`.

## Readability checks

- **Minimum size**: after the figure is at final size, no text below 7 pt; prefer 8–9 pt.
- **Line weight**: hairlines below 0.5 pt disappear in print; use ≥0.5 pt.
- **Gridlines**: light (e.g. `#cccccc`, linewidth 0.4) or none; no heavy box around the plot.
- **No 3D, no decorative elements**: remove chartjunk (backgrounds, shadows, extra borders).
- **Aspect ratio**: keep 1:1 for scatter where scale is meaningful; otherwise choose a ratio that does not exaggerate trends.

## Verification after export

```python
from PIL import Image
im = Image.open("f1.png")
print(im.size, im.info.get("dpi"))          # expect e.g. (1050, 780) at 300 dpi
import os
print(os.path.getsize("f1.pdf") > 0)
```
Run `pdffonts f1.pdf` and confirm fonts are embedded. Open the PDF to confirm no missing glyphs and no overflow (`bbox_inches="tight"` should have removed excess whitespace).
