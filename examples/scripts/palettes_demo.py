"""Demonstrate mplplots color palettes with the Personal style."""

from collections.abc import Mapping, Sequence

import matplotlib.pyplot as plt
import numpy as np
from _common import PERSONAL, SHOWCASE_PAIRS, pastel_edge, require_arial, save
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.ticker import NullLocator

import mplplots as mpp
import mplplots.palettes as palettes
from mplplots.palettes import (
    BLUES,
    CUSTOM,
    GREENS,
    GREYS,
    ORANGES,
    PURPLES,
    REDS,
    get_colors,
)
from mplplots.utils import add_axes_inches, auto_ticks, legend_inches, suptitle_inches

require_arial()
plt.style.use(PERSONAL)


def color_pairs() -> Figure:
    """Compare the same six pairs as opaque swatches, bands, points and bars."""
    if problems := mpp.check_palette(SHOWCASE_PAIRS):
        raise ValueError("\n".join(problems))

    fig = plt.figure(figsize=(7, 2.8))
    ax = add_axes_inches(fig, 0.05, 0.05, 6.9, 2.7)
    ax.set(xlim=(0, 6.9), ylim=(0, 2.7))  # coordinates in inches
    ax.set_axis_off()
    ax.text(0.05, 2.55, "Hue", va="center")
    headings = {1.2: "Fill", 2.25: "Edge", 3.65: "Line and band", 5.1: "Points", 6.3: "Bars"}
    for center, heading in headings.items():
        ax.text(center, 2.55, heading, ha="center", va="center")

    # Keep the marks identical across rows so only the color changes.
    t = np.linspace(0, 1, 65)
    curve = 0.07 * np.sin(2 * np.pi * (t - 0.34))
    band = 0.055 + 0.025 * np.sin(np.pi * t)
    offsets = np.array([-0.02, 0.06, 0.01, -0.06, 0.02, 0.065, 0.01])
    for row, (name, pair) in enumerate(SHOWCASE_PAIRS.items()):
        y = 2.2 - 0.4 * row
        ax.text(0.05, y, name, va="center")
        ax.add_patch(Rectangle((0.75, y - 0.14), 0.9, 0.28, facecolor=pair.fill, edgecolor="none"))
        ax.text(1.2, y, pair.fill, ha="center", va="center")
        ax.text(2.25, y, pair.edge, ha="center", va="center")
        ax.plot([1.85, 2.65], [y - 0.1] * 2, color=pair.edge, linewidth=1.6)
        mpp.plot_mean_sem(ax, 3 + 1.3 * t, y + curve, band, fill=pair.fill, edge=pair.edge)
        ax.scatter(
            5.1 + 0.135 * np.arange(-3, 4),
            y + offsets,
            s=22,
            linewidths=0.5,
            facecolor=pair.fill,
            edgecolor=pair.edge,
            alpha=mpp.SCATTER_ALPHA,
        )
        ax.bar(
            [6, 6.2, 6.4, 6.6],
            [0.09, 0.18, 0.14, 0.24],
            width=0.15,
            bottom=y - 0.12,
            facecolor=pair.fill,
            edgecolor=pair.edge,
            linewidth=0.6,
        )
    return fig


sample = color_pairs()
mpp.assert_figure(sample, warnings_as_errors=True)
save(sample, "color_pairs")


def swatches(
    fig: Figure,
    rows: Mapping[str, Sequence[str]],
    left: float,
    bottom: float,
    cell: tuple[float, float],
    gap: float,
) -> None:
    """Draw one labeled row of color swatches per palette, top to bottom.

    Args:
        fig: The figure to draw on.
        rows: Palette name -> colors, in the order the rows are drawn from the top.
        left: Distance from the figure's left edge to the swatches, in inches.
        bottom: Distance from the figure's bottom edge to the lowest row, in inches.
        cell: Width and height of one swatch, in inches.
        gap: Vertical space between rows, in inches.
    """
    cell_width, cell_height = cell
    for row, (name, colors) in enumerate(reversed(list(rows.items()))):
        ax = add_axes_inches(
            fig, left, bottom + row * (cell_height + gap), len(colors) * cell_width, cell_height
        )
        for i, c in enumerate(colors):
            ax.barh(0, 1, left=i, height=1, color=c, edgecolor="none")
        ax.set_xlim(0, len(colors))
        ax.set_ylim(-0.5, 0.5)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_ylabel(name, rotation=0, ha="right", va="center")
        ax.set_frame_on(False)


# ---------------------------------------------------------------------------
# 1. Offset waves using the CUSTOM palette
# ---------------------------------------------------------------------------
x = np.linspace(0, 10, 300)
fig = plt.figure(figsize=(4.5, 3))
ax = add_axes_inches(fig, 0.55, 0.4, 3.8, 2.25)
# Taper each wave to its labeled baseline at both ends. Draw from the back to the front.
envelope = np.sin(np.pi * x / 10) ** 2
for i, fill in enumerate(CUSTOM):
    baseline = len(CUSTOM) - 1 - i
    wave = baseline + 2.9 * envelope * (0.55 + 0.45 * np.cos(1.6 * x - 0.55 * i))
    ax.fill_between(x, baseline, wave, color=fill, linewidth=0, zorder=i + 1)
    ax.plot(x, wave, color=pastel_edge(fill), linewidth=0.8, zorder=i + 1)
auto_ticks(ax, left=0, right=10, bottom=0, top=13.5)
ax.set_yticks(range(len(CUSTOM)), [str(i) for i in reversed(range(len(CUSTOM)))])
ax.yaxis.set_minor_locator(NullLocator())
ax.tick_params(axis="y", length=0)
ax.spines.left.set_visible(False)
ax.set(xlabel="Position", ylabel="Color index", title="CUSTOM")
save(fig, "custom_multiline")

# ---------------------------------------------------------------------------
# 2. Colormap-derived family swatches
# ---------------------------------------------------------------------------
families = {
    "BLUES": BLUES,
    "GREENS": GREENS,
    "REDS": REDS,
    "PURPLES": PURPLES,
    "ORANGES": ORANGES,
    "GREYS": GREYS,
}
fig = plt.figure(figsize=(4, 2.2))
swatches(fig, families, left=0.75, bottom=0.1, cell=(0.4, 0.2), gap=0.1)
suptitle_inches(fig, "Colormap-derived families")
save(fig, "color_families")

# ---------------------------------------------------------------------------
# 3. get_colors() with different colormaps
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(6, 1.8))
for i, cmap_name in enumerate(["coolwarm", "viridis", "YlGnBu"]):
    ax = add_axes_inches(fig, 0.4 + i * 2, 0.2, 1.5, 1.25)
    colors = get_colors(cmap_name, 6, 0.15, 0.85)
    ax.bar(range(len(colors)), [3 + i * 0.5 for i in range(len(colors))], color=colors)
    ax.set_title(f'get_colors("{cmap_name}", 6)')
    auto_ticks(ax, left=-0.6, right=5.6, bottom=0)  # before the x ticks are removed
    ax.set_xticks([])
save(fig, "get_colors_demo")

# ---------------------------------------------------------------------------
# 4. Full catalog: all 25 custom-style palettes as swatches
# ---------------------------------------------------------------------------
ALL_NAMES = [
    "CUSTOM",
    "PASTEL",
    "WARM",
    "COOL",
    "EARTH",
    "OCEAN",
    "ROSE",
    "FOREST",
    "LAVENDER",
    "SUNSET",
    "COASTAL",
    "SPRING",
    "SUMMER",
    "AUTUMN",
    "WINTER",
    "DAWN",
    "DUSK",
    "CANDY",
    "SMOKE",
    "VINTAGE",
    "NORDIC",
    "MEADOW",
    "CORAL",
    "TROPICAL",
    "POWDER",
]

fig = plt.figure(figsize=(4.25, 5.5))
swatches(
    fig,
    {name: getattr(palettes, name) for name in ALL_NAMES},
    left=0.75,
    bottom=0.1,
    cell=(0.3, 0.15),
    gap=0.05,
)
suptitle_inches(fig, "All 25 custom-style palettes")
save(fig, "all_palettes")

# ---------------------------------------------------------------------------
# 5. Scatter plot: comparing three palette styles
# ---------------------------------------------------------------------------
rng = np.random.default_rng(42)
# Hold the points and their order fixed so that only the colors change.
points = [(rng.normal(j, 0.3, 20), rng.normal(j * 0.5, 0.4, 20)) for j in range(11)]
fig = plt.figure(figsize=(5.5, 1.7))
for i, name in enumerate(["OCEAN", "ROSE", "FOREST"]):
    ax = add_axes_inches(fig, 0.25 + i * 1.75, 0.1, 1.5, 1.25)
    pal = getattr(palettes, name)
    for (xs, ys), fill in zip(points, pal, strict=True):
        ax.scatter(
            xs, ys, color=fill, s=13, alpha=0.7, edgecolors=pastel_edge(fill), linewidths=0.4
        )
    ax.set_title(name)
    ax.set_xticks([])
    ax.set_yticks([])
save(fig, "scatter_comparison")

# ---------------------------------------------------------------------------
# 6. Area chart with SPRING palette
# ---------------------------------------------------------------------------
x = np.linspace(0, 5, 100)
fig = plt.figure(figsize=(4.5, 2.75))
ax = add_axes_inches(fig, 0.55, 0.4, 3, 2)
layers = [np.abs(np.sin(x + i * 0.5)) * (1 + 0.3 * i) for i in range(6)]
bands = ax.stackplot(x, *layers, colors=palettes.SPRING[:6], edgecolor="white", linewidth=0.7)
auto_ticks(ax, left=0, right=5, bottom=0, top=10)
ax.set(xlabel="Time (s)", ylabel="Amplitude (a.u.)", title="SPRING")
# Read the key and the stack in the same order, from top to bottom.
labels = [f"Layer {i}" for i in reversed(range(len(layers)))]
legend_inches(ax, 3.65, 2.4, handles=bands[::-1], labels=labels)
save(fig, "spring_area")

# ---------------------------------------------------------------------------
# 7. Pie chart with CANDY palette
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(2.5, 2.5))
ax = add_axes_inches(fig, 0.1, 0.1, 2.3, 2.3)
sizes = [22, 18, 15, 13, 10, 8, 7, 4, 2, 1]
ax.pie(
    sizes,
    colors=palettes.CANDY[:10],
    startangle=5.4,  # center the two smallest wedges (3% together) on the right
    labels=[f"{size}%" for size in sizes],
    labeldistance=1.18,
    textprops={"ha": "center"},
    wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 1},
)
ax.text(0, 0, "CANDY", ha="center", va="center")
save(fig, "candy_pie")

# ---------------------------------------------------------------------------
# 8. Horizontal bar chart with DUSK palette
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(3.5, 3))
ax = add_axes_inches(fig, 0.6, 0.4, 2.6, 2.25)
dusk = palettes.DUSK
categories = [f"Item {chr(65 + i)}" for i in range(11)]
values = [45, 38, 35, 30, 28, 24, 20, 18, 14, 10, 6]
bars = ax.barh(categories, values, color=dusk, edgecolor="white", linewidth=0.6)
ax.bar_label(bars, padding=3)
ax.set_title("DUSK")
ax.invert_yaxis()
auto_ticks(ax, left=0)
ax.yaxis.set_minor_locator(NullLocator())
save(fig, "dusk_hbar")

print("All palette examples saved to examples/assets/")
