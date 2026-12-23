"""Showcase: the phase diagram of a reaction-diffusion system, drawn by its own patterns.

The Gray-Scott model describes a substrate ``u``, fed at the rate ``F``, and an autocatalyst ``v``,
which turns ``u`` into more ``v`` and is removed at the rate ``F + k``:

    du/dt = 2 lap(u) - u v^2 + F (1 - u),    dv/dt = lap(v) + u v^2 - (F + k) v

Lengths and times are in the units that set the rate constant of the reaction and the diffusivity
of ``v`` to one. Every image shows ``v``, integrated here from seeded random spots, on one scale:

- The large panel is a single simulation. Its kill rate grows from left to right and its feed rate
  from bottom to top, slowly compared with the wavelength of a pattern, so each place shows the
  pattern of its own ``(k, F)``. The curves come from linear stability analysis: the uniform state
  with ``v > 0`` ends at the saddle-node curve and turns unstable at the other two. This is a
  snapshot: the waves and the replicating spots never settle, the stripes still rearrange slowly,
  and how far the pattern reaches into the white region depends on the random spots.
- The three fields on the right are periodic simulations at the points of the map with the same
  symbols. The strips below show their radially averaged power spectra, each divided by its marked
  peak, with the wavelength of that peak, which a finer grid changes by up to 3%.
- The space-time plot follows one pulse in one dimension, at the diamond of the map. At the point
  of the self-replicating spots, a lone pulse in one dimension dies out.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from _common import CORAL, PERSONAL, require_arial, save
from matplotlib.axes import Axes
from matplotlib.colors import ListedColormap, to_rgb
from matplotlib.figure import Figure
from matplotlib.image import AxesImage
from matplotlib.lines import Line2D
from matplotlib.patheffects import AbstractPathEffect, withStroke
from matplotlib.ticker import MultipleLocator
from numpy.typing import NDArray

import mplplots as mpp

type Field = NDArray[np.float32]
type Array = NDArray[np.float64]
type Rate = Array | float
type Extent = tuple[float, float, float, float]

# Layout in inches: the map with a column of three fields beside it, and a row of two panels below.
FIGURE = (7.0, 6.6)
MAP = {"left": 0.5, "bottom": 2.4, "width": 4.8, "height": 4.1}
FIELD_LEFT, FIELD_SIZE = 5.65, 1.2
FIELD_BOTTOMS = (5.3, 3.85, 2.4)  # the first is level with the top of the map, the last its bottom
PULSE = {"left": 0.5, "bottom": 0.4, "width": 3.0, "height": 1.5}
STRIP = {"left": 4.15, "width": 2.7, "height": 0.4}
STRIP_BOTTOMS = (1.5, 0.95, 0.4)
COLOR_BAR = {"left": 3.8, "bottom": 2.8, "width": 1.35, "height": 0.1}
CURVE_KEY = (0.65, 6.35)  # its upper-left corner
MAP_DPI, IMAGE_DPI = 300, 200  # of the images; the map has the finest detail

# The grid of every simulation, 10 to 12 cells per wavelength. Half the spacing with a quarter of
# the time step makes the wavelength of the spots 3% longer and changes the other two by 1%. The
# uniform state turns unstable up to 0.001 in F above the analytic Hopf curve, by the Euler steps.
DX, DT = 4.0, 1.25
DIFFUSIVITY = np.array([2.0, 1.0])  # of u and v
DURATION = 24000.0
KILL, FEED = (0.048, 0.068), (0.010, 0.060)  # the ranges of the map
MAP_CELLS_PER_INCH = 100
FIELDS = {  # the kill rate, the feed rate and the symbol
    "Labyrinth": (0.0625, 0.0480, "o"),
    "Spots": (0.0650, 0.0370, "s"),
    "Self-replication": (0.0565, 0.0210, "^"),
}
FIELD_CELLS, DRAWN_CELLS = 240, 50  # the side of a periodic field and of the corner drawn
PULSE_RATES, PULSE_TIME, PULSE_HALF = (0.0585, 0.033), 5000.0, 300.0
Q_MAX = 0.25

SAMPLE = CORAL  # the simulations at a single (k, F)
if problems := mpp.check_palette({"sample": SAMPLE}):
    raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))
RAMP = ("#ffffff", "#e9f8f4", "#bde8e0", "#a9d5f0", "#b9c0e9", "#af94d1", "#8767b2")
V_MAX, LEVELS = 0.5, 180  # the top of the color scale and its steps; more make a larger file
Options = dict[str, Any]  # keyword arguments that are passed on to Matplotlib
SYMBOL: Options = {"markersize": 7.5, "markerfacecolor": SAMPLE.edge, "markeredgecolor": "white"}
INK = "#3a414c"  # dark stability curves with a thin white edge over the patterns
CASING: list[AbstractPathEffect] = [withStroke(linewidth=2.2, foreground="white")]


def lightness_ramp(colors: tuple[str, ...]) -> ListedColormap:
    """Return a color map from white to lavender with evenly decreasing lightness L*.

    Smooth the transitions between hues. Reflect the ramp about its endpoints to keep zero white.
    """
    luminance = np.array([mpp.relative_luminance(color) for color in colors])
    levels = 116.0 * (1.0 - np.cbrt(luminance))  # 100 - L*
    even = np.linspace(levels[0], levels[-1], LEVELS)
    radius = LEVELS // 14
    window = np.hanning(2 * radius + 1)
    channels = np.array([to_rgb(color) for color in colors]).T
    smooth = []
    for channel in channels:
        ramp = np.interp(even, levels, channel)
        padded = np.pad(ramp, radius, mode="reflect", reflect_type="odd")
        smooth.append(np.convolve(padded, window / window.sum(), "valid"))
    return ListedColormap(np.clip(np.column_stack(smooth), 0.0, 1.0), "lavender")


CONCENTRATION = lightness_ramp(RAMP)


def add_neighbors(flat: Field, columns: int, out: Field) -> None:
    """Write the fourth-order Laplacian of a flat grid to ``out``, times 12 dx^2, less its center.

    Along each axis the weights are (-1, 16, -30, 16, -1) / 12 dx^2. The rows of the grid lie end
    to end, so the neighbors of a cell are 1 or 2 places away, or 1 or 2 times ``columns``.
    """
    start, stop = 2 * columns, flat.shape[1] - 2 * columns
    np.add(flat[:, start - 1 : stop - 1], flat[:, start + 1 : stop + 1], out=out)
    for shift in (-columns, columns):
        out += flat[:, start + shift : stop + shift]
    out *= 16.0
    for shift in (-2, 2, -2 * columns, 2 * columns):
        out -= flat[:, start + shift : stop + shift]


def integrate(state: Field, kill: Rate, feed: Rate, time: float, periodic: bool = False) -> Field:
    """Return ``state``, a stack of ``w = 1 - u`` and ``v``, after ``time`` in explicit Euler steps.

    Both grow by the same reaction, ``w += dt (2 lap(w) + u v^2 - F w)`` and
    ``v += dt (lap(v) + u v^2 - (F + k) v)``; the terms in ``w`` or ``v`` alone are collected in
    ``kept``. It works in place on flat arrays, which is three times as fast as the plain formula.
    The rates may vary from cell to cell. No flux crosses an edge, unless ``periodic`` edges meet.
    """
    padded = np.pad(state, ((0, 0), (2, 2), (2, 2)))  # a frame of ghost cells, two deep
    columns = padded.shape[2]
    sources = (-4, -3, 2, 3) if periodic else (3, 2, -3, -4)  # what the ghost cells copy
    flat = padded.reshape(2, -1)
    inner = flat[:, 2 * columns : -2 * columns]
    w, v = inner  # views, like all of the above
    rates = [np.broadcast_to(rate, state.shape[1:]) for rate in (feed, kill)]
    feed, kill = (np.pad(rate, ((0, 0), (2, 2)), "edge").ravel() for rate in rates)
    weights = (DT * DIFFUSIVITY / (12.0 * DX**2))[:, None].astype(np.float32)
    kept = (1.0 - 60.0 * weights - DT * np.array([feed, feed + kill])).astype(np.float32)
    change, reaction = np.empty_like(inner), np.empty_like(v)
    for _ in range(round(time / DT)):
        for ghost, source in zip((0, 1, -2, -1), sources):
            padded[:, ghost] = padded[:, source]
            padded[:, :, ghost] = padded[:, :, source]
        add_neighbors(flat, columns, out=change)
        change *= weights
        np.subtract(1.0, w, out=reaction)
        for factor in (v, v, DT):
            reaction *= factor
        reaction += 1e-9  # keeps v out of the denormal numbers, which are slow
        inner *= kept
        inner += change
        inner += reaction
    return padded[:, 2:-2, 2:-2].copy()


def seeded(shape: tuple[int, int], spacing: int, seed: int) -> Field:
    """Return a state (1 - u, v) near zero, with noise and small spots ``spacing`` cells apart."""
    rng = np.random.default_rng(seed)
    v = rng.uniform(0.0, 0.01, shape)
    for place in np.ndindex(shape[0] // spacing, shape[1] // spacing):
        shift = rng.integers(-spacing // 3, spacing // 3 + 1, 2)
        y, x = spacing * np.array(place) + spacing // 2 + shift
        v[y - 2 : y + 2, x - 2 : x + 2] = 0.25
    return np.array([2.0 * v, v], np.float32)


def simulate_map() -> Field:
    """Return ``v`` on a domain whose kill rate varies along x and whose feed rate along y."""
    rows, columns = (round(MAP[side] * MAP_CELLS_PER_INCH) for side in ("height", "width"))
    kill, feed = np.linspace(*KILL, columns), np.linspace(*FEED, rows)[:, None]
    return integrate(seeded((rows, columns), 12, 2), kill, feed, DURATION)[1]


def simulate_field(kill: float, feed: float) -> list[Field]:
    """Return ``v`` on a periodic square, at the last eight multiples of 500 time units."""
    state = seeded((FIELD_CELLS, FIELD_CELLS), 30, 5)
    state = integrate(state, kill, feed, DURATION - 4000.0, periodic=True)
    snapshots = []
    for _ in range(8):
        state = integrate(state, kill, feed, 500.0, periodic=True)
        snapshots.append(state[1])
    return snapshots


def simulate_pulse() -> Field:
    """Return ``v`` in one dimension, grown from one pulse: position in rows, time in columns."""
    cells = round(2.0 * PULSE_HALF / DX)
    v = np.zeros((2, cells))  # two equal rows, between which nothing flows
    v[:, cells // 2 - 2 : cells // 2 + 2] = 0.25
    state = np.array([2.0 * v, v], np.float32)
    history = [state[1, 0]]
    for _ in range(400):
        state = integrate(state, *PULSE_RATES, PULSE_TIME / 400)
        history.append(state[1, 0])
    return np.array(history).T


def radial_spectrum(snapshots: list[Field]) -> tuple[Array, Array]:
    """Return wavenumbers and the power spectrum, averaged over rings and over the snapshots."""
    power = np.mean([np.abs(np.fft.fft2(v - v.mean())) ** 2 for v in snapshots], axis=0)
    axis = 2.0 * np.pi * np.fft.fftfreq(len(power), DX)
    wavenumber = np.hypot(axis[:, None], axis)
    drawn = (wavenumber > 0.0) & (wavenumber < 1.1 * Q_MAX)
    q = np.linspace(axis[1], Q_MAX, 300)
    # Rings with a Gaussian profile, as thick as the finite square resolves.
    ring = np.exp(-(((q[:, None] - wavenumber[drawn]) / axis[1]) ** 2) / 2.0)
    return q, (ring * power[drawn]).sum(axis=1) / ring.sum(axis=1)


def stability_curves(kill: Array, feed: Array) -> dict[str, Array]:
    """Return functions of (k, F) that vanish where the uniform state with v > 0 loses stability."""
    discriminant = 1.0 - 4.0 * (feed + kill) ** 2 / feed  # the state exists where this is positive
    u = (1.0 - np.sqrt(np.where(discriminant >= 0.0, discriminant, np.nan))) / 2.0
    v = feed * (1.0 - u) / (feed + kill)
    # The Jacobian of the reaction is [[-v^2 - F, -2 (F + k)], [v^2, F + k]].
    trace = kill - v**2
    determinant = (feed + kill) * (v**2 - feed)
    d_u, d_v = DIFFUSIVITY
    coupling = d_u * (feed + kill) - d_v * (v**2 + feed)
    turing = coupling - 2.0 * np.sqrt(d_u * d_v * np.maximum(determinant, 0.0))
    # The Hopf curve bounds the stable state only up to where it meets the Turing curve.
    hopf = np.where(turing < 0.0, trace, np.nan)
    return {"Hopf": hopf, "Turing": turing, "Saddle-node": discriminant}


def resample(field: Field, shape: tuple[int, int]) -> Array:
    """Return a field on a finer grid of ``shape``, by cubic (Catmull-Rom) interpolation."""
    matrices = []
    for size, cells in zip(shape, field.shape):
        center = (np.arange(size) + 0.5) * cells / size - 0.5
        d = np.abs(center[:, None] - np.arange(cells))
        near, far = 1.0 + d**2 * (1.5 * d - 2.5), 2.0 + d * (d * (2.5 - 0.5 * d) - 4.0)
        weights = np.where(d < 1.0, near, np.where(d < 2.0, far, 0.0))
        matrices.append(weights / weights.sum(axis=1, keepdims=True))  # one, but for the edges
    return matrices[0] @ field @ matrices[1].T


def show(ax: Axes, field: Field, extent: Extent, dpi: int = IMAGE_DPI) -> AxesImage:
    """Draw ``v`` on the common color scale, as an image of ``dpi`` that fills the axes."""
    if field.max() > V_MAX:
        raise ValueError(f"v reaches {field.max():.3f}, beyond the color scale")
    box, pixels_per_dot = ax.get_window_extent(), dpi / ax.figure.dpi
    shape = round(box.height * pixels_per_dot), round(box.width * pixels_per_dot)
    options: dict[str, Any] = {"cmap": CONCENTRATION, "vmin": 0.0, "vmax": V_MAX}
    options |= {"extent": extent, "origin": "lower", "aspect": "auto"}
    image = ax.imshow(resample(field, shape), interpolation="none", **options)  # already smooth
    ax.set(xlim=extent[:2], ylim=extent[2:])  # fixed, so nothing drawn later moves them
    return image


def draw_scale_bar(fig: Figure, x: float, y: float, length: int, width: float) -> None:
    """Draw a scale bar ``width`` wide with its right end at (x, y), all in inches."""
    inches: dict[str, Any] = {"transform": fig.dpi_scale_trans, "color": "black"}
    fig.add_artist(Line2D([x - width, x], [y, y], linewidth=1.2, solid_capstyle="butt", **inches))
    fig.text(x - width / 2.0, y - 0.03, f"{length}", ha="center", va="top", **inches)


def draw_map(fig: Figure, field: Field) -> None:
    """Draw the map of patterns with its curves, regime labels, sampled points and color bar."""
    ax = mpp.add_axes_inches(fig, **MAP)
    image = show(ax, field, (*KILL, *FEED), MAP_DPI)
    kill, feed = np.linspace(*KILL, 800), np.linspace(*FEED, 800)
    curves = stability_curves(kill, feed[:, None])
    for (name, values), dashes in zip(curves.items(), (":", "-", "--")):
        line: Options = {"linestyles": dashes, "linewidths": 1.0, "colors": INK}
        ax.contour(kill, feed, values, [0.0], **line).set_path_effects(CASING)
        key: Options = {"color": INK, "linestyle": dashes, "linewidth": 1.0}
        # A butt cap makes the solid key as long as the dashed keys.
        ax.plot([], [], label=name, solid_capstyle="butt", path_effects=CASING, **key)
    mpp.legend_inches(ax, *CURVE_KEY, handlelength=2.15)  # ends after a whole dash
    ax.text(0.0520, 0.0455, "Uniform, $v > 0$", ha="center")
    ax.text(0.0653, 0.0210, "Uniform, $v = 0$", ha="center")
    pointer = {"arrowstyle": "-", "linewidth": 0.8, "shrinkA": 0, "shrinkB": 0}
    ax.annotate("Holes", (0.0600, 0.0481), (0.0570, 0.0530), ha="center", arrowprops=pointer)
    ax.annotate("Waves", (0.0537, 0.0124), (0.0556, 0.0111), ha="center", arrowprops=pointer)
    for *rates, symbol in (*FIELDS.values(), (*PULSE_RATES, "D")):
        ax.plot(*rates, symbol, **SYMBOL)
    mpp.auto_ticks(ax, left=KILL[0], right=KILL[1], bottom=FEED[0], top=FEED[1])
    ax.xaxis.set_major_locator(MultipleLocator(0.004))
    ax.set(xlabel="Kill rate $k$", ylabel="Feed rate $F$")
    draw_scale_bar(fig, 3.45, 2.75, 200, 200 / (MAP_CELLS_PER_INCH * DX))

    cax = mpp.add_axes_inches(fig, **COLOR_BAR)
    bar = fig.colorbar(image, cax=cax, orientation="horizontal", ticks=np.linspace(0.0, V_MAX, 6))
    bar.outline.set_linewidth(0.6)
    cax.tick_params(length=2.5)
    bar.set_label("Autocatalyst $v$")


def draw_field(fig: Figure, index: int, field: Field) -> None:
    """Draw a corner of a periodic field, with its symbol and name below."""
    name, bottom = list(FIELDS)[index], FIELD_BOTTOMS[index]
    ax = mpp.add_axes_inches(fig, FIELD_LEFT, bottom, FIELD_SIZE, FIELD_SIZE)
    side = DRAWN_CELLS * DX
    show(ax, field[:DRAWN_CELLS, :DRAWN_CELLS], (0.0, side, 0.0, side))
    ax.set_axis_off()
    ax.plot(0.04, -0.09, FIELDS[name][2], transform=ax.transAxes, clip_on=False, **SYMBOL)
    ax.text(0.12, -0.09, name, transform=ax.transAxes, va="center_baseline")
    if index == 0:  # one scale bar serves the three fields
        right = FIELD_LEFT + FIELD_SIZE
        draw_scale_bar(fig, right, bottom - 0.05, 50, 50 / side * FIELD_SIZE)


def draw_spectrum(fig: Figure, index: int, snapshots: list[Field]) -> Axes:
    """Draw the radially averaged power spectrum of a field, divided by its marked peak."""
    name = list(FIELDS)[index]
    ax = mpp.add_axes_inches(fig, bottom=STRIP_BOTTOMS[index], **STRIP)
    q, power = radial_spectrum(snapshots)
    # The power at the lowest wavenumbers is the ebb and flow of whole regions, not a wavelength.
    peak = np.where(q > 0.05, power, 0.0).argmax()
    power /= power[peak]
    ax.fill_between(q, power, color=SAMPLE.fill, linewidth=0)
    ax.axvline(q[peak], **mpp.REFERENCE_LINE)
    ax.plot(q, power, color=SAMPLE.edge, linewidth=1.2)
    ax.set(xlim=(0.0, Q_MAX), ylim=(0.0, 1.1), yticks=[])
    ax.xaxis.set_major_locator(MultipleLocator(0.05))
    ax.spines.left.set_visible(False)
    # Match each strip to its symbol on the map and line up the wavelengths for comparison.
    label = rf"$\lambda \approx {2.0 * np.pi / q[peak]:.0f}$"
    ax.plot(0.04, 0.75, FIELDS[name][2], transform=ax.transAxes, **SYMBOL)
    ax.text(0.09, 0.75, name, transform=ax.transAxes, va="center_baseline")
    ax.text(0.97, 0.75, label, transform=ax.transAxes, va="center_baseline", ha="right")
    ax.tick_params(labelbottom=index == len(FIELDS) - 1)
    return ax


def draw_pulse(fig: Figure, history: Field) -> None:
    """Draw the space-time plot of a pulse that replicates in one dimension."""
    ax = mpp.add_axes_inches(fig, **PULSE)
    show(ax, history, (0.0, PULSE_TIME, -PULSE_HALF, PULSE_HALF))
    ax.plot(170, 245, "D", **SYMBOL)
    ax.text(360, 245, "Replicating pulse, one dimension", va="center_baseline")
    ax.yaxis.set_major_locator(MultipleLocator(100))
    ax.set(xlabel="Time $t$", ylabel="Position $x$")


def main() -> None:
    """Run the simulations, draw the figure and save it."""
    require_arial()
    with ThreadPoolExecutor(2) as pool:  # NumPy frees the interpreter lock, so two run at a time
        phase_map, pulse = pool.submit(simulate_map), pool.submit(simulate_pulse)
        fields = [pool.submit(simulate_field, *rates) for *rates, _ in FIELDS.values()]
    snapshots = [field.result() for field in fields]

    plt.style.use(PERSONAL)
    fig = plt.figure(figsize=FIGURE)
    draw_map(fig, phase_map.result())
    for index, series in enumerate(snapshots):
        draw_field(fig, index, series[-1])
    strips = [draw_spectrum(fig, index, series) for index, series in enumerate(snapshots)]
    strips[-1].set_xlabel("Wavenumber $q$")
    mpp.add_shared_ylabel(fig, strips, "Normalized power")
    draw_pulse(fig, pulse.result())
    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_patterns")


if __name__ == "__main__":
    main()
