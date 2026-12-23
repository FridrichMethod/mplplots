"""Demonstrate the Personal style and the figure toolkit: the Personal gallery.

Every figure takes its colors from a small demo palette of ``ColorPair`` roles, is laid out in
round inches with ``grid_inches`` or ``add_axes_inches``, sets its ticks with ``auto_ticks``, and
passes ``assert_figure`` before it is saved. The data are seeded random numbers, so a rerun
writes the same files.
"""

import itertools
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from _common import BLUE, CORAL, PERSONAL, require_arial, save
from matplotlib.patches import Patch
from matplotlib.ticker import NullLocator
from numpy.typing import NDArray

import mplplots as mpp

require_arial()
plt.style.use(PERSONAL)

# A project keeps one palette module of fill and edge pairs (C1); these roles stand in for it.
REFERENCE = mpp.ColorPair(fill="#cccccc", edge="#7a7a7a")
TREATED = mpp.ColorPair(fill="#c7e9c0", edge="#4f9d58")
CONTROL = mpp.ColorPair(fill="#c6dbef", edge="#3182bd")
VARIANT = mpp.ColorPair(fill="#c7c5dc", edge="#634895")
PALETTE = {"reference": REFERENCE, "treated": TREATED, "control": CONTROL, "variant": VARIANT}

if problems := mpp.check_palette(PALETTE):
    raise SystemExit("The demo palette breaks the palette rules:\n" + "\n".join(problems))

# Line widths for curves that share a panel (L4).
CURVE_WIDTH = 1.2
FIT_WIDTH = 1.4
# Bar borders and error bars set their widths explicitly (L8).
BAR_EDGE_WIDTH = 1.0
ERROR_BAR_WIDTH = 0.8
# The scatter recipe (L7).
DOTS: dict[str, Any] = {"s": 22, "linewidths": 0.5, "alpha": mpp.SCATTER_ALPHA}


# The 0.975 quantiles of Student's t with n - 1 degrees of freedom, t(0.975, n - 1), for n = 2
# to 20 replicates: the half-width of a two-sided 95% interval in SEM, as
# scipy.stats.t.ppf(0.975, n - 1) gives them.
T_975 = (
    12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
    2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093,
)  # fmt: skip


def t_interval(values: NDArray[np.float64]) -> tuple[float, float]:
    """Return the 95% t interval of the mean of independent replicates (E3).

    Args:
        values: One value per independent replicate, 2 to 20 of them.

    Returns:
        The lower and upper ends of the interval, the mean -/+ t(0.975, n - 1) SEM.
    """
    n = values.size
    half_width = T_975[n - 2] * float(values.std(ddof=1)) / np.sqrt(n)
    mean = float(values.mean())
    return mean - half_width, mean + half_width


def permutation_p(first: NDArray[np.float64], second: NDArray[np.float64]) -> float:
    """Return the exact two-sided permutation p value for a difference in means.

    Args:
        first: The replicate values of one group.
        second: The replicate values of the other group.

    Returns:
        The fraction of all relabelings whose mean difference is at least the observed one.
    """
    pooled = np.concatenate([first, second])
    labels = np.array(list(itertools.combinations(range(pooled.size), first.size)))
    in_first = np.zeros((len(labels), pooled.size), dtype=bool)
    np.put_along_axis(in_first, labels, values=True, axis=1)
    sums = (in_first * pooled).sum(axis=1)
    differences = sums / first.size - (pooled.sum() - sums) / second.size
    observed = abs(first.mean() - second.mean())
    return float(np.mean(np.abs(differences) >= observed - 1e-12))


def holm(p_values: list[float]) -> list[float]:
    """Return Holm's multiplicity-corrected values for one family of comparisons (E5).

    Args:
        p_values: The uncorrected p values of the family.

    Returns:
        The corrected values, in the order of ``p_values``.
    """
    corrected = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(np.argsort(p_values)):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        corrected[index] = running
    return corrected


# ---------------------------------------------------------------------------
# 1. The comparison plot of the styles, in Personal
# ---------------------------------------------------------------------------
x = np.linspace(0, 10, 50)
fig = plt.figure(figsize=(3, 2.25))
ax = mpp.add_axes_inches(fig, 0.5, 0.4, 2.25, 1.5)
ax.plot(x, np.sin(x), color=BLUE.edge, linewidth=CURVE_WIDTH, label=r"$\sin(x)$")
ax.plot(x, np.cos(x), color=CORAL.edge, linewidth=CURVE_WIDTH, linestyle="--", label=r"$\cos(x)$")
mpp.auto_ticks(ax, left=0, right=10)
ax.set_title("Personal + auto_ticks")
ax.set_xlabel("$x$")
ax.set_ylabel("$y$")
mpp.legend_inches(ax, 2.75, 1.9, loc="upper right", ncols=2)
mpp.assert_figure(fig, warnings_as_errors=True)
save(fig, "personal_style")

# ---------------------------------------------------------------------------
# 2. A 2 by 2 grid with shared axes and one shared y label
# ---------------------------------------------------------------------------
rng = np.random.default_rng(1)
times = np.arange(5.0, 60.0, 10.0)  # sampled inside the axes, so no dot sits on a spine
fine_times = np.linspace(0.0, 60.0, 121)
# Titles need 0.35 in above each row; the right column shares the left column's y ticks.
fig, axes = mpp.grid_inches(
    2, 2, width=1.5, height=1.0, top=0.35, wspace=0.3, hspace=0.35, sharex=True, sharey=True
)
roles = [
    (REFERENCE, "Reference", 40.0),
    (CONTROL, "Control", 25.0),
    (TREATED, "Treated", 12.0),
    (VARIANT, "Variant", 6.0),
]
for ax, (pair, title, tau) in zip(axes, roles):
    for _ in range(3):  # three replicates per condition
        measured = 1.0 - np.exp(-times / tau) + rng.normal(0.0, 0.05, times.size)
        ax.scatter(times, measured, facecolor=pair.fill, edgecolor=pair.edge, **DOTS)
    model = 1.0 - np.exp(-fine_times / tau)  # the curve the replicates scatter around
    ax.plot(fine_times, model, color=pair.edge, linewidth=FIT_WIDTH, alpha=mpp.LINE_ALPHA)
    ax.set_title(title)
# The panels share their axes, so ticks set on one apply to all four.
mpp.auto_ticks(axes[0], left=0.0, right=60.0, bottom=0.0, top=1.2)
for ax in axes[2:]:
    ax.set_xlabel("Time (min)")
mpp.add_shared_ylabel(fig, axes, "Signal (a.u.)")
mpp.assert_figure(fig, warnings_as_errors=True)
save(fig, "personal_grid")

# ---------------------------------------------------------------------------
# 3. Mean +/- SEM profiles, a second state in one hue, and a threshold
# ---------------------------------------------------------------------------
rng = np.random.default_rng(2)
t = np.linspace(0.0, 10.0, 101)
profiles = {
    "Reference": 1.0 + 0.05 * np.sin(t),
    "Treated, rest": 1.0 + 0.4 * (1.0 - np.exp(-t / 2.0)),
    "Treated, stimulated": 1.0 + 1.0 * (1.0 - np.exp(-t / 1.5)),
}
summary: dict[str, tuple[NDArray[np.float64], NDArray[np.float64]]] = {}
for name, profile in profiles.items():  # six replicates per series, reduced to mean and SEM
    gain = rng.normal(1.0, 0.06, (6, 1))
    drift = 0.05 * np.sin(rng.uniform(0.3, 0.8, (6, 1)) * t + rng.uniform(0.0, 2 * np.pi, (6, 1)))
    series = profile * gain + drift
    summary[name] = (series.mean(axis=0), series.std(axis=0, ddof=1) / np.sqrt(6))
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5, right=1.4)
ax.axhline(1.75, label="Threshold", **mpp.REFERENCE_LINE)
mean, sem = summary["Treated, rest"]
mpp.plot_mean_sem(ax, t, mean, sem, fill=TREATED.fill, edge=TREATED.edge, label="Treated, rest")
mean, sem = summary["Treated, stimulated"]
mpp.plot_mean_sem(
    ax,
    t,
    mean,
    sem,
    fill=TREATED.fill,
    edge=TREATED.edge,
    linestyle=mpp.SECONDARY_LINESTYLE,  # the second state of the treated hue (C5)
    label="Treated, stimulated",
)
mean, sem = summary["Reference"]
mpp.plot_mean_sem(
    ax, t, mean, sem, fill=REFERENCE.fill, edge=REFERENCE.edge, label="Reference", zorder=5.0
)  # the reference on top (L6)
mpp.auto_ticks(ax, left=0.0, right=10.0, bottom=0.8, top=2.2)
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
# Label each curve at its endpoint so that the two solid lines read clearly in grayscale.
for line in ax.lines:
    ax.text(
        1.04,
        np.asarray(line.get_ydata())[-1],
        str(line.get_label()),
        transform=ax.get_yaxis_transform(),
        color=mpp.darken(line.get_color(), 0.15),
        va="center",
    )
mpp.assert_figure(fig, warnings_as_errors=True)
save(fig, "personal_mean_sem")

# ---------------------------------------------------------------------------
# 4. Two binned distributions with their legend proxies
# ---------------------------------------------------------------------------
rng = np.random.default_rng(3)
edges = np.linspace(0.0, 6.0, 31)  # a 0.2 bin grid shared by both series
samples = {"Reference": rng.normal(2.2, 0.65, 5000), "Treated": rng.normal(3.5, 0.75, 4000)}
fig, (ax,) = mpp.grid_inches(width=2.5, height=1.5)
proxies = []
# The reference is drawn on top of the series it overlaps (L6).
for sample, pair, zorder in zip(samples.values(), (REFERENCE, TREATED), (4.0, 2.0)):
    counts, _ = np.histogram(sample, edges)
    proxy = mpp.plot_distribution(
        ax, edges, counts, sample.size, fill=pair.fill, edge=pair.edge, zorder=zorder
    )
    if pair == TREATED:  # Match the dashes on the distribution and its legend key (C6, L8).
        ax.lines[-1].set_linestyle(mpp.SECONDARY_LINESTYLE)
        proxy.set_linestyle(mpp.SECONDARY_LINESTYLE)
    proxies.append(proxy)
mpp.legend_inches(ax, 3.1, 1.9, loc="upper right", handles=proxies, labels=list(samples))
mpp.auto_ticks(ax, left=0.0, right=6.0, bottom=0.0, top=12.0)
ax.set(xlabel="Distance (\u00c5)", ylabel="Percent of samples")
mpp.assert_figure(fig, warnings_as_errors=True)
save(fig, "personal_distribution")

# ---------------------------------------------------------------------------
# 5. Bars: fill and edge, a hollow second state, 95% CI and significance stars
# ---------------------------------------------------------------------------
rng = np.random.default_rng(4)
groups = {"Reference": REFERENCE, "Treated": TREATED, "Variant": VARIANT}
group_means = {"Reference": (1.0, 1.05), "Treated": (1.1, 1.9), "Variant": (0.9, 1.25)}
replicates = {
    (group, state): rng.normal(level, 0.15, 6)  # one value per independent replicate (E2)
    for group, levels in group_means.items()
    for state, level in zip(("Resting", "Stimulated"), levels)
}
intervals = {key: t_interval(values) for key, values in replicates.items()}
q_values = dict(
    zip(
        groups,
        holm([
            permutation_p(replicates[group, "Resting"], replicates[group, "Stimulated"])
            for group in groups
        ]),
    )
)

BAR_WIDTH = 0.36
fig, (ax,) = mpp.grid_inches(width=2.0, height=1.5, right=1.0)
# The individual replicates, as hollow dots (E4).
hollow: dict[str, Any] = {"s": 10, "facecolor": "white", "linewidths": 0.5, "zorder": 3}
for position, (group, pair) in enumerate(groups.items()):
    tops = []
    for offset, state, face in ((-0.2, "Resting", pair.fill), (0.2, "Stimulated", "none")):
        values = replicates[group, state]
        low, high = intervals[group, state]
        ax.bar(
            position + offset,
            values.mean(),
            BAR_WIDTH,
            facecolor=face,
            edgecolor=pair.edge,
            linewidth=BAR_EDGE_WIDTH,
        )
        ax.errorbar(
            position + offset,
            values.mean(),
            yerr=[[values.mean() - low], [high - values.mean()]],
            fmt="none",
            ecolor="black",
            elinewidth=ERROR_BAR_WIDTH,
            capthick=ERROR_BAR_WIDTH,
        )
        ax.scatter(np.full(values.size, position + offset), values, edgecolor=pair.edge, **hollow)
        tops.append(max(high, values.max()))
    bracket = max(tops) + 0.15
    ax.plot(
        [position - 0.2, position - 0.2, position + 0.2, position + 0.2],
        [bracket, bracket + 0.05, bracket + 0.05, bracket],
        color="black",
        linewidth=ERROR_BAR_WIDTH,
    )
    stars = mpp.significance_stars(q_values[group])
    ax.text(position, bracket + 0.05, stars, ha="center", va="bottom")
mpp.auto_ticks(ax, bottom=0.0, top=3.0)
# Set the group labels after auto_ticks, which replaces the major tick locators.
ax.set_xticks(range(len(groups)), list(groups))
ax.xaxis.set_minor_locator(NullLocator())  # a categorical axis has no minor ticks (L2)
ax.set(xlim=(-0.6, len(groups) - 0.4), ylabel="Activity (a.u.)")
# The state legend copies the reference bars' face, edge and edge width (L8).
states = [
    Patch(facecolor=REFERENCE.fill, edgecolor=REFERENCE.edge, linewidth=BAR_EDGE_WIDTH),
    Patch(facecolor="none", edgecolor=REFERENCE.edge, linewidth=BAR_EDGE_WIDTH),
]
mpp.legend_inches(ax, 2.7, 1.9, handles=states, labels=["Resting", "Stimulated"])
mpp.assert_figure(fig, warnings_as_errors=True)
save(fig, "personal_bars")

print("All Personal examples saved to examples/assets/")
