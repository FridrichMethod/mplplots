---
name: mplplots
description: Create, restyle or review publication-quality Matplotlib and Seaborn figures with mplplots and its Personal style. Use for static paper figures, multi-panel layouts, palette choices, uncertainty displays and print-size PNG, PDF or SVG export in projects using mplplots. Skip interactive Plotly, Bokeh and Altair views.
---

# Publication figures with mplplots

Start with the comparison the reader needs to make, the data that support it and the final
print width. Read the relevant sections of the [Personal style guide](references/style-guide.md)
for the rules and runnable examples. Cite their IDs when reviewing a figure.

- **Create.** Read the project's results, units, existing figures and palette. If asked to
  summarize observations, separate that calculation from drawing. Establish the independent
  replicate and sample size for each group or time before showing uncertainty. Flag missing
  units, denominators or uncertainty definitions instead of guessing (E1-E5, X5).
- **Restyle.** Preserve the values, transformations, group order, units and meaning of error
  bars. Check them against the original. Flag any conflict with a statistical convention and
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
2. Reuse named `ColorPair` roles from the project palette. If missing, create the module and
   its `check_palette` test as in "A project palette". A figure using only colormaps needs
   neither. Add dashes, markers or other cues so series remain distinct in grayscale (C1-C9).
3. Budget the full width, including margins, gaps and color bars. The `single`, `onehalf` and
   `double` presets are 3.5, 5 and 7 in. `grid_inches(width=...)` sets each column's **axes width**.
   For asymmetric panels use `figure_size` and `add_axes_inches`. Keep axes, margins, legend
   and title anchors on the 0.05 in grid. Avoid automatic layout and cropping. Leave panel
   letters for manuscript assembly (S1-S8).
4. Draw the data, then use `mpp.auto_ticks(ax)` on ordinary panels. Aim for at least five
   major intervals without clipping data or uncertainty. Set custom category labels last.
   See L2, L10 and L12 for short axes, color bars and item counts.
5. Inspect `mpp.check_figure(fig)` and fix reported issues. For final figures run
   `mpp.assert_figure(fig, warnings_as_errors=True)`. Explain each intentional `ignore` or
   `allow_*` beside the call. Check all panels before ignoring a rule for the whole figure.
6. Call `mpp.save_figure(fig, stem, caption=...)` with no extension. It writes an uncropped
   600 dpi PNG, PDF, SVG and caption, then closes the figure. Inspect the saved result (X1-X5).

## Choose the marks

| Panel | Personal conventions | Guide |
| --- | --- | --- |
| Profile | `plot_mean_sem` for mean +/- 1 SEM. Draw the reference series last with higher `zorder`. Use `REFERENCE_LINE` for a threshold. | L4-L6, E1-E2 |
| Group comparison | Show individual values for small samples. Use 95% t intervals for means. Pass only valid, corrected values to `significance_stars`. Give bars explicit borders. | L8, E1-E5 |
| Distribution | Pass common bin edges, counts and the original denominator to `plot_distribution`. Use the returned legend proxy. | E7 |
| Dense scatter or heat map | Rasterize dense marks without subsampling. Give each color bar its own `cax` in inches, a 0.6 pt outline and 2.5 pt major ticks. | L7, L10-L11, C8 |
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

Open the saved PNG at the intended print width. Look for clipped marks, overlapping labels
(including rotated text), legends over data and series that merge in grayscale. Move the legend
with `legend_inches`, adjust margins or stack panels. When space is tight, explain how the
layout keeps 8 pt text readable at the requested width. Recheck after changes.
Compare the caption with the plotted quantities, units, sample sizes and interval definitions.
Rerun the script with the same inputs and check that the output bytes match. Give the user
the script, rerun command, output paths, final dimensions and any unresolved issues. Say if
visual inspection or a reproducibility check was unavailable.
