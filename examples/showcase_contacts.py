"""Showcase: how well simulated predictions keep the fold and the domain interface of a protein.

The protein is synthetic: 150 C-alpha atoms built here from geometry, not a known structure. Ideal
helices and strands form an alpha/beta sandwich (Domain 1) and a four-stranded sheet with one helix
(Domain 2), and distance restraints close the loops. The 16 predictions are simulated too: each adds
a thermal fluctuation of an elastic network, softer in the loops, and a random rotation of Domain 2
about the linker, after which the restraints repair bonds and clashes. Everything else is measured on
them against the reference fold.

Left: the reference fold, colored by its mean C-alpha lDDT, in front of Domain 2 of the predictions
after a fit on Domain 1. Dashed lines are the contacts between the domains, darker the more
predictions keep them. Below: the share of the long-range contacts of the reference (C-alpha atoms
closer than 8 angstroms, at least 24 residues apart) that each prediction keeps, against the RMSD of
its Domain 2 after that fit. Right, along one residue axis: those contacts; the distances in the
reference (above the diagonal) and the share of the predictions in contact (below); the mean aligned
error; and the lDDT, as the mean and the 10th to 90th percentile of the predictions.

The marks of the pairs between the domains differ from the others without color too: circles among
squares, heavy arcs among thin ones, dashes on the fold and a box around their blocks of the map.

Two limits of the scatter. Its shares are recall, not precision: each prediction also makes 2 to 70
long-range contacts that the reference lacks (335 in all, 211 of them between the domains), and the
shares do not count them. And the 16 predictions are one realization, whose seed was chosen after a
look at the seeds 0 to 15. Over those seeds, the Spearman rank correlation between the share of the
contacts between the domains that a prediction keeps and the RMSD of its Domain 2 runs from -0.05 to
-0.81, with a median of -0.42; it is -0.53 for the seed used here, the sixth strongest. It is
negative for every seed, but 16 predictions do not fix its strength.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, NamedTuple

import matplotlib.pyplot as plt
import numpy as np
from _common import PERSONAL, require_arial, save
from matplotlib.cm import ScalarMappable
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator
from numpy.typing import NDArray

import mplplots as mpp

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

Array = NDArray[Any]
Span = tuple[str, int, int]  # a name and the first and last index of a stretch of the chain

PALETTE = {
    "other contacts": mpp.ColorPair(fill="#cccccc", edge="#7a7a7a"),
    "between domains": mpp.ColorPair(fill="#f4c9bd", edge="#c8553d"),
    "high confidence": mpp.ColorPair(fill="#c3d9ec", edge="#2f6fa8"),
    "medium confidence": mpp.ColorPair(fill="#bfe3df", edge="#1f8a83"),
    "low confidence": mpp.ColorPair(fill="#f0dcae", edge="#b07d1a"),
}
GRAY, CORAL, BLUE, TEAL, GOLD = PALETTE.values()
ramp = LinearSegmentedColormap.from_list
# Dark means reliable in the fold, the lDDT and the error map, which reads the ramp backward. The
# stops space the colors by their lightness.
MIDDLE, NAVY = mpp.darken(TEAL.fill, 0.2), mpp.darken(BLUE.edge, 0.25)
CONFIDENCE = ramp("confidence", [(0.0, GOLD.fill), (0.3, MIDDLE), (0.8, BLUE.edge), (1.0, NAVY)])
# Dark means close or often in contact, between the domains and elsewhere.
BRICK = mpp.darken(CORAL.edge, 0.3)
BETWEEN = ramp("between", [(0.0, "white"), (0.3, CORAL.fill), (0.75, CORAL.edge), (1.0, BRICK)])
ELSEWHERE = ramp("other", ["white", GRAY.fill, GRAY.edge])
# A line shows less of its color than an area, so the arcs and the dashes leave out the pale start
# of the ramps: a contact that few predictions keep still shows, in a gray print too.
SHOWN = np.linspace(0.4, 1.0, 256)
BETWEEN_LINES, ELSEWHERE_LINES = ListedColormap(BETWEEN(SHOWN)), ListedColormap(ELSEWHERE(SHOWN))
LDDT_RANGE = Normalize(65.0, 95.0)

# The layout, in inches: left, bottom, width and height of the hero, then the right column.
HERO = (0.05, 0.9, 3.65, 6.1)
HERO_LOW, ANGSTROMS_PER_INCH = -33.6, 11.25  # the bottom of the hero in angstroms, its scale
MAP_LEFT, MAP_SIZE, TRACK_LEFT, TRACK, BAR_LEFT, BAR = 4.35, 2.0, 4.1, 0.15, 6.45, 0.1
BAR_LABEL = 6.85  # the left edge of the labels of the vertical color bars
CONTACT_MAP, ERROR_MAP = 3.75, 1.45  # the bottoms of the two maps
ROW, ROW_HEIGHT = 0.4, 0.9  # the bottom and the height of the panels in the last row
LABEL_PAD = 17.5  # points from a tick to its label, across the track beside a map
# The keys of the hero share its left margin: the color bar of the fold in the free corner at the
# top, and the left end of the scale bar beside Domain 1. The scatter ends where its labels end.
LDDT_BAR, SCALE_BAR, KEPT = (0.15, 6.8, 0.75, BAR), (0.15, 2.2), (0.6, ROW, 3.0, ROW_HEIGHT)

CONTACT, FAR, LONG_RANGE = 8.0, 20.0, 24  # angstroms, angstroms and residues along the chain
N_PREDICTIONS, FLUCTUATION, HINGE = 16, 1.4, 13.0  # RMS in angstroms, SD in degrees per axis
DOMAIN = np.repeat([1, 0, 2], [92, 6, 52])  # the domain of each residue, 0 for the linker
LINKER = (92.5, 98.5)  # the borders of the linker, in residue numbers
N = DOMAIN.size
SEPARATION = np.abs(np.subtract.outer(np.arange(N), np.arange(N)))
ACROSS = DOMAIN[:, None] * DOMAIN == 2  # the pairs of residues in different domains


class Element(NamedTuple):
    """One helix ("H") or strand ("E"), placed relative to the sheet of its domain."""

    kind: str
    size: int  # residues
    loop: int  # residues of the loop that follows
    across: float  # angstroms across the sheet, along y; strands are 4.8 apart
    above: float = 0.0  # angstroms over the sheet, along z
    up: int = 1  # the direction along x
    tilt: float = 0.0  # degrees from the direction of the strands


# Per domain: the left-handed twist of its sheet (degrees per strand), its rotation vector
# (degrees), its center (angstroms) and its elements.
FOLD = (
    (-20.0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0),
     (Element("E", 7, 3, 0.0), Element("H", 11, 3, -2.6, 10.0, -1),
      Element("E", 6, 3, -4.8), Element("H", 11, 4, -2.6, -10.0, -1),
      Element("E", 6, 3, 4.8), Element("H", 11, 3, 7.4, -10.0, -1),
      Element("E", 6, 3, 9.6), Element("H", 12, 6, 7.4, 10.0, -1))),
    (-16.0, (9.5, 109.0, 7.5), (-22.2, -3.7, -0.3),
     (Element("E", 6, 3, -2.4), Element("E", 6, 4, -7.2, up=-1),
      Element("H", 13, 4, 0.0, 10.5, tilt=35.0),
      Element("E", 6, 3, 7.2, up=-1), Element("E", 7, 0, 2.4))),
)  # fmt: skip
VIEW = (26.0, -19.0, -93.0)  # the rotation vector that turns the fold toward the reader

PER_RESIDUE, AROUND = 20, 48  # cells of the ribbon along and around the chain
TUBE, HELIX, STRAND, HEAD = 0.36, 1.35, 1.15, 2.5  # half widths of the ribbon in angstroms
# The key light and four dim lights around the viewer, each with its strength.
LIGHTS = ((-0.45, 0.6, 0.7), (1, 0, 0.7), (-1, 0, 0.7), (0, 1, 0.7), (0, -1, 0.7))
STRENGTHS = (0.45, 0.12, 0.12, 0.12, 0.12)


def unit(vectors: Any) -> Array:
    """Return the vectors scaled to length 1 along the last axis."""
    return np.asarray(vectors) / np.linalg.norm(vectors, axis=-1, keepdims=True)


def rotation(degrees: Any) -> Array:
    """Return the matrix of a rotation vector in degrees (Rodrigues' formula)."""
    angle = np.radians(np.linalg.norm(degrees)) + 1e-12
    x, y, z = np.radians(degrees) / angle
    cross = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    return np.eye(3) + np.sin(angle) * cross + (1.0 - np.cos(angle)) * cross @ cross


def place(element: Element, twist: float) -> Array:
    """Return the C-alpha atoms of an ideal helix or strand on its twisted sheet."""
    count = np.arange(element.size)[:, None]
    along = count - (element.size - 1) / 2
    if element.kind == "H":  # right-handed: 1.5 rise, 100 degrees and 2.3 radius per residue
        axis = element.up * rotation((0.0, 0.0, element.tilt))[:, 0]
        side = unit(np.cross(axis, [0.0, 0.0, 1.0]))
        angle = np.radians(100.0) * count
        atoms = 1.5 * along * axis + [0.0, 0.0, element.above]
        atoms += 2.3 * (np.cos(angle) * side + np.sin(angle) * np.cross(axis, side))
    else:  # 3.3 rise per residue, pleated by 0.95 to either side of the sheet
        normal = unit(np.hstack([0 * along, np.radians(twist) * 3.3 * along, 0 * along + 4.8]))
        atoms = 3.3 * along * [1.0, 0.0, 0.0] + 0.95 * (-1.0) ** count * normal
        atoms = atoms[:: element.up]
    return atoms @ rotation((0.0, twist * element.across / 4.8, 0.0)).T + [0, element.across, 0]


def restrain(chain: Array, free: Array, steps: int) -> Array:
    """Pull the free residues toward bonds of 3.8 angstroms and push clashing atoms apart."""
    low = np.select([SEPARATION == 1, SEPARATION == 2], [3.8, 5.3], 4.8)
    high = np.select([SEPARATION == 1, SEPARATION == 2], [3.8, 7.0], np.inf)
    weight = np.select([SEPARATION == 0, SEPARATION == 1], [0.0, 0.45], 0.2)
    for _ in range(steps):
        offsets = chain[None] - chain[:, None]
        lengths = np.sqrt((offsets**2).sum(axis=-1) + 1e-12)
        pull = weight * (lengths - np.clip(lengths, low, high)) / lengths
        chain = chain + free[:, None] * (pull[..., None] * offsets).sum(axis=1)
    return chain


def build_fold() -> tuple[Array, list[Span], Array]:
    """Return the C-alpha trace, turned for the figure, its elements and a mask of its loops."""
    pieces: list[Array] = []
    spans: list[Span] = []
    tail, gap = np.zeros((1, 3)), 0  # the residue before the next loop, and that loop's length
    for twist, turn, center, elements in FOLD:
        parts = [place(element, twist) for element in elements]
        middle = np.concatenate(parts).mean(axis=0)
        for element, part in zip(elements, parts):
            atoms = (part - middle) @ rotation(turn).T + center
            # A loop starts as an arch that points away from the domain; the restraints close it.
            step = np.arange(1, gap + 1)[:, None] / (gap + 1)
            arch = 6.0 * np.sin(np.pi * step) * unit((tail + atoms[:1]) / 2 - center)
            pieces += [tail + step * (atoms[:1] - tail) + arch, atoms]
            start = sum(map(len, pieces)) - element.size
            spans.append((element.kind, start, start + element.size - 1))
            tail, gap = atoms[-1:], element.loop
    loops = np.ones(N, dtype=bool)
    loops[np.concatenate([np.arange(start, stop + 1) for _, start, stop in spans])] = False
    chain = restrain(np.concatenate(pieces), loops, 2000)
    return (chain - chain.mean(axis=0)) @ rotation(VIEW).T, spans, loops


def simulate_predictions(chain: Array, loops: Array, rng: np.random.Generator) -> Array:
    """Return predictions of the chain: elastic fluctuations plus a hinge at the linker.

    The network is an anisotropic network model: springs join all pairs of residues, with a
    stiffness that falls as 1/r^2. They are 12 times softer at a loop residue, which lacks the
    packing of a helix or a sheet, and stiffer between neighbors along the chain. Restraints then
    repair the bonds and the clashes that the two motions leave.
    """
    offsets = chain[:, None] - chain[None]
    squares = (offsets**2).sum(axis=-1) + np.eye(N)
    springs = np.where(loops[:, None] | loops, 1.0 / 12.0, 1.0) / squares
    springs *= np.select([SEPARATION == 0, SEPARATION == 1, SEPARATION == 2], [0.0, 30.0, 5.0], 1.0)
    hessian = -np.einsum("ij,ija,ijb->iajb", springs / squares, offsets, offsets)
    hessian[np.arange(N), :, np.arange(N), :] = -hessian.sum(axis=2)
    stiffness, modes = np.linalg.eigh(hessian.reshape(3 * N, 3 * N))
    # The square root of the thermal covariance, without the rigid motions. Unlike the modes, it does
    # not depend on the signs that the solver picks.
    root = (modes[:, 6:] / np.sqrt(stiffness[6:])) @ modes[:, 6:].T
    root *= FLUCTUATION / np.sqrt((root**2).sum() / N)

    pivot = chain[DOMAIN == 0].mean(axis=0)
    share = np.interp(np.arange(1, N + 1), LINKER, (0.0, 1.0))  # the linker takes up the turn
    predictions = []
    for _ in range(N_PREDICTIONS):
        moved = chain + (root @ rng.normal(size=3 * N)).reshape(N, 3)
        hinge = rng.normal(0.0, HINGE, 3)
        turns = np.array([rotation(part * hinge) for part in share])
        moved = np.einsum("iab,ib->ia", turns, moved - pivot) + pivot
        predictions.append(restrain(moved, np.ones(N), 150))
    return np.array(predictions)


def distances(chain: Array) -> Array:
    """Return the matrix of C-alpha distances."""
    return np.linalg.norm(chain[:, None] - chain[None], axis=-1)


def closeness(distance: Array) -> Array:
    """Return the shade of a distance in the contact map: 1 in contact, then from 0.5 down to 0."""
    return np.where(
        distance < CONTACT, 1.0, 0.5 * np.clip((FAR - distance) / (FAR - CONTACT), 0, 1)
    )


def lddt(predicted: Array, reference: Array) -> Array:
    """Return the C-alpha lDDT of each residue, 0 to 100, from two distance matrices.

    It is the share of the distances below 15 angstroms that a prediction keeps within 0.5, 1,
    2 and 4 angstroms, averaged over the four tolerances.
    """
    near = (reference < 15.0) & (SEPARATION > 0)
    error = np.abs(predicted - reference)
    kept = [((error < limit) & near).sum(axis=1) for limit in (0.5, 1.0, 2.0, 4.0)]
    return 100.0 * np.mean(kept, axis=0) / near.sum(axis=1)


def superpose(chain: Array, target: Array, weights: Array) -> Array:
    """Return one copy of the chain per row of weights, fitted onto the target (Kabsch)."""
    weights = weights / weights.sum(axis=1, keepdims=True)
    centered = chain - (weights @ chain)[:, None]
    goal = target - (weights @ target)[:, None]
    u, _, vt = np.linalg.svd(np.einsum("ji,jia,jib->jab", weights, centered, goal))
    u[:, :, -1] *= np.sign(np.linalg.det(u @ vt))[:, None]  # rotations only, no reflections
    return centered @ u @ vt + (weights @ target)[:, None]


def aligned_error(predicted: Array, reference: Array) -> Array:
    """Return the error at each residue (column) after a fit around each residue (row).

    A C-alpha trace has no backbone frame to align, so each fit weights the residues of the same
    domain by a Gaussian of their distance, 8 angstroms wide; the linker fits on both domains.
    """
    same = (DOMAIN[:, None] == DOMAIN) | (DOMAIN[:, None] == 0)
    weights = np.exp(-((distances(reference) / 8.0) ** 2) / 2) * same
    return np.linalg.norm(superpose(predicted, reference, weights) - reference, axis=-1)


def extend(values: Array) -> Array:
    """Add one row at each end that continues the values in a straight line."""
    return np.concatenate([2 * values[:1] - values[1:2], values, 2 * values[-1:] - values[-2:-1]])


def spline(points: Array, steps: int) -> Array:
    """Return the Catmull-Rom curve through the points, with ``steps`` samples per interval."""
    where = np.arange((len(points) - 1) * steps + 1) / steps
    first = np.minimum(where.astype(int), len(points) - 2)
    t = (where - first)[:, None]
    a, b, c, d = (extend(points)[first + shift] for shift in range(4))
    return b + t * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (3 * (b - c) + d - a))) / 2


def ribbon(chain: Array, spans: list[Span]) -> tuple[Array, Array]:
    """Return the surface of a ribbon drawing: points and normals, by length and around.

    Loops are tubes, helices flat coils and strands flat arrows. The flat side follows the
    normal of three consecutive C-alpha atoms, which lies along a helix and across a strand.
    """
    inner = np.concatenate([np.arange(start + 1, stop) for _, start, stop in spans])
    wide = unit(np.cross(chain[inner] - chain[inner - 1], chain[inner + 1] - chain[inner]))
    wide[1:] *= np.cumprod(np.sign((wide[1:] * wide[:-1]).sum(axis=1)))[:, None]  # no flips
    guide = np.hstack([chain, *(np.interp(np.arange(N), inner, w)[:, None] for w in wide.T)])
    longer = extend(guide)
    for kind, start, stop in spans:
        if kind == "E":  # an average over neighbors cancels the pleats
            part = longer[start : stop + 3]
            guide[start : stop + 1] = (part[:-2] + 2 * part[1:-1] + part[2:]) / 4
    center, across = np.hsplit(spline(guide, PER_RESIDUE), 2)
    along = unit(np.gradient(center, axis=0))
    across = unit(across - (across * along).sum(axis=1, keepdims=True) * along)

    where = np.arange(len(center)) / PER_RESIDUE
    width, thickness = np.full((2, len(center)), TUBE)
    power = np.full(len(center), 2.0)  # 2 for a round section, more for a rectangular one
    for kind, start, stop in spans:
        if kind == "H":  # a helix opens over 1.5 residues
            opening = np.clip(np.minimum(where - start + 0.5, stop + 0.5 - where) / 1.5, 0.0, 1.0)
            width += (HELIX - TUBE) * opening
            thickness += (0.25 - TUBE) * opening
            power += opening
        else:  # the head of an arrow is 1.9 residues long
            inside = (where >= start) & (where <= stop)
            head = (stop - where[inside]) / 1.9
            width[inside] = np.where(head < 1.0, TUBE + (HEAD - TUBE) * head, STRAND)
            thickness[inside], power[inside] = 0.3, 5.0
    width[[0, -1]] = thickness[[0, -1]] = 0.01  # close the ends of the chain
    angle = np.linspace(0.0, 2 * np.pi, AROUND + 1)[:, None]
    size = (np.abs(np.cos(angle)) ** power + np.abs(np.sin(angle)) ** power) ** (-1.0 / power)
    flat, high = width * size * np.cos(angle), thickness * size * np.sin(angle)
    points = center + flat[..., None] * across + high[..., None] * np.cross(along, across)
    around = np.gradient(points, axis=0)
    around[[0, -1]] = points[1] - points[-2]  # the section is closed
    return points, unit(np.cross(around, np.gradient(points, axis=1)))


def cells(grid: Array) -> Array:
    """Return the four corners of every cell of a surface grid."""
    corners = [grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]]
    return np.stack(corners, axis=2).reshape(-1, 4, 3)


def shade(points: Array, normals: Array, base: Array, atoms: Array) -> Array:
    """Return the lit colors of surface points, with soft shadows and fog that adds depth."""
    bright = np.full(len(points), 0.5)
    for light, strength in zip(unit(LIGHTS), STRENGTHS):
        shadow = np.zeros(len(points))
        for atom in atoms:  # an atom dims the points within about 2 angstroms of its shadow
            offsets = atom - points
            height = offsets @ light
            shadow += np.exp((height**2 - (offsets**2).sum(axis=1)) / 8.0) * (height > 2.0)
        bright += strength * np.exp(-0.4 * shadow) * np.clip(normals @ light, 0.0, None)
    halfway = unit(unit(LIGHTS)[0] + np.array([0.0, 0.0, 1.0]))
    shine = 0.15 * np.clip(normals @ halfway, 0.0, None) ** 40
    colors = np.clip(base * bright[:, None] + shine[:, None], 0.0, 1.0)
    fog = 0.4 * (points[:, 2:].max() - points[:, 2:]) / np.ptp(points[:, 2])
    return colors * (1.0 - fog) + fog


def draw_molecule(ax: Axes, chain: Array, spans: list[Span], score: Array, kept: Array) -> None:
    """Draw the ribbon and the contacts between the domains, the farthest parts first."""
    points, normals = ribbon(chain, spans)
    faces, facing = cells(points), cells(normals).mean(axis=1)
    near = facing[:, 2] > 0.0
    residue = np.tile(np.arange(points.shape[1] - 1) / PER_RESIDUE, AROUND)[near]
    base = CONFIDENCE(LDDT_RANGE(np.interp(residue, np.arange(N), score)))[:, :3]
    lit = shade(faces[near].mean(axis=1), facing[near], base, chain)
    # The far side of the ribbon, slightly swollen, shows as a dark outline of the near side.
    outline = cells(points + 0.1 * normals)[~near]
    # A contact is a row of 12 dashes, cells without area that show only their edge. They are
    # heavier than the traces behind the fold, to differ from them without color (C6).
    first, second = np.nonzero(np.isfinite(kept) & ACROSS)
    start, along = chain[first, None], (chain[second] - chain[first])[:, None] / 11.5
    dashes = [start + along * (np.arange(12)[:, None] + shift) for shift in (0.0, 0.5, 0.5, 0.0)]

    corners: Any = np.concatenate([faces[near], outline, np.stack(dashes, 2).reshape(-1, 4, 3)])
    coral = np.repeat(BETWEEN_LINES(kept[first, second])[:, :3], 12, axis=0)
    colors = np.concatenate([lit, np.tile([0.2, 0.2, 0.25], (len(outline), 1)), coral])
    order = np.argsort(corners[..., 2].mean(axis=1), kind="stable")
    part = np.repeat([0, 1, 2], [len(lit), len(outline), len(coral)])[order]
    style: dict[str, Any] = {
        "facecolors": np.round(colors[order] * 48) / 48,  # fine steps keep the file small
        "edgecolors": "face",
        "linewidths": np.array([0.25, 0.25, 1.3])[part],
        "antialiaseds": part > 0,  # smooth edges would show the seams between the cells
        "rasterized": True,  # some 150,000 cells (L11)
    }
    ax.add_collection(PolyCollection(corners[order, :, :2], **style))


def draw_hero(ax: Axes, chain: Array, predictions: Array) -> None:
    """Draw Domain 2 of the predictions behind the molecule, with labels and a scale bar."""
    traces = [spline(prediction[DOMAIN == 2], 6)[:, :2] for prediction in predictions]
    # Each trace covers a wider white one, so that crossing traces stay apart.
    pairs = [trace for trace in traces for _ in range(2)]
    style: dict[str, Any] = {"colors": ["white", GRAY.fill], "linewidths": [2.2, 1.0]}
    ax.add_collection(LineCollection(pairs, zorder=0, clip_on=False, **style))
    half = HERO[2] / 2 * ANGSTROMS_PER_INCH
    ax.set(xlim=(-half, half), ylim=(HERO_LOW, HERO_LOW + HERO[3] * ANGSTROMS_PER_INCH))
    ax.axis("off")
    ax.text(chain[0, 0] - 1.8, chain[0, 1] - 3.0, "1", ha="right")
    ax.text(chain[-1, 0] + 0.8, chain[-1, 1] + 0.8, f"{N}")
    ax.text(-19.4, -10.0, "Domain 1")
    ax.text(19.4, 33.9, "Domain 2", ha="right", va="top")
    ax.text(19.4, 32.15, f"{len(traces)} predictions", ha="right", va="top", color=GRAY.edge)
    # The scale bar starts at a point on the inch grid and spans 10 angstroms of this axes. It is
    # as thin as an axis line (L1).
    x, y = ax.transData.inverted().transform(ax.figure.dpi_scale_trans.transform(SCALE_BAR))
    ax.plot([x, x + 10.0], [y, y], color="black", linewidth=0.8, solid_capstyle="butt")
    ax.text(x + 5.0, y - 0.6, "10 \u00c5", ha="center", va="top")


def draw_kept(ax: Axes, moved: Array, between: Array, other: Array) -> None:
    """Draw the share of the contacts that each prediction keeps against its Domain 2 RMSD."""
    dots: dict[str, Any] = {"s": 22, "linewidths": 0.5, "alpha": mpp.SCATTER_ALPHA}  # L7
    for share, pair, marker in ((other, GRAY, "s"), (between, CORAL, "o")):
        dots |= {"color": pair.fill, "edgecolor": pair.edge, "marker": marker}
        ax.scatter(moved, 100 * share, clip_on=False, **dots)
    # Each name stands to the right of its marks: in the row of the squares, beside the circles.
    ax.text(10, 88, "Elsewhere", color=GRAY.edge, ha="right", va="center")
    ax.text(10, 25, "Between domains", color=CORAL.edge, ha="right", va="center")
    ax.set(xlim=(0, 10), ylim=(0, 100), ylabel="Contacts kept (%)")
    ax.set_xlabel("Domain 2 RMSD (\u00c5)")
    ax.xaxis.set_major_locator(MultipleLocator(2))
    ax.yaxis.set_major_locator(MultipleLocator(50))


def draw_track(ax: Axes, spans: list[Span], *, vertical: bool = False) -> None:
    """Draw helices as rounded bars, strands as arrows and domains as named bars on a line."""

    def fill(along: Any, across: Any, color: str = GRAY.edge) -> None:
        ax.fill(*((across, along) if vertical else (along, across)), color=color, linewidth=0)

    fill([1, N, N, 1], [0.46, 0.46, 0.54, 0.54])
    for name, first, last in spans:
        start, stop = first + 0.5, last + 1.5  # residue numbers count from 1
        if name == "H":
            turn = np.linspace(0.0, 2 * np.pi, 61)
            cap = 0.3 * TRACK * N / MAP_SIZE  # the radius of the round ends, in residues
            middle = np.where(np.cos(turn) > 0, stop - cap, start + cap)
            fill(middle + cap * np.cos(turn), 0.5 + 0.3 * np.sin(turn))
        elif name == "E":
            neck = stop - 3.5
            along = [start, neck, neck, stop, neck, neck, start]
            fill(along, [0.25, 0.25, 0.0, 0.5, 1.0, 0.75, 0.75])
        else:
            fill([start, stop, stop, start], [0, 0, 1, 1], GRAY.fill)
            x, y = [(start + stop) / 2, 0.5][:: -1 if vertical else 1]
            ax.text(x, y, name, rotation=90 * vertical, ha="center", va="center")
    ax.set(**({"xlim": (0, 1), "ylim": (N + 0.5, 0.5)} if vertical else {"ylim": (0, 1)}))
    ax.axis("off")


def draw_arcs(ax: Axes, kept: Array) -> None:
    """Draw one arc per long-range contact of the reference, darker the more predictions keep it."""
    angle = np.linspace(0.0, np.pi, 60)
    # The contacts between the domains are also three times as wide and on top, to differ
    # without color (C6).
    for group, colors, width in ((~ACROSS, ELSEWHERE_LINES, 0.4), (ACROSS, BETWEEN_LINES, 1.2)):
        first, second = np.nonzero(np.isfinite(kept) & group)
        middle, half = (first + second)[:, None] / 2 + 1, (second - first)[:, None] / 2
        arcs = np.stack([middle - half * np.cos(angle), 2 * half * np.sin(angle)], axis=-1)
        shades = colors(kept[first, second])
        ax.add_collection(LineCollection(list(arcs), colors=shades, linewidths=width))
    ax.text(0, 1, "Long-range contacts", color=GRAY.edge, va="top", transform=ax.transAxes)
    ax.text(1, 1, "Between domains", color=CORAL.edge, ha="right", va="top", transform=ax.transAxes)
    ax.vlines(LINKER, 0.0, 127.0, color=GRAY.fill, linewidth=0.5, zorder=0)
    ax.set_ylim(0.0, 150.0)  # the separation along the chain, with room for the text
    ax.axis("off")


def draw_map(ax: Axes, values: Array, label: str, line: str, **kwargs: Any) -> ScalarMappable:
    """Draw a matrix with residue 1 at the top left and lines at the borders of the linker."""
    image = ax.imshow(values, extent=(0.5, N + 0.5, N + 0.5, 0.5), aspect="auto", **kwargs)
    for border in LINKER:
        ax.axhline(border, color=line, linewidth=0.5)
        ax.axvline(border, color=line, linewidth=0.5)
    ax.tick_params(axis="x", labelbottom=False)
    ax.tick_params(axis="y", pad=LABEL_PAD)  # the labels go outside the track beside the map
    ax.yaxis.set_major_locator(MultipleLocator(50))
    ax.set_ylabel(label)
    return image


def outline_between(ax: Axes) -> None:
    """Draw a box around the two blocks of a map that hold the pairs between the domains."""
    one, two = (0.5, LINKER[0] - 0.5), (LINKER[1], N + 0.5 - LINKER[1])  # start and size of each
    # Above the lines at the linker, below the axis lines, and whole at the open edges of the map.
    box: dict[str, Any] = {"fill": False, "edgecolor": CORAL.edge, "linewidth": 0.8}
    for (left, width), (top, height) in ((two, one), (one, two)):
        ax.add_patch(Rectangle((left, top), width, height, zorder=2.2, clip_on=False, **box))


def draw_color_bar(
    fig: Figure, box: Any, colors: ScalarMappable, label: str, **kwargs: Any
) -> Axes:
    """Draw a color bar in a box in inches, with lighter lines than a panel (L10)."""
    cax = mpp.add_axes_inches(fig, *box)
    bar = fig.colorbar(colors, cax=cax, **kwargs)
    bar.set_label(label)
    bar.outline.set_linewidth(0.6)
    cax.tick_params(length=2.5)
    cax.tick_params(axis="x", pad=4.5)  # level with the tick labels of a panel
    middle = box[1] + box[3] / 2
    cax.yaxis.set_label_coords(BAR_LABEL, middle, transform=fig.dpi_scale_trans)
    return cax


def draw_contact_bars(fig: Figure) -> None:
    """Draw the scales of the two halves of the contact map, one narrow bar per group of pairs."""
    shades = closeness(np.linspace(0.0, FAR, 200))
    for left, group in ((BAR_LEFT, ELSEWHERE), (BAR_LEFT + BAR / 2, BETWEEN)):
        near = ScalarMappable(Normalize(0, FAR), ListedColormap(group(shades)))
        often = ScalarMappable(Normalize(0, 100), group)
        upper, lower = ((left, CONTACT_MAP + shift, BAR / 2, 0.9) for shift in (1.1, 0.0))
        ticks = MultipleLocator(CONTACT / 2)  # so that one tick marks the limit of a contact
        for cax in (
            draw_color_bar(fig, upper, near, "C\u03b1 distance (\u00c5)", ticks=ticks),
            draw_color_bar(fig, lower, often, "In contact (%)"),
        ):
            cax.yaxis.set_visible(group is BETWEEN)


def draw_score(ax: Axes, scores: Array) -> None:
    """Draw the mean score along the chain over the 10th to 90th percentile of predictions."""
    x, mean = np.arange(1, N + 1), scores.mean(axis=0)
    low, high = np.percentile(scores, (10, 90), axis=0)
    ax.vlines(LINKER, 40, 100, color=GRAY.fill, linewidth=0.5, zorder=0)
    ax.fill_between(x, low, high, color=GRAY.fill, alpha=mpp.BAND_ALPHA, linewidth=0)
    points = np.stack([x, mean], axis=1)
    pieces = list(np.stack([points[:-1], points[1:]], axis=1))
    line = LineCollection(pieces, cmap=CONFIDENCE, norm=LDDT_RANGE, linewidth=1.2, capstyle="round")
    line.set_array((mean[1:] + mean[:-1]) / 2)
    ax.add_collection(line)
    ax.set(xlim=(0.5, N + 0.5), ylim=(40, 100), xlabel="Residue")
    ax.set_ylabel("C\u03b1 lDDT", labelpad=LABEL_PAD)
    ax.xaxis.set_major_locator(MultipleLocator(50))
    ax.yaxis.set_major_locator(MultipleLocator(20))


def main() -> None:
    """Simulate the predictions, measure them and draw the figure."""
    chain, spans, loops = build_fold()
    # The seed was chosen after a look at the seeds 0 to 15, so the scatter is one realization and
    # not a test of its trend. The Spearman rank correlation between the share of the contacts
    # between the domains that a prediction keeps and the RMSD of its Domain 2 is -0.53 for this
    # seed, the sixth strongest, and runs from -0.05 to -0.81 over the 16 (median -0.42).
    predictions = simulate_predictions(chain, loops, np.random.default_rng(2))
    reference = distances(chain)
    predicted = np.array([distances(prediction) for prediction in predictions])
    scores = np.array([lddt(matrix, reference) for matrix in predicted])
    error = np.mean([aligned_error(prediction, chain) for prediction in predictions], axis=0)
    fitted = np.array([superpose(p, chain, (DOMAIN == 1)[None])[0] for p in predictions])
    moved = np.sqrt(((fitted - chain)[:, DOMAIN == 2] ** 2).sum(axis=-1).mean(axis=1))  # RMSD
    made = predicted < CONTACT
    long_range = np.triu(reference < CONTACT, LONG_RANGE)
    # The shares of these contacts are recall: the 2 to 70 long-range contacts that a prediction
    # makes and the reference lacks do not lower them.
    kept = np.where(long_range, made.mean(axis=0), np.nan)
    halves = np.where(np.tri(N, dtype=bool), made.mean(axis=0), closeness(reference))

    fig = plt.figure(figsize=(7.0, 7.0))
    ax_hero = mpp.add_axes_inches(fig, *HERO)
    draw_molecule(ax_hero, chain, spans, scores.mean(axis=0), kept)
    draw_hero(ax_hero, chain, fitted)
    ax_kept = mpp.add_axes_inches(fig, *KEPT)
    draw_kept(ax_kept, moved, *(made[:, long_range & g].mean(axis=1) for g in (ACROSS, ~ACROSS)))

    # The panels of the right column share the residue axis.
    column: dict[str, Any] = {"left": MAP_LEFT, "width": MAP_SIZE}
    ax_score = mpp.add_axes_inches(fig, bottom=ROW, height=ROW_HEIGHT, **column)
    column["sharex"] = ax_score
    draw_score(ax_score, scores)
    draw_arcs(mpp.add_axes_inches(fig, bottom=6.0, height=0.9, **column), kept)
    ax_map = mpp.add_axes_inches(fig, bottom=CONTACT_MAP, height=MAP_SIZE, **column)
    colors = np.where(ACROSS[..., None], BETWEEN(halves), ELSEWHERE(halves))
    draw_map(ax_map, colors, "Residue", GRAY.fill)
    outline_between(ax_map)  # a gray print cannot tell these blocks by their hue (C6)
    ax_map.text(147, 63, "Reference", ha="right", va="center")
    ax_map.text(4, 104, "Predictions", va="center")
    ax_error = mpp.add_axes_inches(fig, bottom=ERROR_MAP, height=MAP_SIZE, **column)
    limits = {"cmap": CONFIDENCE.reversed(), "vmin": 0.0, "vmax": 12.0}
    image = draw_map(ax_error, error, "Aligned residue", "white", **limits)
    domains = [("Domain 1", 0, 91), ("Domain 2", 98, N - 1)]
    for ax, bottom, names in ((ax_map, CONTACT_MAP, spans), (ax_error, ERROR_MAP, domains)):
        top = bottom + MAP_SIZE + 0.05
        draw_track(mpp.add_axes_inches(fig, bottom=top, height=TRACK, **column), names)
        side = mpp.add_axes_inches(fig, TRACK_LEFT, bottom, TRACK, MAP_SIZE, sharey=ax)
        draw_track(side, names, vertical=True)

    lddt_colors = ScalarMappable(LDDT_RANGE, CONFIDENCE)
    draw_color_bar(fig, LDDT_BAR, lddt_colors, "C\u03b1 lDDT", orientation="horizontal")
    draw_color_bar(fig, (BAR_LEFT, ERROR_MAP, BAR, MAP_SIZE), image, "Aligned error (\u00c5)")
    draw_contact_bars(fig)
    # The residue axes count 150 items and end at the last one (L12).
    mpp.assert_figure(fig, ignore={"axis-ends"}, warnings_as_errors=True)
    save(fig, "showcase_contacts")


if __name__ == "__main__":
    require_arial()
    plt.style.use(PERSONAL)
    if problems := mpp.check_palette(PALETTE):
        raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))
    main()
