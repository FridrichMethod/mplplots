"""Showcase: simulated transient absorption and the global fit that takes it apart.

A pump pulse turns part of a sample into the excited species A, which decays to B, B to C and C
back to the ground state, with the time constants 0.8, 30 and 1200 ps. The absorbance change at
the pump-probe delay ``t`` and the probe wavelength ``w`` is

    dA(t, w) = c_A(t) s_A(w) + c_B(t) s_B(w) + c_C(t) s_C(w) + noise

Each population ``c`` solves the rate equations of A -> B -> C -> ground state after a pulse at
``t = 0``, convolved with a Gaussian instrument response 0.15 ps wide (full width at half
maximum). Each difference spectrum ``s`` is a sum of Gaussian bands: the bleach of the ground
state, which the three species share, the stimulated emission of A and the absorption of each
excited species. The noise is independent and Gaussian, 0.4 mOD at every point, from a seeded
generator. Nothing here is measured, and the species stand for no real molecule.

The global fit knows the kinetic scheme and the instrument response, but neither the time
constants nor the spectra. For given time constants the spectra follow by linear least squares
(variable projection), and Gauss-Newton steps on the logarithms of the time constants, with a
Jacobian from central differences, minimize the residual that is left. The covariance of the
last step gives the 95% confidence intervals. The fit starts with the time constants in
increasing order along the chain, and this order is an assumption: the data fix the three
lifetimes, but every order of them fits equally well, each with other spectra.

- The map shows one simulated value per delay and wavelength. Contours follow the global fit
  at 2, 4 and 6 mOD above zero (solid) and below zero (dashed). The delay axis is linear up
  to 1 ps and logarithmic from there. The panel below it and the panel beside it cut the map at
  the carets of the same color and share its axes, and the color bar is the axis of the panel
  above it. Each species has its cuts where it shows best, at the sampled delay of its largest
  fitted population, written over its caret, and at the maximum of its fitted spectrum, and the
  gray cut follows the bleach, where the sum of the fitted spectra is lowest. Symbols are the
  simulated data, lines the fit.
- The bottom row compares the fit with what the data were made from, the spectra and the time
  constants with their 95% confidence intervals, and shows the singular values of the data and
  of the residual of the fit: three components stand above the noise, and the fit leaves none.
"""

import math
from typing import Any, NamedTuple

import matplotlib.pyplot as plt
import numpy as np
from _common import APRICOT, BLUE, CORAL, PERSONAL, PURPLE, TEAL, require_arial, save
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.collections import QuadMesh
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.markers import CARETDOWN, CARETLEFT
from matplotlib.offsetbox import AnchoredOffsetbox, HPacker, TextArea, VPacker
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator
from matplotlib.transforms import Transform
from numpy.typing import NDArray

import mplplots as mpp

type Array = NDArray[np.float64]
type Band = tuple[float, float, float]  # the center and standard deviation in nm, the height in mOD

# The model that makes the data.
TAUS = np.array([0.8, 30.0, 1200.0])  # ps: the lifetimes of A, B and C
IRF_SIGMA = 0.15 / math.sqrt(8.0 * math.log(2.0))  # ps, from the full width at half maximum
NOISE = 0.4  # mOD
SEED = 0  # the first seed tried; it was not selected
WAVELENGTHS = np.arange(400.0, 701.0, 2.0)  # nm
# Delays in ps: every 0.025 ps from -1 to 1 ps, then 25 per decade up to 10 ns.
DELAYS = np.concatenate([np.arange(-40, 41) * 0.025, 10.0 ** (np.arange(1, 101) / 25.0)])
BLEACH: list[Band] = [(456.0, 15.0, -6.0), (430.0, 13.0, -2.8)]
BANDS: dict[str, list[Band]] = {  # besides the bleach: emission is negative, absorption positive
    "A": [(550.0, 22.0, -4.0), (664.0, 30.0, 6.0)],
    "B": [(600.0, 26.0, 7.0)],
    "C": [(510.0, 20.0, 4.5), (640.0, 45.0, 1.2)],
}
# Where the fit starts, in ps: far from the answer, but in increasing order, which it assumes.
START = np.array([0.3, 10.0, 300.0])
COMPONENTS = 8  # the singular values shown

# Each species keeps its hue and marker across the cuts and the lifetime estimates.
# Gray marks the bleach shared by all three species.
GRAY = mpp.ColorPair(fill="#cccccc", edge="#64676c")
SPECIES = dict(zip(BANDS, (APRICOT, TEAL, PURPLE)))
MARKERS = {APRICOT: "o", TEAL: "s", PURPLE: "D", GRAY: "^"}

# Give positive and negative signals similar lightness at the same amplitude.
# The odd number of colors puts pure white at zero.
ABSORPTION = LinearSegmentedColormap.from_list(
    "absorption",
    [
        "#6c9dcd",
        "#93bce1",
        "#b9d9f2",
        "#e1f0fc",
        "white",
        "#fce9e6",
        "#f6c6bd",
        "#eca69d",
        "#d78380",
    ],
    N=257,
)
SCALE = 8.0  # mOD: the color scale and the axes of the cuts run from -SCALE to SCALE

# The layout in inches: the left, bottom, width and height of each axes. The cuts are as long as
# the side of the map they share, and the color bar is as long as the axis of the cut above it.
FIGURE = (7.0, 7.0)
MAP, SLICES = (0.6, 3.8, 4.5, 2.9), (5.3, 3.8, 1.5, 2.9)
TRACES, COLOR_BAR = (0.6, 2.4, 4.5, 1.25), (5.3, 3.55, 1.5, 0.1)
SPECTRA, TIMES, VALUES = (0.6, 0.4, 2.4, 1.4), (3.8, 0.4, 1.3, 1.4), (5.6, 0.4, 1.2, 1.4)
SCHEME, CUT_KEY = (5.3, 3.1), (5.3, 2.8)  # the upper left corners of the scheme and of its key
CONTOUR_KEY = (5.3, 2.45)
SPECTRA_KEY, VALUES_KEY = (2.95, 0.45), (6.8, 1.8)  # a corner of each of the other legends
DOTS: dict[str, Any] = {"linestyle": "none", "markersize": 2.5, "alpha": mpp.SCATTER_ALPHA}
DOTS |= {"markeredgewidth": 0.35, "clip_on": False}  # a dot on an axis limit stays whole
# Where the cuts are named, beside their curves and away from the rows of the carets: the
# wavelengths in ps and mOD on the traces, the delays in mOD and nm, with the side of the text.
TRACE_LABELS = ((-0.5, 5.0), (25.0, 5.7), (200.0, 5.5), (10.0, -4.8))
SLICE_LABELS = ((-2.6, 580.0, "right"), (3.2, 553.0, "left"), (2.5, 480.0, "left"))
# The names on the map: the delay in ps, the wavelength in nm (None is that of the cut of this
# color), the side of the text that is there, and the color, that of the species with the band.
MAP_LABELS: dict[str, tuple[float, float | None, str, mpp.ColorPair]] = {
    "Species A": (3.5, None, "left", APRICOT),
    "Species B": (80.0, None, "left", TEAL),
    "Species C": (9000.0, None, "right", PURPLE),
    "Stimulated emission": (0.9, 545.0, "left", APRICOT),
    "Bleach": (9000.0, None, "right", GRAY),
}
LINE = 11.0  # points from one line of text to the next
DELTA_A = r"$\Delta A$ (mOD)"


class Fit(NamedTuple):
    """The result of the global fit."""

    taus: Array  # the time constants in ps
    errors: Array  # their standard errors in ps
    spectra: Array  # the difference spectrum of each species in mOD, (wavelengths, species)
    residual: Array  # the data less the fit, (delays, wavelengths)


def populations(delays: Array, taus: Array) -> Array:
    """Return the populations of A, B and C at ``delays`` as columns, after a unit pulse.

    The solution of the rate equations is a sum of exponential decays (Bateman, 1910). Each
    decay ``exp(-k t)`` from ``t = 0`` on, convolved with the Gaussian instrument response of
    standard deviation ``s``, is ``exp(k (k s^2 / 2 - t)) erfc((k s^2 - t) / (s sqrt(2))) / 2``.
    """
    rates = 1.0 / taus
    lag = rates * IRF_SIGMA**2 - delays[:, None]  # (delays, rates)
    onset = [math.erfc(x) / 2.0 for x in (lag / (IRF_SIGMA * math.sqrt(2.0))).ravel()]
    decays = np.exp(rates * (lag - rates * IRF_SIGMA**2 / 2.0)) * np.reshape(onset, lag.shape)
    columns = []
    for last in range(1, rates.size + 1):
        k = rates[:last]
        gaps = k[:, None] - k + np.eye(last)  # k_m - k_i, and one on the diagonal
        columns.append(decays[:, :last] @ (np.prod(k[:-1]) / gaps.prod(axis=0)))
    return np.stack(columns, axis=1)


def true_spectra() -> Array:
    """Return the difference spectrum of each species, summed over its bands, as columns."""
    columns = []
    for own in BANDS.values():
        center, width, height = np.array([*BLEACH, *own]).T[:, :, None]
        columns.append((height * np.exp(-0.5 * ((WAVELENGTHS - center) / width) ** 2)).sum(axis=0))
    return np.stack(columns, axis=1)


def simulate() -> Array:
    """Return the absorbance change in mOD, (delays, wavelengths): the model plus noise."""
    rng = np.random.default_rng(SEED)
    clean = populations(DELAYS, TAUS) @ true_spectra().T
    return clean + rng.normal(0.0, NOISE, clean.shape)


def project(data: Array, log_taus: Array) -> tuple[Array, Array]:
    """Return the least-squares spectra for given time constants and the residual they leave."""
    kinetics = populations(DELAYS, np.exp(log_taus))
    spectra = np.linalg.lstsq(kinetics, data, rcond=None)[0]
    return spectra.T, data - kinetics @ spectra


def global_fit(data: Array) -> Fit:
    """Fit the time constants by Gauss-Newton steps on their logarithms, halved while uphill."""
    log_taus, step = np.log(START), 1e-5
    spectra, residual = project(data, log_taus)
    for _ in range(50):
        ahead = [project(data, log_taus + shift)[1] for shift in step * np.eye(TAUS.size)]
        behind = [project(data, log_taus - shift)[1] for shift in step * np.eye(TAUS.size)]
        jacobian = (np.array(ahead) - np.array(behind)).reshape(TAUS.size, -1).T / (2.0 * step)
        move = -np.linalg.lstsq(jacobian, residual.ravel(), rcond=None)[0]
        while np.sum(project(data, log_taus + move)[1] ** 2) > np.sum(residual**2):
            move /= 2.0
        log_taus = log_taus + move
        spectra, residual = project(data, log_taus)
        if np.abs(move).max() < 1e-9:
            break
    else:
        raise RuntimeError("the global fit did not converge")
    free = residual.size - spectra.size - TAUS.size  # the degrees of freedom
    covariance = np.sum(residual**2) / free * np.linalg.inv(jacobian.T @ jacobian)
    taus = np.exp(log_taus)
    return Fit(taus, taus * np.sqrt(np.diag(covariance)), spectra, residual)


def cell_edges(centers: Array, transform: Transform | None = None) -> Array:
    """Return the edges of the cells around ``centers``, halfway between them as drawn."""
    drawn = centers if transform is None else transform.transform(centers)
    inner = (drawn[1:] + drawn[:-1]) / 2.0
    edges = np.concatenate([[2.0 * drawn[0] - inner[0]], inner, [2.0 * drawn[-1] - inner[-1]]])
    return edges if transform is None else transform.inverted().transform(edges)


def set_delay_axis(ax: Axes) -> None:
    """Give the x axis the delays: linear from -1 to 1 ps, which is as long as a decade after it."""
    ax.set_xscale("symlog", linthresh=1.0, linscale=0.45)  # 0.45 / (1 - 1/10) is half a decade
    decades = 10.0 ** np.arange(5)
    ax.xaxis.set_major_locator(FixedLocator([-1.0, 0.0, *decades]))
    minor = np.outer(decades[:-1], np.arange(2, 10)).ravel()
    ax.xaxis.set_minor_locator(FixedLocator([-0.5, 0.5, *minor]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    ax.set_xlim(DELAYS[0], DELAYS[-1])


def delay_name(row: int) -> str:
    """Return the delay of a row of the data as text, with three significant digits."""
    return f"{DELAYS[row]:.3g} ps"


def draw_cut(
    ax: Axes, pair: mpp.ColorPair, dots: tuple[Array, Array], line: tuple[Array, Array]
) -> None:
    """Draw simulated data as symbols and their fit as a line over them."""
    ax.plot(
        *dots, marker=MARKERS[pair], markerfacecolor=pair.fill, markeredgecolor=pair.edge, **DOTS
    )
    ax.plot(*line, color=pair.edge, linewidth=1.2)


def draw_map(ax: Axes, data: Array, fit: Fit, rows: list[int], columns: list[int]) -> QuadMesh:
    """Overlay fit contours on the data and mark each delay and wavelength cut with a caret."""
    if np.abs(data).max() > SCALE:
        raise ValueError(f"the data reach {np.abs(data).max():.2f} mOD, beyond the color scale")
    set_delay_axis(ax)
    edges = cell_edges(DELAYS, ax.xaxis.get_transform()), cell_edges(WAVELENGTHS)
    scale: dict[str, Any] = {"cmap": ABSORPTION, "vmin": -SCALE, "vmax": SCALE}
    mesh = ax.pcolormesh(*edges, data.T, rasterized=True, **scale)
    # Use a matching outline for the two faintest levels on white.
    ax.contour(
        DELAYS,
        WAVELENGTHS,
        (data - fit.residual).T,
        levels=[-6, -4, -2, 2, 4, 6],
        colors=["white", "white", BLUE.edge, CORAL.edge, "white", "white"],
        linewidths=0.6,
        linestyles=["dashed"] * 3 + ["solid"] * 3,
        alpha=0.9,
    )
    # A caret has its tip where it is plotted: on the upper or the right edge of the map.
    caret: dict[str, Any] = {"markeredgewidth": 0.0, "markersize": 6.0, "clip_on": False}
    above = caret | {"marker": CARETDOWN, "transform": ax.get_xaxis_transform()}
    beside = caret | {"marker": CARETLEFT, "transform": ax.get_yaxis_transform()}
    over: dict[str, Any] = {"xycoords": above["transform"], "textcoords": "offset points"}
    pairs = [*SPECIES.values(), GRAY]
    for pair, row in zip(pairs, rows):
        ax.plot(DELAYS[row], 1.0, markerfacecolor=pair.edge, **above)
        name: dict[str, Any] = {"color": pair.edge, "ha": "center", "va": "bottom"}
        ax.annotate(delay_name(row), (DELAYS[row], 1.0), (0.0, 6.0), **over, **name)
    for pair, column in zip(pairs, columns):
        ax.plot(1.0, WAVELENGTHS[column], markerfacecolor=pair.edge, **beside)
    cut = dict(zip(pairs, WAVELENGTHS[columns]))
    for text, (delay, wavelength, side, pair) in MAP_LABELS.items():
        look: dict[str, Any] = {"color": mpp.darken(pair.edge, 0.3), "va": "center_baseline"}
        y = cut[pair] if wavelength is None else wavelength
        label = f"{text}\n{y:.0f} nm" if wavelength is None else text
        ax.text(delay, y, label, ha=side, **look)
    ax.set(ylim=(WAVELENGTHS[0], WAVELENGTHS[-1]), ylabel="Probe wavelength (nm)")
    ax.yaxis.set_major_locator(MultipleLocator(50.0))
    ax.tick_params(labelbottom=False)
    return mesh


def draw_traces(ax: Axes, data: Array, fit: Fit, columns: list[int]) -> None:
    """Draw the data and the fit against the delay, at the wavelengths of ``columns``."""
    fine = np.concatenate([np.linspace(-1.0, 1.0, 401), np.geomspace(1.0, DELAYS[-1], 801)])
    curves = populations(fine, fit.taus) @ fit.spectra.T
    ax.axhline(0.0, zorder=0, **mpp.REFERENCE_LINE)
    for pair, column, place in reversed(
        list(zip([*SPECIES.values(), GRAY], columns, TRACE_LABELS))
    ):
        draw_cut(ax, pair, (DELAYS, data[:, column]), (fine, curves[:, column]))
        ax.text(*place, f"{WAVELENGTHS[column]:.0f} nm", color=pair.edge, ha="center")
    ax.set(ylim=(-SCALE, SCALE), ylabel=DELTA_A)
    ax.set_xlabel("Pump-probe delay (ps), linear up to 1 ps and logarithmic beyond")
    ax.yaxis.set_major_locator(MultipleLocator(4.0))


def draw_slices(ax: Axes, data: Array, fit: Fit, rows: list[int]) -> None:
    """Draw the data and the fit against the wavelength, upward, at the delays of ``rows``."""
    curves = populations(DELAYS[rows], fit.taus) @ fit.spectra.T
    ax.axvline(0.0, zorder=0, **mpp.REFERENCE_LINE)
    for pair, row, curve, (x, y, side) in zip(SPECIES.values(), rows, curves, SLICE_LABELS):
        draw_cut(ax, pair, (data[row], WAVELENGTHS), (curve, WAVELENGTHS))
        ax.text(x, y, delay_name(row), color=pair.edge, ha=side, va="center")
    ax.set_xlim(-SCALE, SCALE)
    ax.xaxis.set_major_locator(MultipleLocator(4.0))
    ax.tick_params(labelleft=False, labelbottom=False)  # the color bar below carries the scale


def draw_spectra(ax: Axes, fit: Fit) -> None:
    """Draw the fitted spectrum of each species as a thin line over the true one, a pale band."""
    for pair, true in zip(SPECIES.values(), true_spectra().T):
        ax.plot(WAVELENGTHS, true, color=pair.fill, linewidth=3.5, solid_capstyle="butt")
    for (name, pair), fitted in zip(SPECIES.items(), fit.spectra.T):
        ax.plot(WAVELENGTHS, fitted, color=pair.edge, linewidth=0.9)
        center, _, height = BANDS[name][0]  # the name goes beyond the tip of this band
        place: dict[str, Any] = {"textcoords": "offset points", "ha": "center", "color": pair.edge}
        place["va"] = "bottom" if height > 0.0 else "top"
        ax.annotate(f"Species {name}", (center, height), (0.0, math.copysign(4.0, height)), **place)
    ax.set(xlim=(WAVELENGTHS[0], WAVELENGTHS[-1]), ylim=(-SCALE, 12.0))
    ax.xaxis.set_major_locator(MultipleLocator(50.0))  # the ticks of the map and of its cuts
    ax.yaxis.set_major_locator(MultipleLocator(4.0))
    ax.set(xlabel="Probe wavelength (nm)", ylabel=f"Species {DELTA_A}")
    keys = [
        Line2D([], [], color=GRAY.fill, linewidth=3.5, solid_capstyle="butt"),
        Line2D([], [], color=GRAY.edge, linewidth=0.9, solid_capstyle="butt"),
    ]
    mpp.legend_inches(ax, *SPECTRA_KEY, loc="lower right", handles=keys, labels=["True", "Fitted"])


def draw_times(ax: Axes, fit: Fit) -> None:
    """Draw the error of each fitted time constant with its 95% confidence interval.

    The fitted values stand in a column of text above the bars, where the zero line ends.
    """
    half = 1.96 * fit.errors  # ps: half of the interval, from the normal distribution
    note: dict[str, Any] = {"xycoords": "axes fraction", "textcoords": "offset points"}
    for row, pair in enumerate(SPECIES.values()):
        bar: dict[str, Any] = {"color": pair.edge, "markerfacecolor": "white", "capsize": 0.0}
        bar |= {"markeredgecolor": pair.edge, "markersize": 4.0, "elinewidth": 1.0}
        error, reach = 100.0 * (fit.taus[row] / TAUS[row] - 1.0), 100.0 * half[row] / TAUS[row]
        ax.errorbar(error, row, xerr=reach, fmt=MARKERS[pair], **bar)
        digits = max(0, 1 - math.floor(math.log10(half[row])))  # two digits of the interval
        value, interval = (f"{x:.{digits}f}" for x in (fit.taus[row], half[row]))
        text = rf"$\tau_{row + 1} = {value} \pm {interval}$ ps"
        ax.annotate(text, (0.0, 1.0), (3.0, -9.0 - LINE * row), color=pair.edge, **note)
    ax.annotate(r"Bars and $\pm$: 95% CI", (0.0, 1.0), (3.0, -9.0 - LINE * TAUS.size), **note)
    ax.plot([0.0, 0.0], [2.5, -0.5], zorder=0, **mpp.REFERENCE_LINE)
    ax.set_yticks(range(TAUS.size), [f"{tau:g} ps" for tau in TAUS])
    mpp.auto_ticks(ax, left=-4.0, right=4.0, bottom=2.5, top=-3.3)
    ax.set(xlabel=r"Error of the fitted $\tau$ (%)", ylabel="True time constant")


def draw_values(ax: Axes, data: Array, residual: Array) -> None:
    """Draw the largest singular values of the data and of the residual of the fit."""
    index = np.arange(1, COMPONENTS + 1)
    looks: list[dict[str, Any]] = [
        {"markersize": 3.0, "markerfacecolor": "black", "markeredgewidth": 0.0, "label": "Data"},
        {"markersize": 5.5, "markerfacecolor": "none", "markeredgewidth": 0.6, "label": "Residual"},
    ]
    for matrix, look in zip((data, residual), looks):
        ax.plot(index, np.linalg.svd(matrix, compute_uv=False)[:COMPONENTS], "o", **look)
    ax.set_yscale("log")
    ax.set_xticks(index, [str(i) for i in index])
    mpp.auto_ticks(ax, left=0.5, right=COMPONENTS + 0.5)  # the y axis runs between decades
    ax.set(xlabel="Component", ylabel="Singular value (mOD)")
    mpp.legend_inches(ax, *VALUES_KEY, loc="upper right")


def draw_scheme(fig: Figure, left: float, top: float) -> None:
    """Write the kinetic scheme from ``left``, ``top`` in inches, each time constant over its step.

    Math text shrinks what it sets over an arrow, so the scheme is packed from texts of full
    size: each species with its arrow, and the time constant above them, flush with the arrow.
    """
    stacks = [
        (rf"$\tau_{step}$", rf"{name} $\rightarrow$", pair.edge)
        for step, (name, pair) in enumerate(SPECIES.items(), 1)
    ]
    columns: list[Artist] = [
        VPacker(
            children=[TextArea(s, textprops={"color": color}) for s in (over, text)],
            align="right",
            pad=0.0,
            sep=0.0,
        )
        for over, text, color in [*stacks, ("", "ground state", "black")]
    ]
    row = HPacker(children=columns, align="bottom", pad=0.0, sep=3.0)
    place: dict[str, Any] = {"bbox_to_anchor": (left, top), "bbox_transform": fig.dpi_scale_trans}
    place |= {"pad": 0.0, "borderpad": 0.0, "frameon": False}  # the text starts at the corner
    fig.add_artist(AnchoredOffsetbox("upper left", child=row, **place))


def draw(data: Array, fit: Fit) -> Figure:
    """Lay out the panels and draw the figure."""
    fig = plt.figure(figsize=FIGURE)
    image = mpp.add_axes_inches(fig, *MAP)
    traces = mpp.add_axes_inches(fig, *TRACES, sharex=image)
    slices = mpp.add_axes_inches(fig, *SLICES, sharey=image)
    spectra, times, values = (mpp.add_axes_inches(fig, *box) for box in (SPECTRA, TIMES, VALUES))

    # Each species is cut where it shows best, and the bleach where the summed spectra are lowest.
    rows = [int(row) for row in populations(DELAYS, fit.taus).argmax(axis=0)]
    columns = [
        *(int(column) for column in fit.spectra.argmax(axis=0)),
        int(fit.spectra.sum(axis=1).argmin()),
    ]
    mesh = draw_map(image, data, fit, rows, columns)
    draw_traces(traces, data, fit, columns)
    draw_slices(slices, data, fit, rows)
    draw_spectra(spectra, fit)
    draw_times(times, fit)
    draw_values(values, data, fit.residual)

    # The color bar is the axis of the panel above it: the same scale over the same length.
    cax = mpp.add_axes_inches(fig, *COLOR_BAR)
    color_bar = fig.colorbar(mesh, cax=cax, orientation="horizontal")
    color_bar.set_ticks(MultipleLocator(4.0))
    color_bar.set_label(DELTA_A)
    color_bar.outline.set_linewidth(0.6)
    cax.tick_params(length=2.5)
    draw_scheme(fig, *SCHEME)
    # After the zero line, the traces alternate markers and fits, from the gray cut back to A.
    samples = tuple(reversed(traces.lines[1::2]))
    mpp.legend_inches(
        traces,
        *CUT_KEY,
        handles=[samples, traces.lines[2]],
        labels=["Simulated", "Global fit"],
        borderpad=0.0,
        handlelength=2.5,
        handler_map={tuple: HandlerTuple(ndivide=None)},
    )
    fig.text(
        *CONTOUR_KEY,
        "Fit contours at $\\pm 2$, $\\pm 4$, $\\pm 6$ mOD\nSolid (+), dashed (-)",
        transform=fig.dpi_scale_trans,
        va="top",
    )
    mpp.align_ylabels([image, traces, spectra])  # last: the y labels of the left column on a line
    return fig


def main() -> None:
    """Simulate the data, fit them, and draw, check and save the figure."""
    require_arial()
    plt.style.use(PERSONAL)
    if problems := mpp.check_palette({**SPECIES, "bleach": GRAY}):
        raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))
    data = simulate()
    figure = draw(data, global_fit(data))
    mpp.assert_figure(figure, warnings_as_errors=True)
    save(figure, "showcase_spectra")


if __name__ == "__main__":
    main()
