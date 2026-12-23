# Gallery

[Compare styles](#style-comparison) &middot;
[Personal](#personal-style) &middot; [GraphPadPrism](#graphpadprism-style) &middot;
[Palettes](#palettes) &middot; [Run the examples](#regenerating-the-images)

## Showcase

Ten figures in the Personal style, each 7 inches wide. The scripts use
[shared color pairs](colors.md#color-pairs) for lines and fills and choose a separate scale
for each heat map. [Run a script](#regenerating-the-images) to compute or simulate the data,
draw the panels and check the result with [`assert_figure`](checking.md).

- **Surfaces and maps** &middot; [Graphene](#graphene-bands) &middot;
  [Proteins](#protein-contacts) &middot; [Genomes](#circular-genome-scan)
- **Patterns and paths** &middot; [Reaction-diffusion](#reaction-diffusion-patterns) &middot;
  [Free energy](#free-energy-landscape) &middot; [Diffusion models](#diffusion-models)
- **Signals** &middot; [Spectra](#transient-absorption) &middot; [Neurons](#neural-activity)
- **Lineages** &middot; [Cell fates](#cell-fates) &middot; [Directed evolution](#directed-evolution)

### Graphene bands

[Python script](../examples/scripts/showcase_graphene.py) &middot; [PDF](../examples/assets/showcase_graphene.pdf) &middot;
[SVG](../examples/assets/showcase_graphene.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_graphene.svg" alt="Peach and pale blue energy bands touch above a hexagonal zone. A close-up shows one Dirac point. The lower panels align the band structure, density of states and Hofstadter butterfly by energy." width="700">
</p>

The two surfaces touch at the Dirac points. A NumPy renderer colors each visible point by its
energy in the tight-binding model. Fine outlines trace the folds. The band plot, density of states
and Hofstadter butterfly share an energy axis. Gap colors encode Hall conductance.

<details>
<summary>Paths, enlargements and dashed curves</summary>

The band plot follows the marked path across the hexagon. The two panels at upper right enlarge
the square around K and the low-flux rectangle in the butterfly. Arrows show pseudospin and
black dashes show the linear Dirac model.

</details>

### Protein contacts

[Python script](../examples/scripts/showcase_contacts.py) &middot; [PDF](../examples/assets/showcase_contacts.pdf) &middot;
[SVG](../examples/assets/showcase_contacts.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_contacts.svg" alt="A pale blue and mint protein ribbon over 16 simulated structures. Coral marks contacts between domains in the ribbon, paired scatter, arcs and contact map. An error map and a local accuracy profile share the residue axis." width="700">
</p>

A synthetic two-domain protein appears against 16 simulated predictions. The ribbon and the
profile below the maps share a color scale for mean C-alpha lDDT. Coral marks contacts between
domains. Each gray line in the scatter joins two contact recall values for one prediction.
The simulation uses a selected seed.

<details>
<summary>Reading the maps and the selected example</summary>

The arcs and maps share a residue axis. The upper triangle shows reference distances and the
lower triangle shows how often predictions place a pair in contact. The second map shows mean
aligned error, from white at zero to lavender at larger errors. The band around the lDDT profile
spans the 10th to 90th percentiles.

The scatter counts long-range reference contacts retained after prediction. It excludes new
contacts. For contacts between domains, the Spearman correlation of recall with Domain 2 RMSD
ranged from -0.81 to -0.05 across seeds 0 through 15. The selected run (seed 2) gave -0.53.

</details>

### Circular genome scan

[Python script](../examples/scripts/showcase_genome.py) &middot; [PDF](../examples/assets/showcase_genome.pdf) &middot;
[SVG](../examples/assets/showcase_genome.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_genome.svg" alt="A circular scan of 12 simulated chromosomes. Coral and blue chords highlight two of nine loci. The strongest peak opens into a regional plot below, with replication results on the right." width="700">
</p>

The outer ring shows associations for 60,000 simulated markers. The strongest peak opens into a
regional plot below. Coral and blue link the two hubs to their effects in the right column. Seed
36 was chosen because the scan finds all nine simulated loci and the top peak falls in the
displayed window.

<details>
<summary>Cohorts, significance and prediction</summary>

The simulation uses 3,000 people for discovery and 1,500 for replication. Inside the scan are
chromosome bands, open chromatin in five tissues, gene density and chords to genes associated
with each locus. The threshold and the envelope for the ordered p-values come from 400 permutations.

The effect estimates have 95% confidence intervals. The last panel groups the replication cohort
by decile of the score built from discovery effects. Points show means with 95% t intervals over
150 people per decile. The regression and R-squared use all 1,500 individuals.

</details>

### Reaction-diffusion patterns

[Python script](../examples/scripts/showcase_patterns.py) &middot; [PDF](../examples/assets/showcase_patterns.pdf) &middot;
[SVG](../examples/assets/showcase_patterns.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_patterns.svg" alt="Simulated holes, stripes and spots fill a phase diagram. Symbols link the map to three separate simulations and their power spectra. A space-time plot follows a replicating pulse." width="700">
</p>

One Gray-Scott simulation fills the phase diagram. The kill rate varies horizontally and the
feed rate vertically. White marks zero concentration. Higher concentrations range from mint to
lavender. Three computed stability curves cross the patterns. Matching symbols link locations
on the map to separate simulations and their power spectra.

<details>
<summary>What the snapshot captures</summary>

The waves and replicating spots keep moving. A finer grid changes the reported wavelengths by
up to 3%. The diamond marks the rates used for the one-dimensional pulse at lower left.

</details>

### Free-energy landscape

[Python script](../examples/scripts/showcase_landscape.py) &middot; [PDF](../examples/assets/showcase_landscape.pdf) &middot;
[SVG](../examples/assets/showcase_landscape.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_landscape.svg" alt="A path connects three basins on a contour map. Free-energy profiles follow its edges, with a trace of one simulated walker and a comparison of state occupancies below." width="700">
</p>

A warm line follows the computed minimum free-energy path through the three basins of the
Mueller-Brown potential. Two simulated paths were chosen to show crossings near and far from
the saddle. The time trace follows a walker chosen for its many transitions.

<details>
<summary>Profiles and uncertainty</summary>

The profiles and occupancy bars come from numerical integration of the Boltzmann distribution.
White dots summarize 40 independent simulated Langevin walkers. The 95% t intervals use the
walkers as replicates. The profiles convert the mean density and its interval limits to free energy.

</details>

### Diffusion models

[Python script](../examples/scripts/showcase_diffusion.py) &middot; [PDF](../examples/assets/showcase_diffusion.pdf) &middot;
[SVG](../examples/assets/showcase_diffusion.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_diffusion.svg" alt="A density map splits into five modes. Smooth ODE paths and jagged SDE paths run above two rows of samples forming a spiral. Three plots compare outcome information, endpoints and sampler error." width="700">
</p>

A computed density splits into five modes. Smooth probability flow ODE paths and jagged reverse
SDE paths share the same density at each time. In both rows of simulated samples, apricot
squares and lilac circles identify which spiral arm each point reaches.

<details>
<summary>Sampling and timing</summary>

The Gaussian mixtures have a closed-form score. The distribution stays close to noise through
the first three frames at times 1.0, 0.8 and 0.6. The bottom row compares how early an outcome
is determined, where paths end given their starting points, and the error of three samplers at
a given number of score evaluations.

</details>

### Transient absorption

[Python script](../examples/scripts/showcase_spectra.py) &middot; [PDF](../examples/assets/showcase_spectra.pdf) &middot;
[SVG](../examples/assets/showcase_spectra.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_spectra.svg" alt="A coral and blue absorption map with solid positive and dashed negative fit contours. Carets mark cuts for spectra and time traces. The bottom panels compare spectra, lifetimes and singular values." width="700">
</p>

The heat map shows simulated transient absorption. The contours trace the global fit at 2, 4
and 6 mOD above zero (solid) and below zero (dashed). Carets mark the cuts through the map.
Symbols show the simulated samples and lines show the fit.

<details>
<summary>Model, fit and uncertainty</summary>

Species A decays to B, B to C and C to the ground state with time constants of 0.8, 30 and
1200 ps. The simulation uses Gaussian bands, a 0.15 ps instrument response and Gaussian noise
with seed 0, the first tried. Each cut uses the delay of peak fitted population or the wavelength
of peak fitted absorption for one species. The gray trace follows the bleach.

The bottom row compares fitted and true spectra, shows 95% confidence intervals for the fitted
time constants and compares the singular values of the data and residual. Three components stand
above the noise in the data and none in the residual. The fit assumes increasing time constants.
Other orders fit equally well with different spectra.

</details>

### Neural activity

[Python script](../examples/scripts/showcase_neurons.py) &middot; [PDF](../examples/assets/showcase_neurons.pdf) &middot;
[SVG](../examples/assets/showcase_neurons.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_neurons.svg" alt="A spike raster on white, population rate and decoded reach directions alongside eight trajectories and a polar tuning plot. Three sets of ridgelines follow individual neurons." width="700">
</p>

Each tick marks a spike in one simulated trial. The tint behind the ticks deepens with the mean
firing rate across 40 training trials for that reach direction. Hue encodes direction across the
raster, trajectories, polar plot and ridgelines.

<details>
<summary>Trials and decoding</summary>

The raster orders 150 neurons by preferred direction. The decoder uses the last 100 ms of
spikes in 96 held-out trials across eight directions. Trajectories follow trial averages on the
two leading principal components of the differences between reaches. The tuning curves show
Poisson regression fits. Bands and error bars are 95% t intervals over 40 trials per direction.

</details>

### Cell fates

[Python script](../examples/scripts/showcase_cells.py) &middot; [PDF](../examples/assets/showcase_cells.pdf) &middot;
[SVG](../examples/assets/showcase_cells.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_cells.svg" alt="An embedding branches from a ring of cycling cells into four fates. Ribbons show the changing state fractions, with expression profiles and a marker gene dot plot beside a lineage tree." width="700">
</p>

This simulation follows 17,500 cells through two decisions. The same four colors identify the
fates in the embedding, the flow diagram and the marker plot. Seed 3 was selected because the
embedding keeps all branches connected.

<details>
<summary>Density, time and gene expression</summary>

Pale contours trace cell density and take their hue from nearby cells. Ribbons follow the same
cells from day 0 to day 6. The three gene programs show means and bands of one standard deviation
across cells along pseudotime. In the marker plot, dot area gives the fraction of cells expressing
a gene and color gives mean expression.

</details>

### Directed evolution

[Python script](../examples/scripts/showcase_evolution.py) &middot; [PDF](../examples/assets/showcase_evolution.pdf) &middot;
[SVG](../examples/assets/showcase_evolution.svg) &middot; [All figures](#showcase)

<p align="center">
  <img src="../examples/assets/showcase_evolution.svg" alt="An activity-colored lineage tree aligns with a substitution matrix. Other panels show activity by round, a Pareto front, a sequence logo and the effects of substitutions in two backgrounds." width="700">
</p>

Ten rounds of a simulated campaign on an NK landscape form a lineage tree. Each tip lines up
with a row of the substitution matrix. Teal marks substitutions in both the matrix and the
sequence logo. The example uses a selected seed, 31.

<details>
<summary>How to read the supporting panels</summary>

The tree highlights the best retained variant. The rose line above the distributions tracks
the best of all 144 variants assayed in each round. Distribution color gives the round's median
activity. The same rose line marks the Pareto front in the plot below.

Gray blocks in the final library logo stand for residues below 0.25 bits. The scatter compares
each retained substitution's effect in the parent with its effect where it was made. Color gives
the activity of that background before the substitution. The solid line is a least-squares fit.

</details>

## Style comparison

The two styles use the same solid sine and dashed cosine curves with [`auto_ticks`](ticks.md#auto_ticks).
The Personal figure is 3 by 2.25 inches. The GraphPadPrism figure is 4 by 3 inches.

<p align="center">
  <img src="../examples/assets/personal_style.svg" alt="Sine and cosine in Personal with Arial 8 pt labels, thin axes and minor ticks" width="300">
  <img src="../examples/assets/graphpadprism_style.svg" alt="Sine and cosine in GraphPadPrism with bold Arial labels, outward ticks and thin curves" width="400">
</p>

<details>
<summary>Show the same curves on Matplotlib's default 6.4 by 4.8 inch canvas</summary>

<p align="center">
  <img src="../examples/assets/default_style.svg" alt="Sine and cosine with Matplotlib's default axes, legend and canvas size" width="640">
</p>

</details>

[`personal_demo.py`](../examples/scripts/personal_demo.py) draws the Personal version using
[axes placed in inches](layout.md#axes-legends-and-titles).
[`styles_demo.py`](../examples/scripts/styles_demo.py) draws the other two.

## Personal style

[`personal_demo.py`](../examples/scripts/personal_demo.py) uses [color pairs](colors.md#color-pairs) for
lines, points and fills. The script sets the ticks with `auto_ticks` and checks every figure with
`assert_figure`.

<p align="center">
  <img src="../examples/assets/personal_mean_sem.svg" alt="Three directly labeled profiles with standard error bands, a dashed line for stimulation and a horizontal threshold" width="450">
  <img src="../examples/assets/personal_distribution.svg" alt="Overlapping reference and treatment distributions with solid and dashed outlines" width="330">
</p>

**Profiles and distributions.** [`plot_mean_sem`](plots.md) shows the mean and one SEM over
six simulated replicates per curve. A dashed line distinguishes the second treatment state.
`plot_distribution` shows the percentage per 0.2 &Aring; bin, using all 5,000 reference and 4,000
treated samples as the respective denominators.

<p align="center">
  <img src="../examples/assets/personal_grid.svg" alt="Four panels with replicate dots and the model curves used to simulate them" width="410">
  <img src="../examples/assets/personal_bars.svg" alt="Filled and hollow bars with individual replicates, confidence intervals and significance brackets" width="360">
</p>

**Small multiples and grouped bars.** `grid_inches` and `add_shared_ylabel` align four simulated
time courses. The bars show means, individual points and 95% t intervals over six replicates per
group and state. `significance_stars` uses Holm-adjusted p-values from permutation tests.

## GraphPadPrism style

For a multi-panel example, see the [seedling growth experiment](#seedling-growth).

[`styles_demo.py`](../examples/scripts/styles_demo.py) draws these examples on Prism's 3 by 2 inch plot
area, except for the five bars on a 2 by 2 inch area. Each figure passes `assert_figure` with
`style="GraphPadPrism"`. The outside legends start 0.4 inches to the right of the axes, aligned
with the top of the plot.

<p align="center">
  <img src="../examples/assets/graphpadprism_ocean.svg" alt="Six phase-shifted waves with distinct symbols in shades of blue" width="550">
</p>

**Phase shifts.** Six `OCEAN` fills sit on darker lines of the same hue. The symbols fall between
crossings so that readers can follow each wave in grayscale.

<p align="center">
  <img src="../examples/assets/graphpadprism_errorbar.svg" alt="Five different marker shapes with horizontal and vertical error bars" width="550">
</p>

**Two-axis uncertainty.** Each point is the mean of 12 simulated pairs. Bars span one standard
deviation on each axis, with divisor 12. The markers use `CORAL` fills and darker edges.

<p align="center">
  <img src="../examples/assets/graphpadprism_bar.svg" alt="Five bars with black borders and fills from light to dark blue" width="300">
  <img src="../examples/assets/graphpadprism_grouped_bar.svg" alt="Pale blue, mint and pink bars with black borders grouped by quarter" width="550">
</p>

**Bar borders.** Both plots use Prism's black borders. The blue bars use `BLUES[:5]`. The grouped
bars use `CUSTOM` colors 0, 5 and 3, ordered from light to dark.

### Seedling growth

[Python script](../examples/scripts/showcase_seedlings.py) &middot; [PDF](../examples/assets/showcase_seedlings.pdf) &middot;
[SVG](../examples/assets/showcase_seedlings.svg) &middot; [GraphPadPrism examples](#graphpadprism-style)

<p align="center">
  <img src="../examples/assets/showcase_seedlings.svg" alt="Simulated seedling responses in GraphPadPrism. The light-response curves level off higher under stronger growth light. Other panels show growth, leaf mass per area, biomass fractions and assimilation versus leaf nitrogen." width="700">
</p>

The GraphPadPrism style pairs fitted curves with observations from eight simulated plants per
light level. Shapes and colors identify the three treatments across all five panels. Seed 0
was the only seed tried. The model spreads were tuned while viewing this figure.

<details>
<summary>Fits, intervals and significance tests</summary>

The curves are least-squares fits of a non-rectangular hyperbola and a logistic curve to all
plants in each treatment. Error bars are 95% Student's t intervals for the mean over eight plants.
The curve panels omit intervals extending less than 5.5 pt from the mean. The inset expands the
shaded range and shifts low and high light symbols left and right by 10 &micro;mol m<sup>-2</sup>
s<sup>-1</sup> to separate them. The fitted curves stay in place.

LMA is leaf mass per area. Two and three stars indicate Holm-adjusted p-values below 0.01 and
0.001 in pairwise Welch's t-tests. Gross <i>A</i><sub>max</sub> is the asymptote of each plant's
fitted gross assimilation curve. Its regression on leaf nitrogen pools all 24 plants and describes
the trend across treatments.

</details>

## Palettes

[`palettes_demo.py`](../examples/scripts/palettes_demo.py) uses the original swatches for fills.
For fine outlines, [`pastel_edge`](../examples/scripts/_common.py) lowers lightness in steps until the
color reaches 3:1 contrast on white at `LINE_ALPHA`. See [Colors](colors.md#color-palettes)
for all 25 palettes, six color families and the `get_colors` examples.

<p align="center">
  <img src="../examples/assets/custom_multiline.svg" alt="Eleven offset waves labeled by their index in the CUSTOM palette" width="450">
  <img src="../examples/assets/dusk_hbar.svg" alt="Eleven ranked horizontal bars with value labels in the DUSK palette" width="350">
</p>

**Eleven colors in order.** The wave plot uses every color in `CUSTOM`. Each wave returns to its
labeled baseline at both ends. The horizontal bars follow the order of `DUSK`.

<p align="center">
  <img src="../examples/assets/spring_area.svg" alt="Six stacked areas in the SPRING palette with the legend in stack order" width="450">
  <img src="../examples/assets/candy_pie.svg" alt="Ring chart with ten CANDY colors and individual percentage labels" width="250">
</p>

**Parts of a whole.** White lines separate adjacent `SPRING` layers and `CANDY` wedges. The area
chart and its legend read in the same order from top to bottom.

<p align="center">
  <img src="../examples/assets/scatter_comparison.svg" alt="The same 220 points colored with OCEAN, ROSE and FOREST" width="550">
</p>

**One point cloud, three palettes.** All three panels plot the same points in the same order.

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
python examples/scripts/readme_logo.py
python examples/scripts/readme_banner.py
```

Each showcase script computes its data, which can take about a minute and up to 3 GB of memory.
[`readme_logo.py`](../examples/scripts/readme_logo.py) draws the three distributions and
the lettering as paths. The [logo](../examples/assets/readme_logo.svg) needs no installed fonts.
[`readme_banner.py`](../examples/scripts/readme_banner.py) arranges the ten Personal SVGs in
three rows on white. It keeps the paths and resizes only the embedded images to fit each
card. The banner PDF uses the same outlines as the SVG. Its PNG is 160 dpi.

## Conventions

The README features Personal. The [seedling figure](#seedling-growth) illustrates GraphPadPrism
here in the gallery. Both styles support [layouts in inches](layout.md).

The README and documentation display SVGs. For each individual plot,
[`save_figure`](saving.md) writes a 600 dpi PNG, PDF and SVG at the full canvas size.
PDF and SVG keep axes and labels as vectors alongside raster layers such as heat maps and
dense point clouds. The styles embed TrueType fonts in PDF and convert text to paths in SVG.
Rerunning a script in the same environment reproduces the files byte for byte.

The README and gallery use 100 pixels per inch of figure width where space allows. The banner
spans the page. The scripts use math text for variables and formulas and name no real genes,
proteins, drugs, cohorts or data sets. Captions identify selected examples and seeds.
