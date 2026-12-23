"""Showcase: a free-energy landscape, its transition path and the walkers that sample it.

Forty independent walkers follow overdamped Langevin dynamics on the Mueller-Brown potential
(K. Mueller and L. D. Brown, Theor. Chim. Acta 53, 75, 1979). With k_B T set to 20 of its energy
units, the highest barrier on the path from A to B is 5.3 k_B T, and a walker changes between A and
B 3.7 times on average. Coordinates are dimensionless, and time is in units of 1/D, where D is the
diffusion constant.

The map shows the landscape F(x, y), its minimum free-energy path, colored by the progress along
it, and two simulated transition paths, picked for crossing the ridge near its saddle point and
far from it. Its isolines are 1 k_B T apart. Along its edges are the profiles F(x) and F(y), in the
inset F along the path, and below it one walker, picked for its many transitions, and the occupancy
of the three states. The profiles and the bars are exact, from quadrature of the Boltzmann
distribution. White dots come from means over the walkers, with 95% t intervals. A profile and its
dots average the density over the same windows and measure F from the same exact peak density.
"""

from typing import Any, NamedTuple

import matplotlib.pyplot as plt
import numpy as np
from _common import APRICOT, BLUE, CORAL, PERSONAL, PURPLE, ROSE, require_arial, save
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from matplotlib.ticker import MultipleLocator, NullLocator
from numpy.typing import NDArray

import mplplots as mpp

type Floats = NDArray[np.floating]

# The published potential: each row is one term, A exp(a dx^2 + b dx dy + c dy^2).
KT = 20.0  # in the energy unit of the published amplitudes
AMPLITUDE = np.array([[-200.0], [-100.0], [-170.0], [15.0]]) / KT
A_XX = np.array([[-1.0], [-1.0], [-6.5], [0.7]])
B_XY = np.array([[0.0], [0.0], [11.0], [0.6]])
C_YY = np.array([[-10.0], [-10.0], [-6.5], [0.7]])
X_0 = np.array([[1.0], [0.0], [-0.5], [-1.0]])
Y_0 = np.array([[0.0], [0.5], [1.5], [1.0]])

SEED = 1
WALKERS = 40
T_95 = 2.0227  # the 97.5% quantile of the t distribution with WALKERS - 1 degrees of freedom
DT = 2.5e-4
BURN_IN = 80_000  # 20 time units; the slowest relaxation, between A and B, takes 4.4
STEPS = 240_000  # 60 time units per walker after the burn-in

CELL = 0.01  # the grid of the quadrature, which also bins the samples
GRID_X = (np.arange(-260, 180) + 0.5) * CELL  # this and y hold all but 2e-5 of the probability
GRID_Y = (np.arange(-120, 300) + 0.5) * CELL
WINDOW = 10  # cells: the marginal densities are averages over 0.1
SPACING = 0.15  # between the dots of a marginal, which puts them on its major and minor ticks
BANDWIDTH = 0.025  # of the Gaussian kernel that averages the density around the path
CORE = 0.15  # the radius of the discs around A and B that a transition path connects
ALONG = np.linspace(0.0, 1.0, 301)  # progress at the images of the path

# Cool colors mean free energy, from blue basins to white plateaus, and warm colors progress along
# the path. Both ramps keep their lightness order after conversion to 8-bit RGB.
INK = mpp.darken(BLUE.edge, 0.4)
CAP = 8.0  # k_B T; the map is white from here on
ENERGY_STOPS = ["#82a9dd", "#a8cfee", "#b8eede", "white"]
ENERGY_MAP = LinearSegmentedColormap.from_list("energy", ENERGY_STOPS, N=96)
ENERGY_SCALE: dict[str, Any] = {"vmin": 0.0, "vmax": CAP, "interpolation": "bilinear"}
PROGRESS_STOPS = [APRICOT.edge, CORAL.edge, ROSE.edge, PURPLE.edge]
PROGRESS_MAP = LinearSegmentedColormap.from_list("progress", PROGRESS_STOPS, N=37)
PATH_WIDTH = 3.5
STOP_NAMES = ("A", "TS$_1$", "C", "TS$_2$", "B")

# The layout in inches: the left, bottom, width and height of each axes. On the map a tick interval
# of 0.3 is 0.5 in long along x and y, and the axes of F(x) and F(y) have the same length.
FIGURE = (7.0, 7.0)
TOP = (0.6, 5.9, 5.0, 1.0)
MAP, SIDE = (0.6, 1.7, 5.0, 4.0), (5.8, 1.7, 1.0, 4.0)
TRACE, STATES = (0.6, 0.4, 5.0, 0.9), (5.8, 0.4, 1.0, 0.9)
INSET, COLOR_BAR = (4.15, 4.4, 1.4, 1.2), (5.8, 6.35, 1.0, 0.1)
MAP_LEGEND, TOP_LEGEND = (0.75, 1.8), (2.2, 6.9)
X_VIEW, Y_VIEW = (-1.8, 1.2), (-0.3, 2.1)

SHOWN_PATHS, SHOWN_WALKER = (4, 5), 5  # the walkers of the map and of the time trace
STRIDE = 80  # the time trace shows every 0.02 time units, one point per pixel at 600 dpi
KT_UNIT = r"($k_\mathrm{B}T$)"
SAMPLED: dict[str, Any] = {
    "fmt": "o",
    "color": "black",
    "markersize": 2.5,
    "markerfacecolor": "white",
    "markeredgewidth": 0.5,
    "elinewidth": 0.8,
    "capsize": 0.0,
    "clip_on": False,  # a dot on an axis limit stays whole
}


class Landscape(NamedTuple):
    """The exact landscape, on the grid with rows along y, and its minimum free-energy path."""

    energy: Floats  # F in k_B T, zero at the global minimum
    share: Floats  # the equilibrium probability of each cell
    progress: Floats  # of the path image nearest to each cell, from 0 at A to 1 at B
    path: Floats  # the x and y of the images
    stops: NDArray[np.intp]  # the images at A, the first saddle, C, the second saddle and B


def energy_and_gradient(position: Floats) -> tuple[Floats, Floats]:
    """Return the potential in k_B T and its gradient at the columns of ``position``."""
    dx, dy = position[0] - X_0, position[1] - Y_0
    terms = AMPLITUDE * np.exp(A_XX * dx * dx + B_XY * dx * dy + C_YY * dy * dy)
    slope_x = (terms * (2.0 * A_XX * dx + B_XY * dy)).sum(axis=0)
    slope_y = (terms * (B_XY * dx + 2.0 * C_YY * dy)).sum(axis=0)
    return terms.sum(axis=0), np.stack([slope_x, slope_y])


def progress_of(points: Floats, path: Floats) -> Floats:
    """Return the progress of the path image nearest to each column of ``points``."""
    return ALONG[np.hypot(*(points[:, :, None] - path[:, None])).argmin(axis=1)]


def solve_landscape() -> Landscape:
    """Evaluate the landscape on the grid and find the path with the string method."""
    path = np.linspace((-0.6, 1.4), (0.6, 0.0), ALONG.size).T
    for _ in range(4000):  # move the images downhill, then space them evenly again
        path -= 2e-3 * energy_and_gradient(path)[1]
        length = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(path)))])
        path = np.stack([np.interp(ALONG, length / length[-1], axis) for axis in path])
    profile = energy_and_gradient(path)[0]
    turns = np.flatnonzero(np.diff(np.sign(np.diff(profile)))) + 1
    rows = [np.stack([GRID_X, np.full(GRID_X.size, y)]) for y in GRID_Y]
    energy = np.stack([energy_and_gradient(row)[0] for row in rows]) - profile[0]
    progress = np.stack([progress_of(row, path) for row in rows])
    weight = np.exp(-energy)
    stops = np.array([0, *turns, ALONG.size - 1])
    return Landscape(energy, weight / weight.sum(), progress, path, stops)


def simulate(start: Floats) -> Floats:
    """Integrate the walkers from ``start`` and return their tracks, (walkers, 2, steps).

    The scheme averages the noise of successive steps (Leimkuhler and Matthews, 2013), which
    makes the sampled distribution accurate to second order in the time step.
    """
    rng = np.random.default_rng(SEED)
    position = np.repeat(start[:, None], WALKERS, axis=1)
    frames = np.empty((BURN_IN + STEPS, *position.shape), dtype=np.float32)
    before = rng.standard_normal(position.shape)
    for step in range(len(frames)):
        noise = rng.standard_normal(position.shape)
        position += np.sqrt(DT / 2.0) * (before + noise) - DT * energy_and_gradient(position)[1]
        frames[step], before = position, noise
    return frames.transpose(2, 1, 0)


def outer_edges(centers: Floats) -> tuple[float, float]:
    """Return the outer edges of a row of cells, which are the extent of their image."""
    return centers[0] - CELL / 2.0, centers[-1] + CELL / 2.0


def time_in_cells(track: Floats) -> Floats:
    """Return the fraction of its time that a walker spends in each cell, with rows along y."""
    shape, spans = (GRID_Y.size, GRID_X.size), [outer_edges(GRID_Y), outer_edges(GRID_X)]
    return np.histogram2d(track[1], track[0], shape, spans)[0] / track.shape[1]


def transition_path(track: Floats, path: Floats) -> Floats:
    """Return the part of a track from its last exit of core A to its first entry into core B."""
    from_a, from_b = (np.hypot(*(track - path[:, [end]])) for end in (0, -1))
    arrival = int(np.argmax(from_b < CORE))
    return track[:, np.flatnonzero(from_a[:arrival] < CORE)[-1] : arrival + 1]


def window_mean(density: Floats) -> Floats:
    """Average a density over the ``WINDOW`` cells around each inner cell edge."""
    total = np.cumsum(density, axis=-1)
    return (total[..., WINDOW:] - total[..., :-WINDOW]) / WINDOW


def kernel_mean(density: Floats, centers: Floats) -> Floats:
    """Average a density on the grid under a Gaussian around each column of ``centers``."""
    offsets = GRID_X[:, None] - centers[0], GRID_Y[:, None] - centers[1]
    along_x, along_y = (np.exp(-0.5 * (offset / BANDWIDTH) ** 2) for offset in offsets)
    total = along_x.sum(axis=0) * along_y.sum(axis=0)
    return ((density @ along_x) * along_y).sum(axis=-2) / total


def mean_and_interval(values: Floats) -> tuple[Floats, Floats]:
    """Return the mean of each column over the walkers and the half-width of its 95% t interval."""
    return values.mean(axis=0), T_95 * values.std(axis=0, ddof=1) / np.sqrt(WALKERS)


def sampled_energy(density: Floats) -> tuple[Floats, Floats]:
    """Return F = -ln(density) of the walkers and the lengths of its lower and upper error bars."""
    mean, half = mean_and_interval(density)
    return -np.log(mean), np.stack([np.log1p(half / mean), -np.log1p(-half / mean)])


def graded_line(ax: Axes, points: Floats, progress: Floats, width: float, **options: Any) -> None:
    """Draw the columns of ``points`` as a line colored by the progress along the path."""
    segments = np.stack([points[:, :-1], points[:, 1:]]).transpose(2, 0, 1)
    line = LineCollection(list(segments), cmap=PROGRESS_MAP, linewidths=width, **options)
    line.set(array=progress[1:], clim=(0.0, 1.0))
    ax.add_collection(line, autolim=False)


def draw_map(ax: Axes, landscape: Landscape, tracks: Floats) -> None:
    """Draw the landscape with two transition paths, the minimum path and the named states."""
    extent = (*outer_edges(GRID_X), *outer_edges(GRID_Y))
    ax.imshow(landscape.energy, ENERGY_MAP, extent=extent, origin="lower", **ENERGY_SCALE)
    lines: dict[str, Any] = {"colors": "white", "linewidths": 0.7, "alpha": 0.95}
    ax.contour(GRID_X, GRID_Y, landscape.energy, np.arange(1.0, CAP + 0.5), **lines)  # per k_B T
    for walker in SHOWN_PATHS:  # each segment is one time step of its first transition
        crossing = transition_path(tracks[walker], landscape.path)
        ax.plot(*crossing, color=INK, linewidth=0.5, alpha=0.8, rasterized=True)
    ax.plot(*landscape.path, color="white", linewidth=PATH_WIDTH + 2.0, solid_capstyle="round")
    graded_line(ax, landscape.path, ALONG, PATH_WIDTH, capstyle="round")

    # Label the minima inside their markers. Offset the saddle labels clear of both tracks.
    for stop, label in zip(landscape.stops[::2], STOP_NAMES[::2], strict=True):
        (x, y), edge = landscape.path[:, stop], PROGRESS_MAP(ALONG[stop])
        ax.scatter(x, y, 144.0, "white", marker="o", edgecolor=edge, linewidths=1.2, zorder=3)
        ax.text(x, y, label, ha="center", va="center_baseline", color=INK, zorder=4)
    tag = {"boxstyle": "round,pad=0.12,rounding_size=0.25", "facecolor": "white", "linewidth": 0.0}
    leader = {"arrowstyle": "-", "color": INK, "linewidth": 0.5, "shrinkA": 0, "shrinkB": 4}
    for stop, label in zip(landscape.stops[1::2], STOP_NAMES[1::2], strict=True):
        (x, y), edge = landscape.path[:, stop], PROGRESS_MAP(ALONG[stop])
        ax.scatter(x, y, 25.0, "white", marker="D", edgecolor=edge, linewidths=1.2, zorder=3)
        ax.annotate(
            label,
            (x, y),
            (-15, -20),
            textcoords="offset points",
            ha="center",
            va="center",
            color=INK,
            bbox=tag,
            arrowprops=leader,
        )
    ax.set(xlim=X_VIEW, ylim=Y_VIEW, xlabel="$x$", ylabel="$y$", aspect="auto")
    ax.xaxis.set_major_locator(MultipleLocator(0.3))
    ax.yaxis.set_major_locator(MultipleLocator(0.3))


def draw_marginal(ax: Axes, landscape: Landscape, times: Floats, *, vertical: bool) -> None:
    """Draw F along x, or with ``vertical`` along y, filled with the colors of the map."""

    def placed(along: Any, across: Any) -> tuple[Any, Any]:
        """Return what belongs to x and to y, given what belongs to the coordinate and to F."""
        return (across, along) if vertical else (along, across)

    grid, view, summed = (GRID_Y, Y_VIEW, -1) if vertical else (GRID_X, X_VIEW, -2)
    at = grid[WINDOW // 2 : -WINDOW // 2] + CELL / 2.0  # the centers of the windows
    density = window_mean(landscape.share.sum(axis=summed))
    peak = density.max()
    energy = -np.log(np.maximum(density / peak, 1e-9))  # finite far outside the view
    dots = np.searchsorted(at, np.arange(view[0] + SPACING, view[1] - CELL, SPACING) - CELL / 2.0)
    sampled, errors = sampled_energy(window_mean(times.sum(axis=summed))[:, dots] / peak)

    x_span, y_span = placed(outer_edges(at), (0.0, CAP))
    strip = energy[:, None] if vertical else energy[None, :]
    area = ax.imshow(strip, ENERGY_MAP, extent=(*x_span, *y_span), origin="lower", **ENERGY_SCALE)
    outline = placed([at[0], *at, at[-1]], [0.0, *energy, 0.0])
    area.set_clip_path(Polygon(np.transpose(outline), transform=ax.transData))
    ax.plot(*placed(at, energy), color=INK, linewidth=1.2, solid_capstyle="butt")
    (x, y), (xerr, yerr) = placed(at[dots], sampled), placed(None, errors)
    ax.errorbar(x, y, xerr=xerr, yerr=yerr, **SAMPLED)

    x_limits, y_limits = placed(view, (0.0, CAP))
    ax.set(xlim=x_limits, ylim=y_limits, aspect="auto")
    ax.tick_params(labelleft=not vertical, labelbottom=vertical)
    along_axis, energy_axis = placed(ax.xaxis, ax.yaxis)
    along_axis.set_major_locator(MultipleLocator(0.3))
    name = f"$F({'y' if vertical else 'x'})$ {KT_UNIT}"
    energy_axis.set(major_locator=MultipleLocator(2.0), label_text=name)


def draw_profile(ax: Axes, landscape: Landscape, times: Floats) -> None:
    """Draw F along the path, with the states and saddle points as ticks."""
    peak = landscape.share.max()
    exact = -np.log(kernel_mean(landscape.share, landscape.path[:, ::3]) / peak)
    graded_line(ax, np.stack([ALONG[::3], exact]), ALONG[::3], 2.4, capstyle="round")
    sampled, errors = sampled_energy(kernel_mean(times, landscape.path[:, ::15]) / peak)
    ax.errorbar(ALONG[::15], sampled, yerr=errors, **SAMPLED)
    ax.set(xlim=(0.0, 1.0), ylim=(0.0, 6.0), ylabel=f"$F$ {KT_UNIT}")
    ax.set_xticks(ALONG[landscape.stops], STOP_NAMES)
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlabel("Progress along the path")


def draw_trace(ax: Axes, landscape: Landscape, track: Floats) -> None:
    """Draw y of one walker against time, colored by its progress along the path."""
    shown = track[:, BURN_IN::STRIDE]
    points = np.stack([np.arange(shown.shape[1]) * STRIDE * DT, shown[1]])
    graded_line(ax, points, progress_of(shown, landscape.path), 0.55, rasterized=True)
    ax.set(xlim=(0.0, STEPS * DT), ylim=(-0.8, 2.4), xlabel="Time $t$ ($1/D$)", ylabel="$y$")
    ax.xaxis.set_major_locator(MultipleLocator(10.0))
    ax.yaxis.set_major_locator(MultipleLocator(0.8))


def draw_occupancy(ax: Axes, landscape: Landscape, times: Floats) -> None:
    """Draw the occupancy of each state as a bar at its y in the time trace."""
    minima, saddles = landscape.stops[::2], landscape.stops[1::2]
    # The saddles split the path, and with it the plane, into the three states.
    masks = [np.searchsorted(ALONG[saddles], landscape.progress) == state for state in range(3)]
    exact = [100.0 * landscape.share[mask].sum() for mask in masks]
    time = 100.0 * np.stack([times[:, mask].sum(axis=1) for mask in masks], axis=1)
    sampled, half = mean_and_interval(time)
    height = landscape.path[1, minima]
    colors = PROGRESS_MAP(ALONG[minima])
    ax.barh(
        height,
        exact,
        0.32,
        color=[mpp.lighten(c, 0.45) for c in colors],
        edgecolor=colors,
        linewidth=0.6,
    )
    ax.errorbar(sampled, height, xerr=half, **SAMPLED)
    ax.set(xlim=(0.0, 100.0), ylim=(-0.8, 2.4), xlabel="Occupancy (%)")
    ax.set_yticks(height, STOP_NAMES[::2])
    ax.tick_params(axis="y", length=0.0, pad=2.0)
    ax.yaxis.set_minor_locator(NullLocator())


def draw(landscape: Landscape, tracks: Floats) -> Figure:
    """Lay out the panels and draw the figure."""
    fig = plt.figure(figsize=FIGURE)
    boxes = (MAP, TOP, SIDE, INSET, TRACE, STATES)
    main, top, side, inset, trace, states = (mpp.add_axes_inches(fig, *box) for box in boxes)
    times = np.stack([time_in_cells(track[:, BURN_IN:]) for track in tracks])
    draw_map(main, landscape, tracks)
    draw_marginal(top, landscape, times, vertical=False)
    draw_marginal(side, landscape, times, vertical=True)
    draw_profile(inset, landscape, times)
    draw_trace(trace, landscape, tracks[SHOWN_WALKER])
    draw_occupancy(states, landscape, times)
    for ax in (main, top, trace):  # of one width, so these fractions put the labels on one line
        ax.yaxis.set_label_coords(-0.065, 0.5)

    # A key of short pieces, which overlap so that no seams show, stands for the graded path.
    ribbon = tuple(
        Line2D([], [], color=color, linewidth=PATH_WIDTH, solid_capstyle="butt")
        for color in PROGRESS_MAP(np.linspace(0.0, 1.0, 16))
    )
    joined: dict[str, Any] = {"handler_map": {tuple: HandlerTuple(ndivide=None, pad=-0.05)}}
    keys, names = [ribbon, main.lines[0]], ["Minimum free-energy path", "Transition paths"]
    mpp.legend_inches(main, *MAP_LEGEND, loc="lower left", handles=keys, labels=names, **joined)
    keys, names = [top.lines[0], top.containers[0]], ["Exact", "Sampled (95% CI)"]
    mpp.legend_inches(top, *TOP_LEGEND, handles=keys, labels=names)
    # The color bar takes the ticks of the profile below it, which has the same scale.
    cax = mpp.add_axes_inches(fig, *COLOR_BAR)
    color_bar = fig.colorbar(main.images[0], cax=cax, orientation="horizontal")
    color_bar.set_ticks(MultipleLocator(2.0))
    color_bar.set_label(f"Free energy $F$ {KT_UNIT}")
    color_bar.outline.set_linewidth(0.6)
    cax.xaxis.set_label_position("top")
    cax.tick_params(length=2.5)
    return fig


if __name__ == "__main__":
    require_arial()
    plt.style.use(PERSONAL)
    pairs = {"blue": BLUE, "apricot": APRICOT, "coral": CORAL, "rose": ROSE}
    if problems := mpp.check_palette({**pairs, "purple": PURPLE}):
        raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))
    solved = solve_landscape()
    figure = draw(solved, simulate(solved.path[:, 0]))
    mpp.assert_figure(figure, warnings_as_errors=True)
    save(figure, "showcase_landscape")
