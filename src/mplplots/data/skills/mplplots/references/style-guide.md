# Style guide

The rules for figures in the Personal style, the default style of mplplots, each with an id
(T1, L1, ...). The guide names a value where a rule needs it; `Personal.mplstyle` holds every
value, from fonts and line widths to export settings (`mplplots styles` prints its path).

Every `python` block below runs as written, in order, in one session that starts with
`import matplotlib.pyplot as plt`, `import numpy as np` and `import mplplots as mpp`.

[Typography](#typography) | [Marks](#lines-and-marks) | [Color](#color) |
[Layout](#layout-and-size) | [Statistics](#statistics) | [Export](#export) | [Checks](#checking-a-figure) |
[Example palette](#a-project-palette) | [Checklist](#checklist)

## Applying the style

Apply the style once, before the first figure is created, and save each figure while the style is
applied: Matplotlib reads some settings (sizes, widths, colors) when it creates an artist and
others (fonts, autoscaled limits, minor ticks, save resolution, PDF font type) when it draws or
saves.

```python
mpp.use()  # the Personal style; mpp.use("GraphPadPrism") applies another packaged style

# Stand-ins for two roles of a project palette (see "A project palette").
GREEN = mpp.ColorPair(fill="#c7e9c0", edge="#4f9d58")
GRAY = mpp.ColorPair(fill="#cccccc", edge="#7a7a7a")

x = np.linspace(0.0, 10.0, 101)
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)
ax.plot(x, np.exp(-x / 4.0), color=GREEN.edge, linewidth=1.2, label="Treated")
mpp.auto_ticks(ax, left=0.0, right=10.0, bottom=0.0)  # after plotting (L2)
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
ax.legend()
mpp.assert_figure(fig)
mpp.save_figure(fig, "quick_start", caption="Signal after the pulse.")
```

`with mpp.context():` applies the style inside a block only, so check and save the figure inside
it. `plt.style.use("mplplots.styles.Personal")` loads the style without importing mplplots. Final
figures need Arial Regular and Italic; without them the style falls back silently to Helvetica, an
Arial-compatible clone or DejaVu Sans. `mpp.add_custom_fonts(path)` registers font files.

## Typography

- **T1.** Every text element is Arial Regular 8 pt: tick labels, axis labels, titles, legends
  and annotations. Figure code passes no `fontsize` or `fontweight`. If text does not fit, the
  panel or the figure grows: shrinking text to make it fit is how a figure becomes unreadable.
- **T2.** Titles are short and in sentence case ("Signal after washout", not "Signal After
  Washout"). The caption carries the detail.
- **T3.** A Greek letter that is part of a name (the alpha of a C-alpha atom, the beta of a
  beta-hairpin) and the angstrom sign are upright literal characters, written as escapes so the
  source stays ASCII: `"C\u03b1 RMSF (\u00c5)"`. Math text sets `$\alpha$` in italic, and an
  italic letter reads as a variable. Arial lacks many other characters, such as the proportional
  sign U+221D and the non-breaking hyphen U+2011, and Matplotlib draws a placeholder for them:
  write a symbol as math text (`r"$\propto$"`) and a hyphen as the ASCII `-`.
- **T4.** Variables and formulas are math text (`"$x$"`, `r"$\sin(x)$"`). Upright words inside
  math use `\mathrm{}`. The style sets math in the text font: variables in italic, function
  names, numbers and operators upright. Arial has no `\phi`, `\vartheta`, `\varrho` or `\varpi`,
  and Matplotlib draws them in a serif font: write `\varphi`, `\theta`, `\rho` and `\pi`, which
  Arial has.
- **T5.** Exponents and subscripts are math text (`"\u00c5$^2$"`, `"kJ mol$^{-1}$"`), never
  precomposed characters such as U+00B2. A precomposed glyph has the font's fixed size and
  baseline, so it does not match a real superscript; Arial also lacks a superscript minus.
- **T6.** Minus signs are the ASCII hyphen-minus in tick labels and in hand-written text alike.
  The style sets `axes.unicode_minus: False`, so a tick label `-2` matches a label such as
  `"Contrast (A - B)"`. Never paste U+2212 into a label.
- **T7.** A statistics annotation is one `$...$` per line, with upright metric names outside it,
  since math text turns an apostrophe into a prime (`rf"Cohen's $d = {d:.2f}$"`, `rf"$n = {n}$"`),
  `linespacing=1.35`, placed in a panel corner in axes coordinates, without a frame.

```python
d, n = 0.82, 6
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5, top=0.35)  # 0.35 in above for the title
ax.plot(x, 40.0 * np.exp(-x / 3.0), color=GREEN.edge, linewidth=1.2)
ax.set_title("Energy after the pulse")
mpp.auto_ticks(ax, left=0.0, right=10.0, bottom=0.0, top=50.0)  # five intervals of 10 (L2)
ax.set(xlabel="Time $t$ (s)", ylabel="Energy (kJ mol$^{-1}$)")
stats = "\n".join([rf"Cohen's $d = {d:.2f}$", rf"$n = {n}$"])
ax.text(0.97, 0.95, stats, transform=ax.transAxes, ha="right", va="top", linespacing=1.35)
mpp.assert_figure(fig)
plt.close(fig)
```

```text
# What these rules exclude:
ax.set_title("Title", fontsize=10)    # a second type size (T1)
ax.set_ylabel(r"C$\alpha$ RMSF")      # an italic alpha reads as a variable (T3)
ax.set_xlabel("sin(x)")               # a formula as upright text (T4)
ax.set_ylabel("Area (\u00c5\u00b2)")  # a precomposed superscript two (T5)
```

## Lines and marks

- **L1.** Axis lines are 0.8 pt. Major ticks are 0.8 pt wide and 3.5 pt long, minor ticks
  0.6 pt and 2 pt. The top and right spines are off. The style sets all of this, so figure code
  leaves spines and ticks alone. A marginal or strip panel shows only its bottom spine. A full
  box is an explicit exception: `mpp.box_axes(ax)`.
- **L2.** Minor ticks are on, one halfway between each pair of major ticks. Call
  `mpp.auto_ticks(ax)` on each panel after plotting, so each axis starts and ends on a major tick.
  When panels share an axis, plot all of them before the first call: the limits set through one
  panel apply to the others and stop autoscaling, so data drawn later can fall outside the axes.
  Pass a limit when the figure needs its value (a zero baseline, a range shared by panels) or when
  the axis comes out with fewer than five major intervals. `auto_ticks` keeps a passed limit and
  puts a major tick on it when a round spacing fits. Check the ends, especially when fixing both
  limits (L12). Five or fewer major ticks give three or four minor ticks per interval on a linear
  numeric axis. Data from 0 to 35 with `bottom=0.0` come out as 0 to 40 every 10 (four intervals).
  `top=35.0` gives seven intervals of 5, and `top=50.0` five of 10. Up to about eight intervals is
  fine while the labels keep clear (S8). A marker on a limit, such as the first or last time point,
  is cut in half by the axes unless drawn with `clip_on=False`. A panel with an axis shorter than
  about 1 in skips `auto_ticks`, which sets both axes: it sets round limits with `ax.set` and keeps
  the style's ticks, which follow the length of each axis, or a `MultipleLocator` spacing. A color
  bar keeps Matplotlib's ticks (L10). Turn minor ticks off on dense and categorical axes
  (`ax.xaxis.set_minor_locator(NullLocator())`).
- **L3.** No grid. If one is needed: alpha 0.18, 0.4 pt, `zorder=0`.
- **L4.** Give a line width when several curves share a panel: 1.2 pt for mean curves, 1.8 pt
  for the one emphasized state, 1.0 pt for distribution outlines, 1.4 pt for regression lines.
  A bare `ax.plot` draws the style's 2 pt.
- **L5.** Reference and threshold lines (y = x, a cutoff) are dashed, gray 0.55, 0.8 pt:
  `**mpp.REFERENCE_LINE`. A region or domain is a shaded span (`ax.axvspan`), not a line.
- **L6.** When series overlap, the reference series is drawn last, with the highest `zorder`, so
  no other series hides it.
- **L7.** Scatter: `s=22`, fill face, edge-color edge 0.5 pt wide, `alpha=mpp.SCATTER_ALPHA`.
- **L8.** Bars set their edge line width explicitly. A legend proxy copies the plotted artist's
  face, edge, line width, line style, alpha, marker and hatch; `mpp.plot_distribution` returns
  such a proxy.
- **L9.** Legends have no frame and sit in the upper right by default. `mpp.legend_inches`
  anchors one in inches, for example beside the axes; `mpp.align_legends_left` gives a stack of
  panel legends one left edge.
- **L10.** A color bar has its own axes, placed in inches and passed as `cax`, not space taken
  from the panel (`fig.colorbar(ax=...)`). Its outline is 0.6 pt, the minor tick width, and its
  major ticks are 2.5 pt long, so it reads lighter than the panel's axis lines; its minor ticks
  keep the style's length and spacing.
- **L11.** Keep axes, labels and ordinary curves as vectors in PDF and SVG. Leave images
  such as heat maps at their intended resolution. For thousands of points, pass
  `rasterized=True` to the scatter so only that layer becomes an image at the save resolution.
  Keep all observations. When grouping dense marks with `ax.set_rasterization_zorder`, keep
  the x and y axis objects, text and legend strictly above the cutoff. Raising a tick label
  alone leaves its parent axis in the raster layer.
- **L12.** An axis that counts items (a position in a sequence, a sample number) is the
  exception to ending on a major tick (L2): it runs from its first item to its last, since a
  tick beyond them would mark an item that does not exist. Pass both limits, as in
  `mpp.auto_ticks(ax, left=1, right=129)`, which keeps them. The checker cannot tell such an
  axis from a continuous one, so its figure passes `ignore={"axis-ends"}`, with that reason. A
  categorical axis, whose tick labels are names, runs from its first item to its last as well,
  and the checker skips it. A panel that leaves the names to its neighbor hides them with
  `ax.tick_params(labelleft=False)`: an empty list of labels makes it an axis of numbers.

```python
rng = np.random.default_rng(0)
measured = rng.uniform(1.0, 9.5, 40)
predicted = measured + rng.normal(0.0, 0.6, 40)
slope, intercept = np.polyfit(measured, predicted, 1)
dots = {"s": 22, "linewidths": 0.5, "alpha": mpp.SCATTER_ALPHA}  # the scatter recipe (L7)
fig, (ax,) = mpp.grid_inches(width=2.0, height=2.0)
ax.axline((0.0, 0.0), slope=1.0, zorder=0, **mpp.REFERENCE_LINE)  # under the data
ax.scatter(measured, predicted, facecolor=GREEN.fill, edgecolor=GREEN.edge, **dots)
ax.plot(x, slope * x + intercept, color=GREEN.edge, linewidth=1.4, alpha=mpp.LINE_ALPHA)
mpp.auto_ticks(ax, left=0.0, right=10.0, bottom=0.0, top=12.0)  # after plotting (L2)
ax.set(xlabel="Measured (a.u.)", ylabel="Predicted (a.u.)")
mpp.assert_figure(fig)
plt.close(fig)

from matplotlib.colors import LinearSegmentedColormap

fig, (ax, cax) = mpp.grid_inches(1, 2, width=[2.0, 0.1], height=2.0, wspace=0.1, right=0.6)
cloud = rng.normal(0.0, 1.5, (2, 5000))
dense = {"s": 4, "linewidths": 0, "rasterized": True}  # one image in the PDF and SVG (L11)
distance = LinearSegmentedColormap.from_list("distance", ["#bde8e0", "#83b4df", "#6d5ca8"], N=65)
points = ax.scatter(*cloud, c=np.hypot(*cloud), cmap=distance, **dense)
mpp.auto_ticks(ax, left=-6.0, right=6.0, bottom=-6.0, top=6.0)
ax.set(xlabel="Component 1", ylabel="Component 2")
colorbar = fig.colorbar(points, cax=cax)  # in its own 0.1 in wide axes (L10)
colorbar.set_label("Distance from the center")
colorbar.outline.set_linewidth(0.6)
colorbar.ax.tick_params(length=2.5)  # the major ticks; the minor ones keep the style's
mpp.assert_figure(fig)
plt.close(fig)
```

## Color

Start with white figure and axes backgrounds and flat, light pastel fills. A large area of
color attracts attention even when pale. Let panel size, position and a few strong strokes
lead the eye. Keep variations in shading for quantities the reader should interpret.

- **C1.** Reuse one project palette module mapping roles to `ColorPair(fill, edge)`. In a
  new project, start with [a project palette](#a-project-palette) and a `check_palette`
  test. Personal leaves the color cycle alone, so set colors explicitly. A figure that uses
  only colormaps (C8) needs no named pairs or palette module.
- **C2.** Use the edge for lines, marker edges and bar borders. Its lighter partner fills bands,
  distributions and points under alpha, and bars at full opacity. A neutral gray can mark a
  reference. Keep a clear hue in the other fills and an edge darker than each fill.
- **C3.** Alphas: `SCATTER_ALPHA` 0.6 for dots; `BAND_ALPHA` 0.5 for mean +/- SEM and confidence
  bands and the fill of `plot_distribution`; `LINE_ALPHA` 0.95 for curves. Judge a fill at its
  alpha: one that looks right at full opacity can vanish at 0.5.
- **C4.** A hue has at most two lightness levels, each a fill and edge pair. A further member of
  a family is derived with `lighten()`, not given a new constant. Lighten the darker level, since
  the derived edge must still meet C7. A third level would compress the contrast between the two
  that the comparison rests on.
- **C5.** A second variable within one hue uses a channel other than color: the dash pattern
  `SECONDARY_LINESTYLE`, hollow markers (`facecolor="white"`), hollow bars (`facecolor="none"`).
- **C6.** Series that share an axis stay distinguishable without color: keep a marker, line
  style, hatch, direct label or position cue. Grayscale prints and color-vision deficiency
  remove hue first. A third line style is `":"`: the short legend key draws `"-."` without its dot.
- **C7.** An edge drawn at `LINE_ALPHA` on white has a contrast ratio of at least 3. Check
  thin lines at print size as well. First try a darker edge if the ratio falls short.
  A required light warm edge can have a documented, role-specific exception with its own
  floor (`check_palette(floors=...)`) and a non-color cue.
- **C8.** A magnitude uses its own sequential colormap (such as the default `viridis`).
  For deviations around a meaningful center use a diverging map, such as `RdBu_r`, with
  the center mapped to its midpoint. Check the lightness order along each side in grayscale.
  Use an identity hue at an endpoint only when it denotes that identity and the label or
  caption explains the direction.
- **C9.** A role keeps its color in every figure of a project, and a hue is not reused for an
  unrelated role within a figure.

### Comparing color choices

Use a reference for the balance of light fills, neutral space and stronger edges. Keep
the project's role assignments unless asked to change them. Compare alternatives on the
same data, axes and scales at the same size. Check both a sparse panel and the densest one.

| What you see | What to adjust |
| --- | --- |
| Several groups read as gray | Choose more distinct hues at a similar lightness. Keep gray for a neutral role. |
| Bright blocks compete with the data | Soften the largest fills first. Keep the colors of fine strokes strong enough to read. |
| A band fades into white | Judge the fill at `BAND_ALPHA` and adjust the fill alone. |
| Two curves merge in grayscale | Add direct labels, dashes or distinct markers. Match the legend keys to the marks. |

For continuous data, preserve the project's scale and limits when restyling. When designing
a new scale, check the actual colors after rounding to 8-bit RGB. The distance map above
darkens as values increase. For signed values with symmetric limits, the example below
puts white at zero. A contour, sign label or another cue can distinguish the two sides
when hue is lost in grayscale (C6, C8).

```python
signed = LinearSegmentedColormap.from_list(
    "signed", ["#6c9dcd", "#b9d9f2", "white", "#f6c6bd", "#d78380"], N=65
)


def luminance_steps(cmap: LinearSegmentedColormap) -> np.ndarray:
    """Return the changes in relative luminance between adjacent 8-bit colors."""
    rgb = np.round(255 * cmap(np.arange(cmap.N))[:, :3]) / 255
    return np.diff([mpp.relative_luminance(color) for color in rgb])


assert (luminance_steps(distance) < 0).all()
steps = luminance_steps(signed)
mid = signed.N // 2
assert (steps[:mid] > 0).all() and (steps[mid:] < 0).all()
```

```python
profiles = 1.0 + 0.5 * np.sin(x) + np.linspace(-0.4, 0.4, 6)[:, None]
mean, sem = profiles.mean(axis=0), profiles.std(axis=0, ddof=1) / np.sqrt(len(profiles))
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5, right=1.1)
dashed = mpp.SECONDARY_LINESTYLE  # a second variable within the green hue (C5)
mpp.plot_mean_sem(ax, x, mean, sem, fill=GREEN.fill, edge=GREEN.edge, label="Resting")
mpp.plot_mean_sem(
    ax, x, mean + 0.6, sem, fill=GREEN.fill, edge=GREEN.edge, linestyle=dashed, label="Stimulated"
)
dotted = {"fill": GRAY.fill, "edge": GRAY.edge, "linestyle": ":"}  # differs without color (C6)
mpp.plot_mean_sem(ax, x, mean - 0.4, sem, **dotted, label="Reference", zorder=5.0)  # on top (L6)
mpp.auto_ticks(ax, left=0.0, right=10.0)
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
mpp.legend_inches(ax, 3.2, 1.9)  # beside the axes, level with their top
mpp.assert_figure(fig)
plt.close(fig)

assert mpp.contrast_ratio(GREEN.edge, alpha=mpp.LINE_ALPHA) >= 3.0  # C7
mid_edge = mpp.lighten("#006d2c", 0.3)  # a further green, from the family's darker level (C4)
assert mpp.contrast_ratio(mid_edge, alpha=mpp.LINE_ALPHA) >= 3.0
```

## Layout and size

Allocate space by comparison. A figure built around one result can give it the largest
panel and align supporting plots with its axes. For comparisons between peers, give the
panels equal dimensions and comparable scales. If a preview is too crowded, show fewer
panels per row and link to the complete SVG. Keep the type at its print size.

- **S1.** A figure's width is a column preset (`mpp.COLUMN_WIDTHS`: single 3.5, onehalf 5.0,
  double 7.0 in; `mpp.figure_size`) or follows from its axis lengths (`mpp.grid_inches`).
- **S2.** Figure size, axis lengths, margins and gaps lie on a 0.05 in grid, mostly on multiples
  of 0.1 or 0.25 in. They are named inch constants, placed with `grid_inches` or
  `add_axes_inches`, not with `tight_layout`, constrained layout, `subplots_adjust` or a cropped
  save, which resize the axes to fit the labels and give the same plot a different size in every
  figure.
- **S3.** A dimension derived from a physical scale stays exact and unrounded, with its
  derivation beside the constant (`FULL_WIDTH = 2.5 * 143 / 100  # 100 units per 2.5 in`).
  Its figure passes `ignore={"round-inches"}` to the checker, with the derivation as reason.
- **S4.** Figures meant to be read against each other keep the same physical data scale, data
  units per inch, even when they show different windows.
- **S5.** Margins for 8 pt text: 0.6 in on the left for tick labels and a y label, 0.4 in below,
  0.1 in on top (0.35 in above for a title) and 0.2 in on the right, where the label of the
  tick at the end of the x-axis overhangs the axes by half its width; 0.1 in is enough there
  for a label of up to three characters. `grid_inches` defaults to them, with `top=0.35` passed
  for a title. Stacked panels that share x need a 0.05 to 0.2 in gap; panels with their own
  tick labels need at least 0.22 in, which is 0.25 in on the grid.
- **S6.** No panel letters in the figure. They are added when the manuscript is assembled, in
  the journal's style, and captions refer to panels by position ("top", "left to right").
- **S7.** A shared x label is the bottom panel's `set_xlabel`, never `supxlabel`, which pins the
  label to the figure's bottom edge instead of the ticks. A shared y label is
  `add_shared_ylabel`, called once the panels are drawn: it measures the tick labels and keeps
  the style's label gap from them.
- **S8.** No text overlaps another: tick labels, axis labels, titles, annotations and legend
  entries keep clear of each other. When two collide, thin the ticks, lengthen the axis or move
  the annotation or the legend; the text keeps its size (T1).

```python
fig, axes = mpp.grid_inches(3, 1, width=3.0, height=0.8, hspace=0.2, sharex=True)
rows = [(GRAY, "-", "Reference", 2), (GREEN, "-", "Resting", 3), (GREEN, dashed, "Stimulated", 4)]
for ax, (pair, linestyle, label, tau) in zip(axes, rows):
    ax.plot(x, np.exp(-x / tau), color=pair.edge, linestyle=linestyle, linewidth=1.2, label=label)
    ax.set_ylim(0.0, 1.0)  # 0.8 in tall: the style's ticks, which follow the length (L2)
    ax.legend()
axes[-1].set(xlim=(0.0, 10.0), xlabel="Time (s)")  # the shared x label (S7)
mpp.add_shared_ylabel(fig, axes, "Signal (a.u.)")
mpp.align_legends_left(axes)  # one left edge for the three legends
mpp.assert_figure(fig)
plt.close(fig)

fig = plt.figure(figsize=mpp.figure_size("double", height=2.5))  # 7.0 by 2.5 in
ax = mpp.add_axes_inches(fig, left=0.6, bottom=0.4, width=6.3, height=2.0)
plt.close(fig)
```

## Statistics

- **E1.** Show 95% confidence intervals when comparing a few discrete groups. Use the analysis
  of the comparison itself for significance (E5). Reserve a +/-1 SEM band for a dense profile
  and say in the caption that it is not a confidence interval. Name the
  [error bars](https://pmc.ncbi.nlm.nih.gov/articles/PMC2064100/) and give n for each group.
- **E2.** The unit of replication is the independent replicate, never the frame, cell or pixel.
  Reduce each replicate to one value first, or resample whole replicates. Samples within one
  replicate are correlated, so an interval over them is spuriously narrow.
- **E3.** For a mean use the [95% t interval](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm),
  mean +/- t(0.975, n - 1) SEM. This interval is exact for independent, identically distributed
  normal replicates. At n = 6 the half-width is 2.571 SEM. For other statistics, such as a median
  or a ratio, the Personal convention is a BCa interval with at least 10,000 resamples from 20
  replicates on. Below that, show the individual values (E4). The caption names the interval.
- **E4.** With few replicates, the individual values are overlaid: a summary hides a bimodal set.
- **E5.** Significance stars come from the multiplicity-corrected value of a comparison family
  (`significance_stars`: `***` below 0.001, `**` below 0.01, `*` below 0.05, otherwise `n.s.`),
  and only comparisons discussed in the text are annotated. Omit missing or invalid results.
  A non-finite input to `significance_stars` would display as `n.s.`.
- **E6.** A shift within one group is shown as two dashed median levels and one bare signed
  value, such as `+0.37 nm`; the interval, effect size and q value go in the caption. The levels
  and the value come from the same estimator, so the gap never disagrees with the number.
- **E7.** A distribution is drawn from pre-binned counts as a curve through the bin centers,
  filled to zero, in percent of samples per bin (`plot_distribution`): no staircase, no kernel
  density, which read as a ladder and flatten sharp peaks. The bin width and the denominator go
  in the caption, and panels that share y share a bin grid.

```python
from matplotlib.ticker import NullLocator

# One value per replicate and 95% t intervals (2.571 SEM at n = 6) from the analysis (E2, E3).
groups, pairs = ["Reference", "Treated"], [GRAY, GREEN]
replicates = [np.array([1.0, 1.2, 0.9, 1.1, 1.05, 0.95]), np.array([1.8, 2.1, 1.6, 2.0, 1.9, 2.2])]
means = np.array([values.mean() for values in replicates])
ci_low, ci_high = np.array([0.92, 1.71]), np.array([1.15, 2.16])
q = 0.004  # corrected over the comparison family (E5)
positions, yerr = np.arange(len(groups)), [means - ci_low, ci_high - means]
fills, borders = [pair.fill for pair in pairs], [pair.edge for pair in pairs]
hollow = {"s": 12, "facecolor": "white", "linewidths": 0.5, "zorder": 3}  # above the error bars
fig, (ax,) = mpp.grid_inches(width=1.5, height=1.5)
ax.bar(positions, means, 0.6, color=fills, edgecolor=borders, linewidth=1.0)  # edge width (L8)
ax.errorbar(positions, means, yerr=yerr, fmt="none", ecolor="black", elinewidth=0.8, capthick=0.8)
for position, values, pair in zip(positions, replicates, pairs):  # the replicates (E4)
    ax.scatter(np.full(values.size, position), values, edgecolor=pair.edge, **hollow)
ax.plot([0.0, 0.0, 1.0, 1.0], [2.4, 2.45, 2.45, 2.4], color="black", linewidth=0.8)
ax.text(0.5, 2.48, mpp.significance_stars(q), ha="center", va="bottom")
mpp.auto_ticks(ax, bottom=0.0, top=3.0)  # after plotting (L2)
ax.set_xticks(positions, groups)
ax.xaxis.set_minor_locator(NullLocator())  # a categorical axis has no minor ticks (L2)
ax.set(xlim=(-0.6, 1.6), ylabel="Activity (a.u.)")
mpp.assert_figure(fig)
plt.close(fig)

# Binning belongs to the analysis; the figure reads edges and counts (E7, X5).
edges = np.linspace(0.0, 6.0, 31)  # a 0.2 bin grid shared by both series
sample_a, sample_b = rng.normal(2.5, 0.6, 5000), rng.normal(3.5, 0.7, 4000)
(counts_a, _), (counts_b, _) = np.histogram(sample_a, edges), np.histogram(sample_b, edges)
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)
treated = mpp.plot_distribution(
    ax, edges, counts_b, sample_b.size, fill=GREEN.fill, edge=GREEN.edge
)
reference = mpp.plot_distribution(
    ax, edges, counts_a, sample_a.size, fill=GRAY.fill, edge=GRAY.edge, zorder=4.0
)  # the reference on top (L6)
for artist in (ax.lines[-1], reference):  # dashed, to differ without color (C6), as its proxy (L8)
    artist.set_linestyle(mpp.SECONDARY_LINESTYLE)
ax.legend([reference, treated], ["Reference", "Treated"])
mpp.auto_ticks(ax, left=0.0, right=6.0, bottom=0.0)
ax.set(xlabel="Distance (\u00c5)", ylabel="Percent of samples")
mpp.assert_figure(fig)
plt.close(fig)
```

## Export

- **X1.** Every figure is saved with `save_figure` as PNG at 600 dpi, PDF and SVG, uncropped.
  The file has the figure's exact size whatever `savefig.bbox` a local matplotlibrc sets;
  `crop=True` trims to the drawn content and so breaks the inch layout.
- **X2.** PDF embeds TrueType text for editing. SVG outlines glyphs so they stay sharp on a
  machine without Arial. Use `editable_svg_text=True` when the recipient needs live SVG text
  and has the fonts. Both formats can contain raster data layers (L11).
- **X3.** Check reproducibility by repeating the export with the same inputs, fonts and
  library versions. A byte difference across environments can reflect font or encoder
  changes. Before Matplotlib 3.10, SVG clip IDs can vary for clipped shapes.
- **X4.** A caption draft is saved beside the figure: `caption=` writes `<path>_caption.txt`.
- **X5.** Figure code reads precomputed results. It does not rerun an analysis.

Inspect the PNG at the intended print width. Zoom into the SVG or PDF around ticks,
annotations and the boundary between images and vector marks. When a README or gallery
is requested, embed the original SVG at the intended page width. Wrapping a full PNG
inside an SVG cannot recover the paths. Keep the PNG and PDF from the same save.

```python
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)
mpp.plot_mean_sem(ax, x, mean, sem, fill=GREEN.fill, edge=GREEN.edge)
mpp.auto_ticks(ax, left=0.0, right=10.0)
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
mpp.assert_figure(fig)
caption = (
    f"Mean of n = {len(profiles)} simulated profiles. "
    "The band shows +/- 1 SEM and does not represent a confidence interval."
)
paths = mpp.save_figure(fig, "figures/signal", caption=caption)  # creates figures/
assert [path.name for path in paths][-1] == "signal_caption.txt"  # after the PNG, PDF and SVG
```

## Checking a figure

`mpp.check_figure(fig)` returns an `Issue(rule, severity, message)` per problem among the drawn
artists, with the expected values read from the style file (`style=` names another style).
`font-size` and `font-weight` accept every text size and weight the style sets for a kind of
text (in the Personal style, 8 pt and regular for all of them; T1).
`mpp.assert_figure(fig)` raises `StyleError` listing the errors, or emits a `StyleWarning` per
warning if there is no error (`warnings_as_errors=True` fails on warnings too). Run one before
every save, fix what it reports, and pass `ignore`, `allow_font_sizes` or `allow_font_weights` (a
bold callout that a figure emphasizes on purpose) only with the reason in a comment.

| Rule id | Severity | Enforces |
| --- | --- | --- |
| `font-size` | error | T1 |
| `font-weight` | error | T1 |
| `font-family` | error | T1, T4 (a letter of math text that Arial lacks is drawn in another font) |
| `font-fallback` | warning | T1 (Arial is not installed, or the style is no longer applied and text renders in another font; reported once per figure) |
| `script-glyph` | error | T5 |
| `missing-glyph` | error | T3 (a character that the font lacks is drawn as a box or a currency sign) |
| `unicode-minus` | warning | T6 |
| `spine-width` | error | L1, L10 (a color bar outline) |
| `open-spines` | warning | L1 |
| `legend-frame` | error | L9 |
| `rasterized-text` | warning | L11, X2 (text inside a raster layer in PDF and SVG) |
| `axis-ends` | warning | L2 (a color bar and an axis with names as tick labels are skipped), L12 (a counting axis is a stated exception) |
| `layout-engine` | error | S2 |
| `round-inches` | warning | S2, S3 (an exact derived size is a stated exception) |
| `off-canvas` | error | S5, X1 (an uncropped file cuts off what lies outside) |
| `text-overlap` | warning | S8 (upright tick labels on one line need a gap of 1 pt; texts at an angle other than a quarter turn are not compared) |
| `panel-letter` | warning | S6 (a single letter placed at a point in data coordinates names the point and is skipped) |
| `default-color` | warning | C1, L8 (a legend proxy made without a color) |

Compare the source, caption and saved figure to check the meaning of colors, interval
definitions and whether a legend covers data. The checker inspects live Matplotlib artists.
It cannot recover text already embedded in an input image.

```python
fig, (ax,) = mpp.grid_inches(width=2.0, height=1.5)
mpp.box_axes(ax)
ax.plot(x, np.cos(x), color=GREEN.edge, linewidth=1.2)
ax.set_xlim(0.0, 10.0)
# A boxed panel is a requested exception to L1, so its top and right spines are not an issue.
mpp.assert_figure(fig, ignore={"open-spines"})
assert {issue.rule for issue in mpp.check_figure(fig, ignore={"open-spines"})} <= {"font-fallback"}
plt.close(fig)

position = np.arange(1, 130)
fig, (ax,) = mpp.grid_inches(width=3.0, height=1.5)
ax.plot(position, 1.0 + 0.5 * np.sin(position / 9.0), color=GREEN.edge, linewidth=1.2)
mpp.auto_ticks(ax, left=1, right=129, bottom=0.0, top=2.5)  # both x limits are kept (L12)
ax.set(xlabel="Position in the sequence", ylabel="Signal (a.u.)")
# The x axis counts 129 items and keeps both endpoints even between ticks (L12).
mpp.assert_figure(fig, ignore={"axis-ends"})
plt.close(fig)
```

## A project palette

The following six examples show how pale fills can pair with stronger edges on white.
Use only the pairs that serve the comparison. A project can keep different hues and hex
values. Give the selected colors stable role names in the project so a changed plotting
order cannot change their meaning.

```python
from mplplots import ColorPair

SWATCHES = {
    "Sky blue": ColorPair(fill="#bce4f9", edge="#3b7eb8"),
    "Teal": ColorPair(fill="#b4e6de", edge="#238f85"),
    "Apricot": ColorPair(fill="#f9d6af", edge="#c4782e"),
    "Coral": ColorPair(fill="#f7c6bd", edge="#c8605b"),
    "Rose": ColorPair(fill="#f6cee4", edge="#bc5279"),
    "Lavender": ColorPair(fill="#d4cef0", edge="#6c5aa6"),
}

REFERENCE = ColorPair(fill="#cccccc", edge="#7a7a7a")
TREATED = ColorPair(fill="#c7e9c0", edge="#4f9d58")
CONTROL = SWATCHES["Sky blue"]
RECOVERY = SWATCHES["Apricot"]
PALETTE = {
    "reference": REFERENCE,
    "treated": TREATED,
    "control": CONTROL,
    "recovery": RECOVERY,
}
```

Put the check below in a test that imports the project's `PALETTE`. Each edge must be
darker than its fill, unique and legible on white at `LINE_ALPHA` (C2, C7).
Check the rendered marks separately for grayscale separation (C6).

```python
from mplplots import check_palette


def test_palette_is_sound() -> None:
    assert check_palette(PALETTE) == []


test_palette_is_sound()
```

## Checklist

- `mpp.use()` runs before the first figure; no `fontsize` or `fontweight` in figure code (T1).
- Greek letters in names and the angstrom sign are escaped upright characters; variables are math text (T3, T4).
- Exponents and subscripts are math text, and minus signs are ASCII hyphen-minus (T5, T6).
- Panels take their ticks from `auto_ticks`, with five or more major intervals per axis; a panel
  with an axis shorter than about 1 in, and a color bar, keep Matplotlib's ticks (L2). An axis
  that counts items ends at its last item (L12).
- Curves sharing a panel have explicit widths, bars explicit edges; proxies copy them (L4, L8).
- Reference lines use `REFERENCE_LINE`, and the reference series has the highest `zorder` (L5, L6).
- Verify role colors across panels and inspect fills on white at their actual alpha. Check
  series without color and look for reversals in continuous scales (C1-C9).
- Figure size, axis lengths and margins are named inch constants on the grid (S1, S2).
- No panel letters, no `supxlabel`, and a shared y label from `add_shared_ylabel` (S6, S7).
- Intervals of a mean are 95% t intervals over replicates, BCa intervals serve another statistic
  from n = 20, and a SEM band is named in the caption (E1 to E3).
- Few replicates are shown individually; stars come from corrected values (E4, E5).
- Distributions use `plot_distribution`, and the caption gives the bin width and denominator (E7).
- `mpp.assert_figure(fig)` passes, and each `ignore` has a stated reason.
- Check the PNG at print width and the SVG or PDF at high zoom. Keep the three exports
  and caption together, and verify a rerun in the same environment (L11, X1-X4).
