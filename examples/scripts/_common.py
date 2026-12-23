"""Shared style names, showcase colors, Arial check and export for the example scripts.

Every figure is laid out in round inches with ``mplplots.grid_inches`` or
``mplplots.add_axes_inches``, ``legend_inches`` and ``suptitle_inches``: the figure size, the
position and size of each axes, and the anchors of legends and figure titles lie on a 0.05 in
grid, mostly on multiples of 0.1, 0.25, 0.5 or 1 in. ``save`` writes each figure through
``mplplots.save_figure``, uncropped and reproducibly, so the files keep that size, as PNG
(600 dpi), SVG and PDF.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from matplotlib import font_manager

import mplplots

if TYPE_CHECKING:
    from matplotlib.figure import Figure

PERSONAL = "mplplots.styles.Personal"
PRISM = "mplplots.styles.GraphPadPrism"
OUT = Path(__file__).resolve().parents[1] / "assets"
DPI = 600

# Light, clear fills for areas and a stronger version of each hue for fine lines on white.
# Each example assigns these pairs to its own roles. Magnitudes have their own color scales.
BLUE = mplplots.ColorPair(fill="#bce4f9", edge="#3b7eb8")
TEAL = mplplots.ColorPair(fill="#b4e6de", edge="#238f85")
APRICOT = mplplots.ColorPair(fill="#f9d6af", edge="#c4782e")
CORAL = mplplots.ColorPair(fill="#f7c6bd", edge="#c8605b")
ROSE = mplplots.ColorPair(fill="#f6cee4", edge="#bc5279")
PURPLE = mplplots.ColorPair(fill="#d4cef0", edge="#6c5aa6")
SHOWCASE_PAIRS = {
    "Sky blue": BLUE,
    "Teal": TEAL,
    "Apricot": APRICOT,
    "Coral": CORAL,
    "Rose": ROSE,
    "Lavender": PURPLE,
}


def pastel_edge(fill: str) -> str:
    """Keep a swatch's hue and saturation while finding a legible outline on white."""
    for step in range(1, 21):
        edge = mplplots.darken(fill, step / 20)
        if mplplots.contrast_ratio(edge, alpha=mplplots.LINE_ALPHA) >= 3:
            return edge
    raise ValueError(f"No contrasting outline for {fill}")


def require_arial(*, bold: bool = False) -> None:
    """Exit unless Arial Regular and Arial Italic are installed, and with ``bold`` its bold faces.

    Without Arial the styles silently fall back to a look-alike font (Liberation Sans,
    ...), so the README images are never written in anything but Arial. The Personal style
    sets text in the regular face and variables in math text (``$x$``) in the italic one; the
    GraphPadPrism style sets them in Arial Bold and Arial Bold Italic.

    Args:
        bold: Also require Arial Bold and Arial Bold Italic, for the GraphPadPrism figures.
    """
    faces = {(f.name, f.style, f.weight) for f in font_manager.fontManager.ttflist}
    needed = {("Arial", "normal", 400), ("Arial", "italic", 400)}
    names = "regular and italic"
    if bold:
        needed |= {("Arial", "normal", 700), ("Arial", "italic", 700)}
        names = "regular, italic, bold and bold italic"
    if not needed <= faces:
        sys.exit(f"Arial ({names}) is not installed; install it to regenerate the images.")


def save(fig: Figure, name: str) -> None:
    """Save fig uncropped in ``examples/assets/`` as PNG (600 dpi), PDF and SVG.

    Args:
        fig: The figure to save; it is closed afterward.
        name: The file name without extension.
    """
    mplplots.save_figure(fig, OUT / name, dpi=DPI)
