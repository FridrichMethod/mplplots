# Gallery

The scripts in [`examples/scripts/`](../examples/scripts/) generate the figures in the README
and documentation. Each showcase has its own script. Three demos draw the other plots, and
`readme_banner.py` assembles the showcase images on one canvas.

## Showcase

Figures at the size and density of a main figure in a journal: 7 in wide, one dominant panel and the
panels that support it, laid out with the helpers of [Layout in inches](layout.md) and checked with
[`assert_figure`](checking.md). They are drawn in the Personal style, except the last, which is in
the GraphPadPrism style. Each comes from its own script, `examples/scripts/showcase_<name>.py`. No figure
shows a measurement: the data are computed from a model or simulated from a seeded generator in the
script, and each caption says which.

<table>
  <tr>
    <td><img src="../examples/assets/showcase_graphene.svg" alt="Graphene in the tight-binding model: shaded conduction and valence bands that touch at the Dirac points above a hexagonal Brillouin zone, energy contours with pseudospin arrows around one Dirac point, a fan of Landau levels, and a bottom row with the band structure, the density of states and a Hofstadter butterfly colored by Hall conductance" width="700"></td>
  </tr>
  <tr>
    <td>Graphene, computed from the tight-binding model: the two bands over the Brillouin zone, contours and pseudospin around a Dirac point, and the bands, the density of states and the spectrum in a magnetic field on one energy axis, with each gap colored by its Hall conductance. Script: <a href="../examples/scripts/showcase_graphene.py"><code>showcase_graphene.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_contacts.svg" alt="A ribbon drawing of a synthetic two-domain protein colored by mean C-alpha lDDT in front of gray traces of 16 simulated predictions, above a scatter of the long-range contacts each prediction keeps against the RMSD of Domain 2, beside contact arcs, a split contact map, an aligned-error map and an lDDT track on one residue axis" width="700"></td>
  </tr>
  <tr>
    <td>Sixteen simulated predictions of a synthetic two-domain protein: the reference fold, colored by its mean C-alpha lDDT, in front of the predicted Domain 2, beside the long-range contacts, the contact map, the aligned error and the lDDT on one residue axis. The scatter gives the share of the reference's long-range contacts that each prediction keeps (recall), between the domains and elsewhere, against the RMSD of its Domain 2. Its seed was chosen: over 16 seeds, the rank correlation between the domains runs from -0.05 to -0.81, and it is -0.53 here. Script: <a href="../examples/scripts/showcase_contacts.py"><code>showcase_contacts.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_genome.svg" alt="Circular genome plot with rings for association, chromosome bands, open chromatin and gene density around chords from two hub loci, a zoomed association panel above a gene track, and three panels with p value quantiles, the effects of nine loci in two cohorts, and observed against predicted trait" width="700"></td>
  </tr>
  <tr>
    <td>A simulated genome scan of 60,000 markers in 3,000 people, with a seed under which it finds all nine simulated loci: association, chromosome bands, open chromatin, gene density and regulatory chords around the circle, with the top locus enlarged above its genes. On the right, the p value quantiles against the envelope of 400 permuted scans, the effects of nine loci in two cohorts with 95% confidence intervals, and the observed trait by decile of a score built from the discovery effects. Script: <a href="../examples/scripts/showcase_genome.py"><code>showcase_genome.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_patterns.svg" alt="Phase diagram of the Gray-Scott model over kill rate and feed rate, filled with its own simulated holes, stripes, spots and waves under three stability curves, beside close-ups of a labyrinth, spots and self-replicating spots, above a space-time plot of a replicating pulse and three power spectra" width="700"></td>
  </tr>
  <tr>
    <td>Gray-Scott reaction-diffusion patterns, all simulated: one domain whose kill and feed rates vary slowly in space, under its computed stability curves, with corners of three periodic simulations, a pulse that replicates in one dimension, and the power spectra of the three fields. The map is a snapshot whose waves and replicating spots never settle, and a finer grid changes the printed wavelengths by up to 3%. Script: <a href="../examples/scripts/showcase_patterns.py"><code>showcase_patterns.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_cells.svg" alt="Simulated single-cell atlas: an embedding in which a ring of cycling cells leads through two decisions to four colored fates, an alluvial chart of cell states over seven days, three gene programs along pseudotime, and a dot plot of marker genes beside the lineage tree" width="700"></td>
  </tr>
  <tr>
    <td>A single-cell differentiation simulated from one generative model, under a chosen seed: the embedding of 17,500 cells with the flow of the model and its decisions, the states of the same cells from day 0 to 6, three gene programs along pseudotime (mean, bands of 1 SD across cells), and the marker genes of each state beside the lineage tree. Script: <a href="../examples/scripts/showcase_cells.py"><code>showcase_cells.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_landscape.svg" alt="Contour map of a free-energy landscape with three basins joined by a color-graded minimum free-energy path and two thin transition paths, framed by free-energy profiles along both axes, with an inset of the energy along the path, a time trace of one walker and bars of state occupancy" width="700"></td>
  </tr>
  <tr>
    <td>The free-energy landscape of the Mueller-Brown potential with its minimum free-energy path and two simulated transition paths, picked as examples, framed by the profiles along <i>x</i>, along <i>y</i> and along the path, above one walker over time, picked for its many transitions, and the occupancy of the three states. Curves and bars are computed exactly; the dots are means over 40 simulated Langevin walkers with 95% t intervals. Script: <a href="../examples/scripts/showcase_landscape.py"><code>showcase_landscape.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_spectra.svg" alt="A heat map of simulated transient absorption over pump-probe delay and probe wavelength with colored carets where it is cut, kinetic traces below it and spectra at three delays beside it with global-fit lines, a kinetic scheme from A to B to C to the ground state, and a bottom row with true and fitted species spectra, three fitted time constants with their errors, and the singular values of the data and of the residual" width="700"></td>
  </tr>
  <tr>
    <td>Transient absorption simulated from a sequential model, A to B to C to the ground state with time constants of 0.8, 30 and 1200 ps, Gaussian bands, a 0.15 ps instrument response and seeded Gaussian noise (seed 0, the first tried), with its global fit: the map is cut at the carets, for each species at the delay of its largest fitted population and at the maximum of its fitted spectrum; dots are simulated data, lines the fit. Below, the fitted spectra over the true ones, the fitted time constants (bars and &plusmn; are 95% confidence intervals), and the singular values of the data and of the residual: three components stand above the noise, and the fit leaves none. The fit assumes that the time constants increase along the chain: every order of the same three fits the data equally well, each with other spectra. Script: <a href="../examples/scripts/showcase_spectra.py"><code>showcase_spectra.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_neurons.svg" alt="Spike raster of 150 simulated neurons sorted by preferred direction above the population rate and the decoded reach directions, beside eight spiral trajectories in the plane of two principal components, polar tuning curves of three neurons inside a color wheel, and ridge plots of their rates" width="700"></td>
  </tr>
  <tr>
    <td>Simulated spikes of 150 neurons around a reach: one trial over the mean rates, the population rate and the direction decoded from 96 held-out trials, beside the mean trajectories of eight reaches on the two leading principal components (PC 1 horizontal) of what differs between the reaches, and the tuning of three neurons with Poisson regression fits. Bands and bars are 95% t intervals over 40 trials, and color is direction in every panel. Script: <a href="../examples/scripts/showcase_neurons.py"><code>showcase_neurons.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_diffusion.svg" alt="Diffusion from noise to data: a dark density map fans out from one Gaussian into five modes with smooth ODE paths and jagged SDE paths, above two filmstrips of a point cloud becoming a two-arm spiral, and three panels on outcome information, path ends against starts, and sampler error" width="700"></td>
  </tr>
  <tr>
    <td>Sampling by diffusion, computed from Gaussian mixtures with a closed-form score: the density of a five-mode mixture from noise to data with probability flow ODE paths and reverse SDE paths, and samples of a two-arm spiral at the same times. Below, how early the outcome is decided, the end of each path against its start, and the error of three samplers against the number of score evaluations. The frames at <i>t</i> = 1.0, 0.8 and 0.6 look alike, as the map above them does there: under this schedule the distribution stays close to the noise until then. Script: <a href="../examples/scripts/showcase_diffusion.py"><code>showcase_diffusion.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_evolution.svg" alt="A simulated directed-evolution campaign: a lineage tree colored by activity beside a matrix of its substitutions, per-round activity distributions, activity against folding cost with a Pareto front, a sequence logo of the final library, and each substitution's effect in the parent against its effect where it was made" width="700"></td>
  </tr>
  <tr>
    <td>A directed-evolution campaign simulated on one NK fitness landscape, under a chosen seed: the variants carried forward through ten rounds as a tree colored by activity, with the substitutions of each tip beside it, each round's library with its best variant, and activity against folding cost with the Pareto front. Below, the final library as a sequence logo, with residues under 0.25 bits as gray blocks, and the effect of each kept substitution in the parent against its effect where it was made, with a least-squares fit. Script: <a href="../examples/scripts/showcase_evolution.py"><code>showcase_evolution.py</code></a>.</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/showcase_seedlings.svg" alt="Simulated seedlings grown in low, medium and high light, in the GraphPadPrism style: light-response curves of net CO2 assimilation that level off higher with more growth light, with a shaded inset of the lowest flux densities, beside leaf area over 40 days, above leaf mass per area of every plant under significance brackets, columns of the leaf, stem and root fractions with the plants on them, and gross assimilation capacity rising with leaf nitrogen along a regression line" width="700"></td>
  </tr>
  <tr>
    <td>The one showcase figure in the GraphPadPrism style: a simulated growth-light experiment with eight seedlings each in low, medium and high light. Bars are the 95% confidence interval of the mean (Student's <i>t</i>, <i>n</i> = 8 plants); in the panels of curves an interval that reaches less than 5.5 pt from its mean is not drawn. The curves are a non-rectangular hyperbola and a logistic curve, fitted by least squares to all plants of a treatment. The inset stretches the shaded range, and in it the symbols of low and high light are moved 10 &micro;mol m<sup>-2</sup> s<sup>-1</sup> to the left and to the right, so that the three do not hide each other. LMA is leaf mass per area; ** is <i>P</i> &lt; 0.01 and *** <i>P</i> &lt; 0.001 in Welch's <i>t</i> tests with Holm's correction. Gross <i>A</i><sub>max</sub> is the asymptote of the gross rate in a hyperbola fitted to each plant, and its regression on leaf nitrogen runs across all 24 plants, so it shows the trend across treatments, not within one. The seed, 0, was not chosen, but the spreads of the model were tuned while looking at this figure. Script: <a href="../examples/scripts/showcase_seedlings.py"><code>showcase_seedlings.py</code></a>.</td>
  </tr>
</table>

## Style comparison

The same plot with Matplotlib's defaults, drawn by
[`examples/scripts/styles_demo.py`](../examples/scripts/styles_demo.py), and in the Personal style with
`auto_ticks`, drawn by [`examples/scripts/personal_demo.py`](../examples/scripts/personal_demo.py) in the layout
of [Layout in inches](layout.md#axes-legends-and-titles):

<table>
  <tr>
    <th>Matplotlib defaults</th>
    <th><code>mplplots.styles.Personal</code> + <code>auto_ticks</code></th>
  </tr>
  <tr>
    <td><img src="../examples/assets/default_style.svg" alt="Sine and cosine plotted with Matplotlib's default style" width="640"></td>
    <td><img src="../examples/assets/personal_style.svg" alt="The same plot in the Personal style with auto_ticks: Arial 8 pt text, no top or right spines, one minor tick between major ticks" width="300"></td>
  </tr>
</table>

## Personal style

Generated by [`examples/scripts/personal_demo.py`](../examples/scripts/personal_demo.py), which also produces the
Personal image of the [style comparison](#style-comparison). Each figure sets its ticks with
[`auto_ticks`](ticks.md#auto_ticks), and every figure passes `assert_figure`:

<table>
  <tr>
    <td><img src="../examples/assets/personal_mean_sem.svg" alt="Mean and SEM bands with a dashed second state and a threshold line" width="450"></td>
    <td><img src="../examples/assets/personal_distribution.svg" alt="Two binned distributions as filled curves" width="330"></td>
  </tr>
  <tr>
    <td><code>plot_mean_sem</code> bands, a second state in <code>SECONDARY_LINESTYLE</code>, and a <code>REFERENCE_LINE</code> threshold</td>
    <td><code>plot_distribution</code> curves with their legend proxies</td>
  </tr>
  <tr>
    <td><img src="../examples/assets/personal_grid.svg" alt="A 2 by 2 grid of panels with replicate dots and fitted curves" width="410"></td>
    <td><img src="../examples/assets/personal_bars.svg" alt="Grouped bars with replicate dots, confidence intervals, and significance stars" width="360"></td>
  </tr>
  <tr>
    <td>A 2 by 2 <code>grid_inches</code> layout with shared axes and <code>add_shared_ylabel</code></td>
    <td>Filled and hollow bars, 95% t intervals, replicates, and <code>significance_stars</code></td>
  </tr>
</table>

## GraphPadPrism style

Generated by [`examples/scripts/styles_demo.py`](../examples/scripts/styles_demo.py), in the GraphPadPrism style,
on Prism's default 3 by 2 in plot area (2 by 2 in for the five bars). Every figure passes
`assert_figure` against the style, and a legend beside the plot starts 0.4 in to its right, at its
top, within about 0.7 pt of where Prism puts it:

<table>
  <tr>
    <td><img src="../examples/assets/graphpadprism_style.svg" alt="Sine and cosine in the GraphPadPrism style: Arial Bold text, 1.44 pt axes, outward ticks, thin lines" width="400"></td>
    <td><img src="../examples/assets/graphpadprism_bar.svg" alt="Bar chart in the GraphPadPrism style with black bar borders" width="300"></td>
  </tr>
  <tr>
    <td>The comparison plot in the GraphPadPrism style</td>
    <td>Bar chart colored with <code>BLUES[:5]</code>, with Prism's black borders</td>
  </tr>
  <tr>
    <td colspan="2"><img src="../examples/assets/graphpadprism_ocean.svg" alt="Multi-line plot with the legend beside it" width="550"></td>
  </tr>
  <tr>
    <td colspan="2">Phase-shifted waves in <code>OCEAN</code></td>
  </tr>
  <tr>
    <td colspan="2"><img src="../examples/assets/graphpadprism_grouped_bar.svg" alt="Grouped bar chart with the legend beside it" width="550"></td>
  </tr>
  <tr>
    <td colspan="2">Grouped bar chart in <code>AUTUMN</code>, with Prism's black borders</td>
  </tr>
  <tr>
    <td colspan="2"><img src="../examples/assets/graphpadprism_errorbar.svg" alt="Error bar plot with the legend beside it" width="550"></td>
  </tr>
  <tr>
    <td colspan="2">Group means with x and y error bars in <code>CORAL</code></td>
  </tr>
</table>

## Palettes

Generated by [`examples/scripts/palettes_demo.py`](../examples/scripts/palettes_demo.py), which also produces the
palette swatches and the `get_colors` figure of [Colors](colors.md#color-palettes):

<table>
  <tr>
    <td><img src="../examples/assets/custom_multiline.svg" alt="Multi-line plot" width="450"></td>
    <td><img src="../examples/assets/dusk_hbar.svg" alt="Horizontal bar chart" width="350"></td>
  </tr>
  <tr>
    <td>All 11 <code>CUSTOM</code> colors as lines</td>
    <td>Horizontal bar chart in <code>DUSK</code></td>
  </tr>
  <tr>
    <td><img src="../examples/assets/spring_area.svg" alt="Stacked area chart" width="450"></td>
    <td><img src="../examples/assets/candy_pie.svg" alt="Pie chart" width="250"></td>
  </tr>
  <tr>
    <td>Stacked area chart in <code>SPRING</code></td>
    <td>Pie chart in <code>CANDY</code></td>
  </tr>
  <tr>
    <td colspan="2"><img src="../examples/assets/scatter_comparison.svg" alt="Scatter plots in three palettes" width="550"></td>
  </tr>
  <tr>
    <td colspan="2">Scatter plots in <code>OCEAN</code>, <code>ROSE</code>, and <code>FOREST</code></td>
  </tr>
</table>

## Regenerating the images

The [scripts](../examples/scripts/) write to [`examples/assets/`](../examples/assets/).
Use a [development checkout](development.md) with Matplotlib 3.11.2, Arial Regular and Italic.
GraphPadPrism also needs Arial Bold and Bold Italic. To regenerate one figure, run its script
from the repository root, for example `python examples/scripts/showcase_genome.py`.

For the full gallery, run the following commands in order. Only the last step needs
`rsvg-convert` from librsvg to make the PDF and PNG copies of the banner.

```bash
python examples/scripts/styles_demo.py
python examples/scripts/personal_demo.py
python examples/scripts/palettes_demo.py
for script in examples/scripts/showcase_*.py; do python "$script"; done
python examples/scripts/readme_banner.py
```

Each showcase script computes its data, which can take about a minute and up to 3 GB of memory.
[`readme_banner.py`](../examples/scripts/readme_banner.py) arranges the ten Personal SVGs in
three rows on white. It keeps the paths and resizes only the embedded images to fit each
card. The banner PDF uses the same outlines as the SVG. Its PNG is 160 dpi.

## Conventions

The images use the Personal style, except the `graphpadprism_*` images and `showcase_seedlings` in
the GraphPadPrism style and the Matplotlib-defaults image of the
[style comparison](#style-comparison). The showcase figures name no real gene, protein, drug,
cohort or data set, and where a seed or an example was chosen, the script and the caption say so.
Each figure is laid out in round inches (its size, the position and size of each axes, and the
anchors of legends and titles), and the files are saved uncropped with `save_figure`, so they keep
that size. The README and these pages show every image at 100 pixels per inch of figure width, so
the text of each figure appears at the same scale; the banner of the README alone spans the page.
Variables in labels and legends are math text, such as `$x$` and `$\sin(x)$`. The scripts need
Arial Regular and Italic installed, and `styles_demo.py` and `showcase_seedlings.py` Arial Bold and
Bold Italic as well; they exit with an error without them, instead of writing images in a fallback
font.
