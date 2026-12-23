"""Showcase: a simulated neural population that prepares and drives reaches to eight targets.

The left column shares one time axis. Under the task epochs and hand speed, ticks mark the spikes
of 150 neurons in one trial, sorted by preferred direction. Their mean rates in 40 training trials
set the tint behind the ticks. Below are the population rate and the direction of the reach
decoded from the last 100 ms of spikes in 96 held-out trials, paler where the decoder is less
certain. The right column shows the trial averages in the plane of their two leading principal
components and the tuning of three neurons in the last 300 ms of the delay. The bottom row follows
the rates of these neurons. Hue gives the reach direction or a neuron's preferred direction. Bands
and error bars are 95% t intervals over 40 trials. A 20 ms Gaussian smooths the rate curves.

The model is a linear, time-varying dynamical system with a complex latent state. In the delay the
state relaxes to the point of the unit circle at the angle of the target. After the go cue it turns
at 1.7 Hz while its radius grows and then decays. The log rate of a neuron is linear in the state
and in a pulse common to all directions, and spikes are Poisson. The sorting, tuning, trajectories
and decoding are estimated from the spikes, not read from the model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import matplotlib.pyplot as plt
import numpy as np
from _common import APRICOT, BLUE, CORAL, PERSONAL, PURPLE, ROSE, TEAL, require_arial, save
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MultipleLocator

import mplplots as mpp

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from numpy.typing import NDArray

    type Array = NDArray[Any]

NEUTRAL = mpp.ColorPair(fill="#e2e4e8", edge="#757a82")
# One hue per reach direction, starting at 0 degrees.
HUES = {
    "blue": BLUE,
    "teal": TEAL,
    "green": mpp.ColorPair(fill="#bfe6cb", edge="#3d8b5e"),
    "lime": mpp.ColorPair(fill="#dfedb4", edge="#869232"),
    "gold": APRICOT,
    "coral": CORAL,
    "rose": ROSE,
    "purple": PURPLE,
}


def wheel(name: str, colors: list[str]) -> LinearSegmentedColormap:
    """Close the cycle at 360 degrees with a color stop every half degree."""
    return LinearSegmentedColormap.from_list(name, [*colors, colors[0]], N=721)


WHEEL = wheel("direction", [pair.edge for pair in HUES.values()])
FILLS = wheel("direction fills", [pair.fill for pair in HUES.values()])

# Left, bottom, width and height of every axes, in inches.
WIDTH, HEIGHT = 7.0, 7.0
BOXES = {
    "epochs": (0.75, 6.3, 3.6, 0.4),
    "strip": (0.6, 3.25, 0.1, 3.0),
    "raster": (0.75, 3.25, 3.6, 3.0),
    "rate": (0.75, 2.75, 3.6, 0.4),
    "decoded": (0.75, 1.95, 3.6, 0.55),
    "plane": (4.6, 4.4, 2.3, 2.3),
    "tuning": (4.95, 2.0, 1.6, 1.6),
    "neuron 1": (0.6, 0.4, 1.7, 0.95),
    "neuron 2": (2.65, 0.4, 1.7, 0.95),
    "neuron 3": (4.9, 0.4, 1.7, 0.95),
}
PLANE_LEGEND = (5.75, 4.2)  # center of the legend below the plane, in inches
YLABEL_X = 0.25  # one x position for the y labels of the left column, in inches
TIME_LABEL = "Time from movement onset (ms)"
WHEEL_RADIUS = 36.0  # of the color wheel around the tuning curves, in Hz
RIDGE_SCALE = 1.5  # height of a ridge, in degrees of the y axis per Hz

# The task, in ms from movement onset. The simulation is longer than what is shown, so that every
# filter and window is full.
START, TARGET, GO, ONSET, END = -800.0, -600.0, -200.0, 0.0, 400.0
STEP = 5.0
TIMES = np.arange(START - 200.0, END + 100.0, STEP) + STEP / 2.0  # bin centers
SHOWN = (TIMES > START) & (TIMES < END)
TUNING_WINDOW = 300.0  # tuning is measured in the last 300 ms of the delay
DELAY = (TIMES > GO - TUNING_WINDOW) & (TIMES < GO)
DIRECTIONS = np.arange(8) * np.pi / 4.0

NEURONS, TRAIN, TEST = 150, 40, 12  # trials are per direction; only the decoder uses TEST
HERO = 2  # the direction of the trial in the raster, 90 degrees
T_975 = 2.023  # Student's t(0.975, 39), for the 95% interval of the mean of 40 trials


def color(angles: Array, cmap: LinearSegmentedColormap = WHEEL) -> Array:
    """Return the color of each angle, given in radians."""
    return cmap((angles / (2.0 * np.pi)) % 1.0)[..., :3]


def key_colors(angles: Array) -> Array:
    """Use the same halfway shade on the direction strip and the rim of the polar plot."""
    return 0.5 * (color(angles) + color(angles, FILLS))


def tint(colors: Array, strength: Array | float) -> Array:
    """Mix colors with white, from white at strength 0 to the full color at 1."""
    return 1.0 - (1.0 - colors) * np.clip(strength, 0.0, 1.0).reshape((*np.shape(strength), 1))


def degrees(angles: Array) -> Array:
    """Map radians to -22.5 up to 337.5 degrees, a cut that no target lies on."""
    return (np.rad2deg(angles) + 22.5) % 360.0 - 22.5


def latent_state() -> Array:
    """Return the complex state of the population, times by directions.

    With the growth rate at its midpoint, a step is exact for a rate that is linear in time.
    """
    state = np.zeros((TIMES.size, DIRECTIONS.size), dtype=complex)
    for i, time in enumerate(TIMES[:-1] + STEP / 2.0):
        if time < GO + 50.0:  # the cues act after about 70 ms (target) and 50 ms (go)
            goal, growth = np.exp(1j * DIRECTIONS) * (time > TARGET + 70.0), -1.0 / 70.0
        else:
            goal, growth = np.zeros(1), 2j * np.pi * 1.7e-3 + (80.0 - time) / 230.0**2
        state[i + 1] = goal + (state[i] - goal) * np.exp(growth * STEP)
    return state


def simulate(rng: np.random.Generator) -> Array:
    """Return spike counts, shaped trials by directions by neurons by times."""
    preferred = 2.0 * np.pi * (np.arange(NEURONS) + rng.uniform(size=NEURONS)) / NEURONS
    gain = rng.lognormal(np.log(1.1), 0.1, NEURONS)
    base = rng.normal(np.log(9.0), 0.25, NEURONS)
    drive = gain * np.real(latent_state()[..., None] * np.exp(-1j * preferred))
    pulse = np.exp(-0.5 * ((TIMES - 30.0) / 110.0) ** 2)[:, None, None]
    rates = np.exp(base + drive + rng.normal(0.2, 0.15, NEURONS) * pulse)  # in Hz
    expected = rates.transpose(1, 2, 0) * STEP / 1000.0
    return rng.poisson(expected, size=(TRAIN + TEST, *expected.shape))


def smooth(counts: Array, sigma: float = 20.0) -> Array:
    """Turn counts per bin into rates in Hz with a Gaussian kernel of ``sigma`` ms."""
    offsets = np.arange(-4.0 * sigma, 4.0 * sigma + STEP, STEP)
    kernel = np.exp(-0.5 * (offsets / sigma) ** 2)
    kernel *= 1000.0 / STEP / kernel.sum()
    return np.apply_along_axis(np.convolve, -1, counts, kernel, mode="same")[..., SHOWN]


def half_width(trials: Array) -> Array:
    """Return the half-width of the 95% t interval of the mean over the 40 trials (axis 0)."""
    return T_975 * trials.std(axis=0, ddof=1) / np.sqrt(TRAIN)


def tuning_basis(angles: Array) -> Array:
    """Return the regressors 1, cos and sin of each angle, one row per angle."""
    return np.stack([np.ones_like(angles), np.cos(angles), np.sin(angles)], axis=1)


def fit_tuning(counts: Array) -> Array:
    """Fit the log rate in the delay as b0 + b1 cos + b2 sin by Poisson maximum likelihood.

    ``counts`` are trials by directions by neurons; the coefficients, for rates in Hz, are
    neurons by 3.
    """
    design = np.tile(tuning_basis(DIRECTIONS), (len(counts), 1))
    observed = counts.reshape(len(design), -1)
    beta = np.zeros((observed.shape[1], 3))
    beta[:, 0] = np.log(observed.mean(axis=0))
    for _ in range(25):  # Newton steps; the likelihood is concave
        mean = np.exp(design @ beta.T)
        hessian = np.einsum("tn,ti,tj->nij", mean, design, design)
        gradient = (observed - mean).T @ design
        beta += np.linalg.solve(hessian, gradient[..., None])[..., 0]
    return beta - np.array([np.log(TUNING_WINDOW / 1000.0), 0.0, 0.0])


def pick_examples(preferred: Array, peaks: Array) -> list[int]:
    """Return the neurons nearest to 30, 150 and 270 degrees with a typical peak rate.

    Typical is within 20% of the population's median, so that no example is an extreme one.
    """
    typical = np.flatnonzero(np.abs(peaks / np.median(peaks) - 1.0) < 0.2)
    distances = np.abs(degrees(preferred[typical])[:, None] - np.array([30.0, 150.0, 270.0]))
    return typical[distances.argmin(axis=0)].tolist()


def principal_plane(rates: Array) -> tuple[Array, float]:
    """Project trial-averaged rates onto their two leading principal components.

    Each neuron is divided by its range plus 5 Hz, and its mean over the directions is removed,
    so the components describe what differs between the reaches. ``rates`` are directions by
    neurons by times, the states directions by times by 2. The second value is the fraction of
    the variance in the plane.
    """
    scaled = rates / (np.ptp(rates, axis=(0, 2)) + 5.0)[:, None]
    flat = (scaled - scaled.mean(axis=0)).transpose(1, 0, 2).reshape(NEURONS, -1)
    _, values, components = np.linalg.svd(flat, full_matrices=False)
    states = (values[:2, None] * components[:2]).T.reshape(DIRECTIONS.size, -1, 2)
    # The sign of a component is arbitrary. This one makes the reaches run counterclockwise.
    states[..., 1] *= np.sign(np.linalg.det(states[[0, 2], np.searchsorted(TIMES[SHOWN], GO)]))
    return states, float(np.sum(values[:2] ** 2) / np.sum(values**2))


def decode(train: Array, test: Array, ends: Array) -> tuple[Array, Array]:
    """Decode the reach direction from the counts in the 100 ms before each time.

    At every time in ``ends``, a ridge regression from square-root counts to the cosine and sine
    of the reach is fitted to the training trials and applied to the test trials. The angles, in
    radians, and the lengths of the decoded vectors are times by trials by directions. The penalty
    shrinks the length toward 0 where the counts say little about the reach; it is near 1 where
    they determine it.
    """
    goals = np.tile(tuning_basis(DIRECTIONS)[:, 1:], (len(train), 1))
    decoded = np.empty((ends.size, *test.shape[:2], 2))
    for i, end in enumerate(ends):
        window = (end - 100.0 < TIMES) & (end > TIMES)
        x = np.sqrt(train[..., window].sum(axis=-1)).reshape(-1, NEURONS)
        center = x.mean(axis=0)
        x -= center
        weights = np.linalg.solve(x.T @ x + 200.0 * np.eye(NEURONS), x.T @ goals)
        decoded[i] = (np.sqrt(test[..., window].sum(axis=-1)) - center) @ weights
    return np.arctan2(decoded[..., 1], decoded[..., 0]), np.hypot(decoded[..., 0], decoded[..., 1])


def add_segments(ax: Axes, starts: Array, ends: Array, colors: Array, **style: Any) -> None:
    """Draw a line from each start to each end, arrays whose last axis holds x and y."""
    pairs = np.stack([starts, ends], axis=-2).reshape(-1, 2, 2)
    ax.add_collection(LineCollection(list(pairs), colors=colors, **style))


def set_direction_ticks(ax: Axes, positions: Array) -> None:
    """Put y ticks at the positions of the eight directions and label every other one."""
    ax.set_yticks(positions[::2], ["0", "90", "180", "270"])
    ax.set_yticks(positions[1::2], minor=True)


def mark_events(ax: Axes) -> None:
    """Span the time axis and mark the target, the go cue and movement onset behind the data."""
    ax.set_xlim(START, END)
    for event in (TARGET, GO, ONSET):
        ax.axvline(event, **mpp.REFERENCE_LINE, zorder=0.5)


def draw_epochs(ax: Axes) -> None:
    """Draw the epochs of the task as a segmented bar under the speed of the hand."""
    names, shades = ("Fixation", "Delay", "Reaction", "Movement"), ("0.95", "0.88", "0.8", "0.7")
    limits = (START, TARGET, GO, ONSET, END)
    for name, shade, left, right in zip(names, shades, limits, limits[1:]):
        ax.fill_between([left, right], 0.0, 1.0, color=shade, linewidth=0)
        ax.text((left + right) / 2.0, 0.46, name, ha="center", va="center")
    phase = np.clip((TIMES[SHOWN] - ONSET) / (END - ONSET), 0.0, 1.0)
    speed = 16.0 * phase**2 * (1.0 - phase) ** 2  # minimum jerk, relative to its peak
    ax.fill_between(TIMES[SHOWN], 1.15, 1.15 + 1.5 * speed, color=NEUTRAL.fill, linewidth=0)
    ax.plot(TIMES[SHOWN], 1.15 + 1.5 * speed, color=NEUTRAL.edge, linewidth=1.0)
    ax.text(ONSET - 20.0, 1.3, "Hand speed", ha="right", va="bottom")
    ax.set(xlim=(START, END), ylim=(0.0, 2.7))
    ax.set_title(f"One trial of {NEURONS} neurons, reach to 90\u00b0")
    ax.set_axis_off()


def draw_raster(ax: Axes, strip: Axes, counts: Array, average: Array, preferred: Array) -> None:
    """Draw the spikes of one trial over the mean rates, beside the preferred directions.

    There is one row per neuron, in sorted order. The strength of the tint behind the spikes is
    proportional to the mean rate over the training trials.
    """
    colors = color(preferred)
    rows, bins = (np.repeat(index, counts[counts > 0]) for index in np.nonzero(counts))
    # Spikes are uniform within their bin, where the rate of the model is constant.
    times = TIMES[SHOWN][bins] + STEP * np.random.default_rng(1).uniform(-0.5, 0.5, rows.size)
    # A spike is taller than its row, or it would print as a square.
    starts, ends = (np.column_stack([times, rows + edge]) for edge in (-0.4, 1.4))
    add_segments(ax, starts, ends, colors[rows], linewidths=0.8, rasterized=True)
    rates = tint(color(preferred, FILLS)[:, None], average / average.max())
    ax.imshow(rates, origin="lower", aspect="auto", extent=(START, END, 0, NEURONS), zorder=0)
    ax.set_ylim(0, NEURONS)
    ax.yaxis.set_visible(False)
    ax.spines["left"].set_visible(False)

    strip.imshow(
        key_colors(preferred)[:, None], origin="lower", aspect="auto", extent=(0, 1, 0, NEURONS)
    )
    middles = np.arange(NEURONS) + 0.5
    set_direction_ticks(strip, np.interp(np.rad2deg(DIRECTIONS), degrees(preferred), middles))
    strip.set_ylabel("Preferred direction (\u00b0)")
    strip.xaxis.set_visible(False)
    strip.spines[:].set_visible(False)


def draw_rate(ax: Axes, counts: Array, average: Array) -> None:
    """Draw the mean rate of the neurons in one trial, in 10 ms bins, and over 40 trials."""
    binned = counts.sum(axis=0).reshape(-1, 2).sum(axis=1) / NEURONS / 0.01
    ax.bar(np.arange(START, END, 10.0), binned, 10.0, align="edge", color=NEUTRAL.fill)
    ax.plot(TIMES[SHOWN], average.mean(axis=0), color="black", linewidth=1.2)
    ax.text(START + 15.0, 29.0, "One trial", color=NEUTRAL.edge, va="top")
    ax.text(TARGET + 15.0, 29.0, f"Mean of {TRAIN} trials", va="top")
    ax.set(ylim=(0.0, 30.0), ylabel="Rate (Hz)")
    ax.yaxis.set_major_locator(MultipleLocator(15.0))


def draw_decoded(ax: Axes, ends: Array, angles: Array, lengths: Array) -> None:
    """Draw a dash per test trial and time step, in the color of the true direction.

    The dash fades to white as the length of the decoded vector, up to 1, falls to 0.
    """
    right = np.stack(np.broadcast_arrays(ends[:, None, None], degrees(angles)), axis=-1)
    left = right - np.array([ends[1] - ends[0], 0.0])
    colors = tint(color(DIRECTIONS), lengths).reshape(-1, 3)
    add_segments(ax, left, right, colors, linewidths=0.8, rasterized=True)
    ax.set(ylim=(-22.5, 337.5), xlabel=TIME_LABEL, ylabel="Decoded (\u00b0)")
    ax.set_title(f"{angles[0].size} held-out trials, all directions", pad=3.0)
    set_direction_ticks(ax, np.rad2deg(DIRECTIONS))


def draw_plane(ax: Axes, states: Array, fraction: float) -> None:
    """Draw one trajectory per direction, darker and wider with the time since the target."""
    go, onset = np.searchsorted(TIMES[SHOWN], [GO, ONSET])
    age = np.clip((TIMES[SHOWN][1:] - TARGET) / (END - TARGET), 0.0, 1.0)
    marks: dict[str, Any] = {"marker": "o", "linestyle": "none", "zorder": 4}
    hollow = marks | {"markersize": 4.5, "markeredgewidth": 1.0, "markerfacecolor": "white"}
    solid = marks | {"markersize": 5.5, "markeredgewidth": 0.6, "markeredgecolor": "white"}
    head = {"arrowstyle": "-|>,head_width=0.2,head_length=0.4", "mutation_scale": 12.0,
            "linewidth": 0.0, "shrinkA": 0.0, "shrinkB": 0.0}  # fmt: skip
    reach = np.linalg.norm(states, axis=-1).max()
    for path, angle, shade in zip(states, DIRECTIONS, color(DIRECTIONS)):
        shades, widths = tint(shade, 0.48 + 0.52 * age), 0.8 + age
        # The line stops inside the arrow head, before the head is narrower than the line.
        neck = np.flatnonzero(np.linalg.norm(path - path[-1], axis=1) > 0.05 * reach)[-1]
        add_segments(ax, path[:neck], path[1 : neck + 1], shades[:neck], linewidths=widths[:neck],
                     capstyle="round")  # fmt: skip
        ax.annotate("", path[-1], path[neck], arrowprops=head | {"color": shade})
        ax.plot(*path[go], markeredgecolor=shade, **hollow)
        ax.plot(*path[onset], markerfacecolor=shade, **solid)
        x, y = 1.16 * reach * path[onset] / np.linalg.norm(path[onset])  # outside all curves
        ax.text(x, y, f"{np.rad2deg(angle):.0f}\u00b0", ha="center", va="center")
    ax.set(xlim=(-1.25 * reach, 1.25 * reach), ylim=(-1.25 * reach, 1.25 * reach))
    ax.set_title(f"PC 1 and 2, {fraction:.0%} of direction variance")
    ax.set_axis_off()
    ax.plot([], [], markeredgecolor=NEUTRAL.edge, label="Go cue", **hollow)
    ax.plot([], [], markerfacecolor=NEUTRAL.edge, label="Movement onset", **solid)
    mpp.legend_inches(ax, *PLANE_LEGEND, loc="center", ncols=2)


def draw_tuning(ax: Any, counts: Array, beta: Array, colors: Array) -> None:
    """Draw the example neurons' rates in the delay, with 95% t intervals and fits, in a wheel.

    ``ax`` is polar, and ``counts`` has the shape trials by directions by example neurons.
    """
    circle = np.linspace(0.0, 2.0 * np.pi, 361)
    rates = counts / (TUNING_WINDOW / 1000.0)
    dots = {"fmt": "o", "markersize": 3.2, "markerfacecolor": "white", "markeredgewidth": 0.8}
    for i, shade in enumerate(colors):
        fit = np.exp(tuning_basis(circle) @ beta[i])
        ax.fill(circle, fit, color=shade, alpha=0.2, linewidth=0)
        ax.plot(circle, fit, color=shade, linewidth=1.4)
        ax.errorbar(DIRECTIONS, rates[..., i].mean(axis=0), half_width(rates[..., i]), ecolor=shade,
                    elinewidth=0.8, capsize=0, markeredgecolor=shade, **dots)  # fmt: skip
        gap = (circle[fit.argmax()] // (np.pi / 4.0) + 0.5) * np.pi / 4.0  # between two spokes
        inside = np.interp(gap, circle, fit) - 4.0
        ax.text(gap, inside, str(i + 1), color=shade, ha="center", va="center")
    wide = np.deg2rad(1.5)  # overlapping bars leave no seams
    ax.bar(circle[1:], 3.0, wide, WHEEL_RADIUS, color=key_colors(circle[1:]), clip_on=False)
    # The innermost ring, not the center, is 0 Hz, which keeps the low rates apart.
    ax.set(ylim=(0.0, WHEEL_RADIUS), rorigin=-8.0)
    ax.text(0.0, -8.0, "0", color=NEUTRAL.edge, ha="center", va="center")
    ax.set_yticks([0, 10, 20, 30], [])
    ax.set_thetagrids(np.arange(0, 360, 45), [])
    sides = ((0, 6, 0, "left"), (90, 0, 8, "center"), (180, -6, 0, "right"), (270, 0, -8, "center"))
    for angle, dx, dy, ha in sides:
        rim = (np.deg2rad(angle), WHEEL_RADIUS + 1.5)
        ax.annotate(f"{angle}\u00b0", rim, (dx, dy), textcoords="offset points", ha=ha,
                    va="center", annotation_clip=False)  # fmt: skip
    ax.grid(color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.set_title("Rate in the delay, 10 Hz per ring", pad=21.0)
    ax.spines["polar"].set_visible(False)
    ax.spines["inner"].set_color(NEUTRAL.edge)


def draw_ridges(ax: Axes, rates: Array) -> None:
    """Draw the mean rate of one neuron with its 95% t interval, one ridge per direction."""
    times, scaled = TIMES[SHOWN], RIDGE_SCALE * rates
    mean, half = scaled.mean(axis=0), half_width(scaled)
    fills = color(DIRECTIONS, FILLS)
    for i, shade in reversed(list(enumerate(color(DIRECTIONS)))):  # from back to front
        level, middle = 45.0 * i, 45.0 * i + mean[i]
        band = {"color": shade, "alpha": mpp.BAND_ALPHA, "linewidth": 0}
        ax.fill_between(times, level, middle, color=fills[i], linewidth=0)
        ax.fill_between(times, middle - half[i], middle + half[i], **band)
        ax.plot(times, middle, color=shade, linewidth=1.0)
    ax.set_ylim(-10.0, 435.0)
    ax.spines["left"].set_bounds(-10.0, 315.0)
    set_direction_ticks(ax, np.rad2deg(DIRECTIONS))
    ax.xaxis.set_major_locator(MultipleLocator(400.0))


def main() -> None:
    """Simulate the population, analyze its spikes and draw the figure."""
    require_arial()
    plt.style.use(PERSONAL)
    if problems := mpp.check_palette({"neutral": NEUTRAL, **HUES}):
        raise SystemExit("\n".join(problems))

    counts = simulate(np.random.default_rng(7))
    beta = fit_tuning(counts[:TRAIN][..., DELAY].sum(axis=-1))
    preferred = np.arctan2(beta[:, 2], beta[:, 1])
    order = np.argsort(degrees(preferred))
    counts, beta, preferred = counts[:, :, order], beta[order], preferred[order]
    train, test = counts[:TRAIN], counts[TRAIN:]
    trial = test[0, HERO][:, SHOWN]
    average = smooth(train.mean(axis=0))
    examples = pick_examples(preferred, average.max(axis=(0, 2)))
    ends = np.arange(START, END + 1.0, 10.0)

    fig = plt.figure(figsize=(WIDTH, HEIGHT))
    axes = {
        name: mpp.add_axes_inches(fig, *box, projection="polar" if name == "tuning" else None)
        for name, box in BOXES.items()
    }
    draw_epochs(axes["epochs"])
    draw_raster(axes["raster"], axes["strip"], trial, average[HERO], preferred)
    draw_rate(axes["rate"], trial, average[HERO])
    draw_decoded(axes["decoded"], ends, *decode(train, test, ends))
    for name in ("raster", "rate", "decoded"):
        mark_events(axes[name])
        axes[name].xaxis.set_major_locator(MultipleLocator(200.0))
        axes[name].tick_params(axis="x", labelbottom=name == "decoded")

    draw_plane(axes["plane"], *principal_plane(average))
    delay = train[:, :, examples][..., DELAY].sum(axis=-1)
    draw_tuning(axes["tuning"], delay, beta[examples], color(preferred[examples]))
    head = {"arrowstyle": "-|>", "linewidth": 0.0, "mutation_scale": 9.0}
    for number, row in enumerate(examples, start=1):
        ax, shade = axes[f"neuron {number}"], color(preferred)[row]
        draw_ridges(ax, smooth(train[:, :, row]))
        mark_events(ax)
        ax.set_title(f"Neuron {number}", color=shade)
        ax.tick_params(axis="y", labelleft=number == 1)
        axes["raster"].annotate(str(number), (END, row + 0.5), (END + 32.0, row + 0.5), va="center",
                                color=shade, annotation_clip=False,
                                arrowprops=head | {"color": shade})  # fmt: skip
    axes["neuron 1"].set_ylabel("Reach direction (\u00b0)")
    axes["neuron 2"].set_xlabel(TIME_LABEL)
    scale_bar = np.array([375.0, 375.0 + 30.0 * RIDGE_SCALE])  # one scale for the three neurons
    axes["neuron 1"].plot([-550.0, -550.0], scale_bar, color="black", linewidth=1.0)
    axes["neuron 1"].text(-525.0, scale_bar.mean(), "30 Hz", va="center")
    for name in ("strip", "rate", "decoded", "neuron 1"):
        left, _, width, _ = BOXES[name]
        axes[name].yaxis.set_label_coords((YLABEL_X - left) / width, 0.5)

    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_neurons")


if __name__ == "__main__":
    main()
