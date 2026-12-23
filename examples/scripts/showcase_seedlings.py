"""Showcase: seedlings acclimate to their growth light, drawn in the GraphPadPrism style.

A simulated experiment: eight seedlings each grow in low, medium or high light. Every value comes
from the seeded generator and the model below, and every curve, interval, star and P value is
computed here from the simulated values.

- A plant's leaf nitrogen per area is normal around the mean of its treatment, with a spread of
  15%. Its light-saturated gross assimilation ``A_max`` rises linearly with that nitrogen, plus
  noise, and its dark respiration ``R_d`` with ``A_max``. Its quantum yield ``phi`` and its
  curvature ``theta`` are normal around 0.05 and 0.7 in every treatment. Net assimilation follows
  the non-rectangular hyperbola

      A(I) = (phi I + A_max - sqrt((phi I + A_max)^2 - 4 theta phi I A_max)) / (2 theta) - R_d

  of the photon flux density ``I`` and is measured with noise (SD 0.3) at ten flux densities. The
  large panel shows the hyperbola fitted to all measurements of a treatment, which levels off at
  the net rate ``A_max - R_d``. Its inset enlarges the shaded range; there the symbols of low and
  high light are moved 10 umol m^-2 s^-1 to the left and to the right, so that the three do not
  hide each other, and the curves are not moved.
- The leaf area of a plant follows its own logistic curve and is measured every five days with
  noise (SD 0.3 cm^2); the curves are logistic fits to the eight plants of a treatment.
- Leaf mass per area (LMA) is normal around the mean of the treatment. The stars come from Welch's
  t tests between the three pairs of treatments, with Holm's correction.
- The fractions of leaf, stem and root in the biomass are log-normal around those of the treatment
  and scaled to add up to 100%.
- The last panel takes the gross ``A_max`` from a fit to each plant's own measurements, at the
  curvature of its treatment, and regresses it on leaf nitrogen across all 24 plants. P is
  two-sided, from the t distribution of the correlation coefficient.

Every bar on a symbol, a mean line or a column is the 95% confidence interval of the mean of the
eight plants of a treatment, from Student's t. In the panels of curves, the inset included, an
interval that reaches less than 5.5 pt from its mean, about 2 pt beyond the symbol, is left out:
it would only put a lid on the symbol. The fits are least squares, by Levenberg-Marquardt. The seed
was not chosen: 0 is the first and only one the figure was drawn with. The spreads of the model
were tuned while looking at that figure.
"""

from collections.abc import Callable
from functools import partial
from itertools import combinations
from typing import Any, NamedTuple

import matplotlib.pyplot as plt
import numpy as np
from _common import PRISM, require_arial, save
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from numpy.typing import ArrayLike, NDArray

import mplplots as mpp

type Floats = NDArray[np.float64]

SEED = 0
PLANTS = 8  # per treatment
TREATMENTS = ("Low light (LL)", "Medium light (ML)", "High light (HL)")
SHORT = ("LL", "ML", "HL")
ORGANS = ("Leaf", "Stem", "Root")
# The photon flux densities of a light-response curve, in micromoles per m^2 and second, and the
# days on which the leaf area is measured.
FLUX = np.array([0.0, 50.0, 100.0, 200.0, 400.0, 600.0, 900.0, 1200.0, 1600.0, 2000.0])
DAYS = np.arange(0.0, 41.0, 5.0)

# The means of the treatments, one row each, from low to high light.
NITROGEN = np.array([[0.9], [1.35], [1.9]])  # leaf nitrogen per area in g m^-2
LEAF_MASS = np.array([[40.0], [48.0], [62.0]])  # per leaf area in g m^-2, with an SD of 5
SHARES = np.array([[0.50, 0.30, 0.20], [0.46, 0.26, 0.28], [0.40, 0.22, 0.38]])  # of the organs
FINAL_AREA = np.array([[14.0], [21.0], [27.0]])  # of the leaves in cm^2, with a spread of 12%
GROWTH_RATE = np.array([[0.17], [0.19], [0.21]])  # per day
MIDPOINT = np.array([[20.0], [18.0], [17.0]])  # the day of the fastest growth

# Both the symbols and the columns get lighter with more growth light, even in grayscale.
PALETTE = (
    mpp.ColorPair(fill="#b8d2f7", edge="#3b7eb8"),
    mpp.ColorPair(fill="#bfe6cb", edge="#3f9164"),
    mpp.ColorPair(fill="#fde9d2", edge="#c4782e"),
)
# A white edge keeps overlapping symbols apart; the colored part is as large as the style's symbol.
HALO: dict[str, Any] = {"markersize": 6.48, "markeredgecolor": "white", "linestyle": "none"}
# Where the three coincide, the triangle lies on top, the circle shows beside it and the corners of
# the square behind both. All lie above the axis lines, so a symbol on an axis stays whole.
MARKS: list[dict[str, Any]] = [
    {"color": pair.edge, "marker": marker, "zorder": zorder, **HALO}
    for pair, marker, zorder in zip(PALETTE, ("o", "s", "^"), (3.2, 3.0, 3.4))
]
# A plant on a column is a smaller symbol.
SMALL: dict[str, Any] = {"markersize": 4.4, "markeredgewidth": 0.5}
ZERO_LINE: dict[str, Any] = {**mpp.REFERENCE_LINE, "linewidth": 0.72}  # this style's thin line

# Layout in inches, as left, bottom, width and height. The large panel and the two panels below it
# share their outer edges, and so do the two panels on the right.
FIGURE = (7.0, 7.0)
MAIN, GROWTH = (0.7, 3.4, 3.75, 3.4), (5.3, 3.4, 1.45, 1.9)
TRAIT, ORGAN, SCALING = (0.7, 0.7, 1.15, 1.9), (2.7, 0.7, 1.75, 1.9), (5.3, 0.7, 1.45, 1.9)
INSET = (2.0, 3.8, 2.25, 0.8)  # in the large panel, below the curve of low light
ZOOM = (0.0, 250.0, -4.0, 8.0)  # the range that the inset enlarges: left, right, bottom, top
SHADE = "#f1f3f5"  # behind the shaded range in the large panel
NUDGE = 10.0  # the inset moves low and high light this far sideways, in the unit of the flux
LEGEND = (4.85, 6.8)  # its upper-left corner, 0.4 in right of the large panel, as in Prism
NOTE = (5.25, 5.9)  # the upper-left corner of the lines below the legend, under its labels
X_LABEL, Y_LABEL = 0.5, 0.4  # from an axis line to the baseline of its label
ROOM, SMALL_ROOM = 6.5 / 72.0, 4.4 / 72.0  # of a symbol among the plants of a column, in inches
REACH = 5.5 / 72.0  # an interval shorter than this would only put a lid on its symbol
UNIT = "(\u00b5mol m$^{-2}$ s$^{-1}$)"


class Plants(NamedTuple):
    """The simulated measurements, with one row per treatment and one column per plant."""

    nitrogen: Floats
    assimilation: Floats  # net, at each flux density
    leaf_mass: Floats
    shares: Floats  # of leaf, stem and root, in percent
    leaf_area: Floats  # on each day


def light_response(
    flux: Floats, capacity: Floats, quantum: Floats, respiration: Floats, curvature: Floats
) -> Floats:
    """Return the net assimilation of the non-rectangular hyperbola with ``A_max = capacity``."""
    total = quantum * flux + capacity
    root = np.sqrt(total**2 - 4.0 * curvature * quantum * flux * capacity)
    return (total - root) / (2.0 * curvature) - respiration


def logistic(day: Floats, final: Floats, rate: Floats, midpoint: Floats) -> Floats:
    """Return the leaf area on ``day`` of a plant that grows to ``final``."""
    return final / (1.0 + np.exp(-rate * (day - midpoint)))


def simulate() -> Plants:
    """Draw the plants of the three treatments and their measurements."""
    rng = np.random.default_rng(SEED)
    shape = (len(TREATMENTS), PLANTS)
    nitrogen = rng.normal(NITROGEN, 0.15 * NITROGEN, shape)
    # A_max and R_d in micromoles of CO2 per m^2 and second; phi in CO2 per photon.
    capacity = 13.0 * nitrogen - 2.0 + rng.normal(0.0, 2.0, shape)
    respiration = 0.2 + 0.07 * capacity + rng.normal(0.0, 0.1, shape)
    quantum, curvature = rng.normal(0.05, 0.003, shape), rng.normal(0.7, 0.04, shape)
    leaf = np.stack([capacity, quantum, respiration, curvature])[..., None]
    assimilation = light_response(FLUX, *leaf)
    assimilation += rng.normal(0.0, 0.3, assimilation.shape)  # the noise of a measurement
    leaf_mass = rng.normal(LEAF_MASS, 5.0, shape)
    shares = SHARES[:, None] * np.exp(rng.normal(0.0, 0.15, (*shape, len(ORGANS))))
    shares *= 100.0 / shares.sum(axis=-1, keepdims=True)
    final = rng.normal(FINAL_AREA, 0.12 * FINAL_AREA, shape)
    rate, midpoint = rng.normal(GROWTH_RATE, 0.01, shape), rng.normal(MIDPOINT, 1.0, shape)
    leaf_area = logistic(DAYS, *np.stack([final, rate, midpoint])[..., None])
    leaf_area += rng.normal(0.0, 0.3, leaf_area.shape)
    return Plants(nitrogen, assimilation, leaf_mass, shares, leaf_area)


def fit(model: Callable[..., Floats], x: Floats, y: Floats, start: ArrayLike) -> Floats:
    """Return the least-squares parameters of ``model(x, *parameters)``, by Levenberg-Marquardt."""
    best, damping = np.array(start, dtype=float), 1e-2
    cost = float(np.sum((y - model(x, *best)) ** 2))
    for _ in range(200):
        steps = np.diag(1e-6 * np.maximum(np.abs(best), 1e-3))
        slopes = [(model(x, *(best + d)) - model(x, *(best - d))) / (2.0 * d.sum()) for d in steps]
        jacobian = np.stack(slopes, axis=1)
        normal = jacobian.T @ jacobian
        scaled = normal + damping * np.diag(np.diag(normal))
        trial = best + np.linalg.solve(scaled, jacobian.T @ (y - model(x, *best)))
        with np.errstate(invalid="ignore"):  # a trial beyond the model's domain is not taken
            trial_cost = float(np.sum((y - model(x, *trial)) ** 2))
        if not trial_cost < cost:
            damping *= 4.0
            continue
        gain = cost - trial_cost
        best, cost, damping = trial, trial_cost, damping / 3.0
        if gain < 1e-12 * cost:
            break
    return best


def fit_light_responses(assimilation: Floats) -> tuple[Floats, Floats]:
    """Return the parameters of each treatment's hyperbola and ``A_max`` of every plant."""
    curves, capacities = [], []
    for plants in assimilation:
        start = (1.2 * plants.max(), 0.05, 1.0, 0.7)
        curve = fit(light_response, np.tile(FLUX, PLANTS), plants.ravel(), start)
        own = partial(light_response, curvature=curve[3])  # a plant's fit keeps this curvature
        capacities.append([fit(own, FLUX, plant, curve[:3])[0] for plant in plants])
        curves.append(curve)
    return np.array(curves), np.array(capacities)


def two_sided_p(t: float, dof: float) -> float:
    """Return the two-sided P value of Student's t with ``dof`` degrees of freedom.

    With ``t = sqrt(dof) tan(angle)``, the density of t is proportional to
    ``cos(angle)^(dof - 1)``, and P is the share of its integral beyond the angle of ``|t|``,
    here by Gauss-Legendre quadrature.
    """
    nodes, weights = np.polynomial.legendre.leggauss(64)

    def tail(start: float) -> float:
        """Return the integral from ``start`` to a right angle."""
        angle = start + (np.pi / 2.0 - start) * (nodes + 1.0) / 2.0
        return float((np.pi / 2.0 - start) / 2.0 * weights @ np.cos(angle) ** (dof - 1.0))

    return tail(float(np.arctan(abs(t) / np.sqrt(dof)))) / tail(0.0)


def critical_t(dof: float, level: float = 0.95) -> float:
    """Return the size that Student's t exceeds with probability ``1 - level``, by bisection."""
    low, high = 0.0, 100.0
    for _ in range(60):
        middle = (low + high) / 2.0
        low, high = (middle, high) if two_sided_p(middle, dof) > 1.0 - level else (low, middle)
    return (low + high) / 2.0


def welch_holm(groups: Floats) -> dict[tuple[int, int], float]:
    """Return the Holm-adjusted P values of Welch's t tests between every two rows."""
    pairs = list(combinations(range(len(groups)), 2))
    mean, error = groups.mean(axis=1), groups.var(axis=1, ddof=1) / groups.shape[1]
    raw = []
    for a, b in pairs:
        t = (mean[a] - mean[b]) / np.sqrt(error[a] + error[b])
        dof = (error[a] + error[b]) ** 2 * (groups.shape[1] - 1) / (error[a] ** 2 + error[b] ** 2)
        raw.append(two_sided_p(t, dof))
    order = np.argsort(raw)
    adjusted = np.maximum.accumulate(np.sort(raw) * (len(raw) - np.arange(len(raw))))
    return {pairs[index]: min(float(p), 1.0) for index, p in zip(order, adjusted)}


def mean_ci(values: Floats) -> tuple[Floats, Floats]:
    """Return the mean over the plants, the first axis, and half its 95% confidence interval."""
    error = values.std(axis=0, ddof=1) / np.sqrt(len(values))
    return values.mean(axis=0), critical_t(len(values) - 1.0) * error


def swarm(levels: Floats, size: float, limit: float = 1.0) -> Floats:
    """Return a sideways offset per symbol, so that symbols ``size`` across keep apart.

    From the lowest up, each symbol goes as near to the middle of its column as those before it
    allow, and at most ``limit`` away; where it cannot keep apart there, to the place with the
    least overlap. The swarm is then centered on its column.
    """
    offsets = np.zeros(levels.size)
    order = np.argsort(levels)
    for rank, index in enumerate(order):
        placed, rise = offsets[order[:rank]], levels[index] - levels[order[:rank]]
        keep = np.sqrt(np.maximum(size**2 - rise**2, 0.0))  # the room each one before it takes
        spots = np.concatenate([[0.0, -limit, limit], placed - keep, placed + keep])
        spots = spots[np.abs(spots) <= limit]
        overlap = np.max(keep - np.abs(spots[:, None] - placed), axis=1, initial=0.0)
        offsets[index] = spots[np.lexsort((np.abs(spots), overlap.round(9)))[0]]
    return offsets - (offsets.min() + offsets.max()) / 2.0


def finish(
    ax: Axes, box: tuple[float, ...], x_step: float | None, y_step: float | None, **labels: str
) -> None:
    """Space the ticks, with one minor tick halfway, and put the labels at fixed distances.

    An axis without a step keeps its ticks. The baselines of the labels of all panels are equally
    far from their axis lines, so those of a row or a column lie on one line.
    """
    for axis, step in ((ax.xaxis, x_step), (ax.yaxis, y_step)):
        if step is not None:
            low, high = axis.get_view_interval()
            axis.set_ticks(np.arange(low, high + step / 4.0, step))
            axis.set_ticks(np.arange(low + step / 2.0, high, step), minor=True)
    ax.set(**labels)
    ax.xaxis.label.set_verticalalignment("baseline")
    ax.xaxis.set_label_coords(0.5, -X_LABEL / box[3])
    ax.yaxis.label.set_verticalalignment("baseline")
    ax.yaxis.set_label_coords(-Y_LABEL / box[2], 0.5)


def draw_means(ax: Axes, height: float, x: Floats, plants: Floats, mark: dict[str, Any]) -> Line2D:
    """Draw the mean of the plants at each ``x``, with its interval where that shows.

    An interval that reaches less than ``REACH`` from the mean is left out. The axes are
    ``height`` inches tall and have their y limits, and the call returns the symbols.
    """
    mean, half = mean_ci(plants)
    shown = half * height / np.ptp(ax.get_ylim()) > REACH
    return ax.errorbar(x, mean, yerr=np.where(shown, half, np.nan), clip_on=False, **mark).lines[0]


def draw_light_response(
    ax: Axes, inset: Axes, assimilation: Floats, curves: Floats
) -> list[Line2D]:
    """Draw each treatment's means over its fitted hyperbola, twice; return the symbols.

    The inset repeats the shaded range of the large panel, with the symbols of low and high
    light moved ``NUDGE`` to the left and to the right of their flux density.
    """
    # All four limits are passed, so the ticks do not have to wait for the data.
    mpp.auto_ticks(ax, left=0.0, right=2000.0, bottom=-5.0, top=25.0)
    left, right, bottom, top = ZOOM
    inset.set(xlim=(left, right), ylim=(bottom, top))
    inset.spines["left"].set_position(("outward", 14.4))  # 0.2 in: room for the moved symbols
    ax.fill_between([left, right], bottom, top, color=SHADE, linewidth=0.0, zorder=0)
    grid, near, symbols = np.linspace(0.0, FLUX[-1], 1001), right > FLUX, []
    for panel in (ax, inset):
        panel.plot([left, right], [0.0, 0.0], **ZERO_LINE)
    for index, (plants, curve, mark) in enumerate(zip(assimilation, curves, MARKS)):
        for panel in (ax, inset):
            panel.plot(grid, light_response(grid, *curve), color=mark["color"])
        symbols.append(draw_means(ax, MAIN[3], FLUX, plants, mark))
        draw_means(inset, INSET[3], FLUX[near] + (index - 1) * NUDGE, plants[:, near], mark)
    finish(inset, INSET, 50.0, 4.0)
    labels = {"xlabel": f"Photon flux density {UNIT}", "ylabel": f"Net CO$_2$ assimilation {UNIT}"}
    finish(ax, MAIN, 500.0, None, **labels)
    return symbols


def draw_growth(ax: Axes, leaf_area: Floats) -> None:
    """Draw the mean and interval of the leaf area over the logistic fit of each treatment."""
    ax.set(xlim=(0.0, 40.0), ylim=(0.0, 35.0))
    grid = np.linspace(0.0, DAYS[-1], 200)
    for plants, mark in zip(leaf_area, MARKS):
        start = (plants.max(), 0.2, DAYS.mean())
        curve = fit(logistic, np.tile(DAYS, PLANTS), plants.ravel(), start)
        ax.plot(grid, logistic(grid, *curve), color=mark["color"])
        draw_means(ax, GROWTH[3], DAYS, plants, mark)
    finish(ax, GROWTH, 10.0, 5.0, xlabel="Time (d)", ylabel="Leaf area (cm$^2$)")
    ax.yaxis.set_ticks([], minor=True)  # eight major ticks are enough on this axis


def draw_leaf_mass(ax: Axes, leaf_mass: Floats) -> None:
    """Draw every plant's leaf mass per area, the mean and interval, and the tests of the pairs."""
    x_view, y_view = (-0.6, 2.6), (20.0, 100.0)
    per_x, per_y = TRAIT[2] / np.ptp(x_view), TRAIT[3] / np.ptp(y_view)  # inches per data unit
    for position, (plants, mark) in enumerate(zip(leaf_mass, MARKS)):
        ax.plot(position + swarm(plants * per_y, ROOM) / per_x, plants, **mark)
        mean, half = mean_ci(plants)
        ax.errorbar(position, mean, yerr=half, fmt="none", ecolor="black", zorder=4)
        ax.plot([position - 0.32, position + 0.32], [mean, mean], color="black", zorder=4)
    for (first, second), p in welch_holm(leaf_mass).items():
        level = 91.0 if second - first > 1 else 82.0
        ends = [first + 0.08, first + 0.08, second - 0.08, second - 0.08]
        ax.plot(ends, [level - 2.0, level, level, level - 2.0], color="black")
        label = mpp.significance_stars(p)
        lift = -3.0 if "*" in label else 2.0  # in points: a star sits high above its baseline
        place: dict[str, Any] = {"textcoords": "offset points", "ha": "center"}
        ax.annotate(label, ((first + second) / 2.0, level), (0.0, lift), **place)
    ax.set_xticks(range(len(SHORT)), SHORT)
    ax.set(xlim=x_view, ylim=y_view)
    finish(ax, TRAIT, None, 20.0, xlabel="Growth light", ylabel="LMA (g m$^{-2}$)")


def draw_fractions(ax: Axes, shares: Floats) -> None:
    """Draw each organ's fraction of the biomass: a column to the mean, the plants, the interval."""
    x_view, y_view, width = (-0.55, 2.55), (0.0, 60.0), 0.27
    per_x, per_y = ORGAN[2] / np.ptp(x_view), ORGAN[3] / np.ptp(y_view)  # inches per data unit
    inside = (width * per_x - SMALL_ROOM) / 2.0 - 1.08 / 72.0  # of the 2.16 pt border of a column
    for index, (plants, mark) in enumerate(zip(shares, MARKS)):
        x = np.arange(len(ORGANS)) + (index - 1) * width
        mean, half = mean_ci(plants)
        ax.bar(x, mean, width, color=PALETTE[index].fill, edgecolor="black")
        for column, organ in zip(x, plants.T):
            sideways = swarm(organ * per_y, SMALL_ROOM, inside) / per_x
            ax.plot(column + sideways, organ, **{**mark, **SMALL})
        ax.errorbar(x, mean, yerr=half, fmt="none", ecolor="black", capsize=2.75, zorder=4)
    ax.set_xticks(range(len(ORGANS)), ORGANS)
    ax.set(xlim=x_view, ylim=y_view)
    finish(ax, ORGAN, None, 20.0, xlabel="Organ", ylabel="Biomass fraction (%)")


def draw_scaling(ax: Axes, nitrogen: Floats, capacity: Floats) -> None:
    """Draw the gross ``A_max`` of every plant against its leaf nitrogen, with the regression."""
    x, y = nitrogen.ravel(), capacity.ravel()
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    dof = x.size - 2
    p = two_sided_p(r * np.sqrt(dof / (1.0 - r**2)), dof)
    ends = np.array([x.min(), x.max()])
    ax.plot(ends, slope * ends + intercept, color="black", zorder=4)
    # Medium light lies on top here: one of its plants sits among those of low light and would
    # vanish behind their circles.
    for rank, index in enumerate((2, 0, 1)):
        ax.plot(nitrogen[index], capacity[index], **{**MARKS[index], "zorder": 3.0 + 0.1 * rank})
    stats = [f"$R^2 = {r**2:.2f}$", "$P < 0.0001$" if p < 1e-4 else f"$P = {p:.4f}$"]
    corner = (1.0, 0.1 / SCALING[3])  # the right end of the x axis, 0.1 in above it
    ax.text(*corner, "\n".join(stats), transform=ax.transAxes, ha="right", linespacing=1.35)
    ax.set(xlim=(0.5, 2.5), ylim=(0.0, 30.0))
    labels = {"xlabel": "Leaf N (g m$^{-2}$)", "ylabel": rf"Gross $A_\mathrm{{max}}$ {UNIT}"}
    finish(ax, SCALING, 0.5, 10.0, **labels)


def main() -> None:
    """Simulate the experiment, fit it, draw the figure and save it."""
    require_arial(bold=True)
    plt.style.use(PRISM)
    if problems := mpp.check_palette(dict(zip(SHORT, PALETTE, strict=True))):
        raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))
    plants = simulate()
    curves, capacity = fit_light_responses(plants.assimilation)

    fig = plt.figure(figsize=FIGURE)
    boxes = (MAIN, INSET, GROWTH, TRAIT, ORGAN, SCALING)
    large, inset, growth, trait, organ, scaling = (mpp.add_axes_inches(fig, *box) for box in boxes)
    symbols = draw_light_response(large, inset, plants.assimilation, curves)
    draw_growth(growth, plants.leaf_area)
    draw_leaf_mass(trait, plants.leaf_mass)
    draw_fractions(organ, plants.shares)
    draw_scaling(scaling, plants.nitrogen, capacity)
    # Each key shows a mean symbol on its fitted line. Darken the text for contrast on white.
    colors = [mpp.darken(pair.edge, 0.12) for pair in PALETTE]
    legend = mpp.legend_inches(
        large, *LEGEND, handles=symbols, labels=TREATMENTS, labelcolor=colors
    )
    for key in legend.get_lines():
        key.set_linestyle("-")
    note = f"Mean and 95% CI,\n$n = {PLANTS}$ plants"  # the measure of every bar in the figure
    fig.text(NOTE[0] / FIGURE[0], NOTE[1] / FIGURE[1], note, va="top", linespacing=1.35)
    mpp.assert_figure(fig, style="GraphPadPrism", warnings_as_errors=True)
    save(fig, "showcase_seedlings")


if __name__ == "__main__":
    main()
