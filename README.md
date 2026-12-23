<h1 align="center">mplplots</h1>

<p align="center">
  <b>Publication figures from plain Matplotlib.</b><br>
  Two styles and the toolkit that a style file alone cannot provide.
</p>

<p align="center">
  <a href="https://github.com/FridrichMethod/mplplots/actions/workflows/ci.yml"><img src="https://github.com/FridrichMethod/mplplots/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/FridrichMethod/mplplots/releases/latest"><img src="https://img.shields.io/github/v/release/FridrichMethod/mplplots?color=blue" alt="Latest release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.12%2B-blue" alt="Python 3.12+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="#gallery"><b>Gallery</b></a> &middot;
  <a href="#installation">Installation</a> &middot;
  <a href="#quick-start">Quick start</a> &middot;
  <a href="#why-mplplots">Why mplplots</a> &middot;
  <a href="#documentation">Documentation</a>
</p>

<p align="center">
  <a href="docs/gallery.md#showcase"><img src="examples/assets/readme_banner.png" alt="The eleven showcase figures of the gallery as white cards on a dark panel: the bands of graphene, a protein ribbon with its contact maps, reaction-diffusion patterns, a circular genome plot, a free-energy landscape, transient absorption spectra, a map of cell fates, a diffusion model, the activity of a neural population, a directed-evolution campaign and a growth-light experiment" width="100%"></a>
</p>

<p align="center">
  Eleven figures at the size of a journal page. Each is drawn by one script with NumPy, Matplotlib
  and mplplots, from data that the script computes or simulates.<br>
  No LaTeX and no image editor: the file a script saves is the figure you see.<br>
  <a href="docs/gallery.md#showcase"><b>Open the gallery &rarr;</b></a>
</p>

## Gallery

Four of the eleven, shown at 100 pixels per inch, large enough to read:

<p align="center">
  <img src="examples/assets/showcase_graphene.png" alt="Graphene in the tight-binding model: shaded conduction and valence bands that touch at the Dirac points above a hexagonal Brillouin zone, energy contours with pseudospin arrows around one Dirac point, a fan of Landau levels, and a bottom row with the band structure, the density of states and a Hofstadter butterfly colored by Hall conductance" width="700">
</p>
<p align="center">
  <b>Graphene from the tight-binding model.</b><br>
  Bands, Dirac cone, Landau levels and the Hofstadter butterfly, all computed &middot; <a href="examples/scripts/showcase_graphene.py">script</a>
</p>

<p align="center">
  <img src="examples/assets/showcase_genome.png" alt="Circular genome plot with rings for association, chromosome bands, open chromatin and gene density around chords from two hub loci, a zoomed association panel above a gene track, and three panels with p value quantiles, the effects of nine loci in two cohorts, and observed against predicted trait" width="700">
</p>
<p align="center">
  <b>A simulated genome scan.</b><br>
  Association around the genome, the top locus enlarged, and its replication statistics &middot; <a href="examples/scripts/showcase_genome.py">script</a>
</p>

<p align="center">
  <img src="examples/assets/showcase_contacts.png" alt="A ribbon drawing of a synthetic two-domain protein colored by mean C-alpha lDDT in front of gray traces of 16 simulated predictions, above a scatter of the long-range contacts each prediction keeps against the RMSD of Domain 2, beside contact arcs, a split contact map, an aligned-error map and an lDDT track on one residue axis" width="700">
</p>
<p align="center">
  <b>Simulated structure predictions of a synthetic two-domain protein.</b><br>
  The ribbon is drawn in Matplotlib, like everything else &middot; <a href="examples/scripts/showcase_contacts.py">script</a>
</p>

<p align="center">
  <img src="examples/assets/showcase_seedlings.png" alt="Simulated seedlings grown in low, medium and high light, in the GraphPadPrism style: light-response curves of net CO2 assimilation that level off higher with more growth light, with a shaded inset of the lowest flux densities, beside leaf area over 40 days, above leaf mass per area of every plant under significance brackets, columns of the leaf, stem and root fractions with the plants on them, and gross assimilation capacity rising with leaf nitrogen along a regression line" width="700">
</p>
<p align="center">
  <b>A simulated growth-light experiment in the <code>GraphPadPrism</code> style.</b><br>
  Fitted curves, a column scatter with computed significance, and columns with every plant &middot; <a href="examples/scripts/showcase_seedlings.py">script</a>
</p>

<p align="center">
  <a href="docs/gallery.md"><b>All eleven figures, with captions and the scripts that draw them &rarr;</b></a>
</p>

## Installation

```bash
pip install git+https://github.com/FridrichMethod/mplplots.git
```

mplplots needs Python 3.12 or newer and Matplotlib 3.8.1 or newer. It is not on PyPI; to pin a
release, install its tag:
`pip install git+https://github.com/FridrichMethod/mplplots.git@v0.7.0`.
[`CHANGELOG.md`](CHANGELOG.md) lists what each release changed. Install Arial for final figures;
without it the styles fall back to a similar font ([Fonts](docs/styles.md#fonts)). Codex and
Claude Code get the style guide and a figure workflow from the
[agent skill](docs/coding-agents.md).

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
and the caption draft `figures/signal_caption.txt`.

Already have a plotting script? Each style is an ordinary Matplotlib style file, so one line
restyles it, with no other mplplots code:

```python
import matplotlib.pyplot as plt

plt.style.use("mplplots.styles.Personal")  # or "mplplots.styles.GraphPadPrism"
```

## Why mplplots

Matplotlib's defaults suit a screen, not a journal page:

<table>
  <tr>
    <th>Matplotlib defaults</th>
    <th><code>Personal</code> style + <code>auto_ticks</code></th>
  </tr>
  <tr>
    <td><img src="examples/assets/default_style.png" alt="Sine and cosine plotted with Matplotlib's default style" width="640"></td>
    <td><img src="examples/assets/personal_style.png" alt="The same plot in the Personal style with auto_ticks: Arial 8 pt text, no top or right spines, one minor tick between major ticks" width="300"></td>
  </tr>
</table>

Both images are shown at the same scale: Matplotlib's default 6.4 by 4.8 in canvas, and a 3 by
2.25 in figure that fits a 3.5 in journal column, with all text at 8 pt. Math text needs no LaTeX
installation.

<table>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/styles.md">Two styles</a></b><br><code>Personal</code>, the default: Arial 8 pt text, thin 0.8 pt axes, and no top or right spines. <code>GraphPadPrism</code>: the default graphs of GraphPad Prism 11, measured from the files Prism exports.</td>
    <td width="50%" valign="top"><b><a href="docs/ticks.md">Prism-like ticks</a></b><br><code>auto_ticks</code> picks about six round major ticks and starts and ends each axis on a major tick.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/layout.md">Layout in inches</a></b><br>Set each axis length directly, as Prism does, or start from a journal column width (3.5, 5, or 7 in). The saved file has exactly the figure's size.</td>
    <td width="50%" valign="top"><b><a href="docs/colors.md">Curated colors</a></b><br>25 hand-picked palettes, six colormap families, and color pairs that give each condition a line color and a pale fill, with a contrast check.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/plots.md">Plot helpers</a></b><br>Mean +/- SEM bands and binned distributions in one fixed form, and significance stars from p-values.</td>
    <td width="50%" valign="top"><b><a href="docs/saving.md">Reproducible files</a></b><br>PNG at 600 dpi, SVG, and PDF with editable TrueType text. Saving the same figure again writes the same bytes.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/checking.md">A style check</a></b><br><code>assert_figure</code> fails on off-style text sizes and fonts, framed legends, and text that runs off the canvas, and warns about stray spines and overlapping labels.</td>
    <td width="50%" valign="top"><b><a href="docs/coding-agents.md">An agent skill</a></b><br>Gives Codex and Claude Code the Personal style guide and a workflow for creating, restyling and reviewing publication figures.</td>
  </tr>
</table>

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
