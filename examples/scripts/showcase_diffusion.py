"""Showcase: two ways a diffusion model turns noise into data, computed exactly.

The data are Gaussian mixtures, so the density and its score (the gradient of the log density) are
known in closed form at every time of a variance-preserving diffusion, and no network is trained.
From standard normal noise, the probability flow ODE and the reverse SDE run that diffusion back.
They share every marginal density, but the ODE fixes the outcome in the noise and the SDE decides
it on the way.

- Top: the density of a five-mode mixture on the line, with ODE paths that start and SDE paths that
  end at evenly spaced quantiles, and the densities at both ends, whose fill is the color key.
- Middle: samples of a two-arm spiral in the plane at the times of the ticks above. Apricot
  squares and lilac circles identify the arm they end in. The ODE row shows score streamlines.
- Bottom, left to right: the information that the state at a time holds about the final mode of the
  line (solid) or arm of the spiral (dashed), in percent of the entropy of that outcome; the end of
  each path against its start; and the Wasserstein-1 distance of the sampled from the data density
  against the number n of score evaluations, for the SDE by the Euler-Maruyama method, with fitted
  power laws of n.
"""

import math
from itertools import product

import matplotlib.pyplot as plt
import numpy as np
from _common import BLUE, CORAL, PERSONAL, require_arial, save
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
from matplotlib.figure import Figure
from matplotlib.patheffects import Normal, Stroke
from matplotlib.ticker import MultipleLocator
from numpy.typing import NDArray

import mplplots as mpp

type Array = NDArray[np.float64]

# One hue per sampler across the map and plots, plus two for the spiral arms.
ODE = CORAL
SDE = mpp.ColorPair(fill=BLUE.fill, edge="#2d6495")
ARM_A = mpp.ColorPair(fill="#fac482", edge="#b86b28")
ARM_B = mpp.ColorPair(fill="#a087d0", edge="#6c5aa6")
# The map and its marginal profiles share a mint scale with white at zero density.
DENSITY_MAP = LinearSegmentedColormap.from_list(
    "density", ["white", "#f2fbf9", "#daefeb", "#bfe7dd", "#a1d7cb", "#82c9ba"]
)
OUTLINE = "#3e6b78"  # the two marginal densities
FIELD = "#bed7e5"  # the streamlines of the score, paler than the points
DIVIDER = "#d9e0e5"  # between the film frames
DENSITY_MAX = 0.8
DENSITY_NORM = PowerNorm(0.7, vmin=0.0, vmax=DENSITY_MAX)

# Layout in inches. The map and the film share one time axis: a film panel is centered under each
# major tick of the map, so the film is as wide as the map with its two profiles.
WIDTH, HEIGHT = 7.0, 7.0
MAP_LEFT, MAP_BOTTOM, MAP_WIDTH, MAP_HEIGHT = 1.0, 3.95, 5.25, 2.8
PROFILE_WIDTH = 0.5
ODE_BOTTOM, SDE_BOTTOM = 3.05, 2.2
FILM_WIDTH, FILM_HEIGHT = 1.0, 0.8
ROW_BOTTOM, ROW_WIDTH, ROW_HEIGHT = 0.4, 1.65, 1.2
ROW_LEFTS = (0.5, 2.8, 5.1)

GRID = np.linspace(-7.0, 7.0, 7001)  # the line, for quantiles and integrals
X_MAX = 4.0  # half the height of the map in data units
PLANE = (3.5, 2.8)  # half the width and height of a film panel in data units
FILM_TIMES = (1.0, 0.8, 0.6, 0.4, 0.2, 0.0)
SEED = 0


def noise_rate(t: float) -> float:
    """Return the rate beta(t) at which the diffusion adds noise."""
    return 0.1 + 52.0 * t**3


def signal(t: float) -> float:
    """Return the factor by which the data have shrunk at time t, exp(-0.5 int_0^t beta)."""
    return math.exp(-0.05 * t - 6.5 * t**4)


def normal_cdf(z: Array) -> Array:
    """Return the distribution function of the standard normal distribution at z."""
    return 0.5 * np.vectorize(math.erfc)(-z / math.sqrt(2.0))


class Mixture:
    """An isotropic Gaussian mixture under the diffusion, which keeps it a mixture."""

    def __init__(self, weights: Array, means: Array, widths: Array) -> None:
        """Store the weights (k,), means (k, dim) and standard deviations (k,) of the data."""
        self.weights, self.means, self.widths = weights, means, widths

    def variances(self, t: float) -> Array:
        """Return the component variances (k,) at time t: scaled data plus added noise."""
        return (signal(t) * self.widths) ** 2 + 1.0 - signal(t) ** 2

    def log_terms(self, x: Array, t: float) -> Array:
        """Return the log of each weighted component density (n, k) at points x (n, dim)."""
        variances = self.variances(t)
        squares = ((x[:, None, :] - signal(t) * self.means) ** 2).sum(axis=2)
        norms = np.log(self.weights) - 0.5 * x.shape[1] * np.log(2.0 * np.pi * variances)
        return norms - 0.5 * squares / variances

    def density(self, x: Array, t: float) -> Array:
        """Return the density (n,) at points x (n, dim)."""
        return np.exp(self.log_terms(x, t)).sum(axis=1)

    def posterior(self, x: Array, t: float) -> Array:
        """Return the probability of each component (n, k) given a state x (n, dim)."""
        logs = self.log_terms(x, t)
        terms = np.exp(logs - logs.max(axis=1, keepdims=True))
        return terms / terms.sum(axis=1, keepdims=True)

    def score(self, x: Array, t: float) -> Array:
        """Return the gradient of the log density (n, dim) at points x (n, dim)."""
        pull = self.posterior(x, t) / self.variances(t)
        return signal(t) * pull @ self.means - pull.sum(axis=1, keepdims=True) * x

    def flow(self, x: Array, t: float) -> Array:
        """Return the velocity of the probability flow toward the data at points x (n, dim)."""
        return 0.5 * noise_rate(t) * (x + self.score(x, t))

    def cdf(self, x: Array, t: float) -> Array:
        """Return the distribution function of a mixture on the line at points x (n,)."""
        z = (x[:, None] - signal(t) * self.means[:, 0]) / np.sqrt(self.variances(t))
        return normal_cdf(z) @ self.weights


def ode_step(model: Mixture, x: Array, t: float, h: float, *, heun: bool = True) -> Array:
    """Take one step of the probability flow from t to t - h with Heun's or Euler's method."""
    slope = model.flow(x, t)
    if heun:
        slope = 0.5 * (slope + model.flow(x + h * slope, t - h))
    return x + h * slope


def run_ode(model: Mixture, x: Array, steps: int) -> Array:
    """Return the states of the probability flow from t = 1 to 0, shape (steps + 1, n, dim)."""
    states = [x]
    for k in range(steps, 0, -1):
        states.append(ode_step(model, states[-1], k / steps, 1.0 / steps))
    return np.array(states)


def run_sde(model: Mixture, x: Array, steps: int, rng: np.random.Generator) -> Array:
    """Return the Euler-Maruyama states of the reverse SDE from t = 1 to 0, as ``run_ode``."""
    states, h = [x], 1.0 / steps
    for k in range(steps, 0, -1):
        rate = noise_rate(k * h)
        drift = rate * (0.5 * x + model.score(x, k * h))
        x = x + h * drift + math.sqrt(rate * h) * rng.standard_normal(x.shape)
        states.append(x)
    return np.array(states)


def ode_error(model: Mixture, steps: int, *, heun: bool) -> float:
    """Return the Wasserstein-1 distance of an ODE sampler from the data density.

    Every step keeps the order of points on the line, so the distribution function of the sampler
    on a grid is that of the noise at the points from which the steps lead to the grid.
    """
    origins = GRID
    for k in range(1, steps + 1):  # undo the steps, the last one first
        landing = ode_step(model, GRID[:, None], k / steps, 1.0 / steps, heun=heun)[:, 0]
        origins = np.interp(origins, landing, GRID)
    return float(np.trapezoid(np.abs(normal_cdf(origins) - model.cdf(GRID, 0.0)), GRID))


def sde_error(model: Mixture, steps: int) -> float:
    """Return the Wasserstein-1 distance of the SDE sampler from the data density.

    The density of the Euler-Maruyama chain is propagated on a grid through its Gaussian steps,
    so the error has no sampling noise.
    """
    x, h = np.linspace(-7.0, 7.0, 1401), 1.0 / steps
    dx = x[1] - x[0]
    mass = np.exp(-0.5 * x**2) / math.sqrt(2.0 * math.pi) * dx
    for k in range(steps, 0, -1):
        rate = noise_rate(k * h)
        drift = rate * (0.5 * x + model.score(x[:, None], k * h)[:, 0])
        centers, spread = (x + h * drift - x[0]) / dx, math.sqrt(rate * h) / dx
        reach = math.ceil(7.0 * spread)  # beyond lies a fraction of 3e-12 of the kernel
        targets = np.rint(centers).astype(int)[:, None] + np.arange(-reach, reach + 1)
        kernel = np.exp(-0.5 * ((targets - centers[:, None]) / spread) ** 2)
        kernel *= mass[:, None] / (math.sqrt(2.0 * math.pi) * spread)
        inside = (targets >= 0) & (targets < x.size)
        mass = np.bincount(targets[inside], kernel[inside], minlength=x.size)
    return float(np.abs(np.cumsum(mass - model.density(x[:, None], 0.0) * dx)).sum() * dx)


def information(model: Mixture, x: Array, t: float, outcomes: int) -> float:
    """Return the mutual information of state and outcome, in percent of the outcome entropy.

    The integral over the states at time t is a sum over the uniform grid x (n, dim). An outcome is
    a run of consecutive components, and all runs have the same length.
    """
    density = model.density(x, t)
    weights = density / density.sum()
    posterior = model.posterior(x, t).reshape(len(x), outcomes, -1).sum(axis=2)
    prior = weights @ posterior
    logs = np.log(np.maximum(posterior, 1e-300))
    return float(100.0 - 100.0 * weights @ (posterior * logs).sum(axis=1) / (prior @ np.log(prior)))


def spiral() -> Mixture:
    """Return a two-arm spiral of standard deviation 1.3; the first 36 components are one arm."""
    s = np.linspace(0.0, 1.0, 36)
    angle = np.pi * (0.35 + 2.6 * s**0.75)
    radius = 0.28 + s**0.9
    arm = radius[:, None] * np.stack([np.cos(angle), np.sin(angle)], axis=1)
    weights = np.tile(np.gradient(angle) * radius, 2)  # about uniform along the arm
    weights /= weights.sum()
    means, widths = np.vstack([arm, -arm]), np.tile(0.035 + 0.05 * s, 2)
    scale = 1.3 / np.sqrt(weights @ (widths**2 + (means**2).mean(axis=1)))
    return Mixture(weights, scale * means, scale * widths)


# Both data sets spread wider than the noise, so they fan out from it. Their mean is zero (nearly,
# on the line), which leaves almost no trace of the data in the density at t = 1.
LINE = Mixture(
    weights=np.array([0.25, 0.20, 0.17, 0.15, 0.23]),
    means=np.array([[-2.75], [-1.50], [0.65], [1.55], [2.80]]),
    widths=np.array([0.14, 0.11, 0.09, 0.08, 0.13]),
)
SPIRAL = spiral()


def draw_map(fig: Figure, sde_paths: Array) -> None:
    """Draw the density over time with the paths of both samplers."""
    ax = mpp.add_axes_inches(fig, MAP_LEFT, MAP_BOTTOM, MAP_WIDTH, MAP_HEIGHT)
    x = np.linspace(-X_MAX, X_MAX, 420)
    density = [LINE.density(x[:, None], t) for t in np.linspace(1.0, 0.0, 315)]
    # A cell is 10 by 4 pixels at 600 dpi, too small to see in print.
    extent = (1.0, 0.0, -X_MAX, X_MAX)
    ax.imshow(np.transpose(density), DENSITY_MAP, DENSITY_NORM, extent=extent, origin="lower")
    times = np.linspace(1.0, 0.0, len(sde_paths))
    lines = [np.column_stack([times, path]) for path in sde_paths.T]
    sde = ax.add_collection(LineCollection(lines, colors=SDE.edge, linewidths=0.55))
    starts = np.interp((np.arange(7) + 0.5) / 7, normal_cdf(GRID), GRID)
    paths = run_ode(LINE, starts[:, None], 200)[:, :, 0]
    # A narrow white edge separates the smooth paths from the many crossings.
    casing = [Stroke(linewidth=2.2, foreground="white"), Normal()]
    times = np.linspace(1.0, 0.0, len(paths))
    ode = ax.plot(times, paths, color=ODE.edge, linewidth=1.2, path_effects=casing)
    ax.set(xlim=(1.0, 0.0), ylim=(-X_MAX, X_MAX), aspect="auto")
    ax.xaxis.set_major_locator(MultipleLocator(0.2))
    ax.tick_params(labelbottom=False)  # the film below carries the labels
    ax.yaxis.set_visible(False)
    ax.spines["left"].set_visible(False)
    labels = ["Probability flow ODE (smooth)", "Reverse SDE (jagged)"]
    corner = MAP_LEFT + 0.05, MAP_BOTTOM + MAP_HEIGHT - 0.05
    mpp.legend_inches(
        ax,
        *corner,
        handles=[ode[0], sde],
        labels=labels,
        labelcolor=[ODE.edge, SDE.edge],
        handlelength=1.6,
    )


def draw_profile(fig: Figure, t: float) -> None:
    """Draw the density at one end of time beside the map, filled with the colors of the map."""
    left = MAP_LEFT - PROFILE_WIDTH if t else MAP_LEFT + MAP_WIDTH
    ax = mpp.add_axes_inches(fig, left, MAP_BOTTOM, PROFILE_WIDTH, MAP_HEIGHT)
    x = np.linspace(-X_MAX, X_MAX, 1201)
    levels, extent = np.linspace(0.0, DENSITY_MAX, 256), (0.0, DENSITY_MAX, -X_MAX, X_MAX)
    ramp = ax.imshow(levels[None], DENSITY_MAP, DENSITY_NORM, extent=extent, aspect="auto")
    density = LINE.density(x[:, None], t)
    (outline,) = ax.fill(density, x, facecolor="none", edgecolor=OUTLINE, linewidth=0.9)
    ramp.set_clip_path(outline)
    ax.set(xlim=(DENSITY_MAX, 0.0) if t else (0.0, DENSITY_MAX), ylim=(-X_MAX, X_MAX))
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    if t:
        ax.set(title="Noise $p_1$", ylabel="$x$")
        return
    ax.set_title("Data $p_0$")
    ax.yaxis.set_visible(False)
    ax.spines["left"].set_visible(False)
    # The scale bar of both profiles, in the gap between two modes.
    ax.plot([0.2, 0.6], [-0.55, -0.55], color="black", linewidth=1.2, solid_capstyle="butt")
    ax.text(0.4, -0.45, "Density\n0.4", ha="center", va="bottom")


def draw_film(fig: Figure, name: str, pair: mpp.ColorPair, bottom: float, states: Array) -> None:
    """Draw the samples of the spiral at the film times in one row, for one sampler."""
    x, y = np.linspace(-PLANE[0], PLANE[0], 181), np.linspace(-PLANE[1], PLANE[1], 145)
    nodes = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
    angles = 2.0 * np.pi * (np.arange(18) + 0.5) / 18
    ring = 0.95 * np.stack([PLANE[0] * np.cos(angles), PLANE[1] * np.sin(angles)], axis=1)
    in_first = SPIRAL.posterior(states[-1], 0.0)[:, :36].sum(axis=1) > 0.5
    # Similar marker areas, with a second cue for the arms in a grayscale print (C6).
    arms = (ARM_A.fill, in_first, "s", 1.2), (ARM_B.fill, ~in_first, "o", 1.35)
    for t in FILM_TIMES:
        left = MAP_LEFT + (1.0 - t) * MAP_WIDTH - FILM_WIDTH / 2
        ax = mpp.add_axes_inches(fig, left, bottom, FILM_WIDTH, FILM_HEIGHT)
        ax.set_facecolor("white")
        # Rasterize the field and all particle batches together. Keep the sampler names,
        # time ticks and shared axis label above that layer in the PDF and SVG (L11).
        ax.set_rasterization_zorder(4.0)
        ax.xaxis.set_zorder(5)
        ax.yaxis.set_zorder(5)
        if name == "ODE":  # the flow follows the score; the SDE row would repeat it
            u, v = SPIRAL.score(nodes, t).T.reshape(2, y.size, x.size)
            ax.streamplot(x, y, u, v, color=FIELD, linewidth=0.4, arrowsize=0.3, start_points=ring)
        points = states[round((1.0 - t) * (len(states) - 1))]
        # Ten batches of each arm in turns, so that neither arm hides the other.
        for k, (color, arm, marker, size) in product(range(10), arms):
            dots = points[arm][k::10].T
            ax.plot(*dots, marker, mfc=color, mew=0.0, ms=size, zorder=3)
        ax.set(xlim=(x[0], x[-1]), ylim=(y[0], y[-1]), xticks=[], yticks=[])
        ax.spines[:].set_visible(False)
        if t == FILM_TIMES[0]:
            ax.set_ylabel(name, color=pair.edge)
        if name == "SDE":  # the time axis of the map and the film, its label under their center
            ax.set_xticks([0.0], [f"{t:.1f}"])
            center = (MAP_LEFT + MAP_WIDTH / 2 - left) / FILM_WIDTH
            ax.set_xlabel("Diffusion time $t$" if t == 0.6 else "", x=center)


def separate_frames(fig: Figure) -> None:
    """Place light dividers in the gaps between the white snapshots, in inches."""
    centers = MAP_LEFT + (1.0 - np.array(FILM_TIMES)) * MAP_WIDTH
    halfway = (ODE_BOTTOM + SDE_BOTTOM + FILM_HEIGHT) / 2
    dividers = [
        [(x, SDE_BOTTOM), (x, ODE_BOTTOM + FILM_HEIGHT)] for x in (centers[:-1] + centers[1:]) / 2
    ]
    ends = centers[0] - FILM_WIDTH / 2, centers[-1] + FILM_WIDTH / 2
    dividers.append([(x, halfway) for x in ends])
    lines = LineCollection(dividers, colors=DIVIDER, linewidths=0.6, transform=fig.dpi_scale_trans)
    fig.add_artist(lines)


def draw_information(fig: Figure) -> None:
    """Draw how much of the outcome the state at each time reveals under both samplers."""
    ax = mpp.add_axes_inches(fig, ROW_LEFTS[0], ROW_BOTTOM, ROW_WIDTH, ROW_HEIGHT)
    times, axis = np.linspace(1.0, 0.0, 101), np.linspace(-5.0, 5.0, 101)
    plane = np.stack(np.meshgrid(axis, axis), axis=-1).reshape(-1, 2)
    modes = [information(LINE, GRID[::10, None], t, 5) for t in times]
    arms = [information(SPIRAL, plane, t, 2) for t in times]
    ax.plot(times, modes, color=SDE.edge, linewidth=1.8)
    ax.plot(times, arms, color=SDE.edge, linewidth=1.8, linestyle=mpp.SECONDARY_LINESTYLE)
    # Any point of an ODE path fixes its end.
    ax.axhline(100.0, color=ODE.edge, linewidth=1.8, clip_on=False, solid_capstyle="butt")
    mpp.auto_ticks(ax, left=1.0, right=0.0, bottom=0.0, top=100.0)
    ax.set(xlabel="Diffusion time $t$", ylabel="Outcome information (%)")
    ax.text(0.95, 94.0, "ODE", color=ODE.edge, va="top")
    ax.text(0.68, 50.0, "SDE,\nmode", color=SDE.edge, ha="center", va="center")
    ax.text(0.1, 40.0, "SDE,\narm", color=SDE.edge, ha="center", va="center")


def draw_transport(fig: Figure, start: Array, end: Array) -> None:
    """Draw the end of each path against its start: a map for the ODE, a cloud for the SDE."""
    ax = mpp.add_axes_inches(fig, ROW_LEFTS[1], ROW_BOTTOM, ROW_WIDTH, ROW_HEIGHT)
    ax.plot(
        start, end, "o", mfc=SDE.edge, mew=0.0, ms=1.6, alpha=mpp.SCATTER_ALPHA, rasterized=True
    )
    # The flow keeps the order of the points, so it maps each quantile to the same quantile.
    ends = np.interp(normal_cdf(GRID), LINE.cdf(GRID, 0.0), GRID)
    ax.plot(GRID, ends, color=ODE.edge, linewidth=1.8)
    mpp.auto_ticks(ax, left=-4.0, right=4.0, bottom=-4.0, top=4.0)
    ax.set(xlabel="Noise $x_1$", ylabel="Sample $x_0$")
    ax.text(-3.4, -0.4, "SDE", color=SDE.edge, va="center")
    ax.text(0.1, -0.4, "ODE", color=ODE.edge, va="center")


def draw_convergence(fig: Figure) -> None:
    """Draw the error of each sampler against its number of score evaluations."""
    ax = mpp.add_axes_inches(fig, ROW_LEFTS[2], ROW_BOTTOM, ROW_WIDTH, ROW_HEIGHT)
    counts = np.array([32, 64, 128, 256, 512])
    heun = [ode_error(LINE, n // 2, heun=True) for n in counts]  # two evaluations a step
    euler = [ode_error(LINE, n, heun=False) for n in counts]
    maruyama = [sde_error(LINE, n) for n in counts]
    series = (
        ("ODE Euler", euler, ODE, "white", "s", (120.0, 1.8e-2)),
        ("SDE", maruyama, SDE, SDE.fill, "o", (200.0, 2.9e-4)),
        ("ODE Heun", heun, ODE, ODE.fill, "s", (36.0, 6e-5)),
    )
    for name, errors, pair, face, marker, label in series:
        slope, offset = np.polyfit(np.log(counts), np.log(errors), 1)
        ax.plot(counts, np.exp(offset) * counts**slope, color=pair.edge, linewidth=1.4)
        # Markers on a limit are drawn whole, over the axis line.
        (dots,) = ax.plot(counts, errors, marker, mfc=face, mec=pair.edge, mew=0.8, ms=3.7)
        dots.set(clip_on=False, zorder=3)
        ax.text(*label, f"{name}, $n^{{{slope:.1f}}}$", color=pair.edge)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set(xlim=(32, 512), ylim=(1e-5, 1e-1))
    ax.set_xticks(counts, [str(n) for n in counts])
    ax.set(xlabel="Score evaluations $n$", ylabel="Wasserstein error $W_1$")


def main() -> None:
    """Sample both models, draw the panels, check the figure and save it."""
    require_arial()
    plt.style.use(PERSONAL)
    if problems := mpp.check_palette({"ode": ODE, "sde": SDE, "arm_a": ARM_A, "arm_b": ARM_B}):
        raise SystemExit("\n".join(problems))
    rng = np.random.default_rng(SEED)
    line_paths = run_sde(LINE, rng.standard_normal((800, 1)), 900, rng)[:, :, 0]
    line_paths = line_paths[:, np.argsort(line_paths[-1])]
    noise = rng.standard_normal((1000, 2))
    ode_states, sde_states = run_ode(SPIRAL, noise, 100), run_sde(SPIRAL, noise, 500, rng)

    fig = plt.figure(figsize=(WIDTH, HEIGHT))
    draw_map(fig, line_paths[::6, 40::80])  # paths that end at evenly spaced quantiles
    draw_profile(fig, 1.0)
    draw_profile(fig, 0.0)
    draw_film(fig, "ODE", ODE, ODE_BOTTOM, ode_states)
    draw_film(fig, "SDE", SDE, SDE_BOTTOM, sde_states)
    separate_frames(fig)
    draw_information(fig)
    draw_transport(fig, line_paths[0], line_paths[-1])
    draw_convergence(fig)
    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_diffusion")


if __name__ == "__main__":
    main()
