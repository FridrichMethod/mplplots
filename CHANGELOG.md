# Changelog

All notable changes to mplplots are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.8.0] - 2026-12-22

This is the first mplplots release on PyPI. Install it with `python -m pip install mplplots`.
The gallery uses softer colors and shows SVGs. Existing figures look the same as in 0.7.0
because the packaged styles and palettes are unchanged. A new warning flags text that would
be rasterized in PDF or SVG, so `assert_figure` with `warnings_as_errors=True` can reject a
figure that passed in 0.7.0.

### Added

- The PyPI project description includes a runnable example, the gallery banner and links
  to the documentation, source and changelog.
- The README opens with a vector logo drawn in Matplotlib. Three evenly spaced copies
  of one curve form a diagonal stack in the gallery colors. The lettering adapts to dark mode.
- The Colors page shows six Personal fill and edge pairs on the same curves, bands,
  points and bars, with hex codes and guidance on adjusting the colors at print size.
- `check_figure` warns about `rasterized-text` when a label, legend or axis would turn
  into an image in PDF and SVG. Dense marks can still be rasterized on their own.

### Changed

- The mplplots skill, project rules and Personal guide explain how to adapt a reference
  palette, keep existing role colors, check plots at print size and embed the exported
  SVG in documentation while retaining the PNG and PDF.
- Example scripts live in `examples/scripts/` and write their figures to `examples/assets/`.
- The README and documentation display SVGs. The banner combines ten Personal showcase SVGs
  in three rows on white and also comes as a PDF and 160 dpi PNG.
- The gallery pairs light pastel fills with stronger outlines. Direct labels, line patterns
  and marker shapes distinguish groups in grayscale. The packaged styles and palettes are
  unchanged.
- The README features four Personal figures at page scale. The gallery links to each
  showcase script, PDF and SVG. GraphPadPrism examples remain in the documentation.
- The README quick start computes the mean and standard error from six simulated responses.
- The README links to the agent skill installation instructions in `docs/coding-agents.md`
  and the import reference in `docs/README.md`.

### Fixed

- The diffusion example keeps the sampler names, time labels and ticks on its two rows of
  snapshots as vector elements in PDF and SVG.

### Removed

- The standalone `install_skill.py` no longer looks for a copy of the skill in
  `~/.codex/skills/mplplots/` or removes one. It works only in `~/.agents/` for Codex and
  `~/.claude/` for Claude Code.

## [0.7.0] - 2026-12-22

The style checker finds more and no longer reports what a figure does not show, `auto_ticks`
keeps tick labels that a plot wrote and no longer runs a log axis away from its data, the skill
installs for Codex in `~/.agents/skills/`, `align_ylabels` lines up the y labels of panels placed
in inches, and the gallery has eleven showcase figures. The packaged styles are unchanged, but
some figures look different from 0.6.0: under `auto_ticks`, an axis with written tick labels keeps
its ticks and limits and some log axes are narrower; the percent axis of `plot_distribution`
starts at zero; and legends aligned with `align_legends_left` move by the legend's border pad. A
figure that passed `assert_figure` may now fail it. mplplots needs Matplotlib 3.8.1 or newer.

### Added

- The standalone `install_skill.py` installs and updates the Personal figure skill for Codex
  (`~/.agents/skills/mplplots/`) and Claude Code (`~/.claude/skills/mplplots/`) from a single
  revision of `main`. The installed files work without a local checkout. The installer preserves
  local edits and checks for links before and after the download. Its lock ends with its process,
  so a killed run does not block the next one, which removes an unfinished copy and keeps a
  previous one. A run for Codex also removes the copy that an earlier installer from `main` wrote
  to the deprecated `~/.codex/skills/mplplots/`, under the same ownership rules.
- The package ships a `py.typed` marker, so mypy checks calls to mplplots in the projects that use
  it instead of treating every mplplots name as `Any`.
- Eleven showcase figures in `examples/`, each drawn by its own `showcase_<name>.py`: multi-panel
  figures at the size of a double-column main figure (7 in wide), ten in the Personal style and
  one in the GraphPadPrism style, laid out in inches and checked with `assert_figure`. Their data
  are computed from a model or simulated in the script, never measured. `docs/gallery.md` shows
  all eleven with captions, and `README.md` four of them. Their images add about 42 MB to a
  checkout.
- `check_figure` has a new error rule, `missing-glyph`: text with a character that its font lacks,
  which Matplotlib draws as a box or, in a line with math text, as a currency sign. The message
  names each character (`U+221D`). A figure that passed `assert_figure` with such a placeholder now
  fails it.
- `align_ylabels(axes)` gives the y labels of several panels one distance from their axes, held in
  inches, so the labels of a column of `grid_inches` or `add_axes_inches` panels line up.
  Matplotlib's `fig.align_ylabels` skips such panels. Labels on the left and labels on the right
  are aligned separately, and both distances are returned.

### Changed

- The `mplplots` skill now distinguishes creating, restyling and reviewing figures. It includes
  a runnable single-column example with simulated replicates, checks for both Arial faces and
  guidance for checking the saved figure at print size. Its checking step now runs
  `assert_figure(fig, warnings_as_errors=True)`, and the rules snippet for `AGENTS.md` is
  reworded. The packaged styles are unchanged.
- The style guide clarifies axis limits, reference drawing order and uncertainty labels. It asks
  for a figure to be checked and saved while its style is applied, and for every panel that shares
  an axis to be plotted before the first `auto_ticks` call. It names `":"` as the third line style,
  puts sizes, margins and gaps on one 0.05 in grid, and derives a further member of a hue family
  from the darker level. Two of its examples now tell their series apart in grayscale.
- `check_figure` reports more, so a figure that passed `assert_figure` before may now fail it:
  - `font-fallback` warns when text renders in another font although the style's first-choice font
    is installed, as in a figure checked after its `mplplots.context` block.
  - `text-overlap` warns about upright tick labels on one line with less than 1 pt between them,
    which read as one number (`10001250`); labels of one character may touch.
  - `default-color` covers the boxes and arrows of texts, annotations and annotation boxes. It also
    reports a legend, once, for a key in a default-cycle color that no plotted mark has, such as a
    proxy made without a color; keys in the colors of a color-mapped scatter or image are fine.
  - `font-family` reports a letter of math text that the style's font lacks, which Matplotlib
    takes from Computer Modern or STIX: `$\phi$`, `$\vartheta$`, `$\varrho$` and `$\varpi$` with
    Arial, which has `$\varphi$`, `$\theta$`, `$\rho$` and `$\pi$`. Symbols and operators from
    those fonts, such as `$\propto$`, are not reported.
  - `script-glyph` covers the superscript and subscript letters U+1D2C to U+1D6A and U+2C7C.
  - The text rules cover the label of a quiver key.
  - `off-canvas` and `text-overlap` measure flat text on 3D axes (`ax.text2D`, annotations,
    anchored text). Only text placed in 3D is not measured.
- The percent axis of a `plot_distribution` panel drawn without a lower y limit starts at zero, as
  for `ax.hist`, instead of up to one major tick below it. An unset top limit can round to a
  different tick, even with `bottom=0`.
- mplplots needs Matplotlib 3.8.1 or newer. Matplotlib 3.8.0 reads a pair of color strings as one
  color with an alpha, so a two-color palette slice such as `OCEAN[:2]` failed as `color=`.
- The package metadata names the license by its SPDX identifier, `MIT`, so building mplplots with a
  current setuptools no longer prints a deprecation warning.

### Fixed

- `auto_ticks` keeps the tick labels that a plot already has on a linear axis, such as the group
  names of `ax.boxplot`, a pandas bar chart, a heatmap or `ax.set_xticks(positions, labels)`. It
  used to replace the ticks under them, which put the names of a box plot under the wrong boxes and
  dropped names elsewhere. Such an axis now keeps its ticks and limits and loses its minor ticks,
  like a categorical axis.
- `auto_ticks` on a twin or stacked panel keeps the category names or date ticks of the axis it
  shares, also when that panel itself was drawn at plain numbers, and ends a shared date, symlog or
  logit axis on major ticks whichever of the panels it is called on.
- `auto_ticks` no longer lets the ends of a log axis run from tick to tick away from the data. With
  Matplotlib 3.11 in the Personal style, data from 2e1 to 6e9 on a 2 x 1.5 in panel gave an axis
  from 1e-15 to 1e20 and now give 1e-2 to 1e13. An axis of many decades, or one on a small panel,
  can still end several decades past the data, where its few ticks are. Some log axes come out
  narrower than before.
- `auto_ticks` leaves the angle axis of a polar plot at its full circle with its ticks in degrees,
  and sets round ticks on the radius only.
- `plot_mean_sem` draws dates and string categories in `x` as `ax.plot` does. NumPy and pandas
  dates used to become raw counts since 1970 on a plain number axis, and lists of dates raised an
  error. A list of numeric strings (`["1", "2"]`) is now drawn as categories, no longer as numbers.
- `legend_inches` keeps the legend at its place beside the axes in cropped files
  (`save_figure(crop=True)`, `bbox_inches="tight"`). It was shifted right and up by the cropped
  margins, and could be cut off or missing from the file. Uncropped files are unchanged.
- `align_legends_left` puts the legends where it says: the widest one ends at `right`, the tops sit
  at `y`, and the returned left edge is where the legends start. Aligned legends move left and up
  by the legend's border pad, 2.4 pt in the Personal style and 6 pt in GraphPadPrism.
- `add_shared_ylabel` centers the label on its panels when they are in a subfigure.
- Figures made with `add_axes_inches` or `grid_inches` can be pickled, and a deep copy of one keeps
  its axis lengths when it is resized.
- `check_figure` no longer reports what a figure does not show: annotations, annotation boxes and
  connection patches whose data point lies outside the axes; the unused face color of open arrows
  and connectors and of stroke-only markers such as error bar caps; and the edge color of a marker
  whose edge width is 0. `round-inches` no longer reports a secondary axis, which takes its place
  from its parent.
- `default-color` no longer reports the color of a line that joins no two points, such as one
  point drawn with a marker. If the line has a legend key, which does draw the line, the legend is
  reported in its place.
- `panel-letter` no longer reports a single letter at a point in data coordinates: a point name
  written with `ax.text` or `ax.annotate`, a pie wedge label, a bar label. A panel letter placed
  in data coordinates is no longer found.
- `check_figure` no longer raises `TypeError` for a line whose marker is a list or array of
  vertices.
- `mplplots install-skill` reports a project or skill directory that it may not search in one line
  with the path, instead of a `PermissionError` traceback.
- The type annotation of `set_palette` accepts RGB and RGBA tuples, such as those of
  `seaborn.color_palette`, as the function already did at run time.
- The style guide's annotation for Cohen's d prints an apostrophe instead of a raised prime, and
  its rules C2 and C3 state the alphas that `plot_distribution` and bars use, as `docs/colors.md`
  now does.
- The documentation says that `assert_figure` emits its `StyleWarning`s only for a figure without
  errors; with errors it raises `StyleError`, which lists the errors alone.
- `docs/styles.md` no longer says that a figure made earlier keeps the old look: fonts, autoscaled
  limits, minor ticks, save resolution and the PDF font type follow the settings in effect when the
  figure is drawn or saved. It also notes the math symbols that the GraphPadPrism style draws as a
  currency sign, the black error-bar caps of the Personal style before Matplotlib 3.10.5, and the
  exponents that sit too high and subscripts that sit too low before Matplotlib 3.11.
- `docs/checking.md` and the style guide say how to hide the names of an axis of items: with
  `ax.tick_params(labelleft=False)`. An empty list of labels leaves an axis of numbers, which
  `axis-ends` then checks.
- `docs/colors.md` says that `get_colors` needs `start=0, end=1` for all colors of a qualitative
  colormap, and that seaborn needs a palette as a list for a numeric `hue` and for the `cmap` of a
  heatmap.
- `docs/colors.md` lists `COASTAL`, which alternates teal and sand, with the thematic palettes
  instead of the single color families, and its swatches of the colormap families now include
  `GREYS`. No palette changes.
- `docs/styles.md` explains three cases: in the Personal style `color` alone does not color markers,
  so the keys of a scatter's `legend_elements()` are black unless they are recolored before the
  legend is made; EPS and PS files written with the Nimbus Sans fallback cannot be read by
  Ghostscript; and before Matplotlib 3.9.1 a very short axis can fail to draw with an
  `IndexError`, which `ax.locator_params(axis="x", nbins=3)` (or `axis="y"`) avoids.

## [0.6.0] - 2026-12-04

The style checker reports a continuous axis that starts or ends between major ticks, and the
style guide names the exception: an axis that counts items. Figures look the same as in 0.5.0,
but `check_figure` now reports an axis of numbers whose limits are not on major ticks.

### Added

- The `axis-ends` rule, a warning: an axis of numbers whose view starts or ends between major
  ticks, as rule L2 of the style guide asks of every panel. A color bar, a secondary axis, and
  an axis whose tick labels are names (string categories, labels written by hand) are not
  checked, and an axis that panels share is reported once.
- Style guide rule L12: an axis that counts items, such as a position in a sequence, runs from
  its first item to its last and is the exception to ending on a major tick; its figure passes
  `ignore={"axis-ends"}`.

## [0.5.0] - 2026-11-22

The GraphPadPrism style reproduces the default graphs of GraphPad Prism 11, measured from the
files Prism exports, and the Personal style draws one minor tick between major ticks. The style
guide asks for `auto_ticks` on every panel, the t interval for every mean, and a palette only
for figures that draw named colors. The README is a short introduction, and the reference
documentation lives in `docs/`. Figures in both styles look different from 0.4.0.

### Changed

- GraphPadPrism style: reproduces the default graphs of GraphPad Prism 11, with every value that
  comes from Prism measured from the SVG and PDF files that Prism 11 exports. Figures look
  different: text is Arial Bold, with 11 pt tick labels, 12 pt axis labels, figure-level labels
  and legend, and 14 pt axes and figure titles (the legend is bold, where Prism draws it
  regular); axis lines and ticks are 1.44 pt wide (Prism's "1 pt"), with outward ticks reaching
  5.4 pt beyond the axis line; minor ticks are off, and 2.7 pt long when turned on; data lines,
  error bars, and caps are 0.72 pt (Prism's "1/2 pt"), data lines have round ends, and caps are
  6.48 pt long; symbols are 5.76 pt across; bars given an edge color get a 2.16 pt border; tick
  labels, axis labels, the title, and legend rows sit at Prism's distances. `docs/styles.md`
  lists where the style departs from Prism, such as Prism's legend outside the plot on the right.
- Personal style: minor ticks split each major interval in two (`xtick.minor.ndivs` and
  `ytick.minor.ndivs` 2), one minor tick between major ticks instead of Matplotlib's three or
  four. `auto_ticks` sets its own minor ticks on linear numeric axes as before. Other axes in the
  Personal style look different, including axes that do not use `auto_ticks` and date or other
  unit axes.
- `check_figure` and `assert_figure` read every text size and weight from the style file: the
  `font-size` rule accepts each size the style sets for a kind of text (`font.size`,
  `axes.labelsize`, `axes.titlesize`, the tick label, legend, and figure text sizes), and
  `font-weight` each weight it sets, in place of `font.size` and regular alone. A figure in the
  GraphPadPrism style passes with the style's 11, 12, and 14 pt bold text. The Personal style
  checks as before.
- The `graphpadprism_*` gallery images use Prism's 3 by 2 in plot area (2 by 2 in for the bar
  chart) and black bar borders, and pass `assert_figure` against the style; the ocean, grouped
  bar, and error bar images place their legend beside the plot, close to where Prism puts it.
- Style guide: rule L2 asks for `auto_ticks` on each panel after plotting, with limits that leave
  five or more major intervals, so one minor tick falls between major ticks; a panel with an axis
  shorter than about 1 in, and a color bar, keep Matplotlib's ticks. Rule L10 gives a color bar's
  major ticks the 2.5 pt length and leaves its minor ticks as the style draws them. Step 4 of the
  skill's workflow and of the rules snippet calls `auto_ticks`, and so do the examples of the
  style guide and the skill.
- Style guide: rule E3 asks for the t interval, mean +/- t(0.975, n - 1) SEM, for every mean, in
  place of a BCa bootstrap interval, which covers only about 85% at n = 5 or 6 and is no better
  than the t interval at larger n, even for skewed data. A BCa interval with at least 10,000
  resamples serves a statistic other than the mean, such as a median or a ratio, from 20
  replicates on; below that, such a statistic is shown by its individual values. The
  `personal_bars` gallery image draws t intervals, and its captions name them.
- Step 2 of the skill's workflow and of the rules snippet takes named colors from the project
  palette, and a figure colored only by color maps needs no palette; rule C1 of the style guide
  says the same.
- The Personal gallery images and the palette figures with numeric axes set their ticks with
  `auto_ticks`, with limits that leave five or more major intervals.
- The README is a short introduction; the reference documentation (styles, ticks, layout, colors,
  plot helpers, saving, checking, coding agents, gallery, development) lives in `docs/`.

### Fixed

- `mpp.use`, `mpp.context`, and `prism_style` first return every setting that any packaged style
  sets to Matplotlib's default, then apply the style. Switching from one packaged style to another
  in a session kept the settings that only the earlier style sets, such as the Personal style's
  black markers and hyphen-minus in a GraphPadPrism figure.

## [0.4.0] - 2026-11-21

The style checker reports overlapping texts, accepts text that a figure emphasizes on purpose, and
checks the outline of a color bar; the style guide gains rules for color bars, dense marks, and
overlapping text. Figures look the same as in 0.3.0, but `check_figure` now reports a color bar
with Matplotlib's default 0.8 pt outline and texts that overlap.

### Added

- `check_figure` and `assert_figure` take `allow_font_weights`: the font weights accepted besides
  regular, as names or numbers, for text that a figure emphasizes on purpose.
- The `text-overlap` rule, a warning: texts whose drawn boxes overlap each other, such as crowded
  tick labels or an annotation over a legend entry. An annotation counts by its text without its
  arrow, and a text at an angle other than a multiple of 90 degrees is not compared.
- Style guide rules for color bars (L10: their own axes passed as `cax`, a 0.6 pt outline, 2.5 pt
  ticks), for artists with thousands of marks (L11: rasterized, never thinned), and against
  overlapping text (S8).

### Changed

- `spine-width` checks the outline of a color bar against the style's minor tick width, 0.6 pt in
  the Personal style, in place of the axis line width: a 0.6 pt outline passes, and Matplotlib's
  default 0.8 pt outline is reported.

## [0.3.0] - 2026-11-21

Adds the Personal style as the default of `mplplots.use()`, a figure toolkit (layout in inches,
color pairs, saving, plot helpers, and a style checker), and an agent skill with its style guide.
Figures made with the GraphPadPrism style look the same as in 0.2.0.

### Added

- The Personal style, `mplplots.styles.Personal`, the default of `mplplots.use()`: Arial Regular
  8 pt for every text element, 0.8 pt axis lines and ticks with minor ticks, no top or right
  spines, ASCII hyphen-minus in tick labels, and files saved uncropped at 600 dpi.
- A style registry in `mplplots.styles`: `DEFAULT_STYLE`, `STYLES`, `style_path`, `use`, and
  `context` apply any packaged style by name. `mplplots.__version__` gives the installed version.
- `mplplots.colors`: `ColorPair` (a role's fill and edge colors), `lighten`, `darken`,
  `relative_luminance`, `contrast_ratio`, `check_palette` (edges darker than fills, unique, and
  above a contrast floor), and the constants `SCATTER_ALPHA`, `BAND_ALPHA`, `LINE_ALPHA`,
  `REFERENCE_LINE`, and `SECONDARY_LINESTYLE`.
- `mplplots.layout`: `grid_inches` lays out a grid of axes from axis lengths, margins, and gaps
  in inches; `figure_size` and `COLUMN_WIDTHS` give journal column widths; `add_shared_ylabel`
  and `align_legends_left` finish multi-panel figures. It also exports the inch helpers of
  `mplplots.utils`.
- `mplplots.export.save_figure` writes PNG, PDF, and SVG at the figure's exact size, byte for
  byte reproducibly, with an optional caption file.
- `mplplots.plots`: `plot_mean_sem`, `plot_distribution`, `significance_stars`, and `box_axes`.
- `mplplots.check`: `check_figure` reports the ways a figure departs from a style as `Issue`s,
  under 14 rules (`RULES`) whose expected values come from the style file; `assert_figure`
  raises `StyleError` on errors and emits a `StyleWarning` per warning.
- The `mplplots` command (also `python -m mplplots`): `styles`, `rules`, `guide`, and
  `install-skill`, which copies the packaged agent skill and its style guide into a project for
  Claude Code and Codex, with `--rules` for the rules snippet and `--check` for stale copies.
- Every public name of the styles and the toolkit is importable from the top-level package
  (`import mplplots as mpp`).
- A Personal gallery: `examples/personal_demo.py` and its five figures in the README.

### Changed

- The README palette images use the Personal style, and the comparison at the top of the README
  shows the Personal style beside Matplotlib's defaults.
- The README describes GraphPadPrism as a style inspired by GraphPad Prism whose values are
  chosen by eye, not measured from Prism's defaults.

## [0.2.0] - 2026-11-16

First tagged release. Figures made with the GraphPadPrism style look different from 0.1.0:
smaller regular text, thinner lines, and saved files that are neither resized nor cropped.

### Changed

- GraphPadPrism style: every text element is Arial Regular 8 pt, including figure titles,
  figure-level labels, and legend titles. It was bold, with a 14 pt base, 12 pt axis labels,
  16 pt titles, 10 pt tick labels, and an 8 pt legend. (#7)
- GraphPadPrism style: saved files are 600 dpi (`savefig.dpi`); the screen stays at 300 dpi. (#7)
- GraphPadPrism style: no figure size is set (it was 4.5 by 3 in). (#7)
- GraphPadPrism style: saved figures are not cropped (`savefig.bbox: tight` removed), so a file
  has exactly the figure's size. Pass `bbox_inches="tight"` to `savefig` to crop. (#9)
- GraphPadPrism style: PDF and PostScript embed fonts as TrueType (Type 42) instead of Type 3,
  so text stays editable; SVG stores glyphs as paths. (#7)
- GraphPadPrism style: axis lines, ticks, and data lines (including error bars) are 1 pt wide.
  Axis lines and ticks were 1.5 pt and data lines 2 pt. (#11)
- README example images use the GraphPadPrism style and Arial throughout, are laid out in round
  inches, and are saved as PNG, SVG, and PDF. Variables in their labels are math text. (#5, #8, #12)

### Added

- `mplplots.utils.add_axes_inches`, `legend_inches`, and `suptitle_inches` place axes (their
  position and axis lengths), legends, and figure titles in inches, as GraphPad Prism sets axis
  lengths. They keep their place when the figure is resized and at any dpi. `LegendCorner` is
  the type of the legend anchor `loc`. (#10)

### Fixed

- `auto_ticks` prefers the smaller tick spacing when two spacings give the same number of
  intervals, so an unset limit moves out only to the nearest major tick. Data from 0 to 2 pi with
  `left=0` now ends at 8 instead of 10. (#6)

## [0.1.0]

Untagged initial version: the GraphPadPrism style (`STYLE_PATH`, `prism_style`), the palettes
in `mplplots.palettes` (`PALETTES`, `set_palette`, `get_colors`), `auto_ticks`, and
`add_custom_fonts`.

[Unreleased]: https://github.com/FridrichMethod/mplplots/compare/v0.8.0...HEAD
[0.8.0]: https://github.com/FridrichMethod/mplplots/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/FridrichMethod/mplplots/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/FridrichMethod/mplplots/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/FridrichMethod/mplplots/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/FridrichMethod/mplplots/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/FridrichMethod/mplplots/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/FridrichMethod/mplplots/releases/tag/v0.2.0
