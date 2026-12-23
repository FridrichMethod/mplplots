# Colors

Choose a [color pair](#color-pairs) for each group readers need to follow across panels.
Use a [colormap](#sampling-any-colormap) for a measured value. The
[palette catalog](#color-palettes) provides individual swatches for either purpose.

## Color pairs

Personal figures use a light, flat fill and a stronger edge on white. In this chart each
row uses the same two colors. Compare the opaque bar with the translucent band and dots.

<img src="../examples/assets/color_pairs.svg" alt="Sky blue, teal, apricot, coral, rose and lavender. Each row shows fill and edge hex codes, a line with a shaded band, scatter points and bars." width="700">

[Color definitions](../examples/scripts/_common.py) &middot;
[Drawing code](../examples/scripts/palettes_demo.py) &middot;
[SVG](../examples/assets/color_pairs.svg) &middot; [PDF](../examples/assets/color_pairs.pdf)

The six pairs are starting points. `mpp.use()` applies the typography and axes settings
and leaves the color cycle alone. Keep a project's established colors for named conditions.
For a new project, pick the pairs you need and give them role names in one palette module.

```python
import mplplots as mpp

REFERENCE = mpp.ColorPair(fill="#cccccc", edge="#7a7a7a")
TREATED = mpp.ColorPair(fill="#bce4f9", edge="#3b7eb8")
RECOVERY = mpp.ColorPair(fill="#f9d6af", edge="#c4782e")
PALETTE = {"reference": REFERENCE, "treated": TREATED, "recovery": RECOVERY}

fill, edge = TREATED  # a ColorPair unpacks as fill, edge
assert mpp.check_palette(PALETTE) == []  # put this in the project's tests
```

### Adjust the layer that needs it

| In the rendered figure | Try first |
| --- | --- |
| A large area dominates the panel | Lighten its fill and keep the outline distinct. Remove decorative shading. |
| Groups look gray or hard to tell apart | Separate the hues. Check them against white at the actual opacity of the marks. |
| The fill works but the curve disappears | Darken the edge alone. For overlapping lines, add dashes, markers or direct labels. |
| The figure reads well in color but loses meaning in grayscale | Use a second cue consistently across panels and in the legend. |

Compare color revisions on the same data at the final size. The [cell fates](gallery.md#cell-fates)
example repeats each fate's color across the embedding, ribbons and profiles. In
[transient absorption](gallery.md#transient-absorption), marker shapes identify species while
a separate scale with a white midpoint shows positive and negative values.

### Lightness and contrast

- `lighten(color, amount=0.4)` and `darken(color, amount=0.3)` multiply HLS lightness by
  `1 + amount` or `1 - amount` and return a lowercase `#rrggbb`. Small adjustments help
  keep an already pale fill from turning white.
- `relative_luminance(color)` returns the WCAG relative luminance.
  `contrast_ratio(color, background="white", *, alpha=1.0)` measures contrast after drawing
  the color at the given opacity over the background.
- `check_palette(palette, *, min_edge_contrast=3.0, alpha=LINE_ALPHA, floors=None)` reports
  repeated edges, edges as light as or lighter than their fills, and edges below the contrast
  floor on white. An empty list means those checks passed. Inspect hue, overlap and legibility
  in the actual plot. Reserve `floors` for a documented exception such as a required yellow
  outline with its own marker shape.

### Alpha and line constants

| Constant | Value | Use |
| --- | --- | --- |
| `SCATTER_ALPHA` | `0.6` | Scatter dots |
| `BAND_ALPHA` | `0.5` | Mean +/- SEM bands, confidence bands and the fill of `plot_distribution` |
| `LINE_ALPHA` | `0.95` | Curves |
| `REFERENCE_LINE` | `{"color": "0.55", "linestyle": "--", "linewidth": 0.8}` | Reference and threshold lines: `ax.axhline(1.0, **mpp.REFERENCE_LINE)` |
| `SECONDARY_LINESTYLE` | `(0, (4, 2))` | The dash pattern of a second variable within one hue |

## Color palettes

`mplplots.palettes` provides 25 hand-picked palettes of 11 colors each, and six single-hue families
sampled from Matplotlib colormaps. Every palette is a plain tuple of hex strings. You can index or
slice it and pass it anywhere Matplotlib or seaborn accepts colors, except that seaborn needs a
list, `list(BLUES[2:5])`, for `palette` with a numeric `hue` and for the `cmap` of `heatmap` and
`clustermap`.

| Group | Palettes |
| --- | --- |
| Mixed hues | `CUSTOM`, `PASTEL`, `WARM`, `COOL`, `EARTH` |
| Single color family (from `CUSTOM`) | `OCEAN`, `ROSE`, `FOREST`, `LAVENDER`, `SUNSET` |
| Seasonal | `SPRING`, `SUMMER`, `AUTUMN`, `WINTER` |
| Time of day | `DAWN`, `DUSK` |
| Thematic | `CANDY`, `SMOKE`, `VINTAGE`, `NORDIC`, `MEADOW`, `CORAL`, `COASTAL`, `TROPICAL`, `POWDER` |

<details>
<summary>Show all 25 palettes</summary>

<img src="../examples/assets/all_palettes.svg" alt="Swatches of all 25 hand-picked palettes" width="425">

</details>

The colormap families `BLUES`, `GREENS`, `REDS`, `PURPLES`, `ORANGES`, and `GREYS` each have 8
shades running from light to dark. Their colors are sampled from the matching Matplotlib colormap
between 0.3 and 0.8 (0.25 and 0.75 for `GREYS`), which skips near-white and near-black.

<img src="../examples/assets/color_families.svg" alt="Swatches of the colormap-derived color families" width="400">

### Using a palette

A swatch can work well as a fill and be hard to see as a thin line. For example,
`OCEAN[0]` has a contrast ratio of about 1.39 on white at `LINE_ALPHA`. Keep the swatch
and derive an edge with a contrast ratio of at least 3.

```python
from matplotlib.ticker import NullLocator

import mplplots as mpp
from mplplots.palettes import OCEAN

fill = OCEAN[0]
pair = mpp.ColorPair(fill=fill, edge=mpp.darken(fill, 0.45))
assert not mpp.check_palette({"treated": pair})

mpp.use()
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)
ax.bar([1, 2, 3], [3, 5, 4], color=pair.fill, edgecolor=pair.edge, linewidth=0.8)
mpp.auto_ticks(ax, bottom=0, top=6)
ax.set_xticks([1, 2, 3], ["Early", "Middle", "Late"])
ax.xaxis.set_minor_locator(NullLocator())  # no intermediate categories
ax.set(xlim=(0.4, 3.6), ylabel="Signal (a.u.)")
mpp.assert_figure(fig)
```

The [palette examples](gallery.md#palettes) derive each outline separately with
[`pastel_edge`](../examples/scripts/_common.py). The amount needed depends on the fill.

### Making a palette the default color cycle

`set_palette` sets Matplotlib's color cycle (`rcParams["axes.prop_cycle"]`), so a palette applies
without passing `color=` on every call. The cycle assigns colors by plotting order. Use
[named pairs](#color-pairs) to keep a condition's color fixed when that order changes.
`PALETTES` maps every palette name to its colors.

```python
import mplplots as mpp
from mplplots.palettes import PALETTES, set_palette

mpp.use()
set_palette("ocean")  # palette name, case-insensitive
set_palette(["#000000", "#E69F00"])  # or any sequence of colors

PALETTES["OCEAN"]  # read-only mapping: UPPER-CASE name -> tuple of hex colors
sorted(PALETTES)  # every named palette, including the six colormap families
```

An unknown name raises `ValueError`. The new cycle applies to axes created after the call. Call
`set_palette` after `mpp.use()`, because a style that defines its own color cycle would replace
it.

To step through a palette by hand, create a cycle over it:

```python
from itertools import cycle

from mplplots.palettes import OCEAN

colors = cycle(OCEAN)
```

### Sampling any colormap

Use a sequential scale for an ordered magnitude. When a midpoint has meaning, center a
diverging scale there. Compare the same quantity with the same limits and normalization
across panels. A project using only colormaps needs no named palette module.

`get_colors(name, n, start=0.2, end=0.8)` returns `n` evenly spaced hex colors from any registered
Matplotlib colormap. The default range skips the extreme ends of the colormap, and `n=1` returns
the color at the midpoint. A qualitative colormap (`Set2`, `tab10`) has only a few colors, so the
default range repeats some as `n` nears that number. Pass `start=0` and `end=1` for up to that many
distinct colors.

```python
from mplplots.palettes import get_colors

get_colors("viridis", 5)  # 5 colors between 0.2 and 0.8 of viridis
get_colors("coolwarm", 6, start=0.15, end=0.85)  # a wider range
get_colors("Blues_r", 3)  # reversed colormaps work too
get_colors("viridis", 5, start=0.8, end=0.2)  # or sample in reverse order
get_colors("Set2", 8, start=0, end=1)  # all 8 colors of a qualitative colormap
```

`n` must be at least 1, and `start` and `end` must be between 0 and 1. Otherwise, and for an
unknown colormap name, `get_colors` raises `ValueError`.

<img src="../examples/assets/get_colors_demo.svg" alt="Bar charts colored with get_colors from coolwarm, viridis, and YlGnBu" width="600">
