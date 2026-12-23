"""Draw the showcase figure of graphene: from its Dirac cones to Hofstadter's butterfly.

Everything is computed from the tight-binding model with one hopping energy t between neighboring
atoms (sketched at the lower left of the hero). The hero shows its two bands, E = +/- t |f(k)|,
above the Brillouin zone. Upper right: the conduction band in the square marked on that zone,
around one Dirac point, with contours at 0.4, 0.7 and 1 t and thin lines on the zone edges. The
arrows are the pseudospin, the phase between the two sublattices, which turns once around the Dirac
point. Bottom, on one energy axis: the bands along the path drawn in the zone, their density of
states, and the spectrum in a magnetic field, where the color of a gap is its quantized Hall
conductance and the bands are dark. The rectangle at low flux is enlarged above it. Dashed: the
linear theory of the Dirac cone, which gives circular contours, a linear density of states and
Landau levels that grow as the square root of n times the flux.

Matplotlib's 3D axes sort whole polygons by depth, which fails where two surfaces touch, so a small
renderer finds the visible point of every pixel and colors it by energy. The spectrum needs the
gaps, not the levels, so the script counts the states below each energy instead of diagonalizing
large matrices: the count takes one pass over the lattice, and its change with the flux is the
Hall conductance.
"""

from itertools import pairwise
from typing import Any

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from _common import BLUE, CORAL, DPI, PERSONAL, TEAL, require_arial, save
from matplotlib.axes import Axes
from matplotlib.cm import ScalarMappable
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib.path import Path
from matplotlib.patheffects import withStroke
from matplotlib.ticker import NullLocator
from matplotlib.transforms import Affine2D
from numpy.typing import NDArray

import mplplots as mpp

type Array = NDArray[np.float64]

CONDUCTION = mpp.ColorPair(fill="#f7cfc2", edge=CORAL.edge)
VALENCE = BLUE
PLUS = mpp.ColorPair(fill="#c7efe5", edge=TEAL.edge)  # the sign of the Hall conductance
MINUS = mpp.ColorPair(fill="#c7c5e5", edge="#7566ae")
INK = "#2a3340"
PALETTE = {"conduction": CONDUCTION, "valence": VALENCE, "plus": PLUS, "minus": MINUS}
if problems := mpp.check_palette(PALETTE):
    raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))

# The surfaces, contours and density of states share a white midpoint at the Dirac points.
BELOW = ["#84b4df", "#a4d0ef", VALENCE.fill, "#e8f5fd"]
ABOVE = ["#fcece6", CONDUCTION.fill, "#f3bcac", "#eca594"]
STOPS = [0.0, 0.17, 0.33, 0.43, 0.5, 0.57, 0.67, 0.83, 1.0]
ENERGY_CMAP = mcolors.LinearSegmentedColormap.from_list(
    "energy", list(zip(STOPS, [*BELOW, "white", *ABOVE])), N=1025
)
ENERGY: dict[str, Any] = {"cmap": ENERGY_CMAP, "norm": mcolors.Normalize(-3.0, 3.0)}
# The Hall conductance: one color per even value from -14 to 14, white at zero, the bands dark.
HALL_RAMP = mcolors.LinearSegmentedColormap.from_list(
    "hall", [MINUS.edge, "#a399d4", MINUS.fill, "white", PLUS.fill, "#92d8c8", PLUS.edge], N=257
)
HALL_COLORS = HALL_RAMP(np.r_[np.linspace(0.0, 0.37, 7), 0.5, np.linspace(0.63, 1.0, 7)])
HALL: dict[str, Any] = {
    "cmap": mcolors.ListedColormap(HALL_COLORS).with_extremes(bad="#4b5164"),
    "norm": mcolors.BoundaryNorm(np.arange(-15, 16, 2), len(HALL_COLORS)),
}
IMAGE: dict[str, Any] = {"origin": "lower", "aspect": "auto", "interpolation": "none"}
# Arial lacks the glyph of \phi, which math text would silently set in Computer Modern.
FLUX_LABEL = r"Magnetic flux per unit cell $\varphi/\varphi_0$"
THEORY: dict[str, Any] = {"color": INK, "linewidth": 0.8, "linestyle": (0, (3.5, 2.0))}
SYMMETRY_POINTS: dict[str, Any] = {
    "s": 10,
    "facecolor": "white",
    "edgecolor": INK,
    "linewidths": 0.8,
    "zorder": 3,
}

# The model: energies in units of t, wave vectors in 1/angstrom.
LATTICE = 2.46  # the lattice constant (angstrom)
CELL = LATTICE * np.array([[0.5, np.sqrt(3.0) / 2.0], [-0.5, np.sqrt(3.0) / 2.0]])  # its vectors
VELOCITY = np.sqrt(3.0) / 2.0 * LATTICE  # the slope of the Dirac cone (t angstrom)
K_LENGTH = 4.0 * np.pi / (3.0 * LATTICE)  # from the zone center to a Dirac point
ANGLES = np.radians(np.arange(0.0, 360.0, 60.0))
CORNERS = K_LENGTH * np.column_stack([np.cos(ANGLES), np.sin(ANGLES)])  # the Dirac points
GAMMA, M_POINT, K_POINT = np.zeros(2), CORNERS[[5, 0]].mean(axis=0), CORNERS[5]
HALF = 0.9  # half the side of the enlarged square around the Dirac point K
LOW_FLUX = 0.04  # the end of the enlarged part of the spectrum (flux quanta per unit cell)

# Layout (inches): left, bottom, width and height of the axes.
FIGURE = (7.0, 7.0)
HERO = (0.7, 2.7, 3.95, 4.3)
MODEL = (0.1, 3.0, 0.95, 0.95)
DIRAC = (5.05, 5.1, 1.8, 1.8)
LANDAU = (5.05, 3.15, 1.8, 1.5)
BANDS = (0.55, 0.45, 1.75, 2.2)
DENSITY = (2.65, 0.45, 0.85, 2.2)
BUTTERFLY = (3.85, 0.45, 2.4, 2.2)
HALL_BAR = (6.35, 0.45, 0.1, 2.2)
ENERGY_BAR = (0.55, 4.4, 0.1, 2.2)

# The camera of the hero is orthographic, so its energies have the scale of the bottom row.
AZIMUTH, ELEVATION = np.radians(-81.0), np.radians(20.0)
RIGHT = np.array([-np.sin(AZIMUTH), np.cos(AZIMUTH)])
AWAY = -np.array([np.cos(AZIMUTH), np.sin(AZIMUTH)])
RADIUS = 1.29 * K_LENGTH  # the bands reach past the Dirac points to show whole cones
K_SCALE = 0.83  # inches per 1/angstrom across the page
DEPTH_SCALE = K_SCALE * np.sin(ELEVATION)  # inches up the page per 1/angstrom away from the viewer
ENERGY_SCALE = ENERGY_BAR[3] / 6.0  # inches up the page per t
ORIGIN = np.array([1.9, ENERGY_BAR[1] + ENERGY_BAR[3] / 2.0 - HERO[1]])  # the zone center at E = 0
FLOOR = -5.25  # the height of the projected Brillouin zone (t)


def structure_factor(kx: Array, ky: Array) -> NDArray[np.complex128]:
    """Return f(k), the sum of the Bloch phases from an atom A to its three neighbors B.

    The conduction band is |f| and the valence band is -|f| (t). The phases are relative to that of
    the first neighbor, which makes f periodic.
    """
    return 1.0 + sum(np.exp(1j * (x * kx + y * ky)) for x, y in CELL)


def band_gradient(kx: Array, ky: Array) -> Array:
    """Return the gradient of |f(k)|, its components along kx and ky in two rows (t angstrom)."""
    phases = np.exp(1j * (CELL @ np.stack([kx, ky])))
    f = 1.0 + phases.sum(axis=0)
    return np.real(1j * np.conj(f) / np.maximum(np.abs(f), 1e-9) * (CELL.T @ phases))


def contour_ink(energy: Array, sign: NDArray[np.int64], slope: Array) -> Array:
    """Return how much ink the energy contours every t/2 leave on points of the bands.

    The energy gradient on the page turns the distance from a level into inches, so the lines have
    the same width everywhere.
    """
    to_right, to_back = np.stack([RIGHT, AWAY]) @ slope
    rise = np.maximum(np.abs(ENERGY_SCALE * sign * to_back + DEPTH_SCALE), 1e-6)
    gradient = np.maximum(np.hypot(to_right * DEPTH_SCALE / K_SCALE, to_back) / rise, 1e-6)
    offset = np.abs((energy + 0.25) % 0.5 - 0.25) / gradient
    saddle = np.abs(energy - 1.0) < 0.25  # the level of the saddle points is emphasized
    line = np.clip((np.where(saddle, 0.35, 0.2) / 72.0 - offset) * DPI + 0.5, 0.0, 1.0)
    line *= energy < 2.75  # the level 3 t is a single point, the top of the band
    return line * np.where(saddle, 0.7, 0.4) * np.clip(2.0 - gradient / 12.0, 0.0, 1.0)


def shade(kx: Array, ky: Array, sign: NDArray[np.int64]) -> Array:
    """Return the colors (RGB) of points on the conduction (sign 1) or valence band (sign -1)."""
    energy, slope = np.abs(structure_factor(kx, ky)), band_gradient(kx, ky)
    color = ENERGY_CMAP(ENERGY["norm"](sign * energy))[:, :3].T
    ink = np.array(mcolors.to_rgb(INK))[:, None]
    return np.clip(color + (ink - color) * contour_ink(energy, sign, slope), 0.0, 1.0).T


def outline_ink(visible: NDArray[np.int16], steps: int, sampling: int) -> Array:
    """Outline folds in the flat colors using the depth of the visible surface.

    A jump of over 4% of the depth range within 0.24 pt marks an occluding edge. The margin
    around the projection is empty, so the shifted edges of the array touch only background.
    """
    radius = round(DPI * sampling * 0.24 / 72.0)
    diagonal = round(radius / np.sqrt(2))
    outline = np.zeros_like(visible, dtype=bool)
    for y, x in ((radius, 0), (0, radius), (diagonal, diagonal), (diagonal, -diagonal)):
        jump = np.abs(visible - np.roll(visible, (y, x), axis=(0, 1))) > 0.04 * steps
        outline |= jump | np.roll(jump, (-y, -x), axis=(0, 1))
    outline &= visible >= 0
    pixels = outline.reshape(visible.shape[0] // sampling, sampling, -1, sampling)
    return 0.45 * pixels.mean(axis=(1, 3))


def render_bands() -> Array:
    """Render both bands as one RGBA image that fills the hero axes at the export resolution.

    A pixel column shows one vertical plane through the bands. The plane is sampled from far to
    near, and near samples overwrite far ones, which leaves the visible point of each pixel.
    """
    sampling = 2  # subpixels along each side of a pixel, to smooth the edges
    density = DPI * sampling
    rows = round(HERO[3] * density)
    depth = np.linspace(RADIUS, -RADIUS, 6000)[:, None]  # fine enough to leave no gaps
    strips = []
    depths = []
    for pixels in np.array_split(np.arange(round(HERO[2] * DPI)), 60):
        columns = (sampling * pixels[:, None] + np.arange(sampling)).ravel()
        across = ((columns + 0.5) / density - ORIGIN[0]) / K_SCALE
        kx, ky = (across * RIGHT[axis] + depth * AWAY[axis] for axis in (0, 1))
        energy = np.abs(structure_factor(kx, ky))
        ground = ORIGIN[1] + DEPTH_SCALE * depth
        height = np.stack([ground - ENERGY_SCALE * energy, ground + ENERGY_SCALE * energy], axis=2)
        height[kx**2 + ky**2 > RADIUS**2] = np.nan
        step, column, band = np.nonzero(np.isfinite(height))
        row = np.floor(height[step, column, band] * density).astype(int)
        nearest = np.full((rows, columns.size), -1)
        nearest[row, column] = 2 * step + band
        # Place the background one full depth range behind the bands for the outline.
        depths.append(np.where(nearest < 0, -len(depth), nearest // 2).astype(np.int16))
        row, column = np.nonzero(nearest >= 0)
        step, band = np.divmod(nearest[row, column], 2)
        strip = np.zeros((rows, columns.size, 4))
        strip[row, column, :3] = shade(kx[step, column], ky[step, column], 2 * band - 1)
        strip[row, column, 3] = 1.0
        strips.append(strip.reshape(rows // sampling, sampling, -1, sampling, 4).mean(axis=(1, 3)))
    image = np.concatenate(strips, axis=1)
    image[..., :3] /= np.maximum(image[..., 3:], 1e-9)  # the colors were weighted by coverage
    ink = outline_ink(np.concatenate(depths, axis=1), len(depth), sampling)
    image[..., :3] += (mcolors.to_rgb(INK) - image[..., :3]) * ink[..., None]
    image[..., :3] = np.round(image[..., :3] * 100.0) / 100.0  # unseen, but the file shrinks
    return image


def density_of_states(energy: Array) -> Array:
    """Return the exact density of states per unit cell and t, with both spins.

    The closed form is a complete elliptic integral, evaluated by its arithmetic-geometric mean.
    """
    e = np.abs(energy)
    terms = np.sort([4.0 * e, (1.0 + e) ** 2 - (e**2 - 1.0) ** 2 / 4.0], axis=0)
    a, b = np.sqrt(terms[1]), np.sqrt(terms[1] - terms[0])
    for _ in range(12):
        a, b = (a + b) / 2.0, np.sqrt(a * b)
    return 2.0 / np.pi * e / a


def count_states(energy: Array, cells: int, steps: int) -> NDArray[np.int64]:
    """Count the states below each energy for the fluxes 0, 1/cells, ..., steps/cells.

    In a field, the lattice maps to a ring of ``cells`` sites (Harper's equation), and E^2 are the
    eigenvalues of a cyclic tridiagonal matrix. Eliminating it after a shift by E^2 leaves as many
    negative pivots as there are eigenvalues below E^2 (Sylvester's law of inertia). The energies
    are positive (t), and the count, out of 2 ``cells`` states, has one row per flux.
    """
    flux = np.arange(steps + 1) / cells
    count = np.full((flux.size, energy.size), cells)  # the states at negative energy
    hop = 2.0 * np.cos(np.pi * np.outer(np.arange(cells), flux) + 0.3)[..., None]
    shifted = 1.0 - energy**2
    pivot, corner = hop[0] ** 2 + shifted, hop[-1] ** 2 + shifted
    closing = hop[0]  # couples the last site of the ring to the one being eliminated
    for site in range(1, cells):
        count += pivot < 0.0
        corner = corner - closing**2 / pivot
        closing = -closing * hop[site] / pivot + (hop[-1] if site == cells - 2 else 0.0)
        pivot = hop[site] ** 2 + shifted - hop[site] ** 2 / pivot
    return count + (corner < 0.0)


def hall_conductance(top: float, levels: int, cells: int, steps: int) -> Array:
    """Return the Hall conductance (e^2/h, both spins) of the gaps from -top to top.

    The number of states below a gap changes with the flux at the rate of the quantized Hall
    conductance (Streda's formula), so each flux step adds exactly C states per spin. The
    conductance is 2 C in the gaps and NaN inside the bands. It has 2 ``levels`` rows of energies
    and ``steps`` columns of fluxes, 1/``cells`` flux quanta per unit cell apart.
    """
    count = count_states((np.arange(levels) + 0.5) * top / levels, cells, steps + 1)
    chern = np.diff(count, axis=0)
    # In a gap, count - C flux is a whole number of bands. No gap inside the spectrum has C = 0.
    in_gap = (count[:-1] - np.arange(len(chern))[:, None] * chern) % cells == 0
    in_gap &= (chern != 0) | (count[:-1] == 2 * cells)
    # Inside a band, a simple fraction such as 1/2 can pass by chance, but not two steps in a row.
    steady = np.pad(chern[1:] == chern[:-1], ((1, 1), (0, 0)))
    in_gap &= steady[1:] | steady[:-1]
    hall = np.where(in_gap, 2.0 * chern, np.nan)[:steps].T
    return np.concatenate([-hall[::-1], hall])  # holes and electrons


def upright(name: str) -> str:
    """Return the name of a point as upright math text, which sets it apart from a panel letter."""
    return rf"$\mathrm{{{name}}}$"


def label_map(ax: Axes, x: float, y: float, text: str, value: float, **scale: Any) -> None:
    """Write a label on a map, with a halo in the color of its value that interrupts lines."""
    halo = withStroke(linewidth=4.5, foreground=scale["cmap"](scale["norm"](value)))
    ax.text(x, y, text, ha="center", va="center_baseline", path_effects=[halo])


def draw_hero(ax: Axes) -> None:
    """Draw the two bands above the Brillouin zone that they are projected on."""
    ax.set(xlim=(0.0, HERO[2]), ylim=(0.0, HERO[3]))  # inches
    ax.set_axis_off()
    ax.imshow(render_bands(), extent=(0.0, HERO[2], 0.0, HERO[3]), zorder=2, **IMAGE)
    for x, y, name in ((1.9, 3.7, "Conduction band"), (1.7, 2.4, "Valence band")):
        ax.text(x, y, name, ha="center", va="center", zorder=3)
    # The floor is drawn in wave vectors, which this map lays flat below the bands.
    lay = Affine2D([
        [K_SCALE * RIGHT[0], K_SCALE * RIGHT[1], ORIGIN[0]],
        [DEPTH_SCALE * AWAY[0], DEPTH_SCALE * AWAY[1], ORIGIN[1] + ENERGY_SCALE * FLOOR],
        [0.0, 0.0, 1.0],
    ])
    floor = lay + ax.transData
    window = K_POINT + HALF * np.array([[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]])
    cut = Path.make_compound_path(*(Polygon(outline).get_path() for outline in (CORNERS, window)))
    k = np.linspace(-2.6, 2.6, 360)
    energy = np.abs(structure_factor(*np.meshgrid(k, k)))
    extent = (-2.6, 2.6, -2.6, 2.6)
    tint = ax.imshow(energy, extent=extent, transform=floor, alpha=0.4, **IMAGE, **ENERGY)
    levels = np.arange(0.5, 3.0, 0.5)
    lines = ax.contour(
        k,
        k,
        energy,
        levels,
        transform=floor,
        linewidths=0.6,
        zorder=0.5,
        colors=CONDUCTION.edge,
        alpha=0.7,
    )
    for artist in (tint, lines):
        artist.set_clip_path(cut, floor)
    edge: dict[str, Any] = {"fill": False, "edgecolor": INK, "joinstyle": "round"}
    for outline, width in ((CORNERS, 1.0), ([GAMMA, M_POINT, K_POINT], 1.0), (window, 0.6)):
        ax.add_patch(Polygon(outline, linewidth=width, transform=floor, **edge))
    for x, y in lay.transform(CORNERS[[0, 3, 4, 5]]):  # the others are hidden behind the bands
        ax.plot([x, x], [y, y - ENERGY_SCALE * FLOOR], zorder=1.5, **mpp.REFERENCE_LINE)
    names = {"\u0393": GAMMA, "M": M_POINT, "K": K_POINT}
    ax.scatter(*lay.transform(list(names.values())).T, **SYMMETRY_POINTS)
    for (name, point), offset in zip(names.items(), ((-0.1, 0.05), (0.11, -0.06), (0.16, -0.12))):
        x, y = lay.transform(point) + offset
        ax.text(x, y, upright(name), ha="center", va="center")


def draw_model(ax: Axes) -> None:
    """Draw a patch of the honeycomb lattice with its two sublattices and the hopping t."""
    ax.set(xlim=(-2.25, 2.25), ylim=(-2.25, 2.25))
    ax.set_axis_off()
    ring = np.column_stack([np.sin(ANGLES), np.cos(ANGLES)])
    for start, end in zip(np.roll(ring, 1, axis=0), ring):
        ax.plot(*np.transpose([start, end, 2.0 * end]), color="0.55", linewidth=1.0)
    faces = ["white", INK] * 3 + [INK, "white"] * 3  # the sublattices B and A alternate
    x, y = np.vstack([ring, 2.0 * ring]).T
    ax.scatter(x, y, s=22, facecolor=faces, edgecolor=INK, linewidths=0.8, zorder=3)
    ax.text(1.05, 0.0, "$t$", va="center")
    for height, name in ((0.42, "A"), (-0.42, "B")):
        ax.text(-0.62, height, upright(name), va="center")


def draw_dirac(ax: Axes) -> None:
    """Draw the conduction band around a Dirac point: contours, circles of the cone, pseudospin."""
    q = np.linspace(-HALF, HALF, 360)
    energy = np.abs(structure_factor(*np.meshgrid(K_POINT[0] + q, K_POINT[1] + q)))
    ax.imshow(energy, extent=(-HALF, HALF, -HALF, HALF), **IMAGE, **ENERGY)
    angles = np.radians([60.0, 180.0, 300.0])
    ends = K_LENGTH / 2.0 * np.array([np.cos(angles), np.sin(angles)])  # the three M points
    for x, y in ends.T:
        ax.plot([0.0, x], [0.0, y], color=INK, linewidth=0.5)
    ax.scatter(*np.column_stack([ends, [0.0, 0.0]]), **SYMMETRY_POINTS)  # M and K
    levels = [0.4, 0.7, 1.0]
    ax.contour(q, q, energy, levels, colors=[INK], linewidths=[0.8, 0.8, 1.2])
    for level, label in zip(levels, ("$0.4t$", "$0.7t$", "$E = t$")):
        ax.add_patch(Circle((0.0, 0.0), level / VELOCITY, fill=False, **THEORY))
        label_map(ax, -0.03, -level / VELOCITY, label, level, **ENERGY)
    for x, y, name in ((0.09, 0.0, "K"), (-0.79, 0.14, "M"), (0.53, 0.68, "M"), (0.53, -0.68, "M")):
        ax.text(x, y, upright(name), ha="center", va="center")
    ring = np.radians(np.arange(0.0, 360.0, 30.0))
    points = 0.62 * np.array([np.cos(ring), np.sin(ring)])
    # An arrow is the phase of B against A, up to a constant, with the way down the bond between them.
    bond = np.exp(-1j * LATTICE / np.sqrt(3.0) * points[1])
    phase = -np.angle(structure_factor(*(K_POINT[:, None] + points)) * bond)
    # The white edge separates the arrows from the zone edges directly under three of them.
    ax.quiver(
        *points,
        np.cos(phase),
        np.sin(phase),
        pivot="mid",
        color=INK,
        edgecolors="white",
        linewidths=0.55,
        scale=11.0,
        width=0.0115,
        headlength=4,
        headaxislength=4,
        headwidth=3.5,
        zorder=3,
    )
    ax.text(-0.84, -0.8, "Pseudospin", va="center")
    ticks = np.linspace(-HALF, HALF, 7)
    ax.set(xticks=ticks, yticks=ticks)
    ax.set(xlabel="$q_x$ (\u00c5$^{-1}$)", ylabel="$q_y$ (\u00c5$^{-1}$)")


def draw_landau(ax: Axes) -> None:
    """Enlarge the spectrum at low flux, where the gaps lie between Landau levels of the cone."""
    steps, levels = 270, 225  # four exported pixels per flux step and two per energy
    gaps = hall_conductance(1.0, levels, round(steps / LOW_FLUX), steps)
    ax.imshow(gaps, extent=(0.0, LOW_FLUX, -1.0, 1.0), **IMAGE, **HALL)
    flux = np.linspace(0.0, LOW_FLUX, 201)
    energy = np.sqrt(2.0 * np.sqrt(3.0) * np.pi * np.outer(flux, range(4)))  # n = 0 to 3
    for style in ({"color": "white", "linewidth": 0.8}, THEORY):  # white between the dashes
        ax.plot(flux, energy, **style)
        ax.plot(flux, -energy, **style)
    for sign in (1, -1):
        for height, gap in ((0.3, 2), (0.71, 6)):
            ax.text(0.035, sign * height, f"{sign * gap}", ha="center", va="center_baseline")
        label_map(ax, 0.028, sign * 0.81, f"{sign * 10}", sign * 10, **HALL)  # on a dashed line
    ax.set(xlim=(0.0, LOW_FLUX), ylim=(-1.0, 1.0), ylabel="Energy $E/t$")
    ax.set_xlabel(FLUX_LABEL)
    ax.set_xticks([0.0, 0.02, 0.04], ["0", "0.02", "0.04"])


def draw_bands(ax: Axes) -> None:
    """Draw the bands along the path from the zone center over M and K back to the center."""
    path = [GAMMA, M_POINT, K_POINT, GAMMA]
    ticks = np.cumsum([0.0, *(np.linalg.norm(end - start) for start, end in pairwise(path))])
    distance = np.linspace(0.0, ticks[-1], 401)
    kx, ky = (np.interp(distance, ticks, axis) for axis in np.transpose(path))
    energy, cone = np.abs(structure_factor(kx, ky)), VELOCITY * np.abs(distance - ticks[2])
    near = cone < 1.0  # the energy of the saddle points, where the linear theory ends
    frame = Rectangle((0.0, -3.5), ticks[-1], 7.0, transform=ax.transData)
    for sign, pair in ((1.0, CONDUCTION), (-1.0, VALENCE)):
        points = np.column_stack([distance, sign * energy])
        (casing,) = ax.plot(*points.T, color=pair.edge, linewidth=2.8)
        segments = list(np.stack([points[:-1], points[1:]], axis=1))
        line = LineCollection(segments, linewidths=1.8, capstyle="round", **ENERGY)
        line.set_array(sign * energy[1:])
        ax.add_collection(line)
        for artist in (casing, line):  # whole at the band edges, where the axes would halve it
            artist.set_clip_path(frame)
        ax.plot(distance[near], sign * cone[near], zorder=3, **THEORY)
        ax.plot(ticks[[1, 3]], [sign, sign], zorder=0, **mpp.REFERENCE_LINE)  # the saddle points
    ax.vlines(ticks[1:3], -3.0, 3.0, color="0.8", linewidth=0.6, zorder=0)
    ax.set_xticks(ticks, ["\u0393", "M", "K", "\u0393"])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set(xlim=(0.0, ticks[-1]), ylabel="Energy $E/t$")
    ax.text(ticks[-1], 0.0, "Dirac cone", ha="right", va="center")


def draw_density(ax: Axes) -> None:
    """Draw the density of states, filled with the colors of its energies."""
    energy = np.linspace(-3.0, 3.0, 2000)
    states = density_of_states(energy)
    fill = ax.fill_betweenx(energy, states, facecolor="none", linewidth=0)
    ramp = ax.imshow(energy[:, None], extent=(0.0, 2.0, -3.0, 3.0), **IMAGE, **ENERGY)
    ramp.set_clip_path(fill.get_paths()[0], ax.transData)
    ax.plot(states, energy, color=INK, linewidth=0.8)
    slope = 4.0 / (np.sqrt(3.0) * np.pi)  # of the two cones in the zone, with both spins
    ax.plot([slope, 0.0, slope], [-1.0, 0.0, 1.0], **THEORY)
    ax.text(2.0, 0.0, "van Hove\npeaks", ha="right", va="center")
    ax.set(xlim=(0.0, 2.0), xlabel="DOS ($t^{-1}$ cell$^{-1}$)")
    ax.tick_params(labelleft=False)


def draw_butterfly(ax: Axes, cax: Axes) -> None:
    """Draw the spectrum in a magnetic field, its gaps colored by their Hall conductance."""
    cells = round(BUTTERFLY[2] * DPI / 2)  # two exported pixels per flux step
    hall = hall_conductance(3.0, round(BUTTERFLY[3] * DPI / 2), cells, cells // 2)
    hall = np.concatenate([hall, -hall[:, ::-1]], axis=1)  # the fluxes f and 1 - f
    image = ax.imshow(hall, extent=(0.0, 1.0, -3.0, 3.0), **IMAGE, **HALL)
    for color, width in (("white", 2.5), (INK, 1.0)):  # the enlarged window
        ax.add_patch(Rectangle((0.0, -1.0), LOW_FLUX, 2.0, fill=False, ec=color, linewidth=width))
    for height, value in ((2.1, -2), (0.9, 2), (-0.9, -2), (-2.1, 2)):
        for flux, sign in ((0.25, 1), (0.75, -1)):
            ax.text(flux, height, f"{sign * value}", ha="center", va="center")
    ax.set(xlim=(0.0, 1.0), xlabel=FLUX_LABEL)
    ax.set_xticks([0.0, 0.5, 1.0], ["0", "0.5", "1"])
    ax.tick_params(labelleft=False)
    draw_bar(cax, image, "Hall conductance ($e^2/h$)", ticks=range(-14, 15, 4), extend="both")
    cax.yaxis.set_minor_locator(NullLocator())


def draw_bar(cax: Axes, mappable: ScalarMappable, label: str, **kwargs: Any) -> None:
    """Draw a color bar with a thin outline and short ticks (L10)."""
    bar = cax.figure.colorbar(mappable, cax=cax, label=label, **kwargs)
    bar.outline.set_linewidth(0.6)
    cax.tick_params(length=2.5)


def main() -> None:
    """Draw the bands and spectrum, check the layout and save the figure."""
    require_arial()
    plt.style.use(PERSONAL)
    fig = plt.figure(figsize=FIGURE)
    draw_hero(mpp.add_axes_inches(fig, *HERO))
    draw_model(mpp.add_axes_inches(fig, *MODEL))
    dirac, landau = mpp.add_axes_inches(fig, *DIRAC), mpp.add_axes_inches(fig, *LANDAU)
    draw_dirac(dirac)
    draw_landau(landau)
    for ax in (dirac, landau):  # the two y labels share one line
        ax.yaxis.set_label_coords(-0.2, 0.5)
    bands = mpp.add_axes_inches(fig, *BANDS)
    draw_bands(bands)
    draw_density(mpp.add_axes_inches(fig, *DENSITY, sharey=bands))
    hall_bar = mpp.add_axes_inches(fig, *HALL_BAR)
    draw_butterfly(mpp.add_axes_inches(fig, *BUTTERFLY, sharey=bands), hall_bar)
    bands.set_ylim(-3.0, 3.0)
    energy_bar = mpp.add_axes_inches(fig, *ENERGY_BAR)
    draw_bar(energy_bar, ScalarMappable(**ENERGY), "Energy $E/t$", ticklocation="left")
    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_graphene")


if __name__ == "__main__":
    main()
