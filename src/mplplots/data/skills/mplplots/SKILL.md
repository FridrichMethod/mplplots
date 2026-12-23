---
name: mplplots
description: Create, restyle or review static Matplotlib and Seaborn figures with mplplots. Use for Personal publication figures, pastel palettes, multi-panel layouts, uncertainty displays and SVG, PDF and PNG export. Skip interactive Plotly, Bokeh and Altair views.
---

# Publication figures with mplplots

Start with the comparison the reader needs to make, the data that support it and the final
print width. Read the relevant sections of the [Personal style guide](references/style-guide.md)
for the rules and runnable examples. Cite their IDs when reviewing a figure.

- **Create.** Read the project's results, units, existing figures and palette. If asked to
  summarize observations, separate that calculation from drawing. Establish the independent
  replicate and sample size for each group or time before showing uncertainty. Flag missing
  units, denominators or uncertainty definitions instead of guessing (E1-E5, X5).
- **Restyle.** Hold data, seeds, transformations, group order, units and interval definitions
  fixed. Compare the same panels at the same width. Flag any statistical conflict and
  explain which quantity the original shows. When removing panel letters, tell the user they
  are added during manuscript assembly (S6).
- **Review only.** Leave files untouched. Inspect the source and the existing render. If a
  live figure is available, run `mpp.check_figure(fig)` before it closes. Report the panel,
  rule, impact and suggested fix. For an image alone, say which properties could not be verified.

## Check the project environment

```bash
python -m mplplots --version
python -c "from matplotlib import font_manager as fm; print({(f.style, f.weight) for f in fm.fontManager.ttflist if f.name == 'Arial'})"
```

Use the project's Python environment and dependency instructions. A user-level skill can
be available even when the [package](https://github.com/FridrichMethod/mplplots) is missing.
Check the installed API with `help(mpp.grid_inches)` or the corresponding function.

Personal needs Arial Regular and Italic (`normal` and `italic` at weight 400). The checker
detects a missing family but can miss a missing face. Register available font files with
`mpp.add_custom_fonts(*paths)` in the plotting process. Label fallback renders as drafts.
`python -m mplplots styles` locates the installed style files. If the user requests
GraphPadPrism, use `mpp.use("GraphPadPrism")` and pass `style="GraphPadPrism"` to the checker.
Its own font sizes, bold faces and tick settings apply.

## Build a Personal figure

1. `import mplplots as mpp` and call `mpp.use()` before creating the figure. Skip Seaborn theme
   calls. Keep every label, title and legend at Arial Regular 8 pt. Omit `fontsize` and
   `fontweight`. Use math text for variables and formulas, upright units, and escaped characters
   for symbols in names (T1-T7).
2. Check for a project palette and representative figures. Reuse named `ColorPair` roles.
   For new roles, see [Color](references/style-guide.md#color) and
   [A project palette](references/style-guide.md#a-project-palette). Keep named pairs in
   one module with a `check_palette` test. Colormap-only figures need neither (C1-C9).
3. Budget the full width, including margins, gaps and color bars. The `single`, `onehalf` and
   `double` presets are 3.5, 5 and 7 in. `grid_inches(width=...)` sets each column's **axes width**.
   Give the main result room and align supporting axes. For a direct comparison, give peers
   equal space and scales. Use `figure_size` and `add_axes_inches` for asymmetric panels.
   Keep axes, margins, legend and title anchors on the 0.05 in grid. Avoid automatic layout
   and cropping. Leave panel letters for manuscript assembly (S1-S8).
4. Draw the data, then use `mpp.auto_ticks(ax)` on ordinary panels. Aim for at least five
   major intervals without clipping data or uncertainty. Set custom category labels last.
   See L2, L10 and L12 for short axes, color bars and item counts.
5. Inspect `mpp.check_figure(fig)` and fix reported issues. For final figures run
   `mpp.assert_figure(fig, warnings_as_errors=True)`. Explain each intentional `ignore` or
   `allow_*` beside the call. Check all panels before ignoring a rule for the whole figure.
6. Pass a stem without an extension to `mpp.save_figure(fig, stem, caption=...)`. One call
   writes the uncropped 600 dpi PNG, PDF, SVG and caption, then closes the figure (X1-X5).

## Tune the colors

Start on white with flat, light pastel fills. Reserve stronger colors for thin lines, edges
and small highlights. Use a reference figure to judge the balance of fill and line color,
how much area each covers and which roles recur. Match exact colors when requested.

Judge fills at their plotted opacity. If they look gray, separate the hues. If a large area
dominates, soften that fill. If a fine line fades, darken its edge alone. Keep a second cue
such as dashes, marker shape or direct labels. Use a separate scale for measured values.
For dense maps, see the lightness and midpoint examples in the guide (L11, C8).

## Choose the marks

| Panel | Personal conventions | Guide |
| --- | --- | --- |
| Profile | `plot_mean_sem` for mean +/- 1 SEM. Draw the reference series last with higher `zorder`. Use `REFERENCE_LINE` for a threshold. | L4-L6, E1-E2 |
| Group comparison | Show individual values for small samples. Use 95% t intervals for means. Pass only valid, corrected values to `significance_stars`. Give bars explicit borders. | L8, E1-E5 |
| Distribution | Pass common bin edges, counts and the original denominator to `plot_distribution`. Use the returned legend proxy. | E7 |
| Dense scatter or heat map | Rasterize only dense data layers. Keep all points and leave axes and labels as vectors. Give each color bar its own `cax` in inches, a 0.6 pt outline and 2.5 pt major ticks. | L7, L10-L11, C8 |
| Shared axes | Use `add_shared_ylabel` after drawing and the bottom panel's `set_xlabel`. Keep comparable scales consistent. | S4, S7 |

## Single-column example

The simulated profiles illustrate the layout. Replace them with project results and import the
project palette when adapting the example.

```python
import numpy as np

import mplplots as mpp

mpp.use()
palette = {
    "Reference": mpp.ColorPair(fill="#cccccc", edge="#7a7a7a"),
    "Treated": mpp.ColorPair(fill="#c7e9c0", edge="#4f9d58"),
}
assert not mpp.check_palette(palette)

t = np.linspace(0.0, 10.0, 101)
rates = np.array([0.16, 0.22, 0.28, 0.34])[:, None]
n = len(rates)
profiles = {"Treated": np.exp(-rates * t), "Reference": np.exp(-2 * rates * t)}
summaries = {
    name: (values.mean(axis=0), values.std(axis=0, ddof=1) / np.sqrt(n))
    for name, values in profiles.items()
}

# 0.6 + 2.7 + 0.2 = 3.5 in. Reserve space above the axes for the legend.
fig, (ax,) = mpp.grid_inches(width=2.7, height=1.5, top=0.35)
for name, line, z in [("Treated", "-", 3), ("Reference", mpp.SECONDARY_LINESTYLE, 5)]:
    pair = palette[name]
    mean, sem = summaries[name]
    mpp.plot_mean_sem(
        ax, t, mean, sem, fill=pair.fill, edge=pair.edge, label=name, linestyle=line, zorder=z
    )
mpp.auto_ticks(ax, left=0.0, right=10.0, bottom=0.0, top=1.2)
ax.set(xlabel="Time $t$ (s)", ylabel="Signal (a.u.)")
mpp.legend_inches(ax, 1.95, 2.1, loc="center", ncols=2)

mpp.assert_figure(fig)  # This draft also runs without Arial.
caption = (
    f"Simulated decay. Lines show the mean of n = {n} replicates per condition. "
    "Bands show +/- 1 SEM and do not represent confidence intervals."
)
paths = mpp.save_figure(fig, "figures/decay", caption=caption)
```

## Inspect and deliver

- At print width, inspect the PNG for clipped marks, overlapping labels, legends over data
  and series that merge in grayscale. Move the legend, adjust margins or stack panels to
  keep 8 pt type readable. Check the caption against units, counts and interval definitions.
- Zoom into the SVG or PDF where labels meet dense data. Keep inspection previews temporary.
- Follow the project's output paths. A plot-only request needs no README. When documentation
  is in scope, embed the exported SVG directly, check it at page width and link small previews
  to a readable figure. Keep the other exports.
- Recheck after edits. Repeat the export with the same inputs and environment. Report the
  script, rerun command, paths, dimensions, any unresolved issues and checks you could not run.
