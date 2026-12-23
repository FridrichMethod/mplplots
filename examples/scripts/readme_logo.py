"""Draw the mplplots logo with three stacked distributions and custom lettering.

The curves and glyphs share a 460 by 92 drawing grid, with y increasing downward.
The letters use a common baseline at 60, x-height at 16 and descenders at 77.
"""

import matplotlib.pyplot as plt
from _common import BLUE, CORAL, OUT, TEAL, save
from matplotlib.figure import Figure
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path
from matplotlib.transforms import Affine2D

import mplplots as mpp

WIDTH, HEIGHT = 3.5, 0.7
POINTS_PER_UNIT = WIDTH * 72 / 460
INK = "#24364b"
SVG_HEADER = """<title>mplplots</title>
 <style>
  @media screen and (prefers-color-scheme: dark) {
   #paper { display: none }
   #wordmark path { fill: #dbe6f1 !important }
  }
 </style>"""


def contour(start: tuple[float, float], *segments: tuple[float, ...]) -> Path:
    """Close an outline made of straight lines (one point) and cubic arcs (three)."""
    vertices = [start]
    codes = [Path.MOVETO]
    for segment in segments:
        vertices.extend(zip(segment[::2], segment[1::2], strict=True))
        codes.extend([Path.LINETO] if len(segment) == 2 else [Path.CURVE4] * 3)
    return Path([*vertices, start], [*codes, Path.CLOSEPOLY])


# The inner contours of p and o run in the opposite direction to leave the counters open.
M = contour(
    (0, 60), (0, 16), (10, 16), (10, 21.8),
    (12.7, 17.4, 17.2, 15, 23, 15), (29.3, 15, 34, 17.8, 36.4, 23),
    (39.7, 17.8, 45.2, 15, 51.3, 15), (61.1, 15, 67, 21.5, 67, 32.3),
    (67, 60), (56.6, 60), (56.6, 34),
    (56.6, 27.6, 53.4, 24.3, 48, 24.3), (42.3, 24.3, 38.5, 28.2, 38.5, 35),
    (38.5, 60), (28.2, 60), (28.2, 34),
    (28.2, 27.6, 25, 24.3, 19.7, 24.3), (14.1, 24.3, 10.3, 28.3, 10.3, 35), (10.3, 60),
)  # fmt: skip
P = Path.make_compound_path(
    contour(
        (0, 77), (0, 16), (10.1, 16), (10.1, 22.3),
        (13.4, 17.6, 18.6, 15, 25.1, 15), (37.3, 15, 46.5, 24.6, 46.5, 38),
        (46.5, 51.4, 37.3, 61, 25.1, 61), (18.8, 61, 13.7, 58.6, 10.4, 54), (10.4, 77),
    ),
    contour(
        (10, 38), (10, 46, 15.5, 51.8, 23.1, 51.8), (30.7, 51.8, 36, 46, 36, 38),
        (36, 30, 30.7, 24.2, 23.1, 24.2), (15.5, 24.2, 10, 30, 10, 38),
    ),
)  # fmt: skip
L = contour((0, 60), (0, 0), (10.4, 0), (10.4, 60))
LETTER_O = Path.make_compound_path(
    contour(
        (0, 38), (0, 24.9, 10, 15, 23.5, 15), (37, 15, 47, 24.9, 47, 38),
        (47, 51.1, 37, 61, 23.5, 61), (10, 61, 0, 51.1, 0, 38),
    ),
    contour(
        (10.5, 38), (10.5, 46, 16, 51.9, 23.5, 51.9), (31, 51.9, 36.5, 46, 36.5, 38),
        (36.5, 30, 31, 24.1, 23.5, 24.1), (16, 24.1, 10.5, 30, 10.5, 38),
    ),
)  # fmt: skip
T = contour(
    (0, 25), (0, 16), (7.7, 16), (7.7, 4.5), (18, 4.5), (18, 16), (30, 16),
    (30, 25), (18, 25), (18, 44.9), (18, 49.5, 19.9, 51.6, 24.1, 51.6),
    (26.3, 51.6, 28.2, 51.1, 30, 50.2), (30, 59.1), (27.7, 60.2, 24.6, 60.9, 21.3, 60.9),
    (12.5, 60.9, 7.7, 56.3, 7.7, 46.7), (7.7, 25),
)  # fmt: skip
S = contour(
    (1, 54.4), (6.1, 47.2), (10.2, 50.7, 15.8, 52.7, 21.3, 52.7),
    (26.2, 52.7, 29, 51, 29, 47.9), (29, 44.7, 25, 43.9, 18.9, 42.5),
    (10.7, 40.7, 3.4, 38.3, 3.4, 28.9), (3.4, 20.5, 10.4, 15, 21, 15),
    (27.5, 15, 33.6, 16.7, 38.4, 20.2), (33.8, 27.7), (29.7, 24.8, 25, 23.3, 20.6, 23.3),
    (16, 23.3, 13.4, 25, 13.4, 27.8), (13.4, 30.8, 17.4, 31.9, 24.2, 33.4),
    (32.3, 35.2, 39, 37.9, 39, 46.7), (39, 55.7, 32, 61, 20.9, 61),
    (13.5, 61, 6, 58.6, 1, 54.4),
)  # fmt: skip


def draw_logo() -> Figure:
    """Draw the three ridges and repeat the front marker inside the letter o."""
    fig = plt.figure(figsize=(WIDTH, HEIGHT), facecolor="white")
    fig.patch.set_gid("paper")
    ax = mpp.add_axes_inches(fig, 0, 0, WIDTH, HEIGHT)
    ax.set(xlim=(-6, 454), ylim=(84.5, -7.5))
    ax.set_axis_off()
    ridges = [
        (BLUE, contour((3, 36), (18, 36, 16, 5, 32, 5), (48, 5, 46, 36, 62, 36))),
        (TEAL, contour((12, 54), (33, 54, 33, 21, 53, 21), (69, 21, 61, 54, 79, 54))),
        (CORAL, contour((21, 72), (34, 72, 31, 43, 46, 43), (61, 43, 65, 72, 84, 72))),
    ]
    for pair, ridge in ridges:
        ax.add_patch(
            PathPatch(
                ridge,
                facecolor=pair.fill,
                edgecolor=pair.edge,
                linewidth=4 * POINTS_PER_UNIT,
                joinstyle="round",
            )
        )
    ax.add_patch(
        Circle(
            (46, 43), 5.7, facecolor="white", edgecolor=CORAL.edge, linewidth=3.6 * POINTS_PER_UNIT
        )
    )

    o_left = 324.4
    letters = (M, P, L, P, L, LETTER_O, T, S)
    offsets = (105, 181, 234.5, 253.9, 307.4, o_left, 373.4, 406.4)
    word = Path.make_compound_path(
        *(
            glyph.transformed(Affine2D().translate(x, 0))
            for glyph, x in zip(letters, offsets, strict=True)
        )
    )
    ax.add_patch(PathPatch(word, facecolor=INK, edgecolor="none", gid="wordmark"))
    ax.add_patch(Circle((o_left + 23.5, 38), 5, facecolor=CORAL.edge, edgecolor="none"))
    return fig


if __name__ == "__main__":
    mpp.use()
    logo = draw_logo()
    mpp.assert_figure(logo, warnings_as_errors=True)
    save(logo, "readme_logo")
    # Insert the title and screen colors without reserializing Matplotlib's path data.
    svg = OUT / "readme_logo.svg"
    markup = svg.read_text(encoding="utf-8")
    start = markup.index("<metadata>")
    svg.write_text(markup[:start] + SVG_HEADER + "\n " + markup[start:], encoding="utf-8")
