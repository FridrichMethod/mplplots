# mplplots

[![CI](https://github.com/FridrichMethod/mplplots/actions/workflows/ci.yml/badge.svg)](https://github.com/FridrichMethod/mplplots/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Publication figures from plain Matplotlib.** Matplotlib's defaults suit a screen, not a journal
page. mplplots adds two styles and the toolkit that a style file alone cannot provide: axes
measured in inches, Prism-like ticks, curated palettes, reproducible export, and a checker that
tests each finished figure against its style. Math text needs no LaTeX installation.

<table>
  <tr>
    <th>Matplotlib defaults</th>
    <th><code>mplplots.styles.Personal</code> + <code>auto_ticks</code></th>
  </tr>
  <tr>
    <td><img src="examples/default_style.png" alt="Sine and cosine plotted with Matplotlib's default style" width="640"></td>
    <td><img src="examples/personal_style.png" alt="The same plot in the Personal style with auto_ticks: Arial 8 pt text, no top or right spines, one minor tick between major ticks" width="300"></td>
  </tr>
</table>

Both images are shown at the same scale: Matplotlib's default 6.4 by 4.8 in canvas, and a 3 by
2.25 in figure that fits a 3.5 in journal column, with all text at 8 pt.

## Why mplplots

- **[Two styles](docs/styles.md).** `Personal`, the default: Arial 8 pt text, thin 0.8 pt axes,
  and no top or right spines. `GraphPadPrism`: the default graphs of GraphPad Prism 11, measured
  from the files Prism exports.
- **[Prism-like ticks](docs/ticks.md).** `auto_ticks` picks about six round major ticks and starts
  and ends each axis on a major tick; the Personal style puts one minor tick halfway between major
  ticks.
- **[Layout in inches](docs/layout.md).** Set each axis length directly, as Prism does, or start
  from a journal column width (3.5, 5, or 7 in); the saved file has exactly the figure's size.
- **[Curated colors](docs/colors.md).** 25 hand-picked palettes, six colormap families, and
  `ColorPair`s that give each condition a line color and a pale fill, with a contrast check.
- **[Plot helpers](docs/plots.md).** Mean +/- SEM bands and binned distributions in one fixed
  form, and significance stars from p-values.
- **[Reproducible files](docs/saving.md).** PNG at 600 dpi, SVG, and PDF with editable TrueType
  text instead of the Type 3 fonts that some journal checks reject; saving the same figure again
  writes the same bytes.
- **[A style check](docs/checking.md).** `assert_figure` fails on off-style text sizes and fonts,
  framed legends, and text that runs off the canvas, and warns about stray spines and overlapping
  labels.
- **[Agent skill](docs/coding-agents.md).** Give Codex and Claude Code the Personal style guide
  and a workflow for creating, restyling and reviewing publication figures.

## Installation

```bash
pip install git+https://github.com/FridrichMethod/mplplots.git
```

mplplots needs Python 3.12 or newer and Matplotlib 3.8.1 or newer. It is not on PyPI; to pin a
release, install its tag:
`pip install git+https://github.com/FridrichMethod/mplplots.git@v0.6.0`.
[`CHANGELOG.md`](CHANGELOG.md) lists what each release changed. Install Arial for final figures;
without it the styles fall back to a similar font without warnings (see
[Fonts](docs/styles.md#fonts)).

### Agent skill

For all projects, download [install_skill.py](https://raw.githubusercontent.com/FridrichMethod/mplplots/main/install_skill.py)
from `main` and run `python3 -I -B install_skill.py --client all` (Windows uses `python`).
Rerun the downloaded installer to update. It needs Git and Python 3.11+ and writes regular
files in `~/.agents/skills/mplplots/` and `~/.claude/skills/mplplots/`. Each project still
needs the Python package for plotting. For a single project, use
`mplplots install-skill --project .`. See [installation and usage](docs/coding-agents.md).

## Quick start

```python
import numpy as np

import mplplots as mpp

mpp.use()  # the Personal style, before the first figure is created

TREATED = mpp.ColorPair(fill="#c7e9c0", edge="#4f9d58")  # one role of a project palette

t = np.linspace(0, 10, 101)
mean, sem = 1 - np.exp(-t / 2), np.full_like(t, 0.05)

fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)  # 2.5 by 1.5 in axes in a 3.3 by 2 in figure
mpp.plot_mean_sem(ax, t, mean, sem, fill=TREATED.fill, edge=TREATED.edge, label="Treated")
mpp.auto_ticks(ax, left=0, right=10, bottom=0, top=1.2)  # round ticks, after plotting
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
ax.legend(loc="lower right")

mpp.assert_figure(fig)  # raises StyleError if the figure breaks a rule of the style
mpp.save_figure(fig, "figures/signal", caption="Mean of n = 6 replicates; the band is 1 SEM.")
```

`save_figure` writes `figures/signal.png` (600 dpi), `.pdf` and `.svg`, each exactly 3.3 by 2 in,
and the caption draft `figures/signal_caption.txt`. The functions and constants of the styles and
the toolkit are all importable from the top-level package, as `mpp.<name>`; the palettes live in
`mplplots.palettes`.

Already have a plotting script? Each style is an ordinary Matplotlib style file, so one line
restyles it, with no other mplplots code:

```python
import matplotlib.pyplot as plt

plt.style.use("mplplots.styles.Personal")  # or "mplplots.styles.GraphPadPrism"
```

## Gallery

Four of the showcase figures, each drawn by one script from data that it computes or simulates,
three in the Personal style and one in the GraphPadPrism style:

<table>
  <tr>
    <td colspan="2"><img src="examples/showcase_graphene.png" alt="Graphene in the tight-binding model: shaded conduction and valence bands that touch at the Dirac points above a hexagonal Brillouin zone, energy contours with pseudospin arrows around one Dirac point, a fan of Landau levels, and a bottom row with the band structure, the density of states and a Hofstadter butterfly colored by Hall conductance" width="700"></td>
  </tr>
  <tr>
    <td colspan="2">Graphene from the tight-binding model: bands, Dirac cone, Landau levels and the Hofstadter butterfly, all computed (<a href="examples/showcase_graphene.py">script</a>)</td>
  </tr>
  <tr>
    <td colspan="2"><img src="examples/showcase_genome.png" alt="Circular genome plot with rings for association, chromosome bands, open chromatin and gene density around chords from two hub loci, a zoomed association panel above a gene track, and three panels with p value quantiles, the effects of nine loci in two cohorts, and observed against predicted trait" width="700"></td>
  </tr>
  <tr>
    <td colspan="2">A simulated genome scan: association around the genome, the top locus enlarged, and its replication statistics (<a href="examples/showcase_genome.py">script</a>)</td>
  </tr>
  <tr>
    <td colspan="2"><img src="examples/showcase_contacts.png" alt="A ribbon drawing of a synthetic two-domain protein colored by mean C-alpha lDDT in front of gray traces of 16 simulated predictions, above a scatter of the long-range contacts each prediction keeps against the RMSD of Domain 2, beside contact arcs, a split contact map, an aligned-error map and an lDDT track on one residue axis" width="700"></td>
  </tr>
  <tr>
    <td colspan="2">Simulated structure predictions of a synthetic two-domain protein, with a ribbon drawn in Matplotlib (<a href="examples/showcase_contacts.py">script</a>)</td>
  </tr>
  <tr>
    <td colspan="2"><img src="examples/showcase_seedlings.png" alt="Simulated seedlings grown in low, medium and high light, in the GraphPadPrism style: light-response curves of net CO2 assimilation that level off higher with more growth light, with a shaded inset of the lowest flux densities, beside leaf area over 40 days, above leaf mass per area of every plant under significance brackets, columns of the leaf, stem and root fractions with the plants on them, and gross assimilation capacity rising with leaf nitrogen along a regression line" width="700"></td>
  </tr>
  <tr>
    <td colspan="2">A simulated growth-light experiment in the <code>GraphPadPrism</code> style: fitted light-response and growth curves, a column scatter with computed significance, and columns with every plant (<a href="examples/showcase_seedlings.py">script</a>)</td>
  </tr>
</table>

The other showcase figures and every example figure, with the script that draws it, are in the
[gallery](docs/gallery.md).

## Documentation

| Page | What it covers |
| --- | --- |
| [Styles](docs/styles.md) | `Personal` and `GraphPadPrism`: applying and combining them, every setting they change, fonts |
| [Ticks](docs/ticks.md) | The minor ticks of the styles and `auto_ticks` |
| [Layout in inches](docs/layout.md) | Axes, legends, and titles placed in inches, grids of panels, margins, colorbars |
| [Colors](docs/colors.md) | Palettes, colormap families, color cycles, `get_colors`, and color pairs |
| [Plot helpers](docs/plots.md) | Mean +/- SEM bands, binned distributions, significance stars, boxed axes |
| [Saving figures](docs/saving.md) | `save_figure`: formats, exact size, and reproducible output |
| [Checking a figure](docs/checking.md) | `check_figure`, `assert_figure`, and the rules they test |
| [For coding agents](docs/coding-agents.md) | The skill, the rules snippet, the style guide, and the `mplplots` command |
| [Gallery](docs/gallery.md) | The showcase figures, every other example figure and how to regenerate the images |
| [Development](docs/development.md) | Setting up a clone, the checks, and CI |

The [documentation index](docs/README.md) lists the same pages.

## License

[MIT](LICENSE), copyright 2025 Zhaoyang Li.
