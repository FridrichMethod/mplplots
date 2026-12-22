"""The banner of the README: the showcase figures as tiles on one dark canvas.

The script draws no data. It reads the PNG that each showcase script wrote, scales it down and
places it on a white card: three large cards in the top row and four smaller ones in each row
below. Run it after the showcase scripts, and again whenever one of their figures changes.

The canvas is laid out in inches like every other example, on the 0.05 in grid. It is saved as a
PNG alone and at 160 dpi, not through ``save`` of ``_common``: a collage of raster images has no
vector form, and the README shows it about 850 pixels wide. The corners outside the dark panel
are transparent, so the banner sits on a light and on a dark page alike.
"""

import matplotlib.pyplot as plt
import numpy as np
from _common import OUT
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from numpy.typing import NDArray

import mplplots as mpp

# The figures row by row from the top. The two dark ones stand in opposite corners.
ROWS = (
    ("graphene", "contacts", "patterns"),
    ("genome", "landscape", "spectra", "cells"),
    ("diffusion", "neurons", "evolution", "seedlings"),
)
MARGIN = 0.2  # from the edge of the canvas to the cards, in inches
GAP = 0.2  # between two cards
INSET = 0.05  # from the edge of a card to its image, so the rounded corners cut nothing off
WIDTH = 10.4
CARD_RADIUS = 0.1
PANEL_RADIUS = 0.2
PANEL_COLOR = "#0d1117"
DPI = 160
REDUCE = 3  # the factor of the block average that comes before Matplotlib's resampling


def card_size(count: int) -> float:
    """Return the side of each of ``count`` square cards that fill one row, in inches."""
    return (WIDTH - 2 * MARGIN - (count - 1) * GAP) / count


def rounded_box(
    left: float, bottom: float, size: tuple[float, float], radius: float
) -> FancyBboxPatch:
    """Return a box with rounded corners, given in inches from the lower left of the canvas."""
    width, height = size
    return FancyBboxPatch(
        (left + radius, bottom + radius),
        width - 2 * radius,
        height - 2 * radius,
        boxstyle=f"round,pad={radius}",
        linewidth=0,
    )


def read_tile(name: str) -> NDArray[np.uint8]:
    """Return the figure ``showcase_<name>`` as a square RGB image, a third as large.

    A figure that is less than 7 in tall is centered on white, the color of its own margins.
    """
    image = plt.imread(OUT / f"showcase_{name}.png")[..., :3]
    height, width = image.shape[:2]
    small = image.reshape(height // REDUCE, REDUCE, width // REDUCE, REDUCE, 3).mean(axis=(1, 3))
    side = max(small.shape[:2])
    tile = np.ones((side, side, 3), dtype=small.dtype)
    top, left = (side - small.shape[0]) // 2, (side - small.shape[1]) // 2
    tile[top : top + small.shape[0], left : left + small.shape[1]] = small
    return np.round(255 * tile).astype(np.uint8)


def draw_banner() -> Figure:
    """Draw the dark panel, the cards and the figures on them."""
    sizes = [card_size(len(row)) for row in ROWS]
    height = 2 * MARGIN + sum(sizes) + (len(ROWS) - 1) * GAP
    fig = plt.figure(figsize=(WIDTH, height), facecolor="none")
    panel = rounded_box(0, 0, (WIDTH, height), PANEL_RADIUS)
    panel.set(facecolor=PANEL_COLOR, transform=fig.dpi_scale_trans, zorder=-2)
    fig.add_artist(panel)

    top = height - MARGIN
    for row, size in zip(ROWS, sizes, strict=True):
        bottom = top - size
        for column, name in enumerate(row):
            left = MARGIN + column * (size + GAP)
            card = rounded_box(left, bottom, (size, size), CARD_RADIUS)
            card.set(facecolor="white", transform=fig.dpi_scale_trans, zorder=-1)
            fig.add_artist(card)
            ax = mpp.add_axes_inches(
                fig, left + INSET, bottom + INSET, size - 2 * INSET, size - 2 * INSET
            )
            ax.imshow(read_tile(name), interpolation="hanning")
            ax.set_axis_off()
        top = bottom - GAP
    return fig


if __name__ == "__main__":
    banner = draw_banner()
    mpp.assert_figure(banner, warnings_as_errors=True)  # the cards lie on the 0.05 in grid
    mpp.save_figure(banner, OUT / "readme_banner", formats=("png",), dpi=DPI)
