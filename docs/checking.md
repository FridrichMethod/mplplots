# Checking a figure

`mplplots.check` turns the mechanical rules of the
[style guide](../src/mplplots/data/skills/mplplots/references/style-guide.md) into code.
`check_figure(fig)` returns a list of `Issue(rule, severity, message)`, reading the expected values
(text sizes and weights, font list, spine width, hidden spines, legend frame, minus sign) from the
style file, so it follows the style instead of restating it. `assert_figure(fig)` raises
`StyleError` listing every error, or emits one `StyleWarning` per warning if there is no error;
`warnings_as_errors=True` fails on warnings too.

```python
import numpy as np

import mplplots as mpp

mpp.use()
fig, (ax,) = mpp.grid_inches(width=2.0, height=1.5)
mpp.box_axes(ax)
ax.plot(np.arange(10), np.arange(10) ** 0.5, color="#4f9d58", linewidth=1.2)
mpp.auto_ticks(ax, left=0, bottom=0)  # each axis starts and ends on a major tick

for issue in mpp.check_figure(fig):
    print(issue.rule, issue.severity, issue.message)
# A boxed panel is a requested exception, so its top and right spines are not an issue.
mpp.assert_figure(fig, ignore={"open-spines"})
```

Both take `style=` to check against another packaged style (`"Personal"` by default), `ignore=`
to skip rule ids, `allow_font_sizes=` for sizes accepted besides the style's text sizes, and
`allow_font_weights=` for weights accepted besides the style's weights, such as a bold callout in
the Personal style. Pass any of the three only with the reason in a comment. They inspect only
drawn artists and handle polar and 3D axes, colorbars, twin axes, and log scales.
`mplplots.RULES` maps each rule id to a one-line description.

Matplotlib looks its fonts up when it draws, so check and save a figure made in a
`with mpp.context():` block inside that block. After it, the text renders in the font of other
settings, which `font-fallback` reports.

## Text sizes and weights

The style's text sizes are the sizes it sets for each kind of text: `font.size`,
`axes.labelsize`, `axes.titlesize`, `xtick.labelsize`, `ytick.labelsize`, `legend.fontsize`,
`legend.title_fontsize`, `figure.titlesize`, and `figure.labelsize`, with a relative size such as
`"large"` taken against `font.size`. Its weights are those of `font.weight`, `axes.labelweight`,
`axes.titleweight`, `figure.titleweight`, and `figure.labelweight`. A key that the style leaves
out counts with Matplotlib's default, which is what text gets when the style is applied over
Matplotlib's defaults. So the Personal style accepts 8 pt regular text only, and the
GraphPadPrism style bold text at 11, 12, or 14 pt.

## Rules

| Rule id | Severity | Reports |
| --- | --- | --- |
| `font-size` | error | Text whose size is neither one of the style's text sizes nor in `allow_font_sizes` |
| `font-weight` | error | Text whose weight is neither one of the style's weights nor in `allow_font_weights` |
| `font-family` | error | Text that resolves to a font outside the style's `font.sans-serif` list, or math text with a letter that the style's font lacks, such as `$\phi$` in Arial, which Matplotlib takes from Computer Modern or STIX; write a form of the letter that the font has, such as `$\varphi$`. Symbols and operators taken from those fonts are not reported, and math set by TeX is not checked |
| `font-fallback` | warning | Text that renders in a fallback, because the style's first-choice font is not installed or the style is not applied when the figure is checked (once per figure) |
| `script-glyph` | error | Text with a precomposed superscript or subscript character, such as U+00B2; write `$^2$` |
| `missing-glyph` | error | Text with a character that its font lacks, such as U+2011 or U+221D in Arial, which Matplotlib draws as a box or, in a line with math text, as a currency sign; write a symbol as math text, such as `$\propto$`, or use another character. Text set by TeX is not checked |
| `unicode-minus` | warning | Text with the Unicode minus sign (U+2212) when the style uses the ASCII hyphen-minus |
| `spine-width` | error | A visible spine whose width differs from the style's `axes.linewidth`, or a colorbar outline whose width differs from the minor tick width |
| `open-spines` | warning | A visible top or right spine where the style hides it |
| `legend-frame` | error | A legend with a frame when the style has none |
| `rasterized-text` | warning | Text marked for rasterization or drawn inside a rasterized axis, panel, legend or figure. See [keeping labels sharp](saving.md#keeping-labels-sharp). |
| `axis-ends` | warning | An axis of numbers, other than a colorbar's, that starts or ends between major ticks; an axis whose tick labels are names is not checked. Hide the labels of an axis of items with `tick_params` (`labelleft=False`), not with an empty list of labels, which leaves an axis of numbers |
| `layout-engine` | error | A figure with a layout engine (tight or constrained) |
| `round-inches` | warning | A figure size, or an axes position or size, off the 0.05 in grid; a secondary axis takes its place from its parent and is not checked |
| `off-canvas` | error | Text or a legend that extends beyond the canvas, which an uncropped file cuts off |
| `text-overlap` | warning | Texts whose drawn boxes overlap each other, and upright tick labels on one line less than 1 pt apart (labels of one character may touch); a text at an angle other than a multiple of 90 degrees is not compared |
| `panel-letter` | warning | Text other than a tick label that is a single letter, such as `a`, `B`, or `(c)`; a text or annotation placed at a point in data coordinates names that point and is not reported |
| `default-color` | warning | A line, patch, collection, text box, or annotation arrow in one of Matplotlib's ten default-cycle colors, or a legend key in one that no plotted mark has, such as a proxy made without a color (once per legend). Color-mapped marks and legend keys in the colors of their maps are not reported |

## What to review by eye

Check the PNG at the intended print width for crowded labels, clipped marks, legends over
data and series that merge in grayscale. In the SVG or PDF, zoom in where labels sit next
to dense data. A label drawn inside an input image is already pixels when Matplotlib sees it.
Finally, compare the axes, units, group order and interval definitions with the source.
