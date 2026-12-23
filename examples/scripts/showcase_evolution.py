"""A simulated directed-evolution campaign on an explicit epistatic fitness landscape.

The hero panel is the lineage: every variant that was carried forward, as a tree whose horizontal
axis is the round and whose branches carry the measured activity of the variant they lead to. A
branch that stops early is a lineage that was dropped; dotted leaders align every tip with the
matrix beside it, which marks the positions where that tip differs from the parent. On the right,
the activity of each round's library and the trade-off against folding stability; below, the final
library as a sequence logo and what every substitution gained where it was made.

Everything is computed from one seeded model. The landscape is an NK model over ``N_POSITIONS``
positions and the 20 amino acids with K = 2: contribution i is read with the residues at i, i + 1
(circular) and one drawn partner, so only coupled pairs can be epistatic. Activity is the sum of
the contributions, as log10 fold change against the parent, and the assay adds Gaussian noise.
A substitution also costs ``COST_MEAN`` kcal/mol of folding stability plus a term with correlation
``COST_RHO`` to the activity it gains, so the trade-off is part of the landscape. Each of the ten
rounds makes ``LIBRARY`` mutants of the variants carried forward, one or two substitutions each,
assays them, discards those above the stability cutoff and carries the ``POOL`` most active on.
``SEED`` is one of the seeds whose campaign meets the assertions of ``check_campaign``.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
from _common import PERSONAL, require_arial, save
from matplotlib import pyplot as plt
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch, Rectangle
from matplotlib.textpath import TextPath
from matplotlib.ticker import FixedLocator, MultipleLocator
from matplotlib.transforms import Affine2D
from numpy.typing import NDArray

import mplplots as mpp

# The style is applied on import, before the logo measures its letters below: they are the
# style's own glyphs, and the font that draws them is the one its rcParams resolve.
require_arial()
plt.style.use(PERSONAL)

# --- Colors ---------------------------------------------------------------------------------
# Activity is the magnitude every panel shares, so it keeps viridis everywhere (C8). Two roles
# carry the rest, each used as the palette means it (C2): the fill where the mark is an area,
# the edge where it is a glyph or a thin line.
PARENT = mpp.ColorPair(fill="#cccccc", edge="#7a7a7a")
SUBSTITUTION = mpp.ColorPair(fill="#bfe3df", edge="#1f8a83")
FRONTIER = mpp.ColorPair(fill="#efc6da", edge="#b8447a")  # rose keeps clear of viridis (C6)
PALETTE = {"parent": PARENT, "substitution": SUBSTITUTION, "frontier": FRONTIER}
if problems := mpp.check_palette(PALETTE):
    raise SystemExit("The palette breaks the palette rules:\n" + "\n".join(problems))

ACTIVITY_MAP = "viridis"
# A parent residue in the logo is a third member of the gray family (C4): pale enough to stay
# apart from the teal letters in grayscale, solid enough to read. A residue too short to read is
# paler still, so that the letters carry the panel. The matrix marks only the substituted
# positions, in the middle of the teal family, so that a clade reads as a block of columns.
UNCHANGED = mpp.lighten(PARENT.edge, 0.44)
FAINT = mpp.lighten(UNCHANGED, 0.25)
MATRIX = mpp.darken(SUBSTITUTION.fill, 0.3)

# --- Layout, in inches ----------------------------------------------------------------------
FIG_WIDTH, FIG_HEIGHT = 7.00, 7.00
TOP_BOTTOM, TOP_TOP = 3.05, 6.50  # the hero row and the right column share both edges
TREE_LEFT, TREE_WIDTH = 0.50, 2.05
STRIP_LEFT, STRIP_WIDTH = 2.65, 1.45
RIGHT_LEFT, RIGHT_WIDTH, RIGHT_HEIGHT = 4.70, 2.10, 1.50
ROUNDS_BOTTOM = 5.00
BAR_BOTTOM, BAR_WIDTH, BAR_HEIGHT = 6.70, 1.30, 0.10  # the color bar, above the tree it reads
KEY_BOTTOM = 6.75  # the two legends, on the line of the color bar's title
LOW_BOTTOM, LOW_HEIGHT = 0.40, 2.10
LOGO_WIDTH = 3.60  # the logo spans the tree and the matrix, the square scatter the right column

# --- Marks ----------------------------------------------------------------------------------
Marks = dict[str, Any]  # the keywords that give one kind of mark its look
BRANCH_WIDTH = (2.1, 1.1)  # the tree's trunk and its last branches, at 58 tips in 3.45 in
CURVE_WIDTH = 0.8  # the outline of a distribution
DOTS = (0.0, (1.0, 2.0))  # the dotted leader from a tip to its row of the matrix
LEADER: Marks = {"color": "#bdbdbd", "linewidth": 0.45, "linestyle": DOTS, "clip_on": False}
RULE: Marks = {"color": "#e5e5e5", "linewidth": 0.5}  # the column boundaries, between the marks
CLOUD: Marks = {"s": 1.6, "linewidths": 0, "rasterized": True}  # 1440 variants per panel (L11)
NODE_DOT = 3.5  # the dot of a variant carried forward, where the two clouds meet
TIP: Marks = {"s": 2.5, "linewidths": 0, "zorder": 3, "clip_on": False}  # where a lineage ends
RINGED: Marks = {"s": 20, "facecolor": "none", "linewidths": 0.9, "zorder": 5, "clip_on": False}
# The emphasized series of a panel: the best of each round, and the front of the campaign (L4).
TRACE: Marks = {"color": FRONTIER.edge, "linewidth": 1.2, "alpha": mpp.LINE_ALPHA, "zorder": 4}
DASHED: Marks = {**TRACE, "linestyle": (0.0, (2.5, 2.0))}  # the front where nothing was assayed
TEXT: Marks = {"color": PARENT.edge}  # a label on the data, in the quiet role of the palette
LABEL: Marks = {  # a label with a leader that reaches both the text and the mark it names
    "textcoords": "data",
    "arrowprops": {"arrowstyle": "-", "color": PARENT.edge, "linewidth": 0.5, "shrinkB": 3.5},
    **TEXT,
}
FIT: Marks = {"color": PARENT.edge, "linewidth": 1.4, "alpha": mpp.LINE_ALPHA, "zorder": 3}  # L4
KEY: Marks = {"loc": "lower left", "ncols": 2, "handlelength": 1.0}  # a key above a panel
# A dot in a key stands at the size and in the color of the dots it reads, without the black
# face and the 1 pt edge that the style gives a marker.
DOT_KEY: Marks = {"marker": "o", "linestyle": "none", "markeredgewidth": 0.0}
FRONT_DOT: Marks = {"facecolor": FRONTIER.fill, "edgecolor": FRONTIER.edge, "linewidths": 0.5}
EFFECT_DOT: Marks = {"s": 14, "linewidths": 0.3, "edgecolor": "white", "zorder": 2}  # 160 of them
MARK = (0.82, 0.90)  # the width and the height of a substitution's mark, of its cell
LOGO_SLOT = 0.86  # the widest a logo letter is drawn, of the 1.0 that a position gets
LOGO_TOP = 3.0  # bits, the height of the logo panel's axis
LOGO_FLOOR = 0.25  # bits; below it a residue is a pale block, not a letter one could read
BEST_LABEL = (0.25, 2.3)  # round and row of the tree's one label, left of the upper clade

# --- Model ----------------------------------------------------------------------------------
ALPHABET = "ACDEFGHIKLMNPQRSTVWY"
N_LETTERS = len(ALPHABET)
N_POSITIONS = 12
N_ROUNDS = 10
LIBRARY = 144  # variants assayed per round
POOL = 12  # variants carried to the next round
ASSAY_NOISE = 0.08  # log10 fold, one standard deviation
CONTRIBUTION = 0.6  # the upper end of one position's contribution, in log10 fold
COST_SD = 0.9  # kcal/mol, the spread of a substitution's folding cost
COST_MEAN = 0.4  # kcal/mol, its mean
COST_RHO = 0.85  # correlation of that cost with the activity the substitution gains
DDG_CUTOFF = 4.0  # kcal/mol; variants above it are not carried forward
ACTIVITY_LIMITS = (-1.0, 4.0)  # log10 fold, the range the two right-hand panels share
DDG_LIMITS = (-4.0, 8.0)  # kcal/mol, the range of the assayed variants
EFFECT_LIMITS = (-1.0, 1.5)  # log10 fold, the range of one substitution's effect
BIN_WIDTH = 0.2  # log10 fold, the bin grid every round's distribution shares (E7)
EDGES = np.arange(ACTIVITY_LIMITS[0], ACTIVITY_LIMITS[1] + 0.5 * BIN_WIDTH, BIN_WIDTH)
SEED = 31

# The logo's letters are the style's own glyphs, measured once at unit size. Its panel is wider
# than it is tall, in position units against bits, and a letter keeps its shape in what it is
# drawn at, so its width is read against that shape.
LOGO_SHAPE = (LOGO_WIDTH / (N_POSITIONS + 0.2)) / (LOW_HEIGHT / LOGO_TOP)
FONT = FontProperties(family=["sans-serif"])
GLYPHS = {c: TextPath((0.0, 0.0), c, size=1.0, prop=FONT) for c in ALPHABET}


@dataclass(frozen=True)
class Landscape:
    """The simulated landscape and the parent it is measured against."""

    neighbors: NDArray[np.int_]  # the three positions each contribution is read with
    table: NDArray[np.float64]  # what every residue triple contributes, by position
    parent: NDArray[np.int_]  # the parent sequence, as indices into ALPHABET
    base: float  # the parent's activity, the zero of every gain
    singles: NDArray[np.float64]  # every single mutant of the parent, against the parent
    costs: NDArray[np.float64]  # the folding cost of every residue, in kcal/mol


@dataclass(frozen=True)
class Campaign:
    """What the rounds produced: ``node_`` per variant carried forward, ``lib_`` per assay."""

    node_round: NDArray[np.int_]  # the round of each variant carried forward, the parent first
    node_parent: NDArray[np.int_]  # its parent's index here, -1 for the parent itself
    node_gain: NDArray[np.float64]  # its measured activity, in log10 fold over the parent
    node_ddg: NDArray[np.float64]  # its folding cost, in kcal/mol
    node_seq: NDArray[np.int_]  # its sequence
    lib_round: NDArray[np.int_]  # round, activity and cost of every variant assayed
    lib_gain: NDArray[np.float64]
    lib_ddg: NDArray[np.float64]
    final: NDArray[np.int_]  # the sequences of the last round's library


@dataclass(frozen=True)
class Effects:
    """Every substitution of the campaign twice over, its background, and the fit between them."""

    alone: NDArray[np.float64]  # its effect in the parent sequence, in log10 fold
    in_context: NDArray[np.float64]  # its effect in the background it was made in
    background: NDArray[np.float64]  # the activity of that background
    slope: float  # the least-squares line of in_context on alone
    intercept: float


def activity(
    seqs: NDArray[np.int_], neighbors: NDArray[np.int_], table: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Return the landscape activity of each sequence, as the sum of its contributions."""
    total = np.zeros(len(seqs))
    for position, (first, second, third) in enumerate(neighbors):
        total += table[position, seqs[:, first], seqs[:, second], seqs[:, third]]
    return total


def build_landscape(rng: np.random.Generator) -> Landscape:
    """Draw the coupling graph, the contributions, the parent and the folding costs."""
    index = np.arange(N_POSITIONS)
    partners = np.array([
        rng.choice([j for j in range(N_POSITIONS) if j not in (i, (i + 1) % N_POSITIONS)])
        for i in index
    ])
    neighbors = np.stack([index, (index + 1) % N_POSITIONS, partners], axis=1)
    table = rng.uniform(0.0, CONTRIBUTION, (N_POSITIONS, N_LETTERS, N_LETTERS, N_LETTERS))
    parent = rng.integers(0, N_LETTERS, N_POSITIONS)
    base = float(activity(parent[None], neighbors, table)[0])
    singles = np.zeros((N_POSITIONS, N_LETTERS))
    for position in range(N_POSITIONS):
        seqs = np.tile(parent, (N_LETTERS, 1))
        seqs[:, position] = np.arange(N_LETTERS)
        singles[position] = activity(seqs, neighbors, table) - base
    # The substitutions that raise activity are the ones that tend to destabilize the fold.
    standard = (singles - singles.mean(axis=1, keepdims=True)) / singles.std(axis=1, keepdims=True)
    independent = rng.standard_normal(singles.shape)
    costs = COST_MEAN + COST_SD * (COST_RHO * standard + np.sqrt(1.0 - COST_RHO**2) * independent)
    costs[index, parent] = 0.0  # the parent is the reference for both objectives
    return Landscape(neighbors, table, parent, base, singles, costs)


def mutate(seqs: NDArray[np.int_], rng: np.random.Generator) -> NDArray[np.int_]:
    """Return copies of the sequences with one substitution each, two in half of them."""
    out = seqs.copy()
    rows = np.arange(len(out))
    first = rng.integers(0, N_POSITIONS, len(out))
    second = (first + rng.integers(1, N_POSITIONS, len(out))) % N_POSITIONS  # never first
    both = rng.random(len(out)) < 0.5
    for places, active in ((first, np.ones(len(out), dtype=bool)), (second, both)):
        where = rows[active]
        step = rng.integers(1, N_LETTERS, where.size)  # 1 to 19 lands on another residue
        out[where, places[active]] = (out[where, places[active]] + step) % N_LETTERS
    return out


def run_campaign(rng: np.random.Generator, landscape: Landscape) -> Campaign:
    """Run the rounds of mutagenesis, assay and selection on the landscape."""
    index = np.arange(N_POSITIONS)
    seqs = [landscape.parent]
    nodes = [(0.0, -1.0, 0.0, 0.0)]  # round, the parent's index here, activity, folding cost
    library: list[NDArray[np.float64]] = []  # the round, activity and cost of every assay
    pool, kids = np.array([0]), landscape.parent[None]
    for step in range(1, N_ROUNDS + 1):
        origin = np.repeat(pool, LIBRARY // pool.size)
        kids = mutate(np.stack([seqs[i] for i in origin]), rng)
        gain = activity(kids, landscape.neighbors, landscape.table) - landscape.base
        gain += rng.normal(0.0, ASSAY_NOISE, len(kids))  # the assay, not the landscape
        ddg = landscape.costs[index[None, :], kids].sum(axis=1)  # the parent's residues cost 0
        library.append(np.stack([np.full(len(kids), step, dtype=float), gain, ddg]))
        passing = np.flatnonzero(ddg <= DDG_CUTOFF)
        chosen = passing[np.argsort(-gain[passing])][:POOL]
        pool = np.arange(len(seqs), len(seqs) + chosen.size)
        for child in chosen:
            seqs.append(kids[child])
            nodes.append((step, origin[child], gain[child], ddg[child]))
    node, lib = np.array(nodes).T, np.concatenate(library, axis=1)
    return Campaign(
        node_round=node[0].astype(int),
        node_parent=node[1].astype(int),
        node_gain=node[2],
        node_ddg=node[3],
        node_seq=np.stack(seqs),
        lib_round=lib[0].astype(int),
        lib_gain=lib[1],
        lib_ddg=lib[2],
        final=kids,
    )


def tree_layout(
    node_parent: NDArray[np.int_], node_gain: NDArray[np.float64]
) -> tuple[NDArray[np.int_], NDArray[np.float64]]:
    """Return the tips from the top row down, and the row of every node, without crossings.

    Children are visited in order of subtree size, then activity, so the long lineages run along
    one edge and the tips of one clade stay together. Parents come first in ``node_parent``.
    """
    children: list[list[int]] = [[] for _ in node_parent]
    for child, parent in enumerate(node_parent):
        if parent >= 0:
            children[parent].append(child)
    size = np.ones(len(node_parent), dtype=int)
    for node in range(len(node_parent) - 1, -1, -1):  # children have the larger index
        if children[node]:
            size[node] = sum(size[child] for child in children[node])
            children[node].sort(key=lambda child: (-size[child], -node_gain[child]))
    tips, stack = [], [0]
    while stack:
        node = stack.pop()
        stack.extend(reversed(children[node]))
        if not children[node]:
            tips.append(node)
    rows = np.zeros(len(node_parent))
    rows[tips] = np.arange(len(tips), dtype=float)
    for node in range(len(node_parent) - 1, -1, -1):
        if children[node]:
            rows[node] = np.mean([rows[child] for child in children[node]])
    return np.array(tips), rows


def branch_collection(
    starts: NDArray[np.float64], ends: NDArray[np.float64], norm: Normalize, steps: int = 16
) -> LineCollection:
    """Return the branches as smooth curves colored by activity along their length.

    ``starts`` and ``ends`` hold the round, row and activity at each branch's two ends. A branch
    runs one round and bends as a cubic smoothstep in the row, so a lineage reads as one path
    instead of a staircase, and thins as it divides. The segments are stacked in path order, so
    that each keeps the color and the width of the sample it covers.
    """
    fraction = np.linspace(0.0, 1.0, steps + 1)
    smooth = fraction**2 * (3.0 - 2.0 * fraction)
    weights = np.stack([fraction, smooth, smooth], axis=1)  # round linear, row and activity smooth
    points = starts[:, None, :] + weights[None, :, :] * (ends - starts)[:, None, :]
    segments = np.stack([points[:, :-1, :2], points[:, 1:, :2]], axis=2)
    middle = 0.5 * (points[:, :-1, :] + points[:, 1:, :])
    widths = BRANCH_WIDTH[0] + (BRANCH_WIDTH[1] - BRANCH_WIDTH[0]) * middle[:, :, 0] / N_ROUNDS
    lines = LineCollection(
        list(segments.reshape(-1, 2, 2)),
        cmap=ACTIVITY_MAP,
        norm=norm,
        linewidths=widths.reshape(-1),
        capstyle="round",
        clip_on=False,
    )
    lines.set_array(middle[:, :, 2].reshape(-1))
    return lines


def substitution_effects(landscape: Landscape, run: Campaign) -> Effects:
    """Return what every substitution of the campaign gave, twice over, with its background.

    A variant carried forward differs at one or two positions from the variant it came from. For
    each of those the entry holds the effect of that substitution in the parent sequence, its
    effect in the background it was made in, and the activity of that background. All three come
    from the landscape, without the assay's noise, so their difference is epistasis and nothing
    else, and the least-squares line of the one on the other measures it.
    """
    child = np.flatnonzero(run.node_parent >= 0)
    after, before = run.node_seq[child], run.node_seq[run.node_parent[child]]
    rows, places = np.nonzero(after != before)
    which, background = np.arange(rows.size), before[rows]
    made = background.copy()
    made[which, places] = after[rows, places]
    alone = landscape.singles[places, made[which, places]]
    alone -= landscape.singles[places, background[which, places]]
    base = activity(background, landscape.neighbors, landscape.table)
    in_context = activity(made, landscape.neighbors, landscape.table) - base
    slope, intercept = np.polyfit(alone, in_context, 1)
    return Effects(alone, in_context, base - landscape.base, float(slope), float(intercept))


def logo_heights(seqs: NDArray[np.int_]) -> NDArray[np.float64]:
    """Return the height in bits of every residue at every position of a library.

    A position carries ``log2(20) - H - e`` bits, with ``H`` the Shannon entropy of its residue
    frequencies and ``e`` Schneider's small-sample correction, shared out by frequency.
    """
    counts = np.stack([np.bincount(s, minlength=N_LETTERS) for s in seqs.T])
    frequency = counts / len(seqs)
    present = np.where(frequency > 0.0, frequency, 1.0)  # log2(1) = 0 drops absent residues
    correction = (N_LETTERS - 1) / (2.0 * np.log(2.0) * len(seqs))  # Schneider's, in bits
    entropy = -(frequency * np.log2(present)).sum(axis=1)
    return frequency * np.clip(np.log2(N_LETTERS) - entropy - correction, 0.0, None)[:, None]


def letter_patch(letter: str, center: float, bottom: float, height: float) -> PathPatch:
    """Return one letter of a logo as the font's outline, scaled to its information.

    The letter stands as many bits tall as its residue carries, so its height alone is the
    quantity drawn, and it is drawn at the proportions it has in the font, up to the width of
    its slot. A tall letter is condensed into the slot, as a sequence logo condenses it; a short
    one keeps its shape instead of flattening, and a narrow glyph keeps the stroke of its
    neighbors instead of spreading into a block.
    """
    box = GLYPHS[letter].get_extents()
    across = min(height * (box.width / box.height) / LOGO_SHAPE, LOGO_SLOT)
    scale = (
        Affine2D()
        .translate(-box.x0, -box.y0)
        .scale(across / box.width, height / box.height)
        .translate(center - 0.5 * across, bottom)
    )
    return PathPatch(scale.transform_path(GLYPHS[letter]), linewidth=0.0)


def pareto_front(cost: NDArray[np.float64], gain: NDArray[np.float64]) -> NDArray[np.int_]:
    """Return the variants that no other variant beats in both objectives, by rising cost."""
    order = np.argsort(cost, kind="stable")
    rising = np.maximum.accumulate(gain[order])  # the best gain up to each cost, in that order
    return order[np.r_[True, np.diff(rising) > 0.0]]  # where a variant reaches a new best


def check_campaign(run: Campaign, effects: Effects) -> None:
    """Assert of the simulated data everything the panels claim of it."""
    # A substitution made in the parent itself is its own control, so the two effects agree
    # there, and elsewhere they differ by epistasis alone: a substitution that helps in the
    # parent gives less where it was made, which is what the fitted slope measures.
    at_parent = effects.background == 0.0
    assert np.allclose(effects.alone[at_parent], effects.in_context[at_parent])
    assert np.abs(effects.in_context - effects.alone).max() > 0.1
    helpful = effects.alone > 0.0
    assert effects.in_context[helpful].mean() < effects.alone[helpful].mean()
    assert 0.0 < effects.slope < 0.9
    # No logo stack is taller than log2 of the alphabet, no variant was carried forward above
    # the stability cutoff, no assayed variant beats a point of the front in both objectives,
    # and every assayed variant lands in a bin of the grid the ten distributions share.
    front = pareto_front(run.lib_ddg, run.lib_gain)
    assert logo_heights(run.final).sum(axis=1).max() <= np.log2(N_LETTERS)
    assert run.node_ddg.max() <= DDG_CUTOFF
    assert not (
        (run.lib_ddg[:, None] < run.lib_ddg[front]) & (run.lib_gain[:, None] > run.lib_gain[front])
    ).any()
    assert np.histogram(run.lib_gain, EDGES)[0].sum() == run.lib_gain.size


def draw_tree(
    ax: Axes, run: Campaign, tips: NDArray[np.int_], rows: NDArray[np.float64], norm: Normalize
) -> None:
    """Draw the lineage, one branch per variant carried forward, and name the best of them."""
    child = np.flatnonzero(run.node_parent >= 0)
    parent_of = run.node_parent[child]
    at = (run.node_round, rows, run.node_gain)  # the three coordinates of every node
    starts = np.stack([value[parent_of] for value in at], axis=1)
    ends = np.stack([value[child] for value in at], axis=1)
    ax.add_collection(branch_collection(starts.astype(float), ends.astype(float), norm))
    # Every tip is led to its row of the matrix, across the gutter between the two panels.
    reach = N_ROUNDS * (1.0 + (STRIP_LEFT - TREE_LEFT - TREE_WIDTH) / TREE_WIDTH)
    ax.hlines(rows[tips], run.node_round[tips], reach, **LEADER)
    ax.scatter(  # where each lineage ends, in the color of its activity
        run.node_round[tips], rows[tips], c=run.node_gain[tips], cmap=ACTIVITY_MAP, norm=norm, **TIP
    )
    champion = int(np.argmax(run.node_gain))  # of every variant carried forward, not of the tips
    champion_at = (float(run.node_round[champion]), float(rows[champion]))
    ax.scatter(*champion_at, edgecolor=FRONTIER.edge, **RINGED)
    mpp.auto_ticks(ax, left=0, right=N_ROUNDS)
    ax.set_ylim(len(tips) - 0.5, -0.5)  # row 0 at the top, beside the first row of the matrix
    ax.set_xlabel("Round")
    ax.yaxis.set_visible(False)
    ax.spines["left"].set_visible(False)
    # The one label of the panel stands in the clear field left of the upper clade, where only
    # its leader crosses a branch.
    ax.annotate("Best variant", champion_at, BEST_LABEL, ha="left", va="center", **LABEL)


def draw_matrix(ax: Axes, parent: NDArray[np.int_], seqs: NDArray[np.int_]) -> None:
    """Draw the substitutions of every tip, on the rows of the tree beside it.

    The mark is inset in its cell across but nearly fills it down, so that a clade, whose tips
    carry the same substitutions, reads as a block of columns while the positions stay apart.
    """
    row, place = np.nonzero(seqs != parent)
    marks = [Rectangle((x - 0.5 * MARK[0], y - 0.5 * MARK[1]), *MARK) for y, x in zip(row, place)]
    ax.add_collection(PatchCollection(marks, facecolor=MATRIX, linewidth=0.0))
    ax.vlines(np.arange(N_POSITIONS - 1) + 0.5, -0.5, len(seqs) - 0.5, **RULE)
    ax.set(xlim=(-0.5, N_POSITIONS - 0.5), ylim=(len(seqs) - 0.5, -0.5))  # the cells, exactly
    ax.spines["left"].set_visible(False)  # a strip panel keeps its bottom spine alone (L1)
    ax.set_xticks(range(0, N_POSITIONS, 2), [str(p) for p in range(1, N_POSITIONS + 1, 2)])
    ax.xaxis.set_minor_locator(FixedLocator(list(range(N_POSITIONS))))
    ax.set_xlabel("Position")
    ax.yaxis.set_visible(False)


def draw_keys(fig: Figure, strip_ax: Axes, rounds_ax: Axes, norm: Normalize) -> None:
    """Draw the keys in one band above the panels they read.

    The color bar gives the activity of a branch, of a tip and of a dot of the last panel, and
    takes the ticks below it and its title above, as the other figures of the gallery do. The
    two legends name a cell of the matrix and the two kinds of dot of the right-hand column.
    """
    bar_ax = mpp.add_axes_inches(fig, TREE_LEFT, BAR_BOTTOM, BAR_WIDTH, BAR_HEIGHT)
    bar = fig.colorbar(
        plt.cm.ScalarMappable(norm=norm, cmap=ACTIVITY_MAP), cax=bar_ax, orientation="horizontal"
    )
    bar.outline.set_linewidth(0.6)
    bar_ax.xaxis.set_major_locator(MultipleLocator(1.0))  # 1 log10 fold, where only 5 ticks fit
    bar_ax.tick_params(axis="x", length=2.5)  # the bar's own axis, not its short one
    bar_ax.set_title("Activity (log$_{10}$ fold over parent)", pad=3)
    cell_keys = [  # the two cells of the matrix, outlined alike so the empty one has a shape
        Rectangle((0, 0), 1, 1, facecolor=tone, edgecolor=UNCHANGED, linewidth=0.5)
        for tone in (MATRIX, "white")
    ]
    dot_keys = [  # the dots of both right-hand panels, in their color and at their size
        Line2D([], [], markerfacecolor=tone, markersize=np.sqrt(size), **DOT_KEY)
        for tone, size in ((PARENT.fill, CLOUD["s"]), (PARENT.edge, NODE_DOT))
    ]
    cell_names, dot_names = ["Substituted", "Parent residue"], ["Assayed", "Carried forward"]
    mpp.legend_inches(strip_ax, STRIP_LEFT, KEY_BOTTOM, handles=cell_keys, labels=cell_names, **KEY)
    mpp.legend_inches(rounds_ax, RIGHT_LEFT, KEY_BOTTOM, handles=dot_keys, labels=dot_names, **KEY)


def draw_rounds(ax: Axes, run: Campaign, norm: Normalize) -> None:
    """Draw each round's library as half a binned distribution, with its variants beside it."""
    centers = 0.5 * (EDGES[:-1] + EDGES[1:])
    jitter_rng = np.random.default_rng(SEED + 1)  # its own stream, so the model's cannot move it
    for step in range(1, N_ROUNDS + 1):
        values = run.lib_gain[run.lib_round == step]
        counts, _ = np.histogram(values, EDGES)
        occupied = np.flatnonzero(counts)
        inside = slice(occupied[0], occupied[-1] + 1)
        # The outline closes on the lowest and the highest variant of the round, so that no tip
        # of it reaches past the data it bins.
        lowest, highest = values.min(), values.max()
        place = np.r_[lowest, np.clip(centers[inside], lowest, highest), highest]
        width = np.r_[0.0, 0.42 * counts[inside] / counts.max(), 0.0]
        color = plt.get_cmap(ACTIVITY_MAP)(norm(np.median(values)))
        ax.fill_betweenx(place, step, step + width, facecolor=color, alpha=0.85, linewidth=0.0)
        ax.plot(step + width, place, color=mpp.darken(color, 0.3), linewidth=CURVE_WIDTH)
        jitter = jitter_rng.uniform(step - 0.40, step - 0.08, values.size)
        ax.scatter(jitter, values, color=PARENT.fill, **CLOUD)
    steps = np.arange(1, N_ROUNDS + 1)
    best = np.array([run.lib_gain[run.lib_round == step].max() for step in steps])
    ax.plot(steps - 0.24, best, **TRACE)
    ax.axhline(0.0, zorder=3, **mpp.REFERENCE_LINE)
    ax.text(10.5, -0.12, "Parent", ha="right", va="top", **TEXT)
    ax.text(0.55, 3.95, "Best of round", ha="left", va="top", color=FRONTIER.edge)
    mpp.auto_ticks(
        ax, left=0.4, right=N_ROUNDS + 0.6, bottom=ACTIVITY_LIMITS[0], top=ACTIVITY_LIMITS[1]
    )
    ax.set_xticks(range(2, N_ROUNDS + 1, 2), [str(step) for step in range(2, N_ROUNDS + 1, 2)])
    ax.xaxis.set_minor_locator(FixedLocator(list(steps)))
    ax.set_xlabel("Round")


def draw_trade(ax: Axes, run: Campaign) -> None:
    """Draw activity against folding cost, with the front of the whole campaign."""
    front = pareto_front(run.lib_ddg, run.lib_gain)
    ax.scatter(run.lib_ddg, run.lib_gain, color=PARENT.fill, **CLOUD)
    ax.scatter(run.node_ddg, run.node_gain, s=NODE_DOT, color=PARENT.edge, linewidths=0, zorder=2)
    ax.step(run.lib_ddg[front], run.lib_gain[front], where="post", **TRACE)
    last = front[-1]  # nothing assayed beyond the front's last point dominates it, at any cost
    ax.plot([run.lib_ddg[last], DDG_LIMITS[1]], np.repeat(run.lib_gain[last], 2), **DASHED)
    ax.scatter(run.lib_ddg[front], run.lib_gain[front], s=12, zorder=5, **FRONT_DOT)
    ax.axhline(0.0, zorder=3, **mpp.REFERENCE_LINE)
    ax.axvline(0.0, zorder=3, **mpp.REFERENCE_LINE)
    # The rejected range is marked on the axis it belongs to, below the cloud, where a shaded
    # span cannot dim the dots in it and the label clears both reference lines and the front.
    ax.axvspan(DDG_CUTOFF, DDG_LIMITS[1], 0.0, 0.04, facecolor=PARENT.fill, linewidth=0.0)
    ax.text(DDG_LIMITS[1], -0.70, "Above the cutoff", ha="right", va="bottom", **TEXT)
    ax.text(-3.8, 3.95, "Front", ha="left", va="top", color=FRONTIER.edge)
    ax.text(DDG_LIMITS[0] + 0.1, 0.1, "Parent", ha="left", va="bottom", **TEXT)
    mpp.auto_ticks(ax, left=DDG_LIMITS[0], right=DDG_LIMITS[1])
    ax.set_xlabel("Folding cost \u0394\u0394$G$ (kcal mol$^{-1}$)")


def draw_logo(ax: Axes, parent: NDArray[np.int_], heights: NDArray[np.float64]) -> None:
    """Draw the final library as a sequence logo, each letter scaled to its information."""
    for position in range(N_POSITIONS):
        bottom = 0.0
        for letter in np.argsort(heights[position]):
            height = float(heights[position][letter])
            patch: Patch
            if height >= LOGO_FLOOR:
                patch = letter_patch(ALPHABET[letter], position + 1.0, bottom, height)
                patch.set_facecolor(UNCHANGED if letter == parent[position] else SUBSTITUTION.edge)
            else:  # too short to read as a letter: a pale block the width of its slot, which
                # keeps the stack its full height and leaves the letters to carry the panel
                patch = Rectangle((position + 1.0 - 0.5 * LOGO_SLOT, bottom), LOGO_SLOT, height)
                patch.set(facecolor=FAINT, linewidth=0.0)
            ax.add_patch(patch)
            bottom += height
    mpp.auto_ticks(ax, left=0.4, right=N_POSITIONS + 0.6, bottom=0.0, top=LOGO_TOP)
    ax.set_xticks(range(1, N_POSITIONS + 1, 2), [str(p) for p in range(1, N_POSITIONS + 1, 2)])
    ax.xaxis.set_minor_locator(FixedLocator(list(range(1, N_POSITIONS + 1))))
    ax.set(xlabel="Position", ylabel="Information (bits)")


def draw_effects(ax: Axes, effects: Effects, norm: Normalize) -> None:
    """Draw what a substitution gave where it was made against what it gives in the parent."""
    ax.axline((0.0, 0.0), slope=1.0, zorder=1, **mpp.REFERENCE_LINE)
    dots: Marks = {"c": effects.background, "cmap": ACTIVITY_MAP, "norm": norm, **EFFECT_DOT}
    ax.scatter(effects.alone, effects.in_context, **dots)
    span = np.array([effects.alone.min(), effects.alone.max()])  # the fit spans its data alone
    ax.plot(span, effects.slope * span + effects.intercept, **FIT)
    low, high = EFFECT_LIMITS
    # Each line is named beside itself, in the empty corner on its own side: the identity line
    # is labeled to the left of where it leaves the panel, the fit beyond its right end (S8).
    ax.text(high - 0.35, high, "No epistasis", ha="right", va="top", **TEXT)
    ax.text(span[1] + 0.06, effects.slope * span[1] + effects.intercept, "Fit", va="center", **TEXT)
    mpp.auto_ticks(ax, left=low, right=high, bottom=low, top=high)
    ax.set(
        xlabel="Effect in the parent (log$_{10}$ fold)",
        ylabel="Effect where it was made (log$_{10}$ fold)",
    )


def draw(landscape: Landscape, run: Campaign, effects: Effects) -> Figure:
    """Lay the panels out in inches and draw the campaign into them."""
    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT))
    top_height = TOP_TOP - TOP_BOTTOM
    tree_ax = mpp.add_axes_inches(fig, TREE_LEFT, TOP_BOTTOM, TREE_WIDTH, top_height)
    strip_ax = mpp.add_axes_inches(fig, STRIP_LEFT, TOP_BOTTOM, STRIP_WIDTH, top_height)
    rounds_ax = mpp.add_axes_inches(fig, RIGHT_LEFT, ROUNDS_BOTTOM, RIGHT_WIDTH, RIGHT_HEIGHT)
    trade_ax = mpp.add_axes_inches(
        fig, RIGHT_LEFT, TOP_BOTTOM, RIGHT_WIDTH, RIGHT_HEIGHT, sharey=rounds_ax
    )
    logo_ax = mpp.add_axes_inches(fig, TREE_LEFT, LOW_BOTTOM, LOGO_WIDTH, LOW_HEIGHT)
    effect_ax = mpp.add_axes_inches(fig, RIGHT_LEFT, LOW_BOTTOM, RIGHT_WIDTH, LOW_HEIGHT)

    norm = Normalize(0.0, np.ceil(run.node_gain.max()))
    tips, rows = tree_layout(run.node_parent, run.node_gain)
    draw_tree(tree_ax, run, tips, rows, norm)
    draw_matrix(strip_ax, landscape.parent, run.node_seq[tips])
    draw_keys(fig, strip_ax, rounds_ax, norm)
    draw_rounds(rounds_ax, run, norm)
    draw_trade(trade_ax, run)
    draw_logo(logo_ax, landscape.parent, logo_heights(run.final))
    draw_effects(effect_ax, effects, norm)
    # Both panels on the right read the same activity axis, so one label serves them (S7).
    mpp.add_shared_ylabel(fig, [rounds_ax, trade_ax], "Activity (log$_{10}$ fold over parent)")
    return fig


def main() -> None:
    """Simulate the campaign, check what the panels claim of it, and draw and save the figure."""
    rng = np.random.default_rng(SEED)
    landscape = build_landscape(rng)
    run = run_campaign(rng, landscape)
    effects = substitution_effects(landscape, run)
    check_campaign(run, effects)
    fig = draw(landscape, run, effects)
    mpp.assert_figure(fig, warnings_as_errors=True)
    save(fig, "showcase_evolution")


if __name__ == "__main__":
    main()
