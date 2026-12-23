<h1 align="center">
  <img src="examples/assets/readme_logo.svg" alt="mplplots" width="350">
</h1>

<p align="center">
  <b>Publication figures in Matplotlib.</b><br>
  Pastel colors, precise layouts and SVG export.
</p>

<p align="center">
  <a href="docs/gallery.md#showcase"><img src="examples/assets/readme_banner.svg" alt="Ten Personal figures in three rows on white. The first row shows graphene bands, a protein ribbon and reaction-diffusion patterns." width="100%"></a>
</p>

<p align="center">
  <a href="docs/gallery.md#showcase"><b>Gallery (10)</b></a> &middot;
  <a href="#installation">Install</a> &middot;
  <a href="#quick-start">Quick&nbsp;start</a> &middot;
  <a href="#documentation">Docs</a>
</p>

## Gallery

These four figures use the **Personal** style. Each script computes or simulates the data, draws
the panels and saves a **7-inch-wide figure** as an SVG, a PDF and a 600 dpi PNG. The SVGs
shown here keep the axes and labels sharp as you zoom.

<p align="center">
  <img src="examples/assets/showcase_graphene.svg" alt="Peach and pale blue energy bands touch above a hexagonal zone. A close-up shows one Dirac point. The lower panels align the band structure, density of states and Hofstadter butterfly by energy." width="700">
</p>
<p align="center">
  <b>Graphene bands.</b> A tight-binding model gives the energies behind the surfaces, contours and butterfly.<br>
  <a href="examples/scripts/showcase_graphene.py">Python script</a> &middot; <a href="examples/assets/showcase_graphene.svg">SVG</a> &middot; <a href="examples/assets/showcase_graphene.pdf">PDF</a> &middot; <a href="docs/gallery.md#graphene-bands">Figure notes</a>
</p>

<p align="center">
  <img src="examples/assets/showcase_genome.svg" alt="A circular scan of 12 simulated chromosomes. Coral and blue chords highlight two of nine loci. The strongest peak opens into a regional plot below, with replication results on the right." width="700">
</p>
<p align="center">
  <b>A circular genome scan.</b> This simulation was selected to show all nine loci among 60,000 markers.<br>
  <a href="examples/scripts/showcase_genome.py">Python script</a> &middot; <a href="examples/assets/showcase_genome.svg">SVG</a> &middot; <a href="examples/assets/showcase_genome.pdf">PDF</a> &middot; <a href="docs/gallery.md#circular-genome-scan">Figure notes</a>
</p>

<p align="center">
  <img src="examples/assets/showcase_contacts.svg" alt="A pale blue and mint protein ribbon over 16 simulated structures. Coral marks contacts between domains in the ribbon, paired scatter, arcs and contact map. An error map and a local accuracy profile share the residue axis." width="700">
</p>
<p align="center">
  <b>A protein ribbon drawn in Matplotlib.</b> Compare a synthetic fold with 16 predictions from a selected simulation.<br>
  <a href="examples/scripts/showcase_contacts.py">Python script</a> &middot; <a href="examples/assets/showcase_contacts.svg">SVG</a> &middot; <a href="examples/assets/showcase_contacts.pdf">PDF</a> &middot; <a href="docs/gallery.md#protein-contacts">Figure notes</a>
</p>

<p align="center">
  <img src="examples/assets/showcase_diffusion.svg" alt="A density map splits into five modes. Smooth ODE paths and jagged SDE paths run above two rows of samples forming a spiral. Three plots compare outcome information, endpoints and sampler error." width="700">
</p>
<p align="center">
  <b>From noise to a spiral.</b> Compare two diffusion samplers at the same six time points.<br>
  <a href="examples/scripts/showcase_diffusion.py">Python script</a> &middot; <a href="examples/assets/showcase_diffusion.svg">SVG</a> &middot; <a href="examples/assets/showcase_diffusion.pdf">PDF</a> &middot; <a href="docs/gallery.md#diffusion-models">Figure notes</a>
</p>

<p align="center">
  <a href="docs/gallery.md#showcase"><b>All ten Personal figures with Python scripts, PDFs and SVGs &rarr;</b></a>
</p>

## Installation

<a href="https://github.com/FridrichMethod/mplplots/actions/workflows/ci.yml"><img src="https://github.com/FridrichMethod/mplplots/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<a href="https://github.com/FridrichMethod/mplplots/releases/latest"><img src="https://img.shields.io/github/v/release/FridrichMethod/mplplots?color=blue" alt="Latest release"></a>
<a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.12%2B-blue" alt="Python 3.12+"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>

```bash
python -m pip install mplplots
```

The [PyPI package](https://pypi.org/project/mplplots/) requires Python 3.12+ and Matplotlib
3.8.1+. To install the latest [release](CHANGELOG.md) from its GitHub tag, use
`pip install git+https://github.com/FridrichMethod/mplplots.git@v0.8.0`.

The Personal style falls back to a similar font if [Arial](docs/styles.md#fonts) is missing.
[Running the gallery scripts](docs/gallery.md#regenerating-the-images) requires Arial and a
checkout of the repository.

## Quick start

To restyle an existing script, add this before creating the first figure.

```python
import matplotlib.pyplot as plt

plt.style.use("mplplots.styles.Personal")
```

For control over the final dimensions, build the axes in inches. This example plots the mean of
six simulated responses with a band of one standard error.

```python
import numpy as np

import mplplots as mpp

mpp.use()  # Personal
treated = mpp.ColorPair(fill="#c7e9c0", edge="#4f9d58")

t = np.linspace(0, 10, 101)
rates = np.random.default_rng(0).uniform(0.2, 0.8, size=(6, 1))
signals = 1 - np.exp(-rates * t)
mean = signals.mean(axis=0)
sem = signals.std(axis=0, ddof=1) / np.sqrt(len(signals))

fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)
mpp.plot_mean_sem(ax, t, mean, sem, fill=treated.fill, edge=treated.edge, label="Treated")
mpp.auto_ticks(ax, left=0, right=10, bottom=0, top=1.2)
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
ax.legend(loc="lower right")

mpp.assert_figure(fig)
mpp.save_figure(fig, "figures/signal", caption="Mean +/- 1 SEM over 6 simulated responses.")
```

`save_figure` writes `figures/signal.png` (600 dpi), `.pdf` and `.svg`, each exactly 3.3 by 2 in,
and the caption draft `figures/signal_caption.txt`.

## Why mplplots

The examples pair pale fills with stronger outlines. Direct labels and dashed lines keep
the groups distinct in grayscale.

<p align="center">
  <img src="examples/assets/personal_mean_sem.svg" alt="Three directly labeled profiles with standard error bands, a dashed line for stimulation and a horizontal threshold" width="450">
  <img src="examples/assets/personal_distribution.svg" alt="Overlapping reference and treatment distributions with solid and dashed outlines" width="330">
</p>

[See how these plots are built](docs/gallery.md#personal-style) or
[browse the 25 palettes](docs/colors.md#color-palettes).

<table>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/styles.md">Personal style</a></b><br>Arial 8 pt text, 0.8 pt axes and open top and right edges. Apply it to an existing Matplotlib script in one line.</td>
    <td width="50%" valign="top"><b><a href="docs/ticks.md">Round ticks</a></b><br><code>auto_ticks</code> picks about six round major ticks and starts and ends each axis on a major tick.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/layout.md">Layout in inches</a></b><br>Set each axis length directly or start from a journal column width (3.5, 5, or 7 in). The saved file has exactly the figure's size.</td>
    <td width="50%" valign="top"><b><a href="docs/colors.md">Curated colors</a></b><br>25 hand-picked palettes, six colormap families, and color pairs that give each condition a line color and a pale fill, with a contrast check.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/plots.md">Plot helpers</a></b><br>Mean +/- SEM bands and binned distributions in one fixed form, and significance stars from p-values.</td>
    <td width="50%" valign="top"><b><a href="docs/saving.md">Reproducible files</a></b><br>SVG with outlined text, PDF with editable TrueType text and PNG at 600 dpi. Saving the same figure again writes the same bytes.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b><a href="docs/checking.md">A style check</a></b><br><code>assert_figure</code> fails on off-style text sizes and fonts, framed legends, and text that runs off the canvas, and warns about stray spines and overlapping labels.</td>
    <td width="50%" valign="top"><b><a href="docs/coding-agents.md">An agent skill</a></b><br>Gives Codex and Claude Code the Personal style guide and a workflow for creating, restyling and reviewing publication figures.</td>
  </tr>
</table>

## Documentation

| Page | What it covers |
| --- | --- |
| [Styles](docs/styles.md) | Applying the Personal style, settings, fonts and the full style reference |
| [Ticks](docs/ticks.md) | The minor ticks of the styles and `auto_ticks` |
| [Layout in inches](docs/layout.md) | Axes, legends, and titles placed in inches, grids of panels, margins, colorbars |
| [Colors](docs/colors.md) | Palettes, colormap families, color cycles, `get_colors`, and color pairs |
| [Plot helpers](docs/plots.md) | Mean +/- SEM bands, binned distributions, significance stars, boxed axes |
| [Saving figures](docs/saving.md) | Formats, exact size and reproducible output with `save_figure` |
| [Checking a figure](docs/checking.md) | `check_figure`, `assert_figure`, and the rules they test |
| [For coding agents](docs/coding-agents.md) | The skill, the rules snippet, the style guide, and the `mplplots` command |
| [Gallery](docs/gallery.md) | The showcase figures, every other example figure and how to regenerate the images |
| [Development](docs/development.md) | Setting up a clone, the checks, and CI |

The [documentation index](docs/README.md) lists the same pages.

## License

[MIT](LICENSE), copyright 2025 Zhaoyang Li.
