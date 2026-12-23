"""Draw a simulated single-cell differentiation atlas: the showcase figure ``showcase_cells``.

Progenitors leave the cycle at one phase and take two binary decisions that lead to four fates,
A to D. The embedding at upper left shows 17,500 cells and the flow of the model. The density
bands show the local mean cell color, white circles mark decisions and the inset shows pseudotime.
At upper right, ribbons join the states of the same cells on days 0 to 6. Below them, three gene
programs are plotted against pseudotime (mean and SD across cells) on both sides of the decision
that switches them. The bottom panel shows four marker genes per program in each state of the
lineage tree, at 1/8, 3/8, 5/8 and 7/8 of its genes in the order in which they switch on.

All data come from one generative model. The latent state of a cell is its cycle phase, its
pseudotime and two decision variables that follow stochastic pitchfork equations; it sets the
rates of 350 genes, whose counts are gamma-Poisson. The embedding sees only the counts: they are
normalized, reduced to principal components and linked into a nearest-neighbor graph, which a
t-SNE with a persistently exaggerated attraction lays out.
"""

from typing import Any, NamedTuple

import matplotlib.pyplot as plt
import numpy as np
from _common import APRICOT, BLUE, PERSONAL, PURPLE, ROSE, TEAL, require_arial, save
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.collections import PathCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patheffects import Normal, Stroke
from matplotlib.ticker import NullLocator
from numpy.typing import NDArray

import mplplots as mpp

type Array = NDArray[Any]
type Point = tuple[float, float]


class State(NamedTuple):
    """A state of the lineage tree, with the gene program of the same name that marks it."""

    name: str
    genes: int  # in the program
    depth: int  # in the tree
    pair: mpp.ColorPair
    spot: Point  # of the name on the map, from the center of the state
    side: str  # the horizontal alignment of the name


# In tree order. The two branches keep their cool and warm colors across panels.
STATES = (
    State("Cycling", 45, 0, mpp.ColorPair("#d7d2f0", "#7b69b2"), (-2.4, -3.6), "center"),
    State("Primed", 30, 1, mpp.ColorPair("#e2e4e8", "#858b92"), (-0.6, 1.8), "center"),
    State("AB", 20, 2, mpp.ColorPair("#bbe7ee", "#3795a4"), (1.5, -1.55), "left"),
    State("Fate A", 35, 3, BLUE, (3.0, 0.5), "left"),
    State("Fate B", 35, 3, TEAL, (0.0, 2.5), "center"),
    State("CD", 20, 2, mpp.ColorPair("#f8cebb", "#c27858"), (1.2, 1.45), "left"),
    State("Fate C", 35, 3, APRICOT, (0.0, -2.5), "center"),
    State("Fate D", 35, 3, ROSE, (3.0, -0.5), "left"),
)
NAMES = [state.name for state in STATES]
# Dense dots act like areas. Use an opaque mix so overlaps keep the same color.
EDGES = np.array([to_rgb(state.pair.edge) for state in STATES])
FILLS = np.array([to_rgb(state.pair.fill) for state in STATES])
COLORS = 0.6 * EDGES + 0.4 * FILLS
LABELS = {state.name: mpp.darken(state.pair.edge, 0.25) for state in STATES}
FATES = [k for k, state in enumerate(STATES) if state.depth == 3]
PAIRS = dict(zip(NAMES, [state.pair for state in STATES]))
# Keep the smallest dots visible on white, even at low expression.
EXPRESSION = LinearSegmentedColormap.from_list(
    "expression", [(0.0, "#f0edf8"), (0.25, PURPLE.fill), (1.0, PURPLE.edge)]
)
# At 80 steps the inset stays ordered in lightness after conversion to 8-bit RGB.
PSEUDOTIME = LinearSegmentedColormap.from_list(
    "pseudotime", [PURPLE.edge, "#86aed9", "#9dd5cc", "#fde9d2"], N=80
)
EXPRESSION_LABEL = r"Mean $\ln(1 + \mathrm{CP10k})$"  # CP10k: counts per 10,000 of the cell
# After the genes of the programs come 40 that vary for reasons unrelated to fate and 55 steady.
GENES = (*[state.genes for state in STATES], 40, 55)
PROGRAM = np.arange(len(GENES)).repeat(GENES)  # of each gene: the index in STATES, or 8 or 9
MARKERS = np.array([0.125, 0.375, 0.625, 0.875])  # the places in each program of the genes shown

DAYS, CELLS = 7, 17500  # the counts of a cell are sampled on one day, from day 0 to 6
DECISIONS = (0.32, 0.52)  # the pseudotimes at which one path becomes two

# Boxes in inches: left, bottom, width, height.
FIGURE_SIZE = (7.0, 6.75)
MAP = (0.1, 2.5, 4.3, 4.15)
INSET = (0.1, 5.8, 0.95, 0.9)
INSET_BAR = (1.2, 5.85, 0.05, 0.75)
SHARES = (4.85, 5.15, 1.7, 1.5)
TRENDS = ((4.85, 4.15, 1.7, 0.5), (4.85, 3.5, 1.7, 0.5), (4.85, 2.85, 1.7, 0.5))
DOTS = (0.95, 0.55, 5.6, 1.6)
DOTS_BAR = (5.55, 0.3, 1.0, 0.1)

MAP_SCALE, INSET_SCALE = 4.6, 21.0  # units of the embedding per inch
CIRCLE: dict[str, Any] = {"marker": "o", "ls": "none", "mfc": "white", "ms": 4.0, "zorder": 6.0}
DOT_AREA = 0.8  # square points per percent of expressing cells


class Atlas(NamedTuple):
    """The simulated cells."""

    latent: Array  # (5, cell) when sampled: pseudotime, two decisions, phase, in the cycle or not
    states: Array  # (day, cell): the index in STATES on every day
    state: Array  # (cell,): the index in STATES when sampled
    expression: Array  # (cell, gene): ln(1 + counts per 10,000)
    position: Array  # (cell, 2): the embedding


# The simulation.


def sigmoid(x: Array) -> Array:
    """Return the logistic function of x."""
    return 1.0 / (1.0 + np.exp(-np.clip(x, -50.0, 50.0)))


def drift(x: Array) -> Array:
    """Return the velocity of pseudotime and of the two decision variables, the rows of x."""
    s, y = x[0], x[1:]
    speed = 0.32 * np.clip((1.0 - s) / 0.3, -1.0, 1.0)  # slows down before maturity at 1
    # Two pitchforks: y = 0 is stable before a decision and gives way to y = -1 and 1 after it.
    r = np.clip((s - np.array(DECISIONS)[:, None]) / 0.08, -1.0, 1.0)
    # A small tilt, felt from just before a decision on, makes the fates unequal: toward AB, then
    # toward A or toward D.
    tilt = np.stack([np.full_like(s, -0.05), np.where(y[0] < 0.0, -0.08, 0.10)])
    choice = 6.0 * (r * y - y**3) + tilt * sigmoid((r + 0.75) / 0.375)
    return np.vstack([speed, choice])


def simulate_states(rng: np.random.Generator) -> Array:
    """Return the latent state of every cell on every day, as (day, variable, cell).

    Progenitors turn around the cycle once a day and leave it with a chance of 0.42 per turn.
    """
    x = np.vstack([np.zeros(CELLS), rng.normal(0.0, 0.08, (2, CELLS))])
    phase, cycling = rng.uniform(size=CELLS), np.ones(CELLS, dtype=bool)
    history = [np.vstack([x, phase, cycling])]
    steps = 50  # per day
    dt = 1.0 / steps
    noise = np.sqrt(dt) * np.array([[0.08], [0.22], [0.22]])
    for step in range(1, (DAYS - 1) * steps + 1):
        phase = phase + dt * cycling
        cycling = cycling & ~((phase >= 1.0) & (rng.uniform(size=CELLS) < 0.42))
        phase = np.where(cycling, phase % 1.0, 0.0)
        change = drift(x) * dt + noise * rng.normal(size=(3, CELLS))
        change[0, cycling] = 0.0  # pseudotime starts when a cell leaves the cycle
        x = x + change
        x[0] = 1.0 - np.abs(1.0 - np.abs(x[0]))  # reflected, so that it stays between 0 and 1
        if step % steps == 0:
            history.append(np.vstack([x, phase, cycling]))
    return np.stack(history)


def classify(latent: Array) -> Array:
    """Return the index in STATES; a cell joins a branch when its decision variable passes 0.5."""
    _, first, second, _, cycling = latent
    branch = 2 + 3 * (first > 0.0)
    fate = np.where(np.abs(second) < 0.5, branch, branch + 1 + (second > 0.0))
    return np.where(cycling > 0.0, 0, np.where(np.abs(first) < 0.5, 1, fate))


def sample_counts(latent: Array, rng: np.random.Generator) -> Array:
    """Draw the gamma-Poisson counts of every cell and gene, as (cell, gene)."""
    place = np.concatenate([(np.arange(n) + 0.5) / n for n in GENES])  # in its program, 0 to 1
    s, first, second, phase, _ = latent[:, :, None]

    def on(start: float, end: float) -> Array:
        """Switch the genes of a program on one after the other between two pseudotimes."""
        return sigmoid((s - start - (end - start) * place) / 0.045)

    ab, up = sigmoid(-first / 0.18), sigmoid(-second / 0.18)
    transient, late = on(0.15, 0.40) * (1.0 - on(0.55, 0.85)), on(0.20, 0.85)
    wave = 0.45 + 0.75 * np.exp(0.8 * (np.cos(2.0 * np.pi * (phase - place)) - 1.0))
    # Two factors unrelated to fate spread the cells of a state.
    factors = np.where(place < 0.5, *rng.normal(0.0, 0.35, (2, CELLS, 1)))
    # The programs of cycling and primed cells, then for each branch its own and those of its fates.
    activity = [wave * (1.0 - on(0.05, 0.35)), on(0.05, 0.20) * (1.0 - on(0.30, 0.50))]
    for branch in (ab, 1.0 - ab):
        activity += [branch * transient, branch * up * late, branch * (1.0 - up) * late]
    activity.append(factors * sigmoid((s - 0.05) / 0.2))
    active = np.select([k == PROGRAM for k in range(len(activity))], activity, 0.0)
    # Genes differ in their level when off, in how far they rise, and in how they burst: few
    # large bursts (a small shape) leave a gene undetected in many cells that express it.
    base = np.where(len(STATES) > PROGRAM, rng.normal(-1.4, 0.5, PROGRAM.size), 3.0)
    rate = np.exp(base + rng.uniform(3.5, 6.0, PROGRAM.size) * active)
    shape = np.exp(rng.uniform(np.log(0.2), np.log(8.0), PROGRAM.size))
    depth = rng.lognormal(0.0, 0.3, (CELLS, 1))
    return rng.poisson(rate * depth * rng.gamma(shape, 1.0 / shape, rate.shape))


# The embedding.


def nearest(query: Array, points: Array, k: int) -> Array:
    """Return the indices of the k points nearest to each query, in no order."""
    squares = (points**2).sum(axis=1)
    blocks = np.array_split(query, len(query) // 1000 + 1)
    return np.concatenate([
        np.argpartition(squares - 2.0 * block @ points.T, k, axis=1)[:, :k] for block in blocks
    ])


def embed(components: Array, rng: np.random.Generator) -> Array:
    """Lay out the nearest-neighbor graph in two dimensions.

    This is t-SNE with equal affinities along the graph and an attraction that stays exaggerated,
    which helps to keep continuous paths connected. In each step every cell is repelled by 20 random
    cells, which stand for all others.
    """
    n, neighbors, exaggeration = len(components), 15, 5.0
    # Each cell is also its own nearest neighbor, a pair that does not pull.
    i = np.arange(n).repeat(neighbors + 1)
    j = nearest(components, components, neighbors + 1).ravel()
    y = (components[:, :2] / components[:, 0].std() * 0.01).T.astype(np.float32)
    velocity = np.zeros_like(y)
    for step in range(400):
        gain = np.interp(step, [100, 200], [30.0, exaggeration])
        rate = np.interp(step, [280, 400], [4.0, 0.4])  # cools down, so the random forces average
        pull = y[:, i] - y[:, j]
        pull /= 1.0 + (pull**2).sum(axis=0)
        ends = np.concatenate([i, j])
        attraction = np.stack([np.bincount(ends, np.concatenate([p, -p]), n) for p in pull])
        gap = y[:, None] - y[:, np.stack([rng.permutation(n) for _ in range(20)])]
        kernel = 1.0 / (1.0 + (gap**2).sum(axis=0))
        repulsion = (gap * kernel**2).sum(axis=1) / kernel.sum()
        force = repulsion - gain * attraction / (2 * neighbors * n)
        velocity = 0.8 * velocity + rate * n / gain * force
        velocity /= np.maximum(1.0, np.hypot(*velocity) / 0.5)  # a cell moves at most 0.5 a step
        y = (y + velocity).astype(np.float32)
    return y.T


def build_atlas() -> Atlas:
    """Simulate the cells and embed their counts."""
    # A seed that keeps the tree whole, by eye: of seeds 1 to 13, six (1, 2 and 8 to 11) tear fate
    # C off it, as t-SNE can.
    rng = np.random.default_rng(3)
    history = simulate_states(rng)
    states = np.stack([classify(latent) for latent in history])
    # Sampled in turn, so that late cells do not cover early ones on the map, where states mix.
    sampled = np.arange(CELLS) % DAYS, np.arange(CELLS)
    latent, state = history.transpose(0, 2, 1)[sampled].T, states[sampled]
    counts = sample_counts(latent, rng)
    expression = np.log1p(counts / counts.sum(axis=1, keepdims=True) * 1e4)
    centered = expression - expression.mean(axis=0)
    axes = np.linalg.eigh(centered.T @ centered)[1][:, :-15:-1]  # 14 principal axes
    # The sign of an axis is arbitrary: fix it, so that the embedding always starts the same way.
    axes = axes * np.sign(axes[np.abs(axes).argmax(axis=0), np.arange(axes.shape[1])])
    position = embed((centered @ axes).astype(np.float32), rng)
    # An embedding has no orientation: turn progenitors to the left and fate A to the top.
    x, y = (np.array([position[state == k, i].mean() for k in range(8)]) for i in (0, 1))
    position = position * np.sign([x[3] - x[0], y[3] - y[7]])
    return Atlas(latent, states, state, expression, position)


# The drawing.


def smooth_sum(points: Array, edges: list[Array], width: float, weights: Any = None) -> Array:
    """Sum the weights of points on a grid and smooth the sums; the width is in pixels."""
    image = np.histogram2d(points[:, 0], points[:, 1], edges, weights=weights)[0].T
    kernel = np.exp(-0.5 * (np.arange(-int(4 * width), int(4 * width) + 1) / width) ** 2)
    for axis in (0, 1):
        image = np.apply_along_axis(np.convolve, axis, image, kernel / kernel.sum(), mode="same")
    return image


def flow(atlas: Atlas, edges: list[Array]) -> Array:
    """Map the velocity of the model to the embedding, in units of the embedding per day.

    The model moves the latent state of a cell from 0.05 days before its sampling to 0.05 days
    after it, without noise. Each end is placed at the mean position of the 60 cells with the
    nearest latent states, and the displacements are averaged on the grid that edges define.
    """
    x, phase, cycling = atlas.latent[:3], *atlas.latent[3:]
    velocity = drift(x) * (cycling == 0.0)

    def coordinates(time: float) -> Array:
        """Return the states after a time, in coordinates that make the cycle a closed loop."""
        later, angle = x + time * velocity, 2.0 * np.pi * (phase + time * cycling)
        radius = 0.6 * np.clip(1.0 - later[0] / 0.3, 0.0, 1.0)
        loop = radius * np.cos(angle), radius * np.sin(angle)
        return np.stack([3.0 * later[0], later[1], later[2], *loop], axis=1)

    some = np.arange(0, CELLS, 3)  # every third cell is enough for a smooth field
    before, after = (
        atlas.position[nearest(coordinates(time)[some], coordinates(0.0), 60)].mean(axis=1)
        for time in (-0.05, 0.05)
    )
    start, moves = atlas.position[some], (after - before).T / 0.1
    count = np.maximum(smooth_sum(start, edges, 2.0), 1e-9)
    return np.stack([smooth_sum(start, edges, 2.0, move) / count for move in moves])


def draw_cells(ax: Axes, atlas: Atlas, scale: float, **style: Any) -> PathCollection:
    """Draw the embedded cells, a dot each, at a scale in units of the embedding per inch."""
    middle = 0.5 * (atlas.position.min(axis=0) + atlas.position.max(axis=0))
    half = 0.5 * scale * np.array(ax.bbox.size) / ax.figure.dpi
    low, high = middle - half, middle + half
    ax.set(xlim=(low[0], high[0]), ylim=(low[1], high[1]))
    ax.set_axis_off()
    return ax.scatter(*atlas.position.T, linewidths=0, rasterized=True, **style)


def draw_flow(ax: Axes, atlas: Atlas, edges: list[Array]) -> None:
    """Draw the flow around the cycle, and a line from the cycle to each fate."""
    s, _, _, _, cycling = atlas.latent
    velocity, density = flow(atlas, edges), smooth_sum(atlas.position, edges, 2.0)
    speed, share = np.hypot(*velocity), density / density.max()
    ring = smooth_sum(atlas.position, edges, 2.0, cycling) > 0.5 * density
    # The line to a fate passes through the middle of the cells on the way to it, just after the
    # last decision. Mature cells rest, so it stops where the flow is slow.
    ways = [(np.abs(s - 0.6) < 0.03) & (atlas.states[-1] == k) & (cycling == 0.0) for k in FATES]
    starts = [np.median(atlas.position[way], axis=0) for way in ways]
    around: dict[str, Any] = {"density": 1.6, "minlength": 0.3, "num_arrows": 4}
    ahead: dict[str, Any] = {"start_points": starts, "broken_streamlines": False, "num_arrows": 4}
    lines: dict[str, Any] = {"linewidth": 0.55 + 0.08 * np.minimum(speed, 6.0), "color": "#424950"}
    lines |= {"arrowsize": 0.85, "integration_max_step_scale": 0.3}
    x, y = (0.5 * (edge[1:] + edge[:-1]) for edge in edges)
    # Only where there are cells, which are dense in the cycle and sparse on the way to a fate.
    cycle, tree = ring & (share > 0.3), ~ring & (share > 0.02) & (speed > 1.0)
    for place, options in ((cycle, around), (tree, ahead)):
        u, v = np.where(place, velocity, np.nan)
        streams = ax.streamplot(x, y, u, v, **lines, **options)
        # Round caps keep the white outline from showing through at the segment joins.
        streams.lines.set_capstyle("round")
        streams.lines.set_path_effects([Stroke(linewidth=2.15, foreground="white"), Normal()])


def draw_density(ax: Axes, points: Array, colors: Array, edges: list[Array]) -> None:
    """Tint the two density bands with the local mean color of the cells."""
    x, y = (0.5 * (edge[1:] + edge[:-1]) for edge in edges)
    density = smooth_sum(points, edges, 3.5)
    channels = [smooth_sum(points, edges, 3.5, channel) for channel in colors.T]
    rgb = np.stack(channels, axis=-1) / np.maximum(density[..., None], 1e-9)
    bands = ax.contourf(x, y, density / density.max(), [0.02, 0.1, 1.0], colors="none", zorder=0)
    # Clip the smooth color field to the same density thresholds for every state.
    for path, alpha in zip(bands.get_paths(), (0.1, 0.22), strict=True):
        tint = ax.imshow(
            rgb,
            origin="lower",
            extent=(*ax.get_xlim(), *ax.get_ylim()),
            aspect="auto",
            interpolation="bilinear",
            alpha=alpha,
            rasterized=True,
            zorder=0,
        )
        tint.set_clip_path(path, ax.transData)


def draw_map(ax: Axes, atlas: Atlas) -> None:
    """Draw the embedding over its density, the flow of the model and the state names."""
    colors = COLORS[atlas.state]
    draw_cells(ax, atlas, MAP_SCALE, s=1.65, c=colors)
    (left, right), (bottom, top) = ax.get_xlim(), ax.get_ylim()
    # A grid with 40 pixels per inch for the density and the flow.
    across, up = (round(40.0 * length) + 1 for length in MAP[2:])
    edges = [np.linspace(left, right, across), np.linspace(bottom, top, up)]
    draw_density(ax, atlas.position, colors, edges)
    for k, state in enumerate(STATES):
        x0, y0 = np.median(atlas.position[atlas.state == k], axis=0) + state.spot
        ax.text(x0, y0, state.name, color=LABELS[state.name], ha=state.side, va="center")
    s, first = atlas.latent[:2]
    here = [np.abs(s - decision) < 0.02 for decision in DECISIONS]
    for cells in (here[0], here[1] & (first < 0.0), here[1] & (first > 0.0)):
        ax.plot(*np.median(atlas.position[cells], axis=0), **CIRCLE)
    draw_flow(ax, atlas, edges)
    # The two axes of the embedding, 0.4 in long.
    corner, reach = np.array([left, bottom]) + 0.15 * MAP_SCALE, 0.4 * MAP_SCALE
    arrows: dict[str, Any] = {"angles": "xy", "scale_units": "xy", "scale": 1.0, "units": "inches"}
    ax.quiver(*corner[:, None].repeat(2, axis=1), [reach, 0.0], [0.0, reach], width=0.01, **arrows)
    ax.text(corner[0], corner[1] - 0.2, "Embedding 1", va="top")
    ax.text(corner[0] - 0.2, corner[1], "Embedding 2", rotation=90, ha="right")


def add_colorbar(marks: ScalarMappable, cax: Axes, label: str, **options: Any) -> None:
    """Draw the color bar of the marks in its own axes, lighter than the axis lines."""
    colorbar = cax.figure.colorbar(marks, cax=cax, label=label, **options)
    colorbar.outline.set_linewidth(0.6)
    cax.tick_params(length=2.5)


def draw_shares(ax: Axes, atlas: Atlas) -> None:
    """Draw the share of the cells in each state on every day, joined by the cells that move."""
    # From the top: a branch lies between its two fates, and the undecided cells in the middle.
    names = ("Fate A", "AB", "Fate B", "Primed", "Cycling", "Fate C", "CD", "Fate D")
    order = [NAMES.index(name) for name in names]
    colors, size = COLORS[order], len(names)
    states = np.argsort(order)[atlas.states]  # indices in names
    shares = np.stack([np.bincount(row, minlength=size) for row in states]) * 100.0 / CELLS
    tops = 100.0 - np.cumsum(shares, axis=1) + shares
    half = 0.09  # half the width of a bar, in days
    bars: dict[str, Any] = {"color": colors, "edgecolor": "white", "linewidth": 0.8, "zorder": 2}
    for day in range(DAYS):
        ax.bar([day] * size, -shares[day], 2.0 * half, tops[day], **bars)
    # A ribbon joins the upper ends of two bars. It is an image that fades from the color of one
    # state to that of the other, clipped to the outline of the ribbon.
    way = np.linspace(0.0, 1.0, 65)
    rise = way**2 * (3.0 - 2.0 * way)
    fade: dict[str, Any] = {"aspect": "auto", "alpha": 0.6, "rasterized": True}
    for day in range(DAYS - 1):
        x = day + half + (1.0 - 2.0 * half) * way
        pairs = np.bincount(size * states[day] + states[day + 1], minlength=size**2)
        moved = pairs.reshape(size, size) * 100.0 / CELLS  # from the row to the column
        left = tops[day][:, None] - np.cumsum(moved, axis=1) + moved
        right = tops[day + 1] - np.cumsum(moved, axis=0) + moved
        for a, b in np.argwhere(moved > 0.0):
            top = left[a, b] + (right[a, b] - left[a, b]) * rise
            outline = [*x, *x[::-1]], [*top, *(top[::-1] - moved[a, b])]
            shades = colors[a] + (colors[b] - colors[a]) * way[:, None]
            image = ax.imshow(shades[None], extent=(x[0], x[-1], 0.0, 100.0), **fade)
            image.set_clip_path(ax.fill(*outline, visible=False)[0])
    for name, top, share in zip(names, tops[-1], shares[-1]):
        if name.startswith("Fate"):
            ax.text(DAYS - 0.78, top - 0.5 * share, name, color=LABELS[name], va="center")
    # Beside the bar of day 1, where the undecided cells take the most room.
    for name, height in (("Primed", 79.0), ("Cycling", 29.0)):
        ax.text(0.5, height, name, rotation=90, ha="center", va="center")
    ax.set_xticks(range(DAYS), [str(day) for day in range(DAYS)])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set(xlim=(-0.25, DAYS - 1 + half), ylim=(0.0, 100.0), xlabel="Day")


def draw_trend(ax: Axes, atlas: Atlas, decision: float, spots: dict[str, Point]) -> None:
    """Draw the program of the first branch along pseudotime, in the cells of both branches.

    The spots are the places of the names of the two branches that part at the decision. A cell
    belongs to the branch where it is on the last day.
    """
    grid = np.linspace(0.0, 1.0, 101)
    program = next(iter(spots))
    score = atlas.expression[:, NAMES.index(program) == PROGRAM].mean(axis=1)
    styles: tuple[Any, Any] = ("-", mpp.SECONDARY_LINESTYLE)
    for (branch, spot), style in zip(spots.items(), styles):
        # The letters of a branch name its fates: AB leads to fates A and B, fate A to itself.
        fates = [NAMES.index(f"Fate {letter}") for letter in branch.split()[-1]]
        cells = np.isin(atlas.states[-1], fates) & (atlas.latent[4] == 0.0)
        weight = np.exp(-0.5 * ((grid[:, None] - atlas.latent[0, cells]) / 0.04) ** 2)
        weight /= weight.sum(axis=1, keepdims=True)
        mean = weight @ score[cells]
        spread = np.sqrt(weight @ score[cells] ** 2 - mean**2)
        mpp.plot_mean_sem(ax, grid, mean, spread, linestyle=style, **PAIRS[branch]._asdict())
        ax.text(*spot, branch, color=LABELS[branch], va="center")
    ax.axvline(decision, zorder=0, **mpp.REFERENCE_LINE)
    ax.plot(decision, 4.0, clip_on=False, **CIRCLE)
    ax.text(0.02, 3.1, f"{program} genes", va="center")
    ax.set(xlim=(0.0, 1.0), ylim=(0.0, 4.0))


def draw_tree(ax: Axes, left: float, step: float) -> None:
    """Draw the lineage tree and the state names beside the rows of the dot plot."""
    for k, state in enumerate(STATES):
        x = left + step * state.depth
        if state.depth:  # it hangs from the last state above it that is one level up
            parent = max(j for j in range(k) if STATES[j].depth == state.depth - 1)
            branch = [x - step, x - step, x], [parent, k, k]
            ax.plot(*branch, color="0.55", linewidth=0.8, clip_on=False, zorder=1)
        ax.scatter(x, k, s=25, color=COLORS[k], linewidth=0.0, clip_on=False, zorder=2)
        ax.text(left + 3.6 * step, k, state.name, va="center")
    ax.text(left - 0.2, -1.0, "Marker genes", va="bottom")


def draw_markers(ax: Axes, cax: Axes, atlas: Atlas) -> None:
    """Draw how many cells of each state express the marker genes, and how strongly."""
    counts = np.array([state.genes for state in STATES])
    starts = np.cumsum(counts) - counts
    genes = (starts[:, None] + counts[:, None] * MARKERS).astype(int).ravel()
    blocks = [atlas.expression[atlas.state == k][:, genes] for k in range(len(STATES))]
    mean = np.stack([block.mean(axis=0) for block in blocks])
    percent = np.stack([100.0 * (block > 0.0).mean(axis=0) for block in blocks])
    free: dict[str, Any] = {"clip_on": False, "linewidth": 0.0}
    row, column = np.indices(mean.shape)
    look: dict[str, Any] = {"cmap": EXPRESSION, "vmin": 0.0, "vmax": 6.0, **free}
    marks = ax.scatter(column, row, s=DOT_AREA * percent, c=mean, **look)
    for k, state in enumerate(STATES):
        first, last = 4 * k - 0.35, 4 * k + 3.35
        ax.fill_between([first, last], -0.87, -0.74, color=COLORS[k], **free)
        ax.text(0.5 * (first + last), -1.0, state.name, ha="center", va="bottom")
    ax.set(xlim=(-0.5, genes.size - 0.5), ylim=(len(STATES) - 0.5, -0.5))
    ax.set_axis_off()
    draw_tree(ax, left=-4.8, step=0.6)
    ax.text(-0.35, 8.5, "Expressing cells (%)", va="center")
    for x, level in zip((6.7, 9.1, 11.5, 13.9), (25, 50, 75, 100)):
        ax.scatter(x, 8.5, s=DOT_AREA * level, color=PURPLE.fill, **free)
        ax.text(x + 0.5, 8.5, str(level), va="center")
    add_colorbar(marks, cax, "", orientation="horizontal", ticks=range(0, 7, 2))
    cax.text(-0.3, 0.5, EXPRESSION_LABEL, ha="right", va="center")


def main() -> None:
    """Build the atlas, draw the figure, check it and save it."""
    require_arial()
    plt.style.use(PERSONAL)
    if problems := mpp.check_palette(PAIRS | {"Expression": PURPLE}):
        raise SystemExit("\n".join(problems))
    atlas = build_atlas()
    fig = plt.figure(figsize=FIGURE_SIZE)
    draw_map(mpp.add_axes_inches(fig, *MAP), atlas)
    look: dict[str, Any] = {"c": atlas.latent[0], "cmap": PSEUDOTIME, "vmin": 0.0, "vmax": 1.0}
    marks = draw_cells(mpp.add_axes_inches(fig, *INSET), atlas, INSET_SCALE, s=0.15, **look)
    bar = mpp.add_axes_inches(fig, *INSET_BAR)
    add_colorbar(marks, bar, "Pseudotime $s$", ticks=[0.0, 0.5, 1.0])
    shares = mpp.add_axes_inches(fig, *SHARES)
    draw_shares(shares, atlas)
    trends = [mpp.add_axes_inches(fig, *box) for box in TRENDS]
    draw_trend(trends[0], atlas, DECISIONS[0], {"AB": (0.72, 3.0), "CD": (0.47, 1.7)})
    draw_trend(trends[1], atlas, DECISIONS[1], {"Fate A": (1.02, 3.5), "Fate B": (1.02, 0.4)})
    draw_trend(trends[2], atlas, DECISIONS[1], {"Fate C": (1.02, 3.5), "Fate D": (1.02, 0.4)})
    for ax in trends[:-1]:
        ax.tick_params(labelbottom=False)
    trends[-1].set_xlabel("Pseudotime $s$")
    draw_markers(mpp.add_axes_inches(fig, *DOTS), mpp.add_axes_inches(fig, *DOTS_BAR), atlas)
    cells = mpp.add_shared_ylabel(fig, [shares], "Cells (%)")
    expression = mpp.add_shared_ylabel(fig, trends, EXPRESSION_LABEL)
    expression.set_x(cells.get_position()[0])  # the labels of the right column on one line
    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_cells")


if __name__ == "__main__":
    main()
