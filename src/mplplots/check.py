"""Check a figure against a packaged style and the style guide's rules.

``check_figure`` returns the issues it finds; ``assert_figure`` raises ``StyleError`` on errors
and, if there are none, emits a ``StyleWarning`` for each warning. The expected values (text sizes
and weights, font list, spine width, hidden spines, legend frame, minus sign) are read from the
named style's file, so the check follows the style instead of restating it.

Only artists that are drawn are inspected: visible, with visible ancestors, and for text,
non-empty. Each message names the artist: its role, its text and the index of its axes in
``fig.axes`` (``axes 0``; an inset or secondary axes of it is ``axes 0 child 0``). The tick
labels of one axis that share a problem are reported in one message.
"""

from __future__ import annotations

import logging
import math
import re
import unicodedata
import warnings
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Literal, cast

import matplotlib.collections as mcollections
import matplotlib.colors as mcolors
import numpy as np
from matplotlib import cbook, font_manager, rc_params_from_file, rcParamsDefault
from matplotlib.artist import Artist
from matplotlib.axis import Axis, Tick
from matplotlib.figure import Figure, SubFigure
from matplotlib.font_manager import FontProperties
from matplotlib.layout_engine import PlaceHolderLayoutEngine
from matplotlib.legend import Legend
from matplotlib.lines import Line2D
from matplotlib.markers import CARETLEFT, MarkerStyle
from matplotlib.mathtext import MathTextParser, get_unicode_index
from matplotlib.patches import FancyArrowPatch, Patch
from matplotlib.quiver import QuiverKey
from matplotlib.spines import Spine
from matplotlib.table import Table
from matplotlib.text import Annotation, Text
from matplotlib.textpath import text_to_path
from matplotlib.transforms import Bbox, BboxBase, Transform

from mplplots.styles import DEFAULT_STYLE, style_path
from mplplots.utils import names_items

if TYPE_CHECKING:
    from matplotlib.axes._base import _AxesBase  # Axes, and SecondaryAxis among child axes
    from matplotlib.backend_bases import RendererBase
    from matplotlib.typing import RcKeyType  # Matplotlib 3.10+

__all__ = [
    "RULES",
    "Issue",
    "Severity",
    "StyleError",
    "StyleWarning",
    "assert_figure",
    "check_figure",
]

type Severity = Literal["error", "warning"]


@dataclass(frozen=True, slots=True)
class Issue:
    """One way in which a figure departs from a style.

    Attributes:
        rule: The rule id, a key of ``RULES``.
        severity: ``"error"`` or ``"warning"``.
        message: What is wrong, naming the artist: its role, its text and the index of its axes.
    """

    rule: str
    severity: Severity
    message: str


class StyleError(AssertionError):
    """Raised by ``assert_figure`` for a figure that breaks a rule, with one line per issue."""


class StyleWarning(UserWarning):
    """Emitted by ``assert_figure`` for each warning that ``check_figure`` reports."""


_RULE_TABLE: tuple[tuple[str, Severity, str], ...] = (
    (
        "font-size",
        "error",
        "Text whose size is neither one of the text sizes the style sets nor an allowed size.",
    ),
    (
        "font-weight",
        "error",
        "Text whose weight is neither one of the weights the style sets nor an allowed weight.",
    ),
    (
        "font-family",
        "error",
        "Text that resolves to a font outside the style's font.sans-serif, or whose math text takes"
        " a letter that the style's font lacks from another font.",
    ),
    (
        "font-fallback",
        "warning",
        "Text in a fallback font: the style's first-choice font is missing, or the style is not"
        " applied when the figure is checked.",
    ),
    ("script-glyph", "error", "Text with a precomposed superscript or subscript character."),
    (
        "missing-glyph",
        "error",
        "Text with a character that its font lacks, drawn as a box or, in math text, as a currency"
        " sign.",
    ),
    ("unicode-minus", "warning", "Text with U+2212 when the style sets axes.unicode_minus: False."),
    (
        "spine-width",
        "error",
        "A drawn spine whose line width differs from axes.linewidth, or a color bar outline whose"
        " width differs from the minor tick width.",
    ),
    ("open-spines", "warning", "A drawn top or right spine where the style hides it."),
    ("legend-frame", "error", "A legend with a frame when the style sets legend.frameon: False."),
    (
        "rasterized-text",
        "warning",
        "Text that would become part of an image in PDF and SVG, including an axis label or"
        " a tick label inside a rasterized layer.",
    ),
    (
        "axis-ends",
        "warning",
        "An axis of numbers, other than a color bar's, that starts or ends between major ticks.",
    ),
    ("layout-engine", "error", "A figure with a layout engine (tight or constrained)."),
    ("round-inches", "warning", "A figure or axes size or position off the 0.05 in grid."),
    ("off-canvas", "error", "Text or a legend that extends beyond the canvas."),
    (
        "text-overlap",
        "warning",
        "Texts whose drawn boxes overlap each other, or tick labels on one line that touch.",
    ),
    (
        "panel-letter",
        "warning",
        "Text other than a tick label that is a single letter (a, B, (c)), unless it is placed at"
        " a point in data coordinates.",
    ),
    (
        "default-color",
        "warning",
        "A line, patch, collection, text box or annotation arrow in a Matplotlib default-cycle"
        " color, or a legend key in one that no plotted mark has.",
    ),
)

RULES: Mapping[str, str] = MappingProxyType({
    rule: description for rule, _, description in _RULE_TABLE
})
"""The rule ids that ``check_figure`` applies, each with a one-line description."""

_SEVERITY: Mapping[str, Severity] = {rule: severity for rule, severity, _ in _RULE_TABLE}

_GRID_INCHES = 0.05
_GRID_TOLERANCE_INCHES = 0.001
_CANVAS_TOLERANCE_PIXELS = 0.5
_OVERLAP_TOLERANCE_POINTS = 1.0
_SIZE_TOLERANCE_POINTS = 1e-6
_TICK_TOLERANCE_POINTS = 0.1
# The rcParams that give text its size: the base size, then the size of each kind of text.
_TEXT_SIZE_KEYS: tuple[RcKeyType, ...] = (
    "font.size",
    "axes.labelsize",
    "axes.titlesize",
    "xtick.labelsize",
    "ytick.labelsize",
    "legend.fontsize",
    "legend.title_fontsize",
    "figure.titlesize",
    "figure.labelsize",
)
# The rcParams that give text its weight: the base weight, then the weight of each kind of text.
_TEXT_WEIGHT_KEYS: tuple[RcKeyType, ...] = (
    "font.weight",
    "axes.labelweight",
    "axes.titleweight",
    "figure.titleweight",
    "figure.labelweight",
)
# The names that messages give the numeric font weights.
_WEIGHT_NAMES: Mapping[int, str] = {
    100: "ultralight",
    200: "light",
    400: "regular",
    500: "medium",
    600: "semibold",
    700: "bold",
    800: "heavy",
    900: "black",
}
_SCRIPT_GLYPH = re.compile("[\u00b2\u00b3\u00b9\u1d2c-\u1d6a\u2070-\u209f\u2c7c]")
_MINUS_SIGN = "\u2212"
# A character with the combining marks after it, which a font can draw as one glyph.
_MARKED_CHARACTER = re.compile(".[\u0300-\u036f]*")
# What Matplotlib logs of a character that has no glyph in math text, which draws the character of
# this code, the currency sign, in its place.
_DUMMY_SYMBOL = re.compile(r"\[U\+([0-9a-f]+)\], substituting with a dummy symbol")
_DUMMY_CODE = 0xA4
# What Matplotlib logs of a symbol that the fonts of math text lack and that it takes from the fonts
# it falls back on, Computer Modern and STIX: the symbol as it is written, and the font.
_SUBSTITUTED_SYMBOL = re.compile(r"Substituting symbol (\S+) from (.+)")
# A character, also as math text: "A", "$x$", "$\alpha$".
_ONE_CHARACTER = re.compile(r".|\$(?:.|\\[A-Za-z]+)\$")
_PANEL_LETTER = re.compile(r"[A-Za-z]|\([A-Za-z]\)")
_LEGEND_TEXT_ROLES = frozenset({"legend label", "legend title"})
_GENERIC_FAMILIES = frozenset({"serif", "sans-serif", "sans", "cursive", "fantasy", "monospace"})
# Matplotlib's default color cycle is tab10; these are its ten hex values.
_DEFAULT_COLORS: Mapping[str, str] = {
    mcolors.to_hex(value): name for name, value in mcolors.TABLEAU_COLORS.items()
}
_NO_LINE = frozenset({"None", "none", "", " "})


@dataclass(frozen=True, slots=True)
class _Expected:
    """The values a style sets, falling back to Matplotlib's defaults for keys it omits.

    ``font_sizes`` and ``font_weights`` hold every size and weight that text takes under the
    style. A size key that the style omits takes Matplotlib's default, as it does when the style
    is applied over Matplotlib's defaults: the default of ``axes.titlesize``, ``"large"``, is
    1.2 times the style's ``font.size``. A relative size resolves against the style's
    ``font.size``, and an unset ``legend.title_fontsize`` is ``font.size``.
    """

    font_sizes: tuple[float, ...]
    font_weights: frozenset[int]
    font_list: tuple[str, ...]
    unicode_minus: bool
    spine_width: float
    colorbar_outline_width: float
    hide_top: bool
    hide_right: bool
    legend_frame: bool

    @classmethod
    def read(cls, style: str) -> _Expected:
        """Read the expected values from the file of a packaged style."""
        rc = rc_params_from_file(style_path(style), use_default_template=False)

        def value(key: RcKeyType) -> Any:
            """Return the style's value for a key, or Matplotlib's default."""
            return rc[key] if key in rc else rcParamsDefault[key]

        base = float(value("font.size"))
        sizes = {_points(value(key), base) for key in _TEXT_SIZE_KEYS}
        weights = {_numeric_weight(value(key)) for key in _TEXT_WEIGHT_KEYS}
        return cls(
            font_sizes=tuple(sorted(sizes)),
            font_weights=frozenset(int(weight) for weight in weights),
            font_list=tuple(value("font.sans-serif")),
            unicode_minus=bool(value("axes.unicode_minus")),
            spine_width=float(value("axes.linewidth")),
            colorbar_outline_width=float(value("xtick.minor.width")),
            hide_top=not value("axes.spines.top"),
            hide_right=not value("axes.spines.right"),
            legend_frame=bool(value("legend.frameon")),
        )


def _points(size: float | str | None, base: float) -> float:
    """Return an rcParams font size in points.

    A relative size (``"large"``) is a multiple of ``base``, the style's ``font.size``, as
    Matplotlib resolves it; ``None``, as an unset ``legend.title_fontsize`` is, means ``base``.
    """
    if size is None or isinstance(size, str):
        return font_manager.font_scalings[size] * base
    return float(size)


def _numeric_weight(weight: int | str) -> int | str:
    """Return a font weight as a number; a name that Matplotlib does not know stays as it is."""
    return font_manager.weight_dict.get(weight, weight) if isinstance(weight, str) else weight


@dataclass(frozen=True, slots=True)
class _Text:
    """A drawn text: the artist, where it is (``figure``, ``axes 0``) and its role there."""

    text: Text
    owner: str
    role: str
    measurable: bool = True


@dataclass(slots=True)
class _Scene:
    """The drawn artists of a figure that the rules inspect."""

    texts: list[_Text] = field(default_factory=list)
    legends: list[tuple[str, Legend]] = field(default_factory=list)
    axes: list[tuple[str, _AxesBase]] = field(default_factory=list)
    spines: list[tuple[str, str, Spine, _AxesBase]] = field(default_factory=list)
    marks: list[tuple[str, Artist]] = field(default_factory=list)
    ticks: Mapping[Axis, Sequence[Tick]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class _Context:
    """What every rule reads: the figure, its drawn artists and the expected values."""

    fig: Figure
    scene: _Scene
    expected: _Expected
    font_sizes: tuple[float, ...]
    font_weights: frozenset[int]


# --- Collecting the drawn artists ---------------------------------------------------------------


def _every_axes(fig: Figure) -> Iterator[_AxesBase]:
    """Yield the axes of a figure and their inset and secondary axes, depth first."""

    def walk(ax: _AxesBase) -> Iterator[_AxesBase]:
        """Yield an axes and, depth first, its child axes."""
        yield ax
        for child in ax.child_axes:
            yield from walk(child)

    for ax in fig.axes:
        yield from walk(ax)


def _is_drawn(artist: Artist) -> bool:
    """Return whether Matplotlib draws an artist whose figure or axes it draws.

    A visible artist is drawn, except an annotation (its text, its offset box) or a connection
    patch whose data point lies outside the axes.
    """
    # The private method with which their draw methods decide it.
    in_view = getattr(artist, "_check_xy", None)
    return artist.get_visible() and (not callable(in_view) or bool(in_view(None)))


class _TickRecorder:
    """Records the ticks that each axis of a figure draws.

    ``Axis.draw`` draws exactly the ticks that the private ``Axis._update_ticks`` returns: those
    inside the view interval, while the locator also proposes ticks just outside it. Calling
    ``_update_ticks`` again after the draw is not safe, because a 3D axis moves its tick labels
    after that call; so the recorder wraps it on each axis for the duration of the draw.
    """

    def __init__(self, axes: Iterable[_AxesBase]) -> None:
        """Prepare to record the ticks of every axis of the given axes."""
        self._axes = [axis for ax in axes for _, axis in _axis_items(ax)]
        self._hooked: list[Axis] = []
        self.drawn: dict[Axis, Sequence[Tick]] = {}

    def __enter__(self) -> _TickRecorder:
        """Wrap each axis's ``_update_ticks`` so that the draw records its ticks."""
        for axis in self._axes:
            update = getattr(axis, "_update_ticks", None)
            if callable(update) and "_update_ticks" not in vars(axis):
                vars(axis)["_update_ticks"] = self._recorder(axis, update)
                self._hooked.append(axis)
            elif axis not in self.drawn:
                # Without the private method, fall back to every tick the locator proposes.
                self.drawn[axis] = [*axis.get_major_ticks(), *axis.get_minor_ticks()]
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Remove the wrappers; an axis that drew no ticks records none."""
        for axis in self._hooked:
            vars(axis).pop("_update_ticks", None)
            self.drawn.setdefault(axis, [])

    def _recorder(
        self, axis: Axis, update: Callable[[], Sequence[Tick]]
    ) -> Callable[[], Sequence[Tick]]:
        """Return a wrapper of ``update`` that records the ticks it returns."""

        def record() -> Sequence[Tick]:
            """Return the ticks that the axis draws, recording them."""
            ticks = update()
            self.drawn[axis] = list(ticks)
            return ticks

        return record


def _scene(fig: Figure, ticks: Mapping[Axis, Sequence[Tick]]) -> _Scene:
    """Collect the drawn artists of a figure, given the ticks each axis drew."""
    scene = _Scene(ticks=ticks)
    if not fig.get_visible():
        return scene
    hidden: set[_AxesBase] = set()
    _collect_figure(fig, "figure", scene, hidden)
    for index, ax in enumerate(fig.axes):
        if ax not in hidden:
            _collect_axes(ax, f"axes {index}", scene)
    return scene


def _collect_figure(
    fig: Figure | SubFigure, owner: str, scene: _Scene, hidden: set[_AxesBase]
) -> None:
    """Add the drawn artists of a figure or subfigure and of its subfigures, but not its axes.

    The axes of a hidden subfigure go into ``hidden``.
    """
    for text in fig.texts:
        _add_text(scene, text, owner, _figure_text_role(fig, text))
    for legend in fig.legends:
        _add_legend(scene, owner, legend)
    scene.marks.extend((owner, mark) for mark in (*fig.lines, *fig.patches) if _is_drawn(mark))
    for artist in fig.artists:
        _add_artist(scene, owner, artist)
    for index, sub in enumerate(fig.subfigs):
        name = f"subfigure {index}" if owner == "figure" else f"{owner}.{index}"
        if sub.get_visible():
            _collect_figure(sub, name, scene, hidden)
        else:
            hidden.update(_subfigure_axes(sub))


def _subfigure_axes(sub: SubFigure) -> Iterator[_AxesBase]:
    """Yield the axes of a subfigure and of its nested subfigures."""
    yield from sub.axes
    for child in sub.subfigs:
        yield from _subfigure_axes(child)


def _figure_text_role(fig: Figure | SubFigure, text: Text) -> str:
    """Return the role of a figure-level text: title, x label, y label or text."""
    for attribute, role in (
        ("_suptitle", "title"),
        ("_supxlabel", "x label"),
        ("_supylabel", "y label"),
    ):
        if getattr(fig, attribute, None) is text:
            return role
    return "text"


def _collect_axes(ax: _AxesBase, owner: str, scene: _Scene) -> None:
    """Add a drawn axes, its texts, spines, legends and marks, and its child axes."""
    if not ax.get_visible():
        return
    if hasattr(ax, "_colorbar"):
        owner += " (color bar)"
    scene.axes.append((owner, ax))
    for title in (ax.title, getattr(ax, "_left_title", None), getattr(ax, "_right_title", None)):
        if isinstance(title, Text):
            _add_text(scene, title, owner, "title")
    # Axes3D sets axison to False and draws its axes itself while _axis3don is true.
    if ax.axison or getattr(ax, "_axis3don", False):
        for name, axis in _axis_items(ax):
            _collect_axis(axis, name, owner, scene)
    # Axes.draw draws the spines only when the axis and the frame are on.
    if ax.axison and ax.get_frame_on():
        scene.spines.extend(
            (owner, name, spine, ax) for name, spine in ax.spines.items() if spine.get_visible()
        )
    _collect_axes_texts(ax, owner, scene)
    if ax.legend_ is not None:
        _add_legend(scene, owner, ax.legend_)
    marks: Sequence[Artist] = (*ax.lines, *ax.patches, *ax.collections)
    scene.marks.extend((owner, mark) for mark in marks if _is_drawn(mark))
    for index, child in enumerate(ax.child_axes):
        _collect_axes(child, f"{owner} child {index}", scene)


def _collect_axes_texts(ax: _AxesBase, owner: str, scene: _Scene) -> None:
    """Add the texts and tables of an axes and the artists placed on it with ``add_artist``."""
    for artist in (*ax.texts, *ax.artists, *ax.tables):
        # A text placed in 3D (Text3D) moves to its projected position only during a draw, so its
        # extent after the draw is wrong and it is not measured.
        _add_artist(scene, owner, artist, measurable=not hasattr(artist, "get_position_3d"))


def _add_artist(scene: _Scene, owner: str, artist: Artist, *, measurable: bool = True) -> None:
    """Add a drawn artist of a figure or axes by its kind.

    A legend is added as a legend, a text or annotation as itself, a line, patch or collection
    as a mark, and any other artist (an offset box, a table) by the texts nested in it. The arrow
    of an annotation and the frame of an offset box are marks as well. This covers the artists
    placed with ``add_artist``, which a figure keeps in ``artists`` whatever their kind.
    """
    if not _is_drawn(artist):
        return
    if isinstance(artist, Legend):
        _add_legend(scene, owner, artist)
    elif isinstance(artist, Text):
        role = "annotation" if isinstance(artist, Annotation) else "text"
        _add_text(scene, artist, owner, role, measurable=measurable)
    elif isinstance(artist, (Line2D, Patch, mcollections.Collection)):
        scene.marks.append((owner, artist))
    else:
        role = "table text" if isinstance(artist, Table) else "text"
        for text in _nested_texts(artist):
            _add_text(scene, text, owner, role, measurable=measurable)
    for name in ("arrow_patch", "patch"):  # The arrow of an annotation, the frame of an offset box.
        patch = getattr(artist, name, None)
        if isinstance(patch, Patch) and patch.get_visible():
            scene.marks.append((owner, patch))


def _axis_items(ax: _AxesBase) -> list[tuple[str, Axis]]:
    """Return the axes' axis objects with their names: x, y and, in 3D, z."""
    items: list[tuple[str, Axis]] = [("x", ax.xaxis), ("y", ax.yaxis)]
    zaxis = getattr(ax, "zaxis", None)
    if isinstance(zaxis, Axis):
        items.append(("z", zaxis))
    return items


def _collect_axis(axis: Axis, name: str, owner: str, scene: _Scene) -> None:
    """Add the label, offset text and drawn tick labels of a drawn axis."""
    if not axis.get_visible():
        return
    _add_text(scene, axis.label, owner, f"{name} label")
    _add_text(scene, axis.offsetText, owner, f"{name} offset text")
    for tick in scene.ticks.get(axis, ()):
        if tick.get_visible():
            for label in (tick.label1, tick.label2):
                _add_text(scene, label, owner, f"{name} tick label")


def _nested_texts(artist: Artist) -> Iterator[Text]:
    """Yield the drawn texts inside an artist: a table, a quiver key or an offset box."""
    if isinstance(artist, Table):
        for cell in artist.get_celld().values():
            if cell.get_visible():
                yield cell.get_text()
        return
    if isinstance(artist, QuiverKey):  # Its label is not among its children.
        yield artist.text
        return
    for child in artist.get_children():
        if child.get_visible():
            if isinstance(child, Text):
                yield child
            yield from _nested_texts(child)


def _add_legend(scene: _Scene, owner: str, legend: Legend) -> None:
    """Add a drawn legend and its texts, once even if the figure holds it twice."""
    if not legend.get_visible() or any(legend is known for _, known in scene.legends):
        return
    scene.legends.append((owner, legend))
    for text in legend.texts:
        _add_text(scene, text, owner, "legend label")
    _add_text(scene, legend.get_title(), owner, "legend title")


def _add_text(scene: _Scene, text: Text, owner: str, role: str, *, measurable: bool = True) -> None:
    """Add a text if it is drawn, visible and not blank, and the box around it as a mark."""
    if not text.get_visible() or not text.get_text().strip():
        return
    scene.texts.append(_Text(text, owner, role, measurable))
    box = text.get_bbox_patch()
    if box is not None and box.get_visible():
        scene.marks.append((owner, box))


# --- Naming artists in messages -----------------------------------------------------------------


def _quote(text: str, limit: int = 40) -> str:
    """Return a text quoted for a message, shortened to ``limit`` characters."""
    return repr(text if len(text) <= limit else text[: limit - 3] + "...")


def _quote_all(texts: Sequence[str], limit: int = 4) -> str:
    """Return the first ``limit`` texts quoted and joined for a message."""
    quoted = [_quote(text) for text in texts[:limit]]
    if len(texts) > limit:
        quoted.append("...")
    return ", ".join(quoted)


def _legend_name(legend: Legend) -> str:
    """Return a legend's name for a message: its title, or else its entries."""
    title = legend.get_title().get_text()
    names = [title] if title else [text.get_text() for text in legend.texts]
    return f"legend {_quote_all(names)}" if names else "legend"


def _mark_name(mark: Artist) -> str:
    """Return a mark's name for a message: its type and its label, if it has one."""
    label = str(mark.get_label() or "")
    kind = type(mark).__name__
    return f"{kind} {_quote(label)}" if label and not label.startswith("_") else kind


def _texts(context: _Context, problem: Callable[[_Text], str | None]) -> Iterator[tuple[str, str]]:
    """Yield ``(subject, problem)`` for each text with a problem.

    The tick labels of one axis that share a problem are reported together.
    """
    ticks: dict[tuple[str, str, str], list[str]] = {}
    for item in context.scene.texts:
        found = problem(item)
        if found is None:
            continue
        if item.role.endswith("tick label"):
            ticks.setdefault((item.owner, item.role, found), []).append(item.text.get_text())
        else:
            yield f"{item.owner} {item.role} {_quote(item.text.get_text())}", found
    for (owner, role, found), labels in ticks.items():
        plural = "s" if len(labels) > 1 else ""
        yield f"{owner} {role}{plural} {_quote_all(labels)}", found


# --- The rules ----------------------------------------------------------------------------------

_Check = Callable[[_Context], Iterator[tuple[str, str]]]


def _alternatives(names: Sequence[str]) -> str:
    """Return names joined for a message: ``8``, ``regular or bold``, ``11, 12 or 14``."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"


def _check_font_size(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text whose size is neither one of the style's sizes nor an allowed size."""
    expected = _alternatives([f"{size:g}" for size in context.expected.font_sizes])

    def problem(item: _Text) -> str | None:
        """Return the text's wrong size, or ``None`` if it is allowed."""
        size = item.text.get_fontproperties().get_size_in_points()
        if any(math.isclose(size, ok, abs_tol=_SIZE_TOLERANCE_POINTS) for ok in context.font_sizes):
            return None
        return f"font size {size:g} pt, expected {expected} pt"

    return _texts(context, problem)


def _check_font_weight(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text whose weight is neither one of the style's weights nor an allowed one."""
    expected = _alternatives([
        _WEIGHT_NAMES.get(weight, str(weight)) for weight in sorted(context.expected.font_weights)
    ])

    def problem(item: _Text) -> str | None:
        """Return the text's wrong weight, or ``None`` if it is allowed."""
        weight = item.text.get_fontweight()
        if _numeric_weight(weight) in context.font_weights:
            return None
        return f"font weight {weight}, expected {expected}"

    return _texts(context, problem)


def _family(text: Text) -> str:
    """Return the family name of the font file that a text renders in."""
    return font_manager.get_font(font_manager.findfont(text.get_fontproperties())).family_name


def _substituted_letters(math: str, prop: FontProperties) -> dict[str, str]:
    """Return the letters of math text that Matplotlib takes from the fonts it falls back on.

    Returns:
        The font that each letter is drawn in, by the letter as it is written: a command or a
        character. A letter that no font has is drawn as a dummy and is not among them.
    """
    # A parser logs a line only once, as it caches its results, so a new one parses it. The draw
    # has logged the warnings already.
    with (
        _logged_warnings("matplotlib.mathtext") as warned,
        _logged_warnings("matplotlib.mathtext", "info") as notes,
    ):
        MathTextParser("path").parse(math, 72, prop)
    dummies = {int(code, 16) for message in warned for code in _DUMMY_SYMBOL.findall(message)}
    letters: dict[str, str] = {}
    for note in notes:
        match = _SUBSTITUTED_SYMBOL.fullmatch(note)
        if match is None:
            continue
        symbol, family = match.groups()
        try:
            code = get_unicode_index(symbol)
        except ValueError:  # A part of a symbol that Matplotlib names itself, as of a root sign.
            continue
        if unicodedata.category(chr(code)).startswith("L") and code not in dummies:
            letters[symbol] = family
    return letters


def _borrowed_letters(line: str, prop: FontProperties, allowed: Collection[str]) -> dict[str, str]:
    r"""Return the letters of a line with math that are drawn in a font outside a style's list.

    Math text takes a symbol that its fonts lack from Computer Modern or STIX. A letter from them
    stands beside the letters of the style's font; an operator does not count, since no font of a
    style has most of them. Neither does a letter that the fonts have and that is taken in another
    alphabet, as in ``$\mathbb{R}$``, nor a glyph of the fonts that the style itself names for
    ``\mathcal`` and ``\mathtt``, which is no substitution.

    Args:
        line: The line, which holds math text.
        prop: The font of its text.
        allowed: The families of the style's list, in lower case.

    Returns:
        The font of each such letter, by the letter as it is written: a command or a character.
    """
    with _logged_warnings("matplotlib.mathtext"):
        glyphs = text_to_path.mathtext_parser.parse(line, 72, prop).glyphs
    if all(glyph[0].family_name.lower() in allowed for glyph in glyphs):
        return {}
    letters = {
        symbol: family
        for symbol, family in _substituted_letters(line, prop).items()
        if family.lower() not in allowed
    }
    if not letters:
        return {}
    # Written alone, a letter is substituted only if the fonts of the math lack the letter itself.
    lacking = _substituted_letters(f"${' '.join(letters)}$", prop)
    return {symbol: family for symbol, family in letters.items() if symbol in lacking}


def _check_font_family(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text that renders in a font outside the style's list.

    That is a text whose font is outside the list, and a text whose math takes a letter that
    the font lacks from the fonts Matplotlib falls back on. TeX, not Matplotlib, sets its own math.
    """
    allowed = {name.lower() for name in context.expected.font_list} - _GENERIC_FAMILIES
    # Panels repeat their labels, and a line is parsed once.
    borrowed: dict[tuple[str, FontProperties], dict[str, str]] = {}

    def problem(item: _Text) -> str | None:
        """Return the text's font, or the letters of its math, outside the list, else ``None``."""
        text = item.text
        family = _family(text)
        if family.lower() not in allowed:
            return f"renders in {family!r}, which is not in the style's font.sans-serif list"
        if text.get_usetex() or not text.get_parse_math():
            return None
        prop = text.get_fontproperties()
        fonts: dict[str, list[str]] = {}
        for line in text.get_text().split("\n"):
            if not cbook.is_math_text(line):
                continue
            if (line, prop) not in borrowed:
                borrowed[line, prop] = _borrowed_letters(line, prop, allowed)
            for symbol, font in borrowed[line, prop].items():
                name = f"'{symbol}'" if len(symbol) > 1 else f"{symbol!r} (U+{ord(symbol):04X})"
                names = fonts.setdefault(font, [])
                if name not in names:
                    names.append(name)
        if not fonts:
            return None
        drawn = " and ".join(f"{', '.join(names)} in {font!r}" for font, names in fonts.items())
        verb = "is" if len(fonts) == 1 else "are"
        return (
            f"draws {drawn}, which {verb} not in the style's font.sans-serif list; write a form of"
            " the letter that the style's font has, such as '\\varphi' for '\\phi'"
        )

    return _texts(context, problem)


def _installed(family: str) -> bool:
    """Return whether ``findfont`` finds a font of ``family`` itself, without falling back."""
    try:
        path = font_manager.findfont(FontProperties(family=family), fallback_to_default=False)
    except ValueError:
        return False
    return font_manager.get_font(path).family_name.lower() == family.lower()


def _check_font_fallback(context: _Context) -> Iterator[tuple[str, str]]:
    """Report once when text does not render in the style's first-choice font.

    That font is either not installed, or not the first choice while the figure is checked:
    Matplotlib resolves the family ``sans-serif`` when it draws a text, so a figure that is
    checked or saved after its style no longer applies renders in the font of other settings.
    A text that names its font itself is left to ``font-family``.
    """
    fonts = context.expected.font_list
    if not fonts or fonts[0].lower() in _GENERIC_FAMILIES or not context.scene.texts:
        return
    if not _installed(fonts[0]):
        yield "figure", f"{fonts[0]!r} is not installed, so text renders in a fallback font"
        return
    for item in context.scene.texts:
        font = item.text.get_fontproperties()
        if font.get_file() is not None or font.get_family() != ["sans-serif"]:
            continue
        family = _family(item.text)
        if family.lower() != fonts[0].lower():
            yield (
                "figure",
                f"text renders in {family!r} although {fonts[0]!r} is installed; check and save"
                " the figure while the style is applied",
            )
            return


def _check_script_glyph(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text with a precomposed superscript or subscript character."""

    def problem(item: _Text) -> str | None:
        """Return the first script character in the text, or ``None``."""
        match = _SCRIPT_GLYPH.search(item.text.get_text())
        if match is None:
            return None
        glyph = match.group()
        return (
            f"contains {glyph!r} (U+{ord(glyph):04X}); write exponents and subscripts as math"
            " text, such as '$^2$'"
        )

    return _texts(context, problem)


@contextmanager
def _logged_warnings(name: str, level: str = "warning") -> Iterator[list[str]]:
    """Collect the warnings that Matplotlib logs to a logger in the block, instead of logging them.

    The draw has logged them already. The logger's method is shadowed, because a handler or a
    filter gets nothing from a logger that the project has silenced. ``level`` names the method
    of another level, such as ``"info"``, whose messages a logger drops unless it is set to show
    them.
    """
    logger = logging.getLogger(name)
    replaced = vars(logger).get(level)  # The project can have shadowed the method itself.
    messages: list[str] = []

    def record(message: str, *args: object, **_: object) -> None:
        """Keep a message."""
        messages.append(message % args if args else message)

    vars(logger)[level] = record
    try:
        yield messages
    finally:
        del vars(logger)[level]
        if replaced is not None:
            vars(logger)[level] = replaced


def _missing_in_plain_text(line: str, prop: FontProperties) -> set[int]:
    """Return the characters of a line of plain text for which its fonts have no glyph."""
    font = font_manager.get_font(font_manager.findfont(prop))
    missing: set[int] = set()
    for marked in _MARKED_CHARACTER.findall(line):
        lacking = {ord(c) for c in marked if not font.get_char_index(ord(c))}
        if not lacking:
            continue
        # Only Matplotlib knows whether it draws what this font lacks: it looks in the other fonts of
        # the text and, from 3.11 on, replaces some characters, such as a thin space, and joins marks
        # to their letter. Its warning then names the letter, so it does not say what is missing.
        with (
            warnings.catch_warnings(record=True) as caught,
            _logged_warnings("matplotlib.font_manager"),
        ):
            warnings.simplefilter("always")
            text_to_path.get_text_width_height_descent(marked, prop, False)
        if any(str(warning.message).startswith("Glyph ") for warning in caught):
            missing |= lacking
    return missing


def _missing_in_math_text(line: str, prop: FontProperties) -> set[int]:
    """Return the characters of a line with math for which no font of the math has a glyph."""
    with _logged_warnings("matplotlib.mathtext") as messages:
        glyphs = text_to_path.mathtext_parser.parse(line, 72, prop).glyphs
        if all(glyph[2] != _DUMMY_CODE for glyph in glyphs):
            return set()
        # The log names the character, and tells the dummy from a currency sign in the text.
        # A parser logs a line only once, as it caches its results, so a new one parses it.
        MathTextParser("path").parse(line, 72, prop)
    return {int(code, 16) for message in messages for code in _DUMMY_SYMBOL.findall(message)}


def _check_missing_glyph(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text with characters that its font lacks; TeX, not Matplotlib, sets its own."""

    def problem(item: _Text) -> str | None:
        """Return the characters of the text that have no glyph, or ``None``."""
        text = item.text
        if text.get_usetex():
            return None
        prop = text.get_fontproperties()
        missing: set[int] = set()
        for line in text.get_text().split("\n"):
            if text.get_parse_math() and cbook.is_math_text(line):
                missing |= _missing_in_math_text(line, prop)
            else:
                missing |= _missing_in_plain_text(line, prop)
        if not missing:
            return None
        named = ", ".join(f"{chr(code)!r} (U+{code:04X})" for code in sorted(missing))
        return (
            f"draws a placeholder for {named}, which its font lacks; write a symbol as a math"
            " command that has a glyph, such as '$\\propto$', or use another character"
        )

    return _texts(context, problem)


def _check_unicode_minus(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text with U+2212 when the style sets ``axes.unicode_minus: False``."""
    if context.expected.unicode_minus:
        return iter(())

    def problem(item: _Text) -> str | None:
        """Return the problem if the text has U+2212, else ``None``."""
        if _MINUS_SIGN in item.text.get_text():
            return "contains U+2212 MINUS SIGN; write the ASCII hyphen-minus"
        return None

    return _texts(context, problem)


def _check_spine_width(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each drawn spine whose line width differs from the style's.

    The outline of a color bar is as wide as a minor tick, lighter than the axis lines of the
    panel it belongs to; every other spine has the width of the axis lines.
    """
    for owner, name, spine, ax in context.scene.spines:
        if name == "outline" and hasattr(ax, "_colorbar"):
            expected, note = context.expected.colorbar_outline_width, ", the minor tick width"
        else:
            expected, note = context.expected.spine_width, ""
        width = spine.get_linewidth()
        if not math.isclose(width, expected, abs_tol=_SIZE_TOLERANCE_POINTS):
            yield (
                f"{owner} {name} spine",
                f"line width {width:g} pt, expected {expected:g} pt{note}",
            )


def _carries_axis(ax: _AxesBase, side: str) -> bool:
    """Return whether the axis on ``side`` has its ticks or label there, as on a twin axis."""
    if side == "top":
        return ax.xaxis.get_ticks_position() == "top" or ax.xaxis.get_label_position() == "top"
    return ax.yaxis.get_ticks_position() == "right" or ax.yaxis.get_label_position() == "right"


def _check_open_spines(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each drawn top or right spine that the style hides."""
    hidden = {"top": context.expected.hide_top, "right": context.expected.hide_right}
    for owner, name, _, ax in context.scene.spines:
        if hidden.get(name, False) and not _carries_axis(ax, name):
            yield f"{owner} {name} spine", "is drawn; the style hides the top and right spines"


def _check_legend_frame(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each drawn legend with a frame when the style draws none."""
    if context.expected.legend_frame:
        return
    for owner, legend in context.scene.legends:
        if legend.get_frame_on():
            yield f"{owner} {_legend_name(legend)}", "has a frame; the style draws none"


def _rasterized_artists(ax: _AxesBase) -> Iterator[Artist]:
    """Yield a rasterized panel or the children drawn into its raster layer."""
    if ax.get_rasterized():
        yield ax
        return
    children = ax.get_children()
    cutoff = ax.get_rasterization_zorder()
    if cutoff is not None:
        # Axes.draw removes the background, hidden frame and disabled axes before
        # splitting the list. A child strictly below the cutoff starts a raster
        # layer, which then includes children *at* the cutoff as well.
        children = [
            child
            for child in children
            if child is not ax.patch
            and (ax.axison or not isinstance(child, Axis))
            and ((ax.axison and ax.get_frame_on()) or not isinstance(child, Spine))
        ]
        if not any(child.get_zorder() < cutoff for child in children):
            cutoff = None
    for child in children:
        if child.get_visible() and (
            child.get_rasterized() or (cutoff is not None and child.get_zorder() <= cutoff)
        ):
            yield child


def _check_rasterized_text(context: _Context) -> Iterator[tuple[str, str]]:
    """Check L11 on drawn text, including labels rasterized through their parent."""
    rasterized: set[Text] = set()
    for _, ax in context.scene.axes:
        for artist in _rasterized_artists(ax):
            if isinstance(artist, Text):
                rasterized.add(artist)
            else:
                rasterized.update(_nested_texts(artist))
    for _, legend in context.scene.legends:
        if legend.get_rasterized():
            rasterized.update(_nested_texts(legend))

    def problem(item: _Text) -> str | None:
        """Only report text that the figure actually draws."""
        if context.fig.get_rasterized() or item.text.get_rasterized() or item.text in rasterized:
            return "rasterized in PDF and SVG. Keep labels above the raster layer"
        return None

    yield from _texts(context, problem)


def _is_secondary(ax: _AxesBase) -> bool:
    """Return whether an axes is a secondary axis, whose limits follow its parent's."""
    # SecondaryAxis lives in a private module of Matplotlib, so it is recognized by its name.
    return any(base.__name__ == "SecondaryAxis" for base in type(ax).__mro__)


def _shows(tick: Tick) -> bool:
    """Return whether a tick draws a mark or a label."""
    parts = (tick.tick1line, tick.tick2line, tick.label1, tick.label2)
    return tick.get_visible() and any(part.get_visible() for part in parts)


def _ends_off_ticks(axis: Axis, ticks: Sequence[Tick], points: float) -> list[float]:
    """Return the view limits of an axis that lie more than a tenth of a point from a major tick.

    Args:
        axis: The axis.
        ticks: The ticks that the axis drew.
        points: The length of the axis in points.

    Returns:
        The limits without a major tick, in the order of the view interval; none for an axis
        that draws no major tick, since it has no tick to end on.
    """
    majors = {id(tick) for tick in axis.majorTicks}
    places = [tick.get_loc() for tick in ticks if id(tick) in majors and _shows(tick)]
    if not places or points <= 0:
        return []
    limits = [float(limit) for limit in axis.get_view_interval()]
    # Distances are measured along the axis as drawn, so that a log axis counts as well.
    transform = axis.get_transform()
    with np.errstate(divide="ignore", invalid="ignore"):
        ends = np.asarray(transform.transform(np.asarray(limits, dtype=float)), dtype=float)
        drawn = np.asarray(transform.transform(np.asarray(places, dtype=float)), dtype=float)
    drawn = drawn[np.isfinite(drawn)]
    span = abs(float(ends[1] - ends[0]))
    if drawn.size == 0 or not math.isfinite(span) or span == 0:
        return []
    tolerance = _TICK_TOLERANCE_POINTS / points * span
    return [limit for limit, end in zip(limits, ends) if np.min(np.abs(drawn - end)) > tolerance]


def _check_axis_ends(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each axis of numbers whose view starts or ends between major ticks.

    An axis whose tick labels name items (string categories, labels written by hand) is not
    checked, nor is one that draws no major tick. Labels that ``tick_params`` hides still name
    items; an empty list of labels leaves an axis of numbers. A color bar keeps the ticks and the
    range that Matplotlib gives it, a secondary axis takes its limits from its parent, and polar,
    3D and map axes do not end where an axis line does, so none of them is checked. An axis that
    panels share is reported once, under the first of them. The rule cannot tell an axis that
    counts items (a position in a sequence) from one that measures; a figure with such an axis
    ignores the rule.
    """
    reported: set[tuple[str, int]] = set()
    for owner, ax in context.scene.axes:
        if not ax.axison or ax.name != "rectilinear":
            continue
        if _is_secondary(ax) or hasattr(ax, "_colorbar"):
            continue
        box = ax.bbox
        for name, axis, pixels, shared in (
            ("x", ax.xaxis, box.width, ax.get_shared_x_axes()),
            ("y", ax.yaxis, box.height, ax.get_shared_y_axes()),
        ):
            if not axis.get_visible() or names_items(axis) or (name, id(ax)) in reported:
                continue
            ticks = context.scene.ticks.get(axis, ())
            off = _ends_off_ticks(axis, ticks, pixels * 72.0 / context.fig.dpi)
            if not off:
                continue
            reported.update((name, id(sibling)) for sibling in shared.get_siblings(ax))
            values = " and ".join(f"{value:g}" for value in off)
            noun, verb = ("limits", "are") if len(off) > 1 else ("limit", "is")
            yield (
                f"{owner} {name} axis",
                f"{noun} {values} {verb} not at a major tick; a continuous axis starts and ends"
                " on one, as mpp.auto_ticks sets it",
            )


def _check_layout_engine(context: _Context) -> Iterator[tuple[str, str]]:
    """Report a tight or constrained layout engine on the figure."""
    engine = context.fig.get_layout_engine()
    if engine is not None and not isinstance(engine, PlaceHolderLayoutEngine):
        yield (
            "figure",
            f"uses the {type(engine).__name__}, which moves the axes; place them in inches",
        )


def _on_grid(inches: float) -> bool:
    """Return whether a length in inches is a multiple of 0.05 in, within 0.001 in."""
    return abs(inches - round(inches / _GRID_INCHES) * _GRID_INCHES) <= _GRID_TOLERANCE_INCHES


def _renderer(fig: Figure) -> RendererBase | None:
    """Return the renderer that Matplotlib measures a figure's artists with, or ``None``."""
    # Text.get_window_extent() and Legend.get_window_extent() measure with this renderer too.
    get_renderer = getattr(fig, "_get_renderer", None)
    return get_renderer() if callable(get_renderer) else None


def _axes_box_inches(ax: _AxesBase, fig: Figure, renderer: RendererBase | None) -> BboxBase:
    """Return the box an axes is placed in, in inches from the figure's lower left corner.

    At each draw, a fixed aspect (``imshow``, ``set_aspect``, ``set_box_aspect``, polar and 3D
    axes) shrinks the drawn axes inside this box, so the box, not the shrunk axes, is what the
    layout chose. An axes locator, as ``add_axes_inches`` and ``grid_inches`` set, returns the
    box at each draw; without a locator, the original position is the box. A color bar with
    extensions wraps its axes' locator in one that shrinks the box by the extensions, so the
    locator it wraps, or the original position when it wraps none, gives the box.
    """
    locator = cast("Callable[[_AxesBase, RendererBase], BboxBase] | None", ax.get_axes_locator())
    if hasattr(ax, "_colorbar"):
        # Matplotlib's private color bar locator keeps the locator it replaced here.
        locator = getattr(locator, "_orig_locator", locator)
    if locator is None:
        position: BboxBase = ax.get_position(original=True)
    elif renderer is not None:
        position = locator(ax, renderer)
    else:
        position = ax.get_position(original=False)
    parent = ax.get_figure()
    to_pixels = parent.transSubfigure if parent is not None else fig.transFigure
    return position.transformed(to_pixels + fig.dpi_scale_trans.inverted())


def _check_round_inches(context: _Context) -> Iterator[tuple[str, str]]:
    """Report a figure size, or an axes position or size, off the grid.

    A secondary axis takes its place from its parent, so it is not checked.
    """
    width, height = context.fig.get_size_inches()
    if not (_on_grid(width) and _on_grid(height)):
        yield "figure", f"size {width:.4g} x {height:.4g} in is not a multiple of 0.05 in"
    renderer = _renderer(context.fig)
    for owner, ax in context.scene.axes:
        if _is_secondary(ax):
            continue
        box = _axes_box_inches(ax, context.fig, renderer)
        if not all(_on_grid(value) for value in (box.x0, box.y0, box.width, box.height)):
            yield (
                owner,
                f"position ({box.x0:.4g}, {box.y0:.4g}) in and size {box.width:.4g} x"
                f" {box.height:.4g} in are not all multiples of 0.05 in",
            )


def _overhang(box: BboxBase | None, canvas: BboxBase) -> str | None:
    """Return which edges of the canvas a box crosses, or ``None`` if it is inside."""
    if box is None:
        return None
    tolerance = _CANVAS_TOLERANCE_PIXELS
    sides = [
        side
        for side, beyond in (
            ("left", box.x0 < canvas.x0 - tolerance),
            ("right", box.x1 > canvas.x1 + tolerance),
            ("bottom", box.y0 < canvas.y0 - tolerance),
            ("top", box.y1 > canvas.y1 + tolerance),
        )
        if beyond
    ]
    if not sides:
        return None
    edges = " and ".join(sides) + (" edges" if len(sides) > 1 else " edge")
    return f"extends beyond the {edges} of the canvas, which an uncropped file cuts off"


def _text_box(text: Text, *, with_arrow: bool = True) -> Bbox | None:
    """Return the drawn extent of a text in pixels, cut to its clip box.

    The extent of an annotation spans its arrow as well; ``with_arrow=False`` gives the extent
    of its text alone.
    """
    box = text.get_window_extent() if with_arrow else Text.get_window_extent(text)
    clip_box = text.get_clip_box() if text.get_clip_on() else None
    return Bbox.intersection(box, clip_box) if clip_box is not None else box


def _check_off_canvas(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text and legend that extends beyond the canvas."""
    canvas = context.fig.bbox

    def problem(item: _Text) -> str | None:
        """Return the edges of the canvas the text crosses, or ``None``."""
        # A legend's texts are reported as the legend.
        if not item.measurable or item.role in _LEGEND_TEXT_ROLES:
            return None
        return _overhang(_text_box(item.text), canvas)

    yield from _texts(context, problem)
    for owner, legend in context.scene.legends:
        found = _overhang(legend.get_window_extent(), canvas)
        if found is not None:
            yield f"{owner} {_legend_name(legend)}", found


def _is_quarter_turn(text: Text) -> bool:
    """Return whether a text is upright or turned by a multiple of 90 degrees."""
    remainder = text.get_rotation() % 90.0
    return min(remainder, 90.0 - remainder) < 1e-6


def _needs_gap(item: _Text) -> bool:
    """Return whether a text is an upright tick label of more than one character."""
    return (
        item.role.endswith("tick label")
        and item.text.get_rotation() == 0
        and not _ONE_CHARACTER.fullmatch(item.text.get_text())
    )


def _check_text_overlap(context: _Context) -> Iterator[tuple[str, str]]:
    """Report the texts whose drawn boxes overlap by more than a point in each direction.

    Only upright texts and texts turned by a multiple of 90 degrees are compared: the bounding
    box of a text at any other angle is larger than the text. An annotation counts by its text,
    without its arrow. Upright tick labels on one line need a gap of a point, because numbers
    that touch read as one (``10001250``); labels of one character, such as the residues of a
    sequence, are read one by one and do not. Each overlap is reported once, under the text that
    comes first, and the tick labels of one axis that overlap each other are reported together.
    """
    items: list[_Text] = []
    extents: list[Sequence[float]] = []
    for item in context.scene.texts:
        if not item.measurable or not _is_quarter_turn(item.text):
            continue
        box = _text_box(item.text, with_arrow=False)
        if box is not None and box.width > 0 and box.height > 0:
            items.append(item)
            extents.append(box.extents)
    if len(items) < 2:
        return
    tolerance = _OVERLAP_TOLERANCE_POINTS * context.fig.dpi / 72.0
    x0, y0, x1, y1 = np.asarray(extents, dtype=float).T
    wide = np.minimum(x1[:, None], x1[None, :]) - np.maximum(x0[:, None], x0[None, :])
    tall = np.minimum(y1[:, None], y1[None, :]) - np.maximum(y0[:, None], y0[None, :])
    # Two labels are on one line if they share more than half of their height.
    on_one_line = tall > 0.5 * np.minimum((y1 - y0)[:, None], (y1 - y0)[None, :])
    gapped = np.array([_needs_gap(item) for item in items])
    allowed = np.where(on_one_line & gapped[:, None] & gapped[None, :], -tolerance, tolerance)
    pairs = np.argwhere(np.triu((wide > allowed) & (tall > tolerance), k=1))

    crowded: dict[tuple[str, str], dict[int, str]] = {}
    partners: dict[int, dict[tuple[str, str], list[str]]] = {}
    for first, second in pairs.tolist():
        a, b = items[first], items[second]
        if a.role.endswith("tick label") and (a.owner, a.role) == (b.owner, b.role):
            labels = crowded.setdefault((a.owner, a.role), {})
            labels[first], labels[second] = a.text.get_text(), b.text.get_text()
        else:
            others = partners.setdefault(first, {})
            others.setdefault((b.owner, b.role), []).append(b.text.get_text())
    for (owner, role), labels in crowded.items():
        yield f"{owner} {role}s {_quote_all(list(labels.values()))}", "overlap or touch each other"
    for first, others in partners.items():
        a = items[first]
        named = " and ".join(
            f"{owner} {role} {_quote_all(texts)}" for (owner, role), texts in others.items()
        )
        verb = "overlaps or touches" if _needs_gap(a) else "overlaps"
        yield f"{a.owner} {a.role} {_quote(a.text.get_text())}", f"{verb} {named}"


def _labels_data(text: Text) -> bool:
    """Return whether a text is placed at a point in the data coordinates of its axes.

    That is a text whose transform ends in the data transform, as that of ``ax.text`` does, and
    an annotation of a point in data coordinates. A blended transform, with one coordinate in
    data coordinates, places a text along an edge of the axes and is not one.
    """
    ax = text.axes
    if ax is None:
        return False
    place = text.xycoords if isinstance(text, Annotation) else text.get_transform()
    return place == "data" or (isinstance(place, Transform) and place.contains_branch(ax.transData))


def _check_panel_letter(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each text that is a letter alone or in parentheses, unless it labels a tick or data.

    A panel letter is placed on the axes or the figure, and a text at a point in data
    coordinates names that point.
    """

    def problem(item: _Text) -> str | None:
        """Return why the text reads as a panel letter, or ``None`` if it does not."""
        # A tick label names a category, and a variable in any other text is math text ($x$).
        if item.role.endswith("tick label"):
            return None
        if _PANEL_LETTER.fullmatch(item.text.get_text().strip()) and not _labels_data(item.text):
            return "is a single letter; panel letters are added when the manuscript is assembled"
        return None

    return _texts(context, problem)


def _shown_marker_colors(line: Line2D) -> list[Any]:
    """Return the colors that the markers of a line draw."""
    marker = line.get_marker()
    if str(marker) in _NO_LINE:  # A marker can also be a tuple, a path or an array of vertices.
        return []
    # A marker made of strokes, such as the cap of an error bar, has a face color but no face.
    # The carets, the integers from CARETLEFT on, call themselves unfilled but draw their face.
    caret = isinstance(marker, int) and marker >= CARETLEFT
    colors = [line.get_markerfacecolor()] if caret or MarkerStyle(marker).is_filled() else []
    if line.get_markeredgewidth() > 0:
        colors.append(line.get_markeredgecolor())
    return colors


def _fills_face(patch: Patch) -> bool:
    """Return whether a patch draws its face; an arrow does only if its style fills a head."""
    if isinstance(patch, FancyArrowPatch):
        # The styles drawn as lines ("-", "->", "|-|") say here which of their heads are filled;
        # the others ("simple", "wedge") are filled shapes.
        style = patch.get_arrowstyle()
        if not (getattr(style, "fillbegin", True) or getattr(style, "fillend", True)):
            return False
    return patch.get_fill()


def _joins_points(line: Line2D) -> bool:
    """Return whether a line has two points in a row to join: a point alone draws only its marker.

    The points are counted as Matplotlib draws them: with units converted to numbers, and with
    a masked or non-finite value as a gap.
    """
    finite = np.isfinite(np.asarray(line.get_xydata(), dtype=float)).all(axis=1)
    return bool(np.any(finite[:-1] & finite[1:]))


def _shown_colors(mark: Artist) -> list[Any]:
    """Return the colors a line, patch or collection draws; none for a color-mapped one."""
    if isinstance(mark, Line2D):
        colors: list[Any] = []
        styled = mark.get_linestyle() not in _NO_LINE and mark.get_linewidth() > 0
        if styled and _joins_points(mark):
            colors.append(mark.get_color())
        return colors + _shown_marker_colors(mark)
    if isinstance(mark, Patch):
        colors = [mark.get_facecolor()] if _fills_face(mark) else []
        if mark.get_linewidth() > 0:
            colors.append(mark.get_edgecolor())
        return colors
    if isinstance(mark, mcollections.Collection) and mark.get_array() is None:
        colors = list(mark.get_facecolor())
        if np.any(np.asarray(mark.get_linewidth()) > 0):
            colors.extend(mark.get_edgecolor())
        return colors
    return []


def _default_colors(mark: Artist) -> list[str]:
    """Return the default-cycle colors that a mark shows."""
    shown = [mcolors.to_rgba(color) for color in _shown_colors(mark)]
    values = [mcolors.to_hex(rgba, keep_alpha=False) for rgba in shown if rgba[3] > 0]
    return [value for value in values if value in _DEFAULT_COLORS]


def _is_mapped(scene: _Scene, value: str) -> bool:
    """Return whether a color is in the color map of a drawn collection or image."""
    collections = (mark for _, mark in scene.marks if isinstance(mark, mcollections.Collection))
    images = (image for _, ax in scene.axes for image in ax.images if image.get_visible())
    return any(
        value in map(mcolors.to_hex, artist.cmap(np.arange(artist.cmap.N)))
        for artist in (*collections, *images)
        if artist.get_array() is not None
    )


def _check_default_color(context: _Context) -> Iterator[tuple[str, str]]:
    """Report each mark that shows a color of Matplotlib's default cycle.

    A legend key repeats the color of its mark, so a legend is reported, once, only for a color
    that no reported mark shows, as when a legend proxy is made without a color. A color-mapped
    mark is not reported, and neither are the keys in colors of its map.
    """

    def problem(value: str) -> str:
        """Return the problem of a default color."""
        return (
            f"color {value} ({_DEFAULT_COLORS[value]}) is from Matplotlib's default cycle;"
            " take colors from the project's palette"
        )

    reported: set[str] = set()
    for owner, mark in context.scene.marks:
        values = _default_colors(mark)
        if values:
            reported.update(values)
            yield f"{owner} {_mark_name(mark)}", problem(values[0])
    for owner, legend in context.scene.legends:
        for key in legend.findobj(Artist.get_visible):
            values = [] if key is legend.get_frame() else _default_colors(key)
            new = [v for v in values if v not in reported and not _is_mapped(context.scene, v)]
            if new:
                yield f"{owner} {_legend_name(legend)} key", problem(new[0])
                break


_CHECKS: Mapping[str, _Check] = {
    "font-size": _check_font_size,
    "font-weight": _check_font_weight,
    "font-family": _check_font_family,
    "font-fallback": _check_font_fallback,
    "script-glyph": _check_script_glyph,
    "missing-glyph": _check_missing_glyph,
    "unicode-minus": _check_unicode_minus,
    "spine-width": _check_spine_width,
    "open-spines": _check_open_spines,
    "legend-frame": _check_legend_frame,
    "rasterized-text": _check_rasterized_text,
    "axis-ends": _check_axis_ends,
    "layout-engine": _check_layout_engine,
    "round-inches": _check_round_inches,
    "off-canvas": _check_off_canvas,
    "text-overlap": _check_text_overlap,
    "panel-letter": _check_panel_letter,
    "default-color": _check_default_color,
}


# --- Public functions ---------------------------------------------------------------------------


def _rule_ids(ignore: Collection[str]) -> frozenset[str]:
    """Return the rule ids to skip, raising ``ValueError`` for an unknown one."""
    ids = frozenset((ignore,) if isinstance(ignore, str) else ignore)
    unknown = sorted(ids - RULES.keys())
    if unknown:
        raise ValueError(
            f"unknown rule {', '.join(map(repr, unknown))}; choose from {', '.join(RULES)}"
        )
    return ids


def _font_weights(allowed: Collection[int | str]) -> frozenset[int]:
    """Return the allowed font weights as numbers.

    Raises:
        ValueError: If a name is not a font weight that Matplotlib knows.
    """
    weights = {
        _numeric_weight(weight) for weight in ((allowed,) if isinstance(allowed, str) else allowed)
    }
    unknown = sorted(weight for weight in weights if isinstance(weight, str))
    if unknown:
        raise ValueError(
            f"unknown font weight {', '.join(map(repr, unknown))};"
            f" choose from {', '.join(font_manager.weight_dict)} or give a number"
        )
    return frozenset(int(weight) for weight in weights)


def check_figure(
    fig: Figure,
    *,
    style: str = DEFAULT_STYLE,
    ignore: Collection[str] = (),
    allow_font_sizes: Collection[float] = (),
    allow_font_weights: Collection[int | str] = (),
) -> list[Issue]:
    """Check a figure against a packaged style and the style guide's rules.

    The figure is drawn once without output, so that tick labels exist and text extents are
    known. Only drawn artists are inspected: visible, with visible ancestors, and for text,
    non-empty. Unusual figures (polar and 3D axes, color bars, twin axes, hidden or empty axes,
    log scales, images) are checked as far as the rules apply to them.

    Args:
        fig: The figure to check.
        style: The style whose file holds the expected values, one of ``STYLES``.
        ignore: Rule ids (keys of ``RULES``) to skip.
        allow_font_sizes: Font sizes in points accepted besides the text sizes the style sets.
        allow_font_weights: Font weights accepted besides the weights the style sets, as names
            (``"bold"``) or numbers (``500``), for text that the figure emphasizes on purpose.

    Returns:
        The issues found, ordered by rule as in ``RULES``; an empty list for a clean figure.

    Raises:
        ValueError: If ``style`` is not a packaged style, ``ignore`` holds an unknown rule id or
            ``allow_font_weights`` holds a name that is not a font weight.
    """
    ignored = _rule_ids(ignore)
    weights = _font_weights(allow_font_weights)
    expected = _Expected.read(style)
    with _TickRecorder(_every_axes(fig)) as recorder:
        fig.draw_without_rendering()
    sizes = (*expected.font_sizes, *(float(size) for size in allow_font_sizes))
    context = _Context(
        fig, _scene(fig, recorder.drawn), expected, sizes, expected.font_weights | weights
    )
    return [
        Issue(rule, _SEVERITY[rule], f"{subject}: {problem}")
        for rule, check in _CHECKS.items()
        if rule not in ignored
        for subject, problem in check(context)
    ]


def assert_figure(
    fig: Figure,
    *,
    style: str = DEFAULT_STYLE,
    ignore: Collection[str] = (),
    allow_font_sizes: Collection[float] = (),
    allow_font_weights: Collection[int | str] = (),
    warnings_as_errors: bool = False,
) -> None:
    """Raise if a figure breaks a rule of a packaged style; warn about the rest.

    Args:
        fig: The figure to check.
        style: The style whose file holds the expected values, one of ``STYLES``.
        ignore: Rule ids (keys of ``RULES``) to skip.
        allow_font_sizes: Font sizes in points accepted besides the text sizes the style sets.
        allow_font_weights: Font weights accepted besides the weights the style sets, as names
            (``"bold"``) or numbers (``500``), for text that the figure emphasizes on purpose.
        warnings_as_errors: Raise for warnings as well as errors.

    Raises:
        StyleError: If ``check_figure`` reports an error, or a warning when
            ``warnings_as_errors`` is true. Its message has one line per issue,
            ``rule: message``.
        ValueError: If ``style`` is not a packaged style, ``ignore`` holds an unknown rule id or
            ``allow_font_weights`` holds a name that is not a font weight.
    """
    issues = check_figure(
        fig,
        style=style,
        ignore=ignore,
        allow_font_sizes=allow_font_sizes,
        allow_font_weights=allow_font_weights,
    )
    failing = [issue for issue in issues if warnings_as_errors or issue.severity == "error"]
    if failing:
        raise StyleError("\n".join(f"{issue.rule}: {issue.message}" for issue in failing))
    for issue in issues:
        warnings.warn(f"{issue.rule}: {issue.message}", StyleWarning, stacklevel=2)
