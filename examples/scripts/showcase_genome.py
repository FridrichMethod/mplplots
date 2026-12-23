"""Draw a circular genome scan with its top locus, its null distribution and what it predicts.

The circle shows a synthetic genome of 12 chromosomes, from the outside in: the association of
60,000 markers with a trait, the bands, open chromatin in five tissues, the gene density, and a
chord from each associated locus to every gene whose expression it changes. It runs
counterclockwise, so that positions increase from left to right at the bottom, where the top locus
opens into its zoom: the scan colored by linkage, above the genes. The right column shows the
quantiles of the scan, the lead effects in two cohorts and what they predict in new people.

Everything comes from one simulated study. Haplotypes are thresholded Gaussian Markov chains whose
correlation is lost at recombination hotspots, so linkage comes in blocks. Nine causal markers act
on the trait, on the nearest gene and on genes elsewhere. Effects, p values, linkage and targets
are estimated from the genotypes by linear regression, as in a real scan; the threshold and the
null envelope come from permutations of the trait. Memory peaks near 1 GB.
"""

import math
from dataclasses import dataclass
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from _common import BLUE, CORAL, PERSONAL, TEAL, require_arial, save
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.collections import PolyCollection
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from matplotlib.ticker import MultipleLocator, NullLocator
from numpy.typing import NDArray

import mplplots as mpp

type Floats = NDArray[np.float64]
type Ints = NDArray[np.int64]
type Doses = NDArray[np.int8]

GRAY = mpp.ColorPair(fill="#d6dade", edge="#818890")  # markers and genes without an association
MINOR = mpp.ColorPair(fill=GRAY.fill, edge="#505962")  # the other loci, and all loci together
PALETTE = {"rest": GRAY, "top": CORAL, "second": BLUE, "open": TEAL, "minor": MINOR}
if problems := mpp.check_palette(PALETTE):
    raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))
# By locus, from the strongest; the last entry, at index -1, is for markers without a locus.
LOCUS_COLORS = np.array([CORAL.edge, BLUE.edge, *[MINOR.edge] * 7, GRAY.edge])
OPEN_MAP = LinearSegmentedColormap.from_list("open", ["white", TEAL.fill, "#68b6ac"])
# Five steps of linkage; the coral end is the lead marker of the top locus itself (C8).
STEPS = LinearSegmentedColormap.from_list("linkage", [CORAL.fill, CORAL.edge], N=4)
LINKAGE_MAP = ListedColormap([GRAY.fill, *STEPS(range(4))])
DARK_GRAY, LIGHT_GRAY = mpp.darken(GRAY.edge, 0.25), mpp.lighten(GRAY.edge)
BAND_SHADES = np.array([DARK_GRAY, LIGHT_GRAY, GRAY.fill, "white"])  # gene-poor to gene-rich

# The genome and the cohorts.
CHROMOSOME_MB = np.array([112, 102, 94, 88, 82, 76, 72, 68, 62, 56, 50, 46], dtype=float)
CHROMOSOME_START = np.cumsum(CHROMOSOME_MB) - CHROMOSOME_MB
GENOME_MB = float(CHROMOSOME_MB.sum())
MARKERS, GENES, TISSUES = 60_000, 5_000, 5
BINS = np.arange(0.0, GENOME_MB, 2.0)  # left ends of the 2 Mb bins of the annotation
DISCOVERY, REPLICATION, PERMUTATIONS = 3_000, 1_500, 400
# The causal markers: chromosome (from 0), position (Mb), effect per allele (SD), targeted genes.
CAUSAL = (
    (4, 63.0, 0.26, 70), (9, 40.0, -0.24, 40), (0, 78.0, 0.20, 5), (1, 30.0, -0.17, 3),
    (2, 60.0, 0.19, 6), (6, 40.0, 0.18, 4), (7, 22.0, -0.19, 5), (8, 45.0, 0.17, 3),
    (11, 25.0, -0.19, 4),
)  # fmt: skip
EXPRESSION_EFFECT = 0.17  # of a causal marker on each of its genes (SD per SD)
LOCUS_MB = 5.0  # markers this close to a lead marker belong to its locus
WINDOW = CHROMOSOME_START[4] + np.array([61.0, 65.0])  # the zoomed region, around the top locus

# Layout in inches: figure size, then left, bottom, width and height of each axes.
FIGURE = (7.0, 7.0)
CIRCLE = (0.1, 2.15, 4.8, 4.8)
REGION, TRACK = (0.5, 0.85, 4.0, 1.0), (0.5, 0.4, 4.0, 0.4)
QUANTILES, EXCESS = (5.35, 5.75, 1.5, 1.05), (5.35, 5.15, 1.5, 0.45)
EFFECTS, SCORE = (5.35, 2.4, 1.15, 1.95), (5.35, 0.4, 1.5, 1.45)
OPEN_BAR, LINKAGE_BAR = (0.2, 2.45, 0.7, 0.1), (0.7, 1.5, 0.7, 0.1)
# Radii of the rings, in inches from the center of the circle.
SCAN = (1.80, 2.45)  # from 0 to 30 of -log10 p
NAMES = (1.61, 1.75)  # the chromosome numbers, clear of the 20 Mb ticks above
IDEOGRAM = (1.50, 1.60)
CHROMATIN = (1.27, 1.47)
DENSITY = (1.04, 1.23)  # from 0 to 50 genes per bin
CHORDS = 1.01
OPENING, SPACER = math.radians(36.0), math.radians(1.2)  # the gap at the top; between chromosomes

SCAN_LABEL = "$-\\log_{10}\\,P$"
THIN: dict[str, Any] = {"color": "black", "linewidth": 0.8, "solid_capstyle": "butt"}
STEM: dict[str, Any] = {"fmt": "none", "elinewidth": 0.8, "capsize": 0}  # of an interval
MIDDLE: dict[str, Any] = {"ha": "center", "va": "center"}


@dataclass(frozen=True)
class Study:
    """What the study measures. Positions run in Mb from the start of the genome."""

    place: Floats  # of every marker, sorted
    genotypes: Doses  # copies of the counted allele: markers by people, discovery cohort first
    trait: Floats  # of every person (SD)
    expression: Floats  # discovery people by genes (SD)
    genes: Floats  # left end of every gene, sorted
    lengths: Floats  # of the genes (Mb)
    forward: NDArray[np.bool_]  # the strand of the genes
    richness: Floats  # by bin, the latent signal behind bands, openness and gene density
    openness: Floats  # open fraction: tissues by bins


@dataclass(frozen=True)
class Scan:
    """What the analysis finds. Loci are numbered from the strongest."""

    strength: Floats  # -log10 p of every marker
    threshold: float  # the 5% genome-wide level of -log10 p
    leads: Ints  # the strongest marker of each locus
    locus: Ints  # the locus of each significant marker, -1 for the others
    null: Floats  # -log10 p of the markers away from every locus, in descending order
    envelope: Floats  # rows: expected -log10 p, and its 2.5% and 97.5% quantiles by permutation
    effects: Floats  # of the leads: discovery and replication by loci (SD per allele)
    errors: Floats  # their standard errors
    links: Ints  # rows of locus and targeted gene
    linkage: Floats  # r^2 of every marker with the top lead
    score: Floats  # predicted trait of the replication cohort (SD)


def correlate(genotypes: Doses, values: Floats) -> Floats:
    """Return the correlation of every marker (rows) with every column of values.

    In double precision, so that the files do not depend on the number of threads.
    """
    y = (values - values.mean(axis=0)) / values.std(axis=0)
    result = np.empty((len(genotypes), y.shape[1]))
    for start in range(0, len(genotypes), 4_000):  # in blocks, to save memory
        x = genotypes[start : start + 4_000].astype(float)
        x = (x - x.mean(axis=1, keepdims=True)) / x.std(axis=1, keepdims=True)
        result[start : start + 4_000] = x @ y / len(y)
    return result


def log_p(z: Floats) -> Floats:
    """Return -log10 of the two-sided normal p value of each z."""
    p = [math.erfc(abs(value) / math.sqrt(2.0)) for value in z.flat]
    return -np.log10(p).reshape(z.shape)


def t_statistic(r: Floats) -> Floats:
    """Return the t statistic of the slope from each correlation in the discovery cohort."""
    return r * np.sqrt((DISCOVERY - 2) / (1.0 - r**2))


def expected(size: int) -> Floats:
    """Return the expected -log10 p of a number of null markers, in descending order."""
    return -np.log10(np.arange(1, size + 1) / (size + 1))


def simulate_genotypes(rng: np.random.Generator, place: Floats) -> Doses:
    """Return the genotypes (markers by people) of two haplotypes per person."""
    hotspots = np.sort(rng.uniform(0.0, GENOME_MB, int(1.5 * GENOME_MB)))
    jumps = np.concatenate([[0.0], np.cumsum(rng.exponential(0.5, hotspots.size))])
    distance = 0.02 * place + jumps[np.searchsorted(hotspots, place)]
    keep = np.exp(-np.diff(distance, prepend=-np.inf)).astype(np.float32)
    keep[np.searchsorted(place, CHROMOSOME_START)] = 0.0  # chromosomes are independent
    renew = np.sqrt(1.0 - keep**2)
    # Eight allele frequencies from 0.05 to 0.5: markers in a block that share one are proxies.
    cut = rng.choice(np.linspace(-1.6, 0.0, 8), place.size)
    genotypes = np.empty((place.size, DISCOVERY + REPLICATION), dtype=np.int8)
    latent = np.zeros((2, DISCOVERY + REPLICATION), dtype=np.float32)
    for j in range(place.size):  # one step along the chromosome
        latent = keep[j] * latent + renew[j] * rng.standard_normal(latent.shape, np.float32)
        genotypes[j] = (latent < cut[j]).sum(axis=0)
    return genotypes


def simulate_study(rng: np.random.Generator) -> Study:
    """Return a study in which the CAUSAL markers act on the trait and on gene expression."""
    place = np.sort(rng.uniform(0.0, GENOME_MB, MARKERS))
    genotypes = simulate_genotypes(rng, place)
    # One smooth signal along the genome sets the bands, the open chromatin and the gene density.
    kernel = np.exp(-0.5 * (np.arange(-6, 7) * 2.0 / 3.0) ** 2)  # over 3 Mb
    noise = rng.standard_normal((1 + TISSUES, BINS.size))
    smooth = np.stack([np.convolve(row, kernel, "same") for row in noise])
    smooth = (smooth - smooth.mean(axis=1)[:, None]) / smooth.std(axis=1)[:, None]
    openness = 1.0 / (1.0 + np.exp(-1.2 * smooth[0] - 0.9 * smooth[1:]))
    weight = np.exp(0.55 * smooth[0])
    genes = np.sort(rng.choice(BINS, GENES, p=weight / weight.sum()) + rng.uniform(0, 2, GENES))
    forward, lengths = rng.random(GENES) < 0.5, rng.lognormal(math.log(0.06), 0.6, GENES)
    for own in (forward, ~forward):  # genes on one strand do not overlap
        lengths[own] = np.minimum(lengths[own], 0.8 * np.diff(genes[own], append=GENOME_MB))

    common = np.abs(genotypes.mean(axis=1) / 2.0 - 0.4) < 0.1
    trait = np.zeros(DISCOVERY + REPLICATION)
    expression = rng.standard_normal((DISCOVERY, GENES))
    for chromosome, mb, effect, count in CAUSAL:
        away = np.abs(place - CHROMOSOME_START[chromosome] - mb)
        marker = np.where(common, away, np.inf).argmin()
        trait += effect * genotypes[marker]
        nearest = np.maximum(genes - place[marker], place[marker] - genes - lengths).argmin()
        others = rng.choice(np.delete(np.arange(GENES), nearest), count - 1, replace=False)
        dose = genotypes[marker, :DISCOVERY] - genotypes[marker, :DISCOVERY].mean()
        signs = rng.choice([-EXPRESSION_EFFECT, EXPRESSION_EFFECT], count)
        expression[:, np.append(nearest, others)] += np.outer(dose / dose.std(), signs)
    trait += rng.normal(-trait.mean(), math.sqrt(1.0 - trait.var()), trait.size)
    return Study(place, genotypes, trait, expression, genes, lengths, forward, smooth[0], openness)


def analyze(study: Study, rng: np.random.Generator) -> Scan:
    """Scan the discovery cohort, calibrate it by permutation and test the leads elsewhere."""
    genotypes, trait = study.genotypes[:, :DISCOVERY], study.trait[:DISCOVERY]
    strength = log_p(t_statistic(correlate(genotypes, trait[:, None])[:, 0]))
    # The same scan on permuted traits keeps the linkage between markers. It gives the threshold
    # that 5% of the null scans pass anywhere, and the spread of the ordered p values.
    shuffled = np.stack([rng.permutation(trait) for _ in range(PERMUTATIONS)], axis=1)
    shuffled = np.abs(t_statistic(correlate(genotypes, shuffled)))
    threshold = float(log_p(np.quantile(shuffled.max(axis=0), [0.95]))[0])

    found: list[int] = []
    left = strength.copy()
    while left.max() > threshold:
        found.append(int(left.argmax()))
        left[np.abs(study.place - study.place[found[-1]]) < LOCUS_MB] = 0.0
    leads = np.array(found)
    away = np.abs(study.place[:, None] - study.place[leads])
    outside = away.min(axis=1) >= LOCUS_MB
    locus = np.where(outside | (strength <= threshold), -1, away.argmin(axis=1))
    null = np.sort(strength[outside])[::-1]
    shuffled = np.sort(shuffled[outside], axis=0)[::-1]
    ranks = np.unique(np.geomspace(1, null.size, 200).astype(int)) - 1
    spread = log_p(np.quantile(shuffled[ranks], (0.025, 0.975), axis=1))
    envelope = np.vstack([expected(null.size)[ranks], spread])

    doses, fits = study.genotypes[leads], []
    for part in (slice(DISCOVERY), slice(DISCOVERY, None)):
        r = correlate(doses[:, part], study.trait[part, None])[:, 0]
        scale = study.trait[part].std() / doses[:, part].std(axis=1)
        fits.append((r * scale, scale * np.sqrt((1.0 - r**2) / (study.trait[part].size - 2))))
    effects, errors = np.stack(fits, axis=1)
    score = effects[0] @ (doses[:, DISCOVERY:] - doses[:, :DISCOVERY].mean(axis=1)[:, None])
    # A locus targets the genes that pass a Bonferroni threshold over all loci and genes.
    evidence = log_p(t_statistic(correlate(doses[:, :DISCOVERY], study.expression)))
    links = np.argwhere(evidence > -math.log10(0.05 / evidence.size))
    linkage = correlate(genotypes, genotypes[leads[0], :, None].astype(float))[:, 0] ** 2
    return Scan(
        strength, threshold, leads, locus, null, envelope, effects, errors, links, linkage, score
    )


def angle(place: Any) -> Any:
    """Return the counterclockwise angle from the top (radians) of a place in the genome (Mb)."""
    chromosome = np.searchsorted(CHROMOSOME_START, place, side="right") - 1
    free = 2.0 * math.pi - OPENING - SPACER * (CHROMOSOME_MB.size - 1)
    return OPENING / 2.0 + SPACER * chromosome + np.asarray(place) / GENOME_MB * free


def around(theta: Any, radius: Any) -> Any:
    """Return x and y in inches from the center for counterclockwise angles and radii."""
    theta, radius = np.broadcast_arrays(theta, radius)
    return np.stack([-radius * np.sin(theta), radius * np.cos(theta)])


def sectors(start: Any, stop: Any, inner: Any, outer: Any) -> list[Any]:
    """Return the outlines of ring sectors between angles and radii, one per start."""
    outlines = []
    for first, last, low, high in zip(*np.broadcast_arrays(start, stop, inner, outer)):
        theta = np.linspace(first, last, math.ceil((last - first) / 0.02) + 1)
        outlines.append(np.hstack([around(theta, high), around(theta[::-1], low)]).T)
    return outlines


def add_color_bar(fig: Figure, box: tuple[float, ...], values: ScalarMappable, title: str) -> None:
    """Draw a horizontal color bar from 0 to 1 with thin lines (L10) and its title on top."""
    cax = mpp.add_axes_inches(fig, *box)
    bar = fig.colorbar(values, cax=cax, orientation="horizontal")
    bar.set_ticks([0.0, 0.5, 1.0], labels=["0", "0.5", "1"])
    bar.outline.set_linewidth(0.6)
    cax.tick_params(length=2.5)
    cax.set_title(title, pad=3)


def align_labels(fig: Figure, left: float, *axes: Axes) -> None:
    """Put the y labels of a column of panels on one baseline, in inches from the left edge.

    Matplotlib's own ``align_ylabels`` skips axes that are placed freely, without a grid.
    """
    for ax in axes:
        box = ax.get_position()
        ax.yaxis.label.set_verticalalignment("baseline")
        place = left / FIGURE[0], (box.y0 + box.y1) / 2.0
        ax.yaxis.set_label_coords(*place, transform=fig.transFigure)


def draw_genome(ax: Axes, study: Study) -> None:
    """Draw the chromosomes with 20 Mb ticks, their annotation by bin, and the radial scales."""
    ends = CHROMOSOME_START + CHROMOSOME_MB - 1e-9
    foot = SCAN[0] - 1 / 72  # the axis line, clear of the lowest dots of the scan
    blocks = sectors(angle(CHROMOSOME_START), angle(ends), *NAMES)
    shades = ["#eef5fa", "#d7e8f5"]  # alternate, as in the scan
    ax.add_collection(PolyCollection(blocks, facecolors=shades, edgecolors="none"))
    for number, (start, end) in enumerate(zip(CHROMOSOME_START, ends), start=1):
        ax.plot(*around(np.linspace(angle(start), angle(end), 100), foot), **THIN)
        marks = angle(np.arange(start, end, 20.0))
        ax.plot(*around(marks, [[foot], [foot - 1.5 / 72]]), color="black", linewidth=0.6)
        x, y = around(angle((start + end) / 2.0), sum(NAMES) / 2.0)
        ax.text(x, y, str(number), **MIDDLE)
    frame = sectors(angle(CHROMOSOME_START), angle(ends), *IDEOGRAM)
    ax.add_collection(PolyCollection(frame, facecolors="none", edgecolors=MINOR.edge, zorder=3))

    # Neighbors share an edge, so antialiasing would only show the page between them.
    seamless: dict[str, Any] = {"edgecolors": "face", "linewidths": 0.3, "antialiaseds": False}
    spans = angle(BINS), angle(BINS + 2.0 - 1e-9)
    bands = np.digitize(study.richness, np.quantile(study.richness, (0.15, 0.35, 0.6)))
    stain = {"facecolors": BAND_SHADES[bands]} | seamless
    ax.add_collection(PolyCollection(sectors(*spans, *IDEOGRAM), **stain))
    rows = np.linspace(CHROMATIN[1], CHROMATIN[0], TISSUES + 1)
    for tissue, inner, outer in zip(OPEN_MAP(study.openness), rows[1:], rows):
        cells = PolyCollection(sectors(*spans, inner, outer), facecolors=tissue, **seamless)
        ax.add_collection(cells).set_rasterized(True)
    density = np.histogram(study.genes, np.append(BINS, GENOME_MB))[0]
    bars = sectors(*spans, DENSITY[0], DENSITY[0] + density / 50.0 * (DENSITY[1] - DENSITY[0]))
    ax.add_collection(PolyCollection(bars, facecolors=GRAY.edge, **seamless))

    side = 0.03 - OPENING / 2.0  # the radial axes stand in the opening, beside chromosome 12
    for ring, values in ((SCAN, (0, 10, 20, 30)), (DENSITY, (0, 50))):
        ax.plot(*around(side, ring), **THIN)
        for value, x, y in zip(values, *around(side, np.linspace(*ring, len(values)))):
            ax.plot([x, x - 3.5 / 72], [y, y], **THIN)
            ax.text(x - 0.07, y, str(value), ha="right", va="center")
    ax.text(0.0, sum(SCAN) / 2.0, SCAN_LABEL, **MIDDLE)
    ax.text(0.0, sum(NAMES) / 2.0, "Chr.", **MIDDLE)
    ax.text(0.0, sum(CHROMATIN) / 2.0, "Chromatin", **MIDDLE)
    ax.text(-0.1, sum(DENSITY) / 2.0, "Genes", **MIDDLE)


def draw_scan(ax: Axes, study: Study, scan: Scan) -> None:
    """Draw every marker, the significant ones in their locus color, and the zoomed window."""
    theta, hits = angle(study.place), scan.locus >= 0
    radius = np.interp(scan.strength, (0.0, 30.0), SCAN)
    odd = np.searchsorted(CHROMOSOME_START, study.place) % 2 == 1
    shades = np.where(hits, LOCUS_COLORS[scan.locus], np.where(odd, GRAY.fill, LIGHT_GRAY))
    order = np.argsort(hits, stable=True)  # the significant markers on top
    look: dict[str, Any] = {"c": shades[order], "linewidths": 0, "zorder": 2, "rasterized": True}
    x, y = around(theta[order], radius[order])
    ax.scatter(x, y, s=np.where(hits, 4.0, 0.7)[order], **look)
    arc = np.linspace(angle(0.0), angle(GENOME_MB - 1e-9), 600)
    level = np.interp(scan.threshold, (0.0, 30.0), SCAN)
    ax.plot(*around(arc, level), zorder=1, **mpp.REFERENCE_LINE)
    for locus, lead in enumerate(scan.leads):
        # Each label stands beyond its peak, but L1 beside it, clear of the zoom.
        turn, rise = (0.0, 0.13) if locus else (0.055, -0.1)
        x, y = around(theta[lead] + turn, radius[lead] + rise)
        ax.text(x, y, f"L{locus + 1}", color=LOCUS_COLORS[locus], **MIDDLE)

    # The window widens smoothly from the ring down to the panel of the top locus.
    (first, last), (top, _) = around(angle(WINDOW), SCAN[0])
    left, low = np.array([REGION[0], REGION[1] + REGION[3]]) - CIRCLE[:2] - CIRCLE[2] / 2.0
    t = np.linspace(-2.2, 1.0, 200)
    flare = t.clip(0.0) ** 2 * (3.0 - 2.0 * t)
    west, east = first + (left - first) * flare, last + (left + REGION[2] - last) * flare
    look = {
        "color": CORAL.fill,
        "alpha": mpp.BAND_ALPHA,
        "linewidth": 0,
        "zorder": 0,
        "clip_on": False,
    }
    ax.fill_betweenx(np.linspace(top, low, t.size), west, east, **look)


def draw_chords(ax: Axes, study: Study, scan: Scan) -> None:
    """Draw a chord from each locus to each of its genes, the top locus last."""
    for locus in range(scan.leads.size)[::-1]:
        hub, color = angle(study.place[scan.leads[locus]]), LOCUS_COLORS[locus]
        # Opaque pastel strokes keep dense crossings as light as a single chord.
        tone = mpp.lighten(color, 0.29) if locus < 2 else GRAY.fill
        line = {"edgecolor": tone, "linewidth": 0.7}
        genes = study.genes[scan.links[scan.links[:, 0] == locus, 1]]
        turns = np.sort((angle(genes) - hub) % (2.0 * math.pi))
        # The chords leave side by side, in the order of their genes, so that they do not cross.
        fan = 0.001 * (np.arange(turns.size)[::-1] - (turns.size - 1) / 2.0)
        for start, turn in zip(fan, turns):
            # The farther apart the ends, the closer to the center the chord passes.
            pull = 0.9 * CHORDS * (1.0 - math.sin(turn / 2.0))
            bend = around(hub + np.array([start, start, turn, turn]), [CHORDS, pull, pull, CHORDS])
            chord = Path(bend.T, [Path.MOVETO, *[Path.CURVE4] * 3])
            ax.add_patch(PathPatch(chord, fill=False, **line))
        if locus < 2:  # the hubs, from their peak to their chords, clear of the heat map
            for radii in ((CHORDS, CHROMATIN[0]), (IDEOGRAM[1], SCAN[0])):
                ax.plot(*around(hub, radii), **THIN | {"color": color})


def draw_zoom(fig: Figure, study: Study, scan: Scan) -> None:
    """Draw the scan around the top locus, colored by linkage, above the genes on both strands."""
    ax = mpp.add_axes_inches(fig, *REGION)
    track = mpp.add_axes_inches(fig, *TRACK, sharex=ax)
    offset, (left, right) = CHROMOSOME_START[4], WINDOW - CHROMOSOME_START[4]
    near = np.flatnonzero((study.place > WINDOW[0]) & (study.place < WINDOW[1]))
    near = near[np.argsort(scan.linkage[near])]  # the strongest linkage above
    x, y = study.place[near] - offset, scan.strength[near]
    steps = BoundaryNorm(np.linspace(0.0, 1.0, 6), LINKAGE_MAP.N)
    look: dict[str, Any] = {"edgecolor": GRAY.edge, "linewidths": 0.3, "clip_on": False}
    dots = ax.scatter(x, y, 16, scan.linkage[near], cmap=LINKAGE_MAP, norm=steps, **look)
    ax.scatter(x[-1], y[-1], 28, CORAL.edge, marker="D", edgecolor="black", linewidths=0.5)
    ax.text(x[-1] + 0.06, y[-1] + 1.8, "L1", color=CORAL.edge, va="center")
    ax.axhline(scan.threshold, zorder=0, **mpp.REFERENCE_LINE)
    ax.text(right, scan.threshold + 1.0, "5% genome-wide", color=GRAY.edge, ha="right")
    mpp.auto_ticks(ax, left=left, right=right, bottom=0.0, top=30.0)
    ax.tick_params(labelbottom=False)
    ax.set_ylabel(SCAN_LABEL)
    add_color_bar(fig, LINKAGE_BAR, dots, "$r^2$ with L1")

    targets = scan.links[scan.links[:, 0] == 0, 1]
    ends = study.genes + study.lengths
    box: dict[str, Any] = {"width": 0.5, "head_width": 0.5, "length_includes_head": True}
    for gene in np.flatnonzero((ends > WINDOW[0]) & (study.genes < WINDOW[1])):
        length, row = study.lengths[gene], int(study.forward[gene])  # an arrow along its strand
        tail, step = (study.genes[gene], length) if row else (ends[gene], -length)
        face, rim = (CORAL.edge, CORAL.edge) if gene in targets else (GRAY.fill, GRAY.edge)
        look = {"facecolor": face, "edgecolor": rim, "linewidth": 0.4} | box
        track.arrow(tail - offset, row, step, 0, head_length=min(0.04, length), **look)
    track.axvline(x[-1], zorder=0, color=CORAL.edge, linewidth=0.6)
    track.set(ylim=(-0.7, 1.7), xlabel="Position on chromosome 5 (Mb)", ylabel="Genes")
    track.set_yticks([1, 0], ["+", "-"])
    track.yaxis.set_minor_locator(NullLocator())
    align_labels(fig, 0.2, ax, track)


def draw_quantiles(fig: Figure, scan: Scan) -> None:
    """Draw observed against expected p values, and below, the excess outside the loci."""
    ax = mpp.add_axes_inches(fig, *QUANTILES)
    excess = mpp.add_axes_inches(fig, *EXCESS, sharex=ax)
    dots: dict[str, Any] = {"linewidths": 0, "rasterized": True}
    order, x = np.argsort(scan.strength)[::-1], expected(scan.null.size)
    colors = LOCUS_COLORS[scan.locus[order]]
    ax.scatter(expected(order.size), scan.strength[order], s=5, color=colors, **dots)
    ax.scatter(x, scan.null, s=3, color=GRAY.edge, **dots)
    ax.axline((0.0, 0.0), slope=1.0, zorder=0, **mpp.REFERENCE_LINE)
    at, low, high = scan.envelope
    band: dict[str, Any] = {"alpha": mpp.BAND_ALPHA, "linewidth": 0, "zorder": 0}
    excess.fill_between(at, low - at, high - at, color=GRAY.fill, **band)
    excess.scatter(x, scan.null - x, s=3, color=GRAY.edge, **dots)
    excess.axhline(0.0, zorder=0.5, **mpp.REFERENCE_LINE)
    mpp.auto_ticks(ax, left=0.0, right=5.0, bottom=0.0, top=30.0)
    ax.yaxis.set_major_locator(MultipleLocator(10))
    ax.tick_params(labelbottom=False)
    ax.text(2.55, 16.0, "All markers", color=MINOR.edge, ha="right")
    ax.text(5.0, 7.0, "Outside loci", color=GRAY.edge, ha="right")
    ax.set_ylabel(f"Observed {SCAN_LABEL}")
    excess.set(ylim=(-2.0, 2.0), ylabel="Excess", xlabel=f"Expected {SCAN_LABEL}")
    align_labels(fig, 5.0, ax, excess)


def draw_effects(fig: Figure, scan: Scan) -> None:
    """Draw the lead effects with 95% intervals in both cohorts, and count the targets."""
    ax = mpp.add_axes_inches(fig, *EFFECTS)
    rows = np.arange(scan.leads.size)
    colors = LOCUS_COLORS[rows]
    column: dict[str, Any] = {"ha": "right", "transform": ax.get_yaxis_transform()}
    ring: dict[str, Any] = {"s": 14, "linewidths": 0.8, "zorder": 3}
    looks = (("Discovery", -0.17, colors, MINOR.edge), ("Replication", 0.17, "white", "white"))
    for (name, shift, faces, face), effect, error in zip(looks, scan.effects, scan.errors):
        ax.errorbar(effect, rows + shift, xerr=1.96 * error, **STEM | {"ecolor": colors})
        ax.scatter(effect, rows + shift, facecolor=faces, edgecolor=colors, **ring)
        ax.scatter([], [], facecolor=face, edgecolor=MINOR.edge, label=name, **ring)
    ax.axvline(0.0, zorder=0, **mpp.REFERENCE_LINE)
    for row, count in enumerate(np.bincount(scan.links[:, 0])):
        ax.text(1.3, row, str(count), color=colors[row], va="center", **column)
    ax.text(1.3, -0.93, "Targets", **column)
    ax.xaxis.set_major_locator(MultipleLocator(0.2))
    ax.set_yticks(rows, [f"L{row + 1}" for row in rows])
    for label, color in zip(ax.get_yticklabels(), colors):
        label.set_color(color)
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set(xlabel="Effect per allele (SD)", xlim=(-0.4, 0.4), ylim=(rows.size - 0.5, -0.5))
    mpp.legend_inches(ax, 5.25, 4.7)


def draw_score(fig: Figure, study: Study, scan: Scan) -> None:
    """Draw the trait of new people by decile of the score from the discovery effects."""
    ax = mpp.add_axes_inches(fig, *SCORE)
    trait = study.trait[DISCOVERY:]
    tenths = np.argsort(scan.score).reshape(10, -1)
    x, y = scan.score[tenths].mean(axis=1), trait[tenths].mean(axis=1)
    # 1.976 is t(0.975, 149), for the 150 people of a decile (E3).
    half = 1.976 * trait[tenths].std(axis=1, ddof=1) / math.sqrt(tenths.shape[1])
    slope, intercept = np.polyfit(scan.score, trait, 1)
    ax.axline((0.0, 0.0), slope=1.0, zorder=0, **mpp.REFERENCE_LINE)
    ax.axline((0.0, intercept), slope=slope, color=MINOR.edge, linewidth=1.4, zorder=1)
    ax.errorbar(x, y, half, ecolor=MINOR.edge, **STEM)
    ax.scatter(x, y, s=22, facecolor="white", edgecolor=MINOR.edge, linewidths=0.8, zorder=3)
    fit = np.corrcoef(scan.score, trait)[0, 1] ** 2
    stats = f"$n = {trait.size}$\n$R^2 = {fit:.2f}$"  # over the people, not over the deciles
    ax.text(0.97, 0.05, stats, transform=ax.transAxes, ha="right", linespacing=1.35)
    mpp.auto_ticks(ax, left=-1.0, right=1.0, bottom=-1.0, top=1.0)
    ax.set(xlabel="Predicted trait (SD)", ylabel="Observed trait (SD)")
    align_labels(fig, 5.0, ax)


def main() -> None:
    """Simulate the study, analyze it, and draw, check and save the figure."""
    require_arial()
    plt.style.use(PERSONAL)
    # With this seed the scan finds all nine loci, and the strongest one lies inside WINDOW.
    rng = np.random.default_rng(36)
    study = simulate_study(rng)
    scan = analyze(study, rng)
    fig = plt.figure(figsize=FIGURE)
    ax = mpp.add_axes_inches(fig, *CIRCLE)
    half = CIRCLE[2] / 2.0
    ax.set(xlim=(-half, half), ylim=(-half, half))  # one data unit is one inch
    ax.axis("off")
    draw_genome(ax, study)
    draw_scan(ax, study, scan)
    draw_chords(ax, study, scan)
    add_color_bar(fig, OPEN_BAR, ScalarMappable(cmap=OPEN_MAP), "Open fraction")
    draw_zoom(fig, study, scan)
    draw_quantiles(fig, scan)
    draw_effects(fig, scan)
    draw_score(fig, study, scan)
    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_genome")


if __name__ == "__main__":
    main()
