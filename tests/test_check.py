import inspect
import json
import logging
import os
import re
import subprocess
import sys
import warnings
import xml.etree.ElementTree as ET
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.collections import PathCollection
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.image import AxesImage
from matplotlib.legend import Legend
from matplotlib.lines import Line2D
from matplotlib.markers import CARETDOWNBASE
from matplotlib.mathtext import MathTextParser
from matplotlib.offsetbox import AnchoredText, AnnotationBbox, TextArea
from matplotlib.patches import ConnectionPatch, FancyArrowPatch, Patch
from matplotlib.text import Annotation, Text
from matplotlib.ticker import MultipleLocator

import mplplots
from mplplots import check
from mplplots.check import RULES, Issue, StyleError, StyleWarning, assert_figure, check_figure

SEVERITY = {
    "font-size": "error",
    "font-weight": "error",
    "font-family": "error",
    "font-fallback": "warning",
    "script-glyph": "error",
    "missing-glyph": "error",
    "unicode-minus": "warning",
    "spine-width": "error",
    "open-spines": "warning",
    "legend-frame": "error",
    "rasterized-text": "warning",
    "axis-ends": "warning",
    "layout-engine": "error",
    "round-inches": "warning",
    "off-canvas": "error",
    "text-overlap": "warning",
    "panel-letter": "warning",
    "default-color": "warning",
}


@pytest.fixture
def clean() -> tuple[Figure, Axes]:
    """A 3 x 2 in Personal figure with axes at (0.6, 0.4) in, 2.2 x 1.4 in, and no issue."""
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    ax = fig.add_axes((0.6 / 3.0, 0.4 / 2.0, 2.2 / 3.0, 1.4 / 2.0))
    ax.plot([0, 1], [0, 1], color="#4f9d58", label="series")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Signal")
    ax.legend()
    return fig, ax


def rules(issues: list[Issue]) -> set[str]:
    return {issue.rule for issue in issues}


def found(fig: Figure, rule: str, *, style: str = mplplots.DEFAULT_STYLE) -> list[Issue]:
    return [issue for issue in check_figure(fig, style=style) if issue.rule == rule]


def subjects(fig: Figure, rule: str) -> set[str]:
    return {issue.message.split(": ", 1)[0] for issue in found(fig, rule)}


def test_rules_table() -> None:
    assert list(RULES) == list(SEVERITY)
    assert all(RULES.values())


def test_a_clean_figure_has_no_issue_except_a_missing_font(clean: tuple[Figure, Axes]) -> None:
    assert rules(check_figure(clean[0])) <= {"font-fallback"}


# What Matplotlib says when it draws a text with a character that its font lacks.
MISSING_GLYPH_WARNING = "ignore:Glyph .* missing from:UserWarning"

Mutation = Callable[[Figure, Axes], object]

MUTATIONS: dict[str, Mutation] = {
    "font-size": lambda _fig, ax: ax.set_title("Title", fontsize=10),
    "font-weight": lambda _fig, ax: ax.set_xlabel("Time (s)", fontweight="bold"),
    "font-family": lambda _fig, ax: ax.text(0.5, 0.5, "serif", family="serif"),
    "script-glyph": lambda _fig, ax: ax.set_ylabel("Area (\u00c5\u00b2)"),
    "missing-glyph": lambda _fig, ax: ax.set_xlabel("\u4e2d"),
    "unicode-minus": lambda _fig, ax: ax.text(0.5, 0.5, "\u22122"),
    "spine-width": lambda _fig, ax: ax.spines["left"].set_linewidth(1.5),
    "open-spines": lambda _fig, ax: ax.spines["top"].set_visible(True),
    "legend-frame": lambda _fig, ax: ax.legend(frameon=True),
    "rasterized-text": lambda _fig, ax: ax.xaxis.label.set_rasterized(True),
    "axis-ends": lambda _fig, ax: ax.set_xlim(0.0, 1.1),
    "layout-engine": lambda fig, _ax: fig.set_layout_engine("tight"),
    "round-inches": lambda fig, _ax: fig.set_size_inches(3.03, 2.0),
    "off-canvas": lambda _fig, ax: ax.text(1.5, 0.5, "outside", transform=ax.transAxes),
    "text-overlap": lambda _fig, ax: ax.text(0.0, -0.11, "note", transform=ax.transAxes),
    "panel-letter": lambda fig, _ax: fig.text(0.02, 0.92, "a"),
    "default-color": lambda _fig, ax: ax.plot([0, 1], [1, 0]),
}


@pytest.mark.filterwarnings(MISSING_GLYPH_WARNING)
@pytest.mark.parametrize("rule", MUTATIONS)
def test_each_rule_fires_with_its_severity(clean: tuple[Figure, Axes], rule: str) -> None:
    fig, ax = clean
    MUTATIONS[rule](fig, ax)
    found = [issue for issue in check_figure(fig) if issue.rule == rule]
    assert found, rule
    assert {issue.severity for issue in found} == {SEVERITY[rule]}


def test_messages_name_the_artist(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_ylabel("Signal", fontsize=12)
    (issue,) = [issue for issue in check_figure(fig) if issue.rule == "font-size"]
    assert "Signal" in issue.message
    assert "12" in issue.message


@pytest.mark.parametrize(
    ("layer", "missing"),
    [
        ("points", set()),
        ("label", {"Time (s)"}),
        ("axis", {"Signal"}),
        ("legend", {"series"}),
        ("panel", {"Time (s)", "Signal", "series"}),
        ("threshold", {"Time (s)", "Signal"}),
        ("raised axes", set()),
    ],
)
def test_rasterized_text_agrees_with_svg(
    clean: tuple[Figure, Axes], tmp_path: Path, layer: str, missing: set[str]
) -> None:
    fig, ax = clean
    markers = ax.scatter([0.5], [0.3], color="#3b7eb8", zorder=1)
    if layer == "points":
        markers.set_rasterized(True)
    elif layer == "label":
        ax.xaxis.label.set_rasterized(True)
    elif layer == "axis":
        ax.yaxis.set_rasterized(True)
    elif layer == "legend":
        legend = ax.get_legend()
        assert legend is not None
        legend.set_rasterized(True)
    elif layer == "panel":
        ax.set_rasterized(True)
    else:
        # The scatter sits below the cutoff. Axis objects exactly at it are included too.
        ax.set_rasterization_zorder(ax.xaxis.get_zorder())
        if layer == "raised axes":
            ax.xaxis.set_zorder(3)
            ax.yaxis.set_zorder(3)

    reported = found(fig, "rasterized-text")
    (svg,) = mplplots.save_figure(
        fig, tmp_path / "plot", formats=("svg",), editable_svg_text=True, dpi=72
    )
    root = ET.parse(svg)
    assert root.find(".//{*}image") is not None
    labels = {"Time (s)", "Signal", "series"}
    assert labels - {t.text for t in root.findall(".//{*}text")} == missing
    assert {s for s in labels if any(s in issue.message for issue in reported)} == missing
    assert bool(reported) == bool(missing)


def test_rasterized_text_skips_hidden_labels(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.xaxis.set_rasterized(True)
    ax.xaxis.set_visible(False)
    ax.text(0.1, 0.2, "hidden", rasterized=True, visible=False)
    assert not found(fig, "rasterized-text")


def test_rasterization_needs_a_mark_below_the_cutoff(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_rasterization_zorder(ax.xaxis.get_zorder())
    assert not found(fig, "rasterized-text")


def test_rasterized_text_reports_a_figure_label_once(clean: tuple[Figure, Axes]) -> None:
    fig, _ = clean
    fig.text(0.5, 0.5, "Summary", rasterized=True)
    (issue,) = found(fig, "rasterized-text")
    assert "figure" in issue.message and "Summary" in issue.message
    assert "rasterized-text" not in rules(check_figure(fig, ignore={"rasterized-text"}))


def test_math_exponents_and_tick_letters_pass(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_ylabel("Area (\u00c5$^2$)")
    ax.bar(["A", "B", "C"], [1, 2, 3], color="#4f9d58")
    assert not rules(check_figure(fig)) & {"script-glyph", "panel-letter"}


@pytest.mark.filterwarnings(MISSING_GLYPH_WARNING)
@pytest.mark.parametrize(
    "glyph",
    ["\u00b2", "\u00b3", "\u00b9", "\u207b", "\u2082", "\u1d40", "\u1d62", "\u2c7c"],
)
def test_each_script_glyph_is_reported(clean: tuple[Figure, Axes], glyph: str) -> None:
    fig, ax = clean
    ax.set_xlabel(f"K{glyph} (nM)")
    (issue,) = found(fig, "script-glyph")
    assert f"(U+{ord(glyph):04X})" in issue.message


# No font of the styles, nor one that they fall back on, has the characters that are named here.
@pytest.mark.filterwarnings(MISSING_GLYPH_WARNING)
@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("\u4e2d", ["U+4E2D"]),
        ("\u6587 a \u4e2d\u4e2d", ["U+4E2D", "U+6587"]),
        ("first\n\u4e2d", ["U+4E2D"]),
        ("$x$ \u4e2d", ["U+4E2D"]),
        ("\u4e2d $x$ \u6587", ["U+4E2D", "U+6587"]),
        ("$\u4e2d$", ["U+4E2D"]),
        ("$\\mathrm{\u4e2d}$", ["U+4E2D"]),
        ("$x$\n\u4e2d", ["U+4E2D"]),
        ("\u00a4 $x$ \u4e2d", ["U+4E2D"]),
        ("\\$5 \u4e2d", ["U+4E2D"]),
        ("x\U0001f3fd", ["U+1F3FD"]),  # Matplotlib 3.11 warns about the letter.
    ],
)
def test_each_missing_character_is_named_at_every_check(
    clean: tuple[Figure, Axes], text: str, named: list[str]
) -> None:
    fig, ax = clean
    ax.set_title(text)
    for _ in range(2):  # Matplotlib caches the layout of a text and warns about it once.
        (issue,) = found(fig, "missing-glyph")
        assert issue.message.startswith("axes 0 title ")
        problem = issue.message.split("draws a placeholder for ", 1)[1]
        assert re.findall(r"\(([^)]*)\)", problem) == named


@pytest.mark.parametrize(
    "text",
    [
        "C\u03b1 RMSF (\u00c5)",
        "caf\u00e9 5 \u00b1 1 \u00b5m",
        "\u00a4 5",
        "\u00a4 $x$",  # A currency sign, which also stands in for a missing character.
        r"$x \ast y$",  # Computer Modern has the asterisk at the code of the currency sign.
        r"$\propto\ \sim\ \cdot$",
        r"$\left[\frac{a}{b}\right]$ and \$5",
        r"cost: \$5",
        "",
    ],
)
@pytest.mark.parametrize("style", mplplots.STYLES)
def test_characters_that_the_fonts_have_pass(text: str, style: str) -> None:
    mplplots.use(style)
    fig = plt.figure(figsize=(3.0, 2.0))
    fig.text(0.5, 0.5, text)
    assert not found(fig, "missing-glyph", style=style)


def test_a_character_from_another_font_of_the_text_passes(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    # STIX General has the relation, and Matplotlib's DejaVu Sans Mono does not.
    ax.set_xlabel("a \u2a7d b", family=["DejaVu Sans Mono", "STIXGeneral"])
    assert not found(fig, "missing-glyph")


@pytest.mark.filterwarnings(MISSING_GLYPH_WARNING)
@pytest.mark.parametrize("character", ["\u2009", "\u202f", "\u212b"])
def test_a_character_is_missing_when_matplotlib_warns_about_it(
    clean: tuple[Figure, Axes], character: str
) -> None:
    fig, ax = clean
    # Matplotlib 3.11 draws these with other glyphs of a font that lacks them, 3.8 does not.
    ax.set_xlabel(f"1{character}m")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.savefig(os.devnull, format="png")
    warned = any(str(w.message).startswith("Glyph ") for w in caught)
    assert bool(found(fig, "missing-glyph")) == warned


@pytest.mark.filterwarnings(MISSING_GLYPH_WARNING)
def test_missing_combining_marks_are_named_and_their_letters_are_not(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    # The font maps the letters and U+00C0, the A with a grave accent, but no combining mark.
    # Matplotlib 3.11 draws "A\u0300" as U+00C0, 3.8 does not, and for a missing mark 3.11 warns
    # about its letter.
    ax.set_xlabel("A\u0300 x\u0304 x\u0305", family="cmr10")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.savefig(os.devnull, format="png")
    grave = any(str(w.message).startswith(f"Glyph {0x300} ") for w in caught)
    (issue,) = found(fig, "missing-glyph")
    named = re.findall(r"\((U\+\w+)\)", issue.message)
    assert named == (["U+0300"] if grave else []) + ["U+0304", "U+0305"]


def test_only_text_that_matplotlib_sets_as_math_is_parsed_as_math(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.text(0.5, 0.5, r"$\notacommand$", parse_math=False)
    assert not found(fig, "missing-glyph")


def test_text_set_by_tex_is_not_checked_for_its_glyphs() -> None:
    text = Text(text="\u4e2d")
    context: Any = SimpleNamespace(scene=check._Scene(texts=[check._Text(text, "figure", "text")]))
    assert list(check._check_missing_glyph(context))
    text.set_usetex(True)  # Drawing it, as check_figure does, would need LaTeX.
    assert not list(check._check_missing_glyph(context))


def test_the_missing_glyph_rule_does_not_repeat_what_matplotlib_says(
    clean: tuple[Figure, Axes], caplog: pytest.LogCaptureFixture
) -> None:
    fig, ax = clean
    ax.set_xlabel("$y$ \u4e2d")
    ax.set_ylabel("\u4e2d y", family=["No Such Font Family", "DejaVu Sans"])

    def said(ignore: tuple[str, ...]) -> list[str]:
        """Return the warnings and log entries of a second check, whose layouts are cached."""
        caplog.clear()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            check_figure(fig, ignore=ignore)
        return [str(w.message) for w in caught if w.category is UserWarning] + caplog.messages

    said(())
    assert said(()) == said(("missing-glyph",))


def test_missing_math_characters_are_found_with_matplotlibs_log_silenced(
    clean: tuple[Figure, Axes], monkeypatch: pytest.MonkeyPatch
) -> None:
    fig, ax = clean
    logger = logging.getLogger("matplotlib.mathtext")
    monkeypatch.setattr(logger, "disabled", True)
    ax.set_xlabel("$z$ \u4e2d")
    assert found(fig, "missing-glyph")
    assert "warning" not in vars(logger)

    def quiet(*_: object, **__: object) -> None:
        """Log nothing."""

    monkeypatch.setitem(vars(logger), "warning", quiet)
    assert found(fig, "missing-glyph")
    assert vars(logger)["warning"] is quiet


# A style whose text and math are in fonts that Matplotlib bundles, so that the tests of the
# letters of math text do not depend on the machine. DejaVu Sans Mono lacks the letters of "\ell"
# (U+2113), "\Re" and "\beth" and the symbols of "\wp" and "\parallel".
MONO_STYLE = """\
font.family: sans-serif
font.sans-serif: DejaVu Sans Mono
font.cursive: DejaVu Serif
mathtext.fontset: custom
mathtext.rm: sans
mathtext.it: sans:italic
mathtext.bf: sans:bold
mathtext.cal: cursive
"""


@pytest.fixture
def mono(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Figure:
    """A 3 x 2 in figure under a style that sets text and math in DejaVu Sans Mono."""
    style = tmp_path / "Mono.mplstyle"
    style.write_text(MONO_STYLE)
    monkeypatch.setattr(check, "style_path", lambda _name: style)
    plt.style.use(style)
    return plt.figure(figsize=(3.0, 2.0))


def test_a_math_letter_from_another_font_is_named_at_every_check(mono: Figure) -> None:
    mono.text(0.5, 0.5, r"Length $\ell/\ell_0$")
    for _ in range(2):  # Matplotlib caches the layout of a math text and logs about it once.
        (issue,) = found(mono, "font-family")
        assert issue.severity == "error"
        assert issue.message == (
            "figure text 'Length $\\\\ell/\\\\ell_0$': draws '\\ell' in 'Computer Modern', which is"
            " not in the style's font.sans-serif list; write a form of the letter that the style's"
            " font has, such as '\\varphi' for '\\phi'"
        )


def test_math_letters_from_other_fonts_are_named_once_with_their_fonts(mono: Figure) -> None:
    mono.text(0.5, 0.5, r"$\ell$ and $\Re$" + "\n" + r"$\beth + \ell$")
    (issue,) = found(mono, "font-family")
    assert issue.message.split(": ", 1)[1].startswith(
        "draws '\\ell', '\\Re' in 'Computer Modern' and '\\beth' in 'STIXGeneral', which are not in"
    )


def test_a_math_letter_written_as_a_character_is_named_with_its_code(mono: Figure) -> None:
    mono.text(0.5, 0.5, "$\u2113$")
    (issue,) = found(mono, "font-family")
    assert "draws '\u2113' (U+2113) in 'STIXGeneral', which is not in" in issue.message


@pytest.mark.parametrize(
    "text",
    [
        r"$\alpha x$",  # Letters that the font has.
        r"$a \wp b \parallel c$",  # Symbols that are no letters, from Computer Modern and STIX.
        r"$\mathbb{R}$ and $\mathfrak{g}$",  # Letters that the font has, in other alphabets.
        r"$\mathcal{L}$ and $\mathtt{x}$",  # The fonts that the style names for them.
        r"cost \$5 \ell",  # No math text.
    ],
)
def test_math_text_without_a_letter_that_the_font_lacks_passes(mono: Figure, text: str) -> None:
    mono.text(0.5, 0.5, text)
    assert not found(mono, "font-family")


def test_a_math_letter_that_no_font_has_is_a_missing_glyph_only(mono: Figure) -> None:
    mono.text(0.5, 0.5, "$\u4e2d$")
    assert rules(check_figure(mono)) & {"font-family", "missing-glyph"} == {"missing-glyph"}


def test_only_math_that_matplotlib_sets_is_checked_for_its_letters(mono: Figure) -> None:
    text = mono.text(0.5, 0.5, r"$\ell$", parse_math=False)
    assert not found(mono, "font-family")
    text.set_parse_math(True)
    assert found(mono, "font-family")
    expected = SimpleNamespace(font_list=("DejaVu Sans Mono",))
    scene = check._Scene(texts=[check._Text(text, "figure", "text")])
    context: Any = SimpleNamespace(scene=scene, expected=expected)
    assert list(check._check_font_family(context))
    text.set_usetex(True)  # Drawing it, as check_figure does, would need LaTeX.
    assert not list(check._check_font_family(context))


@pytest.mark.parametrize("style", mplplots.STYLES)
def test_phi_is_reported_where_math_text_takes_it_from_computer_modern(style: str) -> None:
    # Arial has no U+03D5, the letter of "\phi"; DejaVu Sans, which the styles end on, has it.
    mplplots.use(style)
    fig = plt.figure(figsize=(3.0, 2.0))
    label = fig.text(0.5, 0.5, r"Flux $\phi/\phi_0$")
    drawn = MathTextParser("path").parse(r"$\phi$", 72, label.get_fontproperties()).glyphs[0][0]
    issues = found(fig, "font-family", style=style)
    assert len(issues) == (drawn.family_name == "cmmi10")
    assert all("draws '\\phi' in 'Computer Modern', which is" in i.message for i in issues)
    label.set_text(r"Flux $\varphi/\varphi_0$")
    assert not found(fig, "font-family", style=style)


def test_the_font_family_rule_does_not_repeat_what_matplotlib_says(
    mono: Figure, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="matplotlib.mathtext")
    # Matplotlib notes the letter that it substitutes and warns about the character without a
    # glyph, each time it parses the line.
    mono.text(0.5, 0.5, "$\\ell$ \u4e2d")

    def said(ignore: tuple[str, ...]) -> list[str]:
        """Return the log entries of a second check, whose layouts are cached."""
        caplog.clear()
        check_figure(mono, ignore=ignore)
        return caplog.messages

    said(())
    assert found(mono, "font-family")
    assert said(()) == said(("font-family",))


def test_math_letters_are_found_with_matplotlibs_log_silenced(
    mono: Figure, monkeypatch: pytest.MonkeyPatch
) -> None:
    logger = logging.getLogger("matplotlib.mathtext")
    monkeypatch.setattr(logger, "disabled", True)
    mono.text(0.5, 0.5, r"$\ell$")
    assert found(mono, "font-family")
    assert not {"info", "warning"} & vars(logger).keys()

    def quiet(*_: object, **__: object) -> None:
        """Log nothing."""

    monkeypatch.setitem(vars(logger), "info", quiet)
    assert found(mono, "font-family")
    assert vars(logger)["info"] is quiet


def test_allow_font_sizes(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.text(0.5, 0.5, "small", fontsize=6)
    assert "font-size" in rules(check_figure(fig))
    assert "font-size" not in rules(check_figure(fig, allow_font_sizes=[6]))


def test_allow_font_weights(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.text(0.2, 0.5, "medium", fontweight=500)
    ax.text(0.6, 0.5, "bold", fontweight="bold")
    assert "font-weight" in rules(check_figure(fig))
    # A weight is allowed by name or by number, whichever way the text gives it.
    (issue,) = [i for i in check_figure(fig, allow_font_weights=[700]) if i.rule == "font-weight"]
    assert "'medium'" in issue.message
    assert "font-weight" not in rules(check_figure(fig, allow_font_weights=["medium", "bold"]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", StyleWarning)
        assert_figure(fig, allow_font_weights=[500, 700])  # Does not raise.
    with pytest.raises(ValueError, match="heavyish"):
        check_figure(fig, allow_font_weights=["heavyish"])


def test_hidden_artists_are_ignored(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Hidden", fontsize=20)
    ax.title.set_visible(False)
    hidden = fig.add_axes((0.11, 0.13, 0.2, 0.2))
    hidden.set_ylabel("Hidden", fontweight="bold")
    hidden.set_visible(False)
    assert not rules(check_figure(fig)) & {"font-size", "font-weight", "round-inches"}


def test_ignore_and_unknown_rule(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Title", fontsize=10)
    assert "font-size" not in rules(check_figure(fig, ignore={"font-size"}))
    with pytest.raises(ValueError, match="font-sise"):
        check_figure(fig, ignore={"font-sise"})


def test_the_expected_values_follow_the_named_style() -> None:
    mplplots.use("GraphPadPrism")
    fig = plt.figure(figsize=(3.0, 2.0))
    ax = fig.add_axes((0.2, 0.2, 0.7, 0.7))
    ax.plot([0, 1], [0, 1], color="#4f9d58")
    assert "spine-width" not in rules(check_figure(fig, style="GraphPadPrism"))
    assert "spine-width" in rules(check_figure(fig, style="Personal"))


def test_the_text_sizes_and_weights_of_each_packaged_style() -> None:
    personal = check._Expected.read("Personal")
    assert personal.font_sizes == (8.0,)
    assert personal.font_weights == {400}
    prism = check._Expected.read("GraphPadPrism")
    assert prism.font_sizes == (11.0, 12.0, 14.0)
    assert prism.font_weights == {700}


def test_personal_messages_name_its_one_size_and_regular(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Title", fontsize=10)
    ax.set_xlabel("Time (s)", fontweight="bold")
    (size,) = found(fig, "font-size")
    assert size.message == "axes 0 title 'Title': font size 10 pt, expected 8 pt"
    (weight,) = found(fig, "font-weight")
    assert weight.message == "axes 0 x label 'Time (s)': font weight bold, expected regular"


def prism_figure() -> tuple[Figure, Axes]:
    """A GraphPadPrism figure with every kind of text at the size and weight the style gives it."""
    mplplots.use("GraphPadPrism")
    fig = plt.figure(figsize=(5.0, 3.5))
    ax = mplplots.add_axes_inches(fig, 0.9, 0.7, 2.5, 2.0)
    ax.plot([0, 1], [0, 1], color="#4f9d58", label="Control")
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.set_title("Response")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel("Signal")
    ax.text(0.1, 0.8, "$n = 6$")
    mplplots.legend_inches(ax, 3.8, 2.7, title="Group")
    mplplots.suptitle_inches(fig, "Overview")
    fig.supylabel("Figure label", x=0.0, ha="left")
    return fig, ax


def test_prism_text_passes_against_the_prism_style() -> None:
    fig, _ = prism_figure()
    fig.draw_without_rendering()
    texts = [text for text in fig.findobj(Text) if text.get_visible() and text.get_text()]
    assert {text.get_fontsize() for text in texts} == {11.0, 12.0, 14.0}
    assert {text.get_fontweight() for text in texts} == {"bold"}
    checked = {"font-size", "font-weight", "font-family"}
    assert not rules(check_figure(fig, style="GraphPadPrism")) & checked
    # The same texts break the Personal style's 8 pt regular text.
    assert {"font-size", "font-weight"} <= rules(check_figure(fig, style="Personal"))


def test_prism_text_at_another_size_or_weight_is_reported() -> None:
    fig, ax = prism_figure()
    ax.set_title("Response", fontsize=13)
    ax.set_xlabel("Time (h)", fontweight="normal")
    ax.tick_params(axis="y", labelsize=8)
    sizes = [issue.message for issue in found(fig, "font-size", style="GraphPadPrism")]
    assert sizes[0] == "axes 0 title 'Response': font size 13 pt, expected 11, 12 or 14 pt"
    assert sizes[1].startswith("axes 0 y tick labels '0.0', ")
    assert sizes[1].endswith(": font size 8 pt, expected 11, 12 or 14 pt")
    assert len(sizes) == 2
    (weight,) = found(fig, "font-weight", style="GraphPadPrism")
    assert weight.message == "axes 0 x label 'Time (h)': font weight normal, expected bold"


def test_prism_allows_regular_legend_text_only_on_request() -> None:
    # Prism draws its legend in regular type, which the style cannot express.
    fig, ax = prism_figure()
    mplplots.legend_inches(ax, 3.8, 2.7, title="Group", prop={"weight": "normal"})
    (weight,) = found(fig, "font-weight", style="GraphPadPrism")
    assert weight.message == "axes 0 legend label 'Control': font weight normal, expected bold"
    issues = check_figure(fig, style="GraphPadPrism", allow_font_weights=["normal"])
    assert "font-weight" not in rules(issues)


def test_text_sizes_and_weights_come_from_the_style_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    style = tmp_path / "Sparse.mplstyle"
    style.write_text(
        "font.size: 10\naxes.titlesize: x-large\naxes.titleweight: bold\nxtick.labelsize: 9\n"
    )
    monkeypatch.setattr(check, "style_path", lambda _name: style)
    expected = check._Expected.read("Sparse")
    # A relative size resolves against the style's font.size, and a key the style omits takes
    # Matplotlib's default: "medium" axis labels, y tick labels and legend (10 pt), a "large"
    # figure title and figure labels (12 pt), and a legend title of font.size, all regular.
    assert expected.font_sizes == pytest.approx((9.0, 10.0, 12.0, 14.4))
    assert expected.font_weights == {400, 700}
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    fig.text(0.1, 0.5, "Note", fontsize=20, fontweight="light")
    (size,) = found(fig, "font-size", style="Sparse")
    assert size.message == "figure text 'Note': font size 20 pt, expected 9, 10, 12 or 14.4 pt"
    (weight,) = found(fig, "font-weight", style="Sparse")
    assert weight.message == "figure text 'Note': font weight light, expected regular or bold"


# Every rcParam that gives a kind of text its size or weight, listed here rather than read from
# check.py, so that a key missing there fails its case below.
TEXT_SIZE_KEYS = (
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
TEXT_WEIGHT_KEYS = (
    "font.weight",
    "axes.labelweight",
    "axes.titleweight",
    "figure.titleweight",
    "figure.labelweight",
)


@pytest.mark.parametrize("key", TEXT_SIZE_KEYS)
def test_each_text_size_key_is_read(
    key: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Every other size is 9 pt, so 13.5 pt can only come from the key under test.
    style = tmp_path / "Sizes.mplstyle"
    style.write_text(
        "".join(f"{other}: {13.5 if other == key else 9}\n" for other in TEXT_SIZE_KEYS)
    )
    monkeypatch.setattr(check, "style_path", lambda _name: style)
    assert check._Expected.read("Sizes").font_sizes == (9.0, 13.5)


@pytest.mark.parametrize("key", TEXT_WEIGHT_KEYS)
def test_each_text_weight_key_is_read(
    key: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Every other weight is regular, so semibold can only come from the key under test.
    style = tmp_path / "Weights.mplstyle"
    style.write_text(
        "".join(f"{other}: {600 if other == key else 'normal'}\n" for other in TEXT_WEIGHT_KEYS)
    )
    monkeypatch.setattr(check, "style_path", lambda _name: style)
    assert check._Expected.read("Weights").font_weights == {400, 600}


def test_font_fallback_is_one_warning(
    clean: tuple[Figure, Axes], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(check, "_installed", lambda _family: False)
    issues = check_figure(clean[0])
    assert [issue.rule for issue in issues].count("font-fallback") == 1
    assert "font-family" not in rules(issues)


def test_a_figure_checked_after_its_style_is_a_font_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The style lists fonts that Matplotlib bundles, so the test does not depend on the machine.
    style = tmp_path / "Mono.mplstyle"
    style.write_text("font.sans-serif: DejaVu Sans Mono, DejaVu Sans\n")
    monkeypatch.setattr(check, "style_path", lambda _name: style)
    with plt.style.context(style):
        fig = plt.figure(figsize=(3.0, 2.0))
        # These two keep the font they ask for.
        fig.text(0.1, 0.8, "named", family="DejaVu Sans")
        fig.text(0.5, 0.8, "file", font=Path(font_manager.findfont("DejaVu Sans")))
        fig.text(0.1, 0.5, "first")
        fig.text(0.1, 0.2, "second")
        assert not found(fig, "font-fallback")
    # Matplotlib looks the font up when it draws, by now in its own list.
    (issue,) = found(fig, "font-fallback")
    assert issue.message == (
        "figure: text renders in 'DejaVu Sans' although 'DejaVu Sans Mono' is installed; check and"
        " save the figure while the style is applied"
    )
    assert issue.severity == "warning"


def polar() -> Figure:
    fig = plt.figure()
    fig.add_subplot(projection="polar").plot([0, 1], [0, 1])
    return fig


def three_d() -> Figure:
    fig = plt.figure()
    fig.add_subplot(projection="3d").plot([0, 1], [0, 1], [0, 1])
    return fig


def twin_log_and_colorbar() -> Figure:
    fig, ax = plt.subplots()
    twin = ax.twinx()
    twin.set_yscale("log")
    twin.plot([0, 1], [1, 10])
    fig.colorbar(ax.imshow([[0, 1], [1, 0]]), ax=ax)
    return fig


def axis_off() -> Figure:
    fig, ax = plt.subplots()
    ax.axis("off")
    return fig


@pytest.mark.parametrize("build", [plt.figure, polar, three_d, twin_log_and_colorbar, axis_off])
def test_unusual_figures_do_not_crash(build: Callable[[], Figure]) -> None:
    mplplots.use()
    assert isinstance(check_figure(build()), list)


def test_assert_figure_passes_a_clean_figure(clean: tuple[Figure, Axes]) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", StyleWarning)
        assert_figure(clean[0])


def test_assert_figure_raises_on_errors(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Title", fontsize=10)
    with pytest.raises(StyleError, match="font-size"):
        assert_figure(fig)


def test_assert_figure_warns_or_raises_on_warnings(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.plot([0, 1], [1, 0])
    with pytest.warns(StyleWarning, match="default-color"):
        assert_figure(fig)
    with pytest.raises(StyleError, match="default-color"):
        assert_figure(fig, warnings_as_errors=True)


def test_assert_figure_warns_once_per_warning_and_raises_only_for_errors(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.plot([0, 1], [1, 0])
    ax.plot([0, 1], [0.5, 0.5])
    # Whether font-fallback warns depends on the fonts of the machine.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert_figure(fig, ignore={"font-fallback"})
    messages = [str(w.message) for w in caught if issubclass(w.category, StyleWarning)]
    assert len(messages) == 2
    assert all(message.startswith("default-color: ") for message in messages)
    ax.set_title("Title", fontsize=10)
    with pytest.raises(StyleError) as raised:
        assert_figure(fig, ignore={"font-fallback"})
    assert [line.split(": ", 1)[0] for line in str(raised.value).splitlines()] == ["font-size"]
    with pytest.raises(StyleError) as raised:
        assert_figure(fig, ignore={"font-fallback"}, warnings_as_errors=True)
    assert [line.split(": ", 1)[0] for line in str(raised.value).splitlines()] == [
        "font-size",
        "default-color",
        "default-color",
    ]


def test_assert_figure_passes_every_option_on(monkeypatch: pytest.MonkeyPatch) -> None:
    passed: dict[str, object] = {}
    monkeypatch.setattr(check, "check_figure", lambda _fig, **options: passed.update(options) or [])
    options: dict[str, Any] = {
        name: object() for name in inspect.signature(check_figure).parameters if name != "fig"
    }
    assert_figure(plt.figure(), **options)
    assert passed == options


# Cases beyond the rule table: where a rule could misfire, and more unusual figures.


def test_messages_name_role_text_and_axes(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xlabel("Time (s)", fontweight="bold")
    ax.spines["left"].set_linewidth(1.5)
    ax.plot([0, 1], [1, 0], label="fit")
    (weight,) = found(fig, "font-weight")
    assert weight.message.startswith("axes 0 x label 'Time (s)': ")
    assert "bold" in weight.message
    (spine,) = found(fig, "spine-width")
    assert spine.message.startswith("axes 0 left spine: ")
    assert "1.5" in spine.message
    (color,) = found(fig, "default-color")
    assert color.message.startswith("axes 0 Line2D 'fit': ")
    assert "#1f77b4" in color.message


def test_tick_labels_are_reported_once_per_axis(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.tick_params(axis="x", labelsize=6)
    (issue,) = found(fig, "font-size")
    assert issue.message.startswith("axes 0 x tick labels '")
    assert "'0.0'" in issue.message
    assert "6 pt" in issue.message


def test_math_text_and_italic_text_pass(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xlabel("$t$ (s)")
    ax.set_ylabel(r"$\sin(x)$")
    ax.text(0.1, 0.6, r"$\mathrm{Cohen's}\ d = 0.52$" + "\n" + "$n = 3$", linespacing=1.35)
    ax.text(0.1, 0.3, "italic", fontstyle="italic")
    checked = {"font-size", "font-weight", "font-family", "script-glyph", "panel-letter"}
    assert not rules(check_figure(fig)) & checked


def test_figure_labels_legend_titles_and_colorbar_labels_pass_at_the_style_size() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    ax = fig.add_axes((0.6 / 3.0, 0.4 / 2.0, 1.6 / 3.0, 1.4 / 2.0))
    cax = fig.add_axes((2.4 / 3.0, 0.4 / 2.0, 0.1 / 3.0, 1.4 / 2.0))
    ax.plot([0, 1], [0, 1], color="#4f9d58", label="series")
    ax.legend(title="Group")
    colorbar = fig.colorbar(
        ax.imshow([[0, 1], [1, 0]], extent=(0, 1, 0, 1)), cax=cax, label="Level"
    )
    colorbar.outline.set_linewidth(0.6)
    fig.supxlabel("Time (s)", y=0.0, va="bottom")
    fig.suptitle("Overview", y=1.0, va="top")
    checked = {"font-size", "font-weight", "font-family", "spine-width", "open-spines"}
    assert not rules(check_figure(fig)) & checked


def test_legend_titles_figure_titles_and_colorbar_labels_are_checked() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    ax = fig.add_axes((0.6 / 3.0, 0.4 / 2.0, 1.6 / 3.0, 1.4 / 2.0))
    cax = fig.add_axes((2.4 / 3.0, 0.4 / 2.0, 0.1 / 3.0, 1.4 / 2.0))
    ax.plot([0, 1], [0, 1], color="#4f9d58", label="series")
    ax.legend(title="Group", title_fontsize=10)
    colorbar = fig.colorbar(ax.imshow([[0, 1], [1, 0]], extent=(0, 1, 0, 1)), cax=cax)
    colorbar.set_label("Level", fontsize=10)
    fig.suptitle("Overview", y=1.0, va="top", fontsize=10)
    messages = [issue.message for issue in found(fig, "font-size")]
    assert any(message.startswith("axes 0 legend title 'Group': ") for message in messages)
    assert any(message.startswith("axes 1 (color bar) y label 'Level': ") for message in messages)
    assert any(message.startswith("figure title 'Overview': ") for message in messages)
    assert len(messages) == 3


def test_single_letters_other_than_tick_labels_are_panel_letters(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.set_xticks([0.0, 1.0], labels=["A", "B"])
    ax.set_xlabel("$x$")
    ax.set_ylabel("(b)")
    ax.plot([0, 1], [0.5, 0.5], color="#dd6692", label="C")
    ax.legend(title="n")
    fig.supylabel("y")
    subjects = {issue.message.split(": ", 1)[0] for issue in found(fig, "panel-letter")}
    assert subjects == {
        "axes 0 y label '(b)'",
        "axes 0 legend label 'C'",
        "axes 0 legend title 'n'",
        "figure y label 'y'",
    }


def test_titles_and_anchored_text_can_be_panel_letters(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("(b)", loc="left")
    ax.add_artist(AnchoredText("C", loc="center", frameon=False))
    messages = [issue.message for issue in found(fig, "panel-letter")]
    assert len(messages) == 2
    assert any(message.startswith("axes 0 title '(b)': ") for message in messages)
    assert any(message.startswith("axes 0 text 'C': ") for message in messages)


def test_a_single_letter_at_a_point_in_data_coordinates_names_the_point(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.text(0.5, 0.5, "K")
    ax.annotate("A", (0.2, 0.2))
    ax.annotate("M", (0.4, 0.4), xytext=(3, 3), textcoords="offset points")
    ax.annotate("N", (0.6, 0.6), xytext=(0.1, 0.8), textcoords="axes fraction")
    ax.annotate("(t)", (0.8, 0.2), xycoords=ax.transData)
    assert not found(fig, "panel-letter")


def test_a_single_letter_placed_on_the_axes_or_the_figure_is_a_panel_letter(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.text(0.05, 0.9, "a", transform=ax.transAxes)
    ax.text(0.5, 1.02, "b", transform=ax.get_xaxis_transform())  # x in data, y in axes coordinates
    ax.annotate("c", (0.0, 1.0), xycoords="axes fraction")
    ax.annotate("d", (0.5, 1.05), xycoords=("data", "axes fraction"))
    fig.text(0.02, 0.92, "e")
    assert subjects(fig, "panel-letter") == {
        "axes 0 text 'a'",
        "axes 0 text 'b'",
        "axes 0 annotation 'c'",
        "axes 0 annotation 'd'",
        "figure text 'e'",
    }


def test_the_texts_of_every_kind_of_axes_are_checked(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Right", loc="right", fontsize=10)
    ax.set_ylim(0.0, 1e6)
    ax.ticklabel_format(axis="y", style="sci", scilimits=(0, 0))
    ax.yaxis.offsetText.set_fontsize(6)
    table = ax.table(cellText=[["1.5"]], loc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    fig.legend(ax.lines, ["Key"], fontsize=10)
    twin = ax.twinx()
    inset = ax.inset_axes((0.1, 0.5, 0.3, 0.3))
    cax = fig.add_axes((0.9, 0.2, 0.05, 0.7))
    fig.colorbar(ax.scatter([0, 1], [0, 1], c=[0.0, 1.0]), cax=cax)
    for axes in (twin, inset, cax):
        axes.set_yticks([0.0, 1.0], ["low", "high"])
        axes.tick_params(axis="y", labelsize=6)
    assert subjects(fig, "font-size") == {
        "axes 0 title 'Right'",
        "axes 0 y offset text '1e6'",
        "axes 0 table text '1.5'",
        "figure legend label 'Key'",
        "axes 1 y tick labels 'low', 'high'",
        "axes 0 child 0 y tick labels 'low', 'high'",
        "axes 2 (color bar) y tick labels 'low', 'high'",
    }


def test_the_texts_of_a_3d_axes_are_checked_but_not_measured() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 3.0))
    ax = fig.add_subplot(projection="3d")
    ax.set(xlim=(0, 100), xticks=[0, 100])
    ax.set_zlabel("Height", fontsize=10)
    ax.tick_params(axis="x", labelsize=6)
    ax.text(50.0, 0.5, 0.5, "far", fontsize=10)  # Projected only during a draw.
    assert subjects(fig, "font-size") == {
        "axes 0 z label 'Height'",
        "axes 0 x tick labels '0', '100'",
        "axes 0 text 'far'",
    }
    assert "axes 0 text 'far'" not in subjects(fig, "off-canvas")


def test_flat_text_on_a_3d_axes_is_measured() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 3.0))
    ax = fig.add_subplot(projection="3d")
    ax.text2D(0.95, 0.5, "beside the plot", transform=ax.transAxes)
    ax.annotate("above", (0.5, 1.2), xycoords="axes fraction")
    ax.add_artist(AnchoredText("below", loc="lower left", bbox_to_anchor=(100.0, -20.0)))
    ax.text(50.0, 0.5, 0.5, "far")
    assert subjects(fig, "off-canvas") == {
        "axes 0 text 'beside the plot'",
        "axes 0 annotation 'above'",
        "axes 0 text 'below'",
    }


def test_tick_labels_outside_the_view_are_not_inspected() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    # The axes reach the top edge of the canvas.
    ax = fig.add_axes((0.6 / 3.0, 0.4 / 2.0, 2.2 / 3.0, 1.6 / 2.0))
    ax.plot([0, 1], [0, 1], color="#4f9d58")
    ax.set_ylim(0.05, 0.95)
    # The locator proposes a tick above the view whose label would cross the top edge.
    assert max(ax.yaxis.get_majorticklocs()) > 0.95
    assert not found(fig, "off-canvas")


@pytest.mark.parametrize(("width", "reported"), [(3.0009, False), (3.0011, True)])
def test_round_inches_tolerates_a_thousandth_of_an_inch(
    clean: tuple[Figure, Axes], width: float, reported: bool
) -> None:
    fig, _ = clean
    fig.set_size_inches(width, 2.0)
    assert any(issue.message.startswith("figure: ") for issue in found(fig, "round-inches")) is (
        reported
    )


@pytest.mark.parametrize(("overhang", "reported"), [(0.4, False), (0.6, True)])
def test_off_canvas_tolerates_half_a_pixel(
    clean: tuple[Figure, Axes], overhang: float, reported: bool
) -> None:
    fig, _ = clean
    text = fig.text(0.5, 0.5, "Edge")
    fig.draw_without_rendering()
    # Shift the text so that its left edge lies `overhang` pixels left of the canvas.
    text.set_x(0.5 - (text.get_window_extent().x0 + overhang) / fig.bbox.width)
    fig.draw_without_rendering()
    assert text.get_window_extent().x0 == pytest.approx(-overhang, abs=1e-6)
    assert bool(found(fig, "off-canvas")) is reported


@pytest.mark.parametrize(
    ("x", "y", "edge"),
    [(0.0, 0.5, "left"), (1.0, 0.5, "right"), (0.5, 0.0, "bottom"), (0.5, 1.0, "top")],
)
def test_off_canvas_names_the_edge_that_a_text_crosses(
    clean: tuple[Figure, Axes], x: float, y: float, edge: str
) -> None:
    fig, _ = clean
    fig.text(x, y, "Edge", ha="center", va="center")
    (issue,) = found(fig, "off-canvas")
    assert f"extends beyond the {edge} edge of the canvas" in issue.message


def test_a_legend_off_the_canvas_is_reported(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0))
    (issue,) = found(fig, "off-canvas")
    assert issue.message.startswith("axes 0 legend 'series': ")
    assert "right" in issue.message


def test_a_legend_kept_with_add_artist_is_checked_as_a_legend(clean: tuple[Figure, Axes]) -> None:
    # Matplotlib's way to show two legends on one axes: keep the first with add_artist.
    fig, ax = clean
    (line,) = ax.lines
    (other,) = ax.plot([0, 1], [1, 0], color="#dd6692", label="other")
    first = ax.legend(handles=[line], loc="upper left", frameon=True, title="A", title_fontsize=10)
    ax.add_artist(first)
    ax.legend(handles=[other], loc="lower right")
    (frame,) = found(fig, "legend-frame")
    assert frame.message.startswith("axes 0 legend 'A': ")
    (size,) = found(fig, "font-size")
    assert size.message.startswith("axes 0 legend title 'A': ")
    (letter,) = found(fig, "panel-letter")
    assert letter.message.startswith("axes 0 legend title 'A': ")


def test_a_legend_kept_with_add_artist_off_the_canvas_is_reported_as_a_legend(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    (line,) = ax.lines
    (other,) = ax.plot([0, 1], [1, 0], color="#dd6692", label="other")
    ax.add_artist(ax.legend(handles=[line], loc="upper left", bbox_to_anchor=(1.0, 1.0)))
    ax.legend(handles=[other], loc="lower right")
    (issue,) = found(fig, "off-canvas")
    assert issue.message.startswith("axes 0 legend 'series': ")
    assert "right" in issue.message


def test_a_legend_that_is_also_kept_with_add_artist_is_reported_once(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.add_artist(ax.legend(frameon=True))
    assert len(found(fig, "legend-frame")) == 1


def test_artists_added_to_the_figure_are_checked(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    fig.add_artist(Text(0.5, 0.5, "Note", fontsize=10))
    fig.add_artist(Text(1.02, 0.5, "Outside"))
    fig.add_artist(
        Annotation("Arrow", xy=(0.5, 0.3), xycoords="figure fraction", fontweight="bold")
    )
    fig.add_artist(Line2D([0.1, 0.9], [0.05, 0.05]))  # Matplotlib's default line color, C0.
    fig.add_artist(Legend(fig, [ax.lines[0]], ["Key"], frameon=True))
    sub = fig.subfigures(1, 1, squeeze=False)[0, 0]
    sub.add_artist(Text(0.5, 0.9, "Sub", fontsize=10))
    subjects = {
        rule: [issue.message.split(": ", 1)[0] for issue in found(fig, rule)]
        for rule in ("font-size", "font-weight", "off-canvas", "default-color", "legend-frame")
    }
    assert subjects == {
        "font-size": ["figure text 'Note'", "subfigure 0 text 'Sub'"],
        "font-weight": ["figure annotation 'Arrow'"],
        "off-canvas": ["figure text 'Outside'"],
        "default-color": ["figure Line2D"],
        "legend-frame": ["figure legend 'Key'"],
    }


def test_artists_in_hidden_containers_are_ignored(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.legend(title="Hidden", title_fontsize=20, frameon=True).set_visible(False)
    ax.xaxis.set_visible(False)
    ax.set_xlabel("Hidden", fontsize=20)
    ax.text(0.5, 0.5, "", fontsize=20)
    ax.text(0.5, 0.5, "   ", fontsize=20)
    ax.text(0.5, 0.5, "Hidden", fontsize=20, visible=False)
    box = AnchoredText("Hidden", loc="center", prop={"fontsize": 20})
    ax.add_artist(box).set_visible(False)
    ax.plot([0, 1], [1, 0], visible=False)
    sub = fig.subfigures(1, 1, squeeze=False)[0, 0]
    sub.text(0.5, 0.5, "Hidden", fontsize=20)
    sub.add_axes((0.11, 0.13, 0.2, 0.2)).set_title("Hidden", fontsize=20)
    sub.set_visible(False)
    hidden = {"font-size", "legend-frame", "default-color", "round-inches"}
    assert not rules(check_figure(fig)) & hidden


def test_annotations_of_points_outside_the_view_are_ignored(clean: tuple[Figure, Axes]) -> None:
    # Matplotlib draws no annotation or connector whose data point lies outside the axes.
    fig, ax = clean
    ax.set(xlim=(0.0, 1.0), ylim=(0.0, 1.0))
    for name, x in (("A12V", 5.0), ("G45D", 7.0)):
        ax.annotate(name, (x, 0.5), xytext=(3, 3), textcoords="offset points", fontsize=12)
    ax.add_artist(AnnotationBbox(TextArea("late point"), (1.9, 0.5), frameon=False))
    ax.add_artist(ConnectionPatch((0.5, 0.5), (5.0, 0.5), "data", color="C0"))
    assert rules(check_figure(fig)) <= {"font-fallback"}
    ax.annotate("K70R", (5.0, 0.5), xytext=(0.4, 0.4), fontsize=12, annotation_clip=False)
    assert subjects(fig, "font-size") == {"axes 0 annotation 'K70R'"}


def test_the_label_of_a_quiver_key_is_checked(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    arrows = ax.quiver([0.2, 0.5], [0.2, 0.5], [1, 1], [0, 1])
    ax.quiverkey(arrows, 0.95, 0.3, 1, "$1$ nm ns$^{-1}$", labelpos="E")
    (issue,) = found(fig, "off-canvas")
    assert issue.message.startswith("axes 0 text '$1$ nm ns$^{-1}$': extends beyond the right edge")


def test_spines_that_are_not_drawn_are_ignored(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.spines["top"].set_linewidth(2.0)  # hidden by the style
    assert not found(fig, "spine-width")
    ax.spines["left"].set_linewidth(2.0)
    ax.set_frame_on(False)
    assert not found(fig, "spine-width")


def test_the_top_and_right_spines_are_open(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.spines[["top", "right"]].set_visible(True)
    assert subjects(fig, "open-spines") == {"axes 0 top spine", "axes 0 right spine"}


def test_the_right_spine_of_a_twin_axis_is_not_open(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    twin = ax.twinx()
    twin.spines["right"].set_visible(True)
    twin.plot([0, 1], [1, 2], color="#dd6692")
    assert not found(fig, "open-spines")


def test_marks_that_show_no_default_color_pass(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.plot([0, 1], [1, 0], "o")  # The style's markers are black; the C0 line is not drawn.
    ax.scatter([0, 1], [0, 1], c=[0.0, 1.0], cmap="tab10")  # Color-mapped.
    ax.plot([0, 1], [0.2, 0.2], color="C0", visible=False)
    assert not found(fig, "default-color")


def test_a_line_that_joins_no_points_does_not_show_its_color(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    hollow: dict[str, Any] = {"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black"}
    ax.plot([0.5], [0.5], **hollow)  # A point alone draws only its marker.
    ax.plot([0.0, 0.5, 1.0], [0.2, np.nan, 0.4], **hollow)  # So does a point between gaps.
    masked = np.ma.masked_array([0.6, 0.7, 0.8], mask=[False, True, False])
    ax.plot([0.0, 0.5, 1.0], masked, **hollow)
    ax.add_line(Line2D([], [], color="C0"))
    assert not found(fig, "default-color")
    ax.plot([0.0, 1.0], [0.3, 0.3], label="pair", **hollow)
    ax.plot([0.0, np.nan, 0.5, 1.0], [0.9, 0.9, 0.9, 0.9], label="after a gap", **hollow)
    assert subjects(fig, "default-color") == {
        "axes 0 Line2D 'pair'",
        "axes 0 Line2D 'after a gap'",
    }


@pytest.mark.parametrize(
    "x",
    [["first", "second"], np.array(["2024-01-01", "2024-01-02"], dtype="datetime64[D]")],
    ids=["strings", "dates"],
)
def test_the_points_of_a_line_with_units_are_counted_as_they_are_drawn(x: Any) -> None:
    mplplots.use()  # The style's markers are black.
    fig, (ax,) = mplplots.grid_inches(width=2.0, height=2.0)
    ax.plot(x[:1], [1.0], marker="o")
    assert not found(fig, "default-color")
    ax.plot(x, [1.0, 2.0], marker="o")
    assert subjects(fig, "default-color") == {"axes 0 Line2D"}


def test_the_legend_key_of_a_point_alone_shows_the_color_of_its_line(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.plot([0.5], [0.5], marker="o", label="point")
    ax.legend()  # The key draws the line through its marker, which the plot does not.
    assert subjects(fig, "default-color") == {"axes 0 legend 'series', 'point' key"}


def test_marker_parts_that_are_not_drawn_have_no_color() -> None:
    # GraphPadPrism leaves the marker colors to Matplotlib, whose default is the cycle's blue.
    mplplots.use("GraphPadPrism")
    fig = plt.figure(figsize=(3.0, 3.0))
    ax = mplplots.add_axes_inches(fig, 0.8, 0.6, 2.0, 2.0)
    ax.bar([0, 1], [2, 3], yerr=[0.2, 0.3], color="#c7e9c0", edgecolor="black")
    ax.errorbar([0, 1], [1, 1], yerr=0.2, fmt="none", ecolor="black")
    ax.plot([0, 1], [4, 4], "o", markerfacecolor="#4f9d58", markeredgewidth=0)
    assert not found(fig, "default-color", style="GraphPadPrism")
    ax.plot([0, 1], [5, 5], "x", color="C0", label="crosses")  # Drawn in its edge color.
    (issue,) = found(fig, "default-color", style="GraphPadPrism")
    assert issue.message.startswith("axes 0 Line2D 'crosses': ")


def test_a_marker_given_by_its_vertices_is_checked(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    triangle = [(-1, -1), (1, -1), (0, 1)]
    ax.plot([0, 1], [1, 0], marker=triangle, color="#4f9d58")
    ax.plot([0, 1], [1, 0], marker=np.array(triangle), color="#4f9d58", markerfacecolor="C1")
    (issue,) = found(fig, "default-color")
    assert "#ff7f0e" in issue.message


def test_default_colors_in_bars_bands_markers_and_edges_are_reported(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.bar([0.5], [0.5], width=0.2)
    ax.fill_between([0, 1], [0, 0.1], [0.2, 0.3])
    messages = [issue.message for issue in found(fig, "default-color")]
    assert any("Rectangle" in message for message in messages)
    assert any("Collection" in message for message in messages)
    ax.hist([0.2, 0.4, 0.4], histtype="step", color="C1", label="step")
    ax.vlines([0.5], 0.0, 1.0, color="C2", label="lines")
    ax.plot([0, 1], [1, 0], "o", markerfacecolor="C3", label="faces")
    ax.plot([0, 1], [0, 1], "o", markeredgecolor="C4", label="rings")
    # The arrowhead that errorbar draws for an upper limit.
    ax.plot([0, 1], [0, 1], marker=CARETDOWNBASE, ls="none", markerfacecolor="C5", label="carets")
    assert subjects(fig, "default-color") >= {
        "axes 0 Polygon 'step'",
        "axes 0 LineCollection 'lines'",
        "axes 0 Line2D 'faces'",
        "axes 0 Line2D 'rings'",
        "axes 0 Line2D 'carets'",
    }


def test_an_arrow_shows_its_face_only_if_its_style_has_a_filled_head(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ends = ((0.2, 0.8), (0.6, 0.6))
    ax.add_patch(FancyArrowPatch(*ends, arrowstyle="->", mutation_scale=8))
    ax.add_patch(FancyArrowPatch(*ends, arrowstyle="|-|", mutation_scale=8))
    fig.add_artist(ConnectionPatch((0.2, 0.2), (0.4, 0.2), "data", axesA=ax, axesB=ax))
    assert not found(fig, "default-color")
    ax.add_patch(FancyArrowPatch(*ends, arrowstyle="-|>", mutation_scale=8, label="filled"))
    ax.add_patch(FancyArrowPatch(*ends, arrowstyle="simple", mutation_scale=8, label="simple"))
    assert subjects(fig, "default-color") == {
        "axes 0 FancyArrowPatch 'filled'",
        "axes 0 FancyArrowPatch 'simple'",
    }


def test_default_colors_in_text_boxes_and_annotation_arrows_are_reported(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.text(0.1, 0.8, "white", bbox={"facecolor": "white"})
    ax.annotate("open", (0.8, 0.3), (0.2, 0.4), arrowprops={"arrowstyle": "->"})
    assert not found(fig, "default-color")
    ax.text(0.1, 0.6, "box", bbox={"boxstyle": "round"})
    fig.text(0.4, 0.92, "figure box", bbox={"boxstyle": "round"})
    ax.annotate("", (0.8, 0.3), (0.2, 0.2), arrowprops={"arrowstyle": "-|>"})  # A bare arrow.
    assert subjects(fig, "default-color") == {
        "axes 0 FancyBboxPatch",
        "figure FancyBboxPatch",
        "axes 0 FancyArrowPatch",
    }


def test_default_colors_of_an_annotation_box_are_reported(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    arrow = {"arrowstyle": "->"}
    ax.add_artist(AnnotationBbox(TextArea("plain"), (0.8, 0.3), (0.2, 0.2), arrowprops=arrow))
    assert not found(fig, "default-color")
    arrow = {"arrowstyle": "-|>"}
    ax.add_artist(
        AnnotationBbox(
            TextArea("blue"),
            (0.8, 0.8),
            (0.2, 0.7),
            arrowprops=arrow,
            bboxprops={"facecolor": "C1"},
        )
    )
    assert subjects(fig, "default-color") == {"axes 0 FancyBboxPatch", "axes 0 FancyArrowPatch"}


def test_a_legend_key_in_a_default_color_that_no_mark_has_is_reported_once(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    keys = [
        Patch(facecolor="#c7e9c0", edgecolor="#4f9d58", label="Control"),
        Patch(edgecolor="#4f9d58", label="Treated"),  # No face color.
        Line2D([], [], color="C1", linestyle="--", label="Threshold"),
    ]
    ax.legend(handles=keys)
    (issue,) = found(fig, "default-color")
    assert issue.message.startswith("axes 0 legend 'Control', 'Treated', 'Threshold' key: color ")
    assert "#1f77b4" in issue.message
    fig.legend(handles=keys[2:], title="Lines")
    assert subjects(fig, "default-color") == {
        "axes 0 legend 'Control', 'Treated', 'Threshold' key",
        "figure legend 'Lines' key",
    }


def test_a_legend_key_of_a_reported_mark_is_not_reported(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.plot([0, 1], [1, 0], color="C0", label="line")
    ax.errorbar([0, 1], [1, 0], yerr=0.1, color="C1", capsize=2, label="points")
    ax.bar([0.5], [0.5], color="C2", label="bar")
    ax.legend(frameon=True, facecolor="C3")  # The frame is not a key.
    assert not any("legend" in subject for subject in subjects(fig, "default-color"))


def test_a_legend_key_in_any_color_of_a_reported_mark_is_not_reported(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.scatter([0, 1, 2], [0, 1, 2], c=["C0", "C1", "C2"])
    keys = [Patch(color=f"C{i}", label=f"class {i}") for i in range(4)]
    ax.legend(handles=keys[:3])
    assert subjects(fig, "default-color") == {"axes 0 PathCollection"}
    ax.legend(handles=[Patch(facecolor="C0", edgecolor="C3", label="class 3")])
    assert any(
        "legend" in i.message and "#d62728" in i.message for i in found(fig, "default-color")
    )


def test_a_hidden_legend_key_is_not_reported(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    legend = ax.legend(handles=[Patch(label="proxy")])
    assert found(fig, "default-color")
    legend.get_patches()[0].set_visible(False)
    assert not found(fig, "default-color")


@pytest.mark.parametrize("kind", ["scatter", "image"])
def test_legend_keys_in_the_colors_of_a_color_map_are_not_reported(kind: str) -> None:
    mplplots.use("GraphPadPrism")  # Its markers take their edge color from the line.
    fig = plt.figure(figsize=(3.0, 3.0))
    ax = mplplots.add_axes_inches(fig, 0.8, 0.6, 2.0, 2.0)
    mapped: PathCollection | AxesImage
    if kind == "scatter":
        mapped = ax.scatter([0, 1], [0, 1], c=[0, 1], cmap="tab10", vmin=0, vmax=9)
        legend = ax.legend(*mapped.legend_elements())
        assert [to_hex(key.get_color()) for key in legend.get_lines()] == ["#1f77b4", "#ff7f0e"]
    else:
        mapped = ax.imshow([[0, 1]], cmap="tab10", vmin=0, vmax=9)
        ax.legend(handles=[Patch(facecolor=mapped.cmap(1), label="class 1")])
    assert not found(fig, "default-color", style="GraphPadPrism")
    mapped.set_visible(False)  # Then no drawn mark has the color.
    assert len(found(fig, "default-color", style="GraphPadPrism")) == 1


def test_unicode_minus_follows_the_style(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.plot([-1, 0], [-1, 0], color="#4f9d58")  # Negative tick labels use the hyphen-minus.
    assert not found(fig, "unicode-minus")
    ax.text(0.5, 0.5, "\u22122")
    assert found(fig, "unicode-minus")
    assert not found(fig, "unicode-minus", style="GraphPadPrism")


# Constrained layout warns about axes placed with add_axes; the warning is about the figure.
@pytest.mark.filterwarnings("ignore:There are no gridspecs with layoutgrids:UserWarning")
def test_only_tight_and_constrained_layout_engines_are_reported(
    clean: tuple[Figure, Axes],
) -> None:
    fig, _ = clean
    fig.set_layout_engine("tight")
    fig.set_layout_engine("none")  # Leaves a placeholder engine that moves nothing.
    assert not found(fig, "layout-engine")
    fig.set_layout_engine("constrained")
    (issue,) = found(fig, "layout-engine")
    assert "ConstrainedLayoutEngine" in issue.message


def test_axes_in_subfigures_are_measured_in_inches() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(4.0, 2.0))
    left, right = fig.subfigures(1, 2, squeeze=False)[0]
    for sub in (left, right):
        # 0.5 in from the left and 0.4 in from the bottom of a 2 x 2 in subfigure, 1.4 x 1.4 in.
        sub.add_axes((0.25, 0.2, 0.7, 0.7)).plot([0, 1], [0, 1], color="#4f9d58")
    assert not found(fig, "round-inches")
    right.add_axes((0.2625, 0.2, 0.7, 0.7))  # 0.525 in into the subfigure
    (issue,) = found(fig, "round-inches")
    assert "position (2.525, 0.4) in and size 1.4 x 1.4 in" in issue.message


def test_round_inches_checks_every_length() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.03))
    for box in ((0.63, 0.4, 2.2, 1.4), (0.6, 0.43, 2.2, 1.4), (0.6, 0.4, 2.23, 1.4)):
        mplplots.add_axes_inches(fig, *box)
    mplplots.add_axes_inches(fig, 0.6, 0.4, 2.2, 1.43)
    assert subjects(fig, "round-inches") == {"figure", "axes 0", "axes 1", "axes 2", "axes 3"}


def test_a_secondary_axis_of_a_fixed_aspect_panel_is_not_measured() -> None:
    # A secondary axis sits on the drawn edge of its parent, here the shrunk box of the image.
    mplplots.use()
    fig, (ax,) = mplplots.grid_inches(width=2.0, height=1.5, top=0.5)
    ax.imshow(np.zeros((3, 7)))
    ax.secondary_xaxis("top")
    assert not found(fig, "round-inches")


def test_fixed_aspect_axes_placed_in_inches_are_on_the_grid() -> None:
    # A fixed aspect shrinks the drawn axes inside the box that the axes locator places; the
    # box, not the shrunk axes, is the layout. The color bar recipe of add_axes_inches.
    mplplots.use()
    fig, (ax, cax) = mplplots.grid_inches(
        1, 2, width=[2.0, 0.1], height=1.5, wspace=0.15, right=0.6, top=0.35
    )
    fig.colorbar(ax.imshow(np.arange(21.0).reshape(3, 7)), cax=cax, label="Value")
    boxed = mplplots.add_axes_inches(fig, 0.6, 0.0, 0.5, 0.3)
    boxed.set_box_aspect(1.0)
    boxed.set_axis_off()
    assert not found(fig, "round-inches")
    fig.set_size_inches(3.5, 2.5)  # The locators keep every box in inches.
    assert not found(fig, "round-inches")


@pytest.mark.parametrize("extend", ["min", "max", "both"])
def test_a_color_bar_with_extensions_is_measured_by_the_box_it_was_given(extend: str) -> None:
    # Matplotlib shrinks a color bar's axes by its extensions at each draw; the layout is the
    # box the axes were given, with or without an axes locator.
    mplplots.use()
    fig, (ax, cax) = mplplots.grid_inches(
        1, 2, width=[2.0, 0.1], height=1.5, wspace=0.15, right=0.6
    )
    image = ax.imshow(np.arange(21.0).reshape(3, 7), aspect="auto")
    fig.colorbar(image, cax=cax, extend=extend)
    assert not found(fig, "round-inches")

    fig = plt.figure(figsize=(3.0, 2.0))
    ax = fig.add_axes((0.2, 0.2, 0.6, 0.7))  # 0.6, 0.4 in; 1.8 x 1.4 in
    cax = fig.add_axes((0.85, 0.2, 0.05, 0.7))  # 2.55, 0.4 in; 0.15 x 1.4 in
    fig.colorbar(ax.imshow(np.zeros((3, 7)), aspect="auto"), cax=cax, extend=extend)
    assert not found(fig, "round-inches")


def test_a_color_bar_with_extensions_placed_off_the_grid_is_reported() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    ax = mplplots.add_axes_inches(fig, 0.6, 0.4, 1.8, 1.4)
    cax = mplplots.add_axes_inches(fig, 2.53, 0.4, 0.1, 1.4)
    fig.colorbar(ax.imshow(np.zeros((3, 7)), aspect="auto"), cax=cax, extend="both")
    (issue,) = found(fig, "round-inches")
    assert "position (2.53, 0.4) in and size 0.1 x 1.4 in" in issue.message


def test_a_color_bar_outline_is_as_wide_as_a_minor_tick() -> None:
    mplplots.use()
    fig, (ax, cax) = mplplots.grid_inches(
        1, 2, width=[2.0, 0.1], height=1.5, wspace=0.15, right=0.6
    )
    colorbar = fig.colorbar(ax.imshow(np.zeros((3, 7)), aspect="auto"), cax=cax)
    (issue,) = found(fig, "spine-width")
    assert issue.message == (
        "axes 1 (color bar) outline spine: line width 0.8 pt, expected 0.6 pt, the minor tick width"
    )
    colorbar.outline.set_linewidth(0.6)
    assert not found(fig, "spine-width")


def test_a_color_bar_outline_follows_the_style_that_is_checked() -> None:
    # GraphPadPrism draws axis lines and minor ticks at 1.44 pt, so the default outline passes.
    with mplplots.context("GraphPadPrism"):
        fig = plt.figure(figsize=(3.0, 2.0))
        ax = mplplots.add_axes_inches(fig, 0.6, 0.4, 1.8, 1.4)
        cax = mplplots.add_axes_inches(fig, 2.55, 0.4, 0.1, 1.4)
        fig.colorbar(ax.imshow(np.zeros((3, 7)), aspect="auto"), cax=cax)
        issues = check_figure(fig, style="GraphPadPrism")
    assert "spine-width" not in rules(issues)


def test_a_fixed_aspect_axes_placed_off_the_grid_is_reported() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    mplplots.add_axes_inches(fig, 0.63, 0.4, 2.2, 1.4).imshow(np.zeros((3, 7)))
    (issue,) = found(fig, "round-inches")
    assert "position (0.63, 0.4) in and size 2.2 x 1.4 in" in issue.message


def test_each_overlap_is_reported_once_under_the_first_text(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.text(0.5, 0.5, "first")
    ax.text(0.5, 0.5, "second")
    ax.text(0.52, 0.52, "third")
    issues = found(fig, "text-overlap")
    assert [issue.message for issue in issues] == [
        "axes 0 text 'first': overlaps axes 0 text 'second', 'third'",
        "axes 0 text 'second': overlaps axes 0 text 'third'",
    ]
    assert {issue.severity for issue in issues} == {"warning"}


def test_texts_that_only_touch_do_not_overlap(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.text(0.5, 0.5, "upper", va="bottom")
    lower = ax.text(0.5, 0.5, "lower", va="top")
    assert not found(fig, "text-overlap")
    to_data = ax.transData.inverted().transform
    point = (to_data((0.0, fig.dpi / 72.0)) - to_data((0.0, 0.0)))[1]  # 1 pt in data units
    lower.set_y(0.5 + 0.4 * point)  # The line boxes are 0.4 pt into each other.
    assert not found(fig, "text-overlap")
    lower.set_y(0.5 + 2.0 * point)
    (issue,) = found(fig, "text-overlap")
    assert issue.message == "axes 0 text 'upper': overlaps axes 0 text 'lower'"


def test_the_arrow_of_an_annotation_is_not_part_of_its_text(clean: tuple[Figure, Axes]) -> None:
    # The extent of an annotation spans its arrow as well, which may pass close to other text.
    fig, ax = clean
    ax.annotate("note", xy=(0.1, 0.1), xytext=(0.6, 0.6), arrowprops={"arrowstyle": "->"})
    ax.text(0.2, 0.42, "label")
    assert not found(fig, "text-overlap")
    ax.text(0.6, 0.6, "over the note")
    (issue,) = found(fig, "text-overlap")
    assert issue.message == "axes 0 annotation 'note': overlaps axes 0 text 'over the note'"


def test_crowded_tick_labels_are_reported_per_axis(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xlim(0.0, 1.0)
    ax.set_xticks(np.linspace(0.0, 1.0, 41))
    (issue,) = found(fig, "text-overlap")
    assert issue.message.startswith("axes 0 x tick labels '0.000', '0.025', ")
    assert issue.message.endswith(": overlap or touch each other")


@pytest.mark.parametrize(("gap", "reported"), [(0.7, True), (1.3, False)])
def test_numbers_side_by_side_need_a_gap(
    clean: tuple[Figure, Axes], gap: float, reported: bool
) -> None:
    # Tick labels that touch, such as "1000" and "1250", read as one number.
    fig, ax = clean
    ax.set_xticks([0.0, 1.0], ["1000", "1250"])
    fig.draw_without_rendering()
    first, second = (label.get_window_extent() for label in ax.get_xticklabels())
    # Bring the labels, centered on the ticks at 0 and 1, to `gap` points from each other.
    apart = (first.width + second.width) / 2.0 * 72.0 / fig.dpi + gap
    ax.set_xlim(0.0, 158.4 / apart)  # The axes are 158.4 pt wide.
    assert subjects(fig, "text-overlap") == (
        {"axes 0 x tick labels '1000', '1250'"} if reported else set()
    )


def test_one_character_tick_labels_may_touch() -> None:
    # The residues of a sequence along a heat map are read one by one.
    mplplots.use()
    fig = plt.figure(figsize=(3.0, 2.0))
    ax = mplplots.add_axes_inches(fig, 0.6, 0.4, 1.8, 1.4)
    ax.set_xlim(-0.5, 19.5)
    ax.set_xticks(range(20), list("ACDEFGHIKLMNPQRSTVWY"))
    fig.draw_without_rendering()
    boxes = [label.get_window_extent() for label in ax.get_xticklabels()]
    assert min(right.x0 - left.x1 for left, right in pairwise(boxes)) < fig.dpi / 72.0
    assert not found(fig, "text-overlap")


def test_one_symbol_in_math_text_is_one_character(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xticks([0.0, 1.0], [r"$\alpha$", "$x$"])
    fig.draw_without_rendering()
    first, second = (label.get_window_extent() for label in ax.get_xticklabels())
    # The axes are 158.4 pt wide; the labels touch.
    ax.set_xlim(0.0, 158.4 / ((first.width + second.width) / 2.0 * 72.0 / fig.dpi))
    assert not found(fig, "text-overlap")


def test_numbers_side_by_side_on_two_axes_need_a_gap() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(3.5, 2.0))
    label = fig.text(0.0, 0.5, "1000")
    width = label.get_window_extent().width * 72.0 / fig.dpi
    label.remove()
    for left in (0.4, 1.6 + (width + 0.5) / 72.0):  # The labels are 0.5 pt from each other.
        ax = mplplots.add_axes_inches(fig, left, 0.4, 1.2, 1.4)
        ax.set_xticks([0.0, 1.0], ["2000", "1000"])
        ax.set_xlim(0.0, 1.0)
    (issue,) = found(fig, "text-overlap")
    expected = "axes 0 x tick label '1000': overlaps or touches axes 1 x tick label '2000'"
    assert issue.message == expected


@pytest.mark.parametrize("case", ["texts", "stacked", "turned", "staggered"])
def test_only_numbers_side_by_side_need_a_gap(clean: tuple[Figure, Axes], case: str) -> None:
    fig, ax = clean
    gap = 0.5 * fig.dpi / 72.0  # Between the boxes of "1000" and "1250", in pixels.
    if case == "texts":
        first = fig.text(0.3, 0.92, "1000").get_window_extent()
        fig.text((first.x1 + gap) / fig.bbox.width, 0.92, "1250")
    elif case == "stacked":
        ax.set_yticks([0.0, 1.0], ["1000", "1250"])
        fig.draw_without_rendering()
        height = ax.get_yticklabels()[0].get_window_extent().height
        ax.set_ylim(0.0, ax.bbox.height / (height + gap))
    elif case == "staggered":  # As along the tilted axes of a 3D plot.
        ax.set_xticks([0.0, 1.0], ["1000", "1250"])
        fig.draw_without_rendering()
        label, lower = ax.get_xticklabels()
        box = label.get_window_extent()
        ax.set_xlim(0.0, ax.bbox.width / (box.width + gap))
        lower.set_y(-0.7 * box.height / ax.bbox.height)
        fig.draw_without_rendering()
        assert lower.get_window_extent().y1 < box.y1 - 0.6 * box.height
    else:
        ax.set_xticks([0.0, 1.0], ["1000", "1250"], rotation=90)
        fig.draw_without_rendering()
        width = ax.get_xticklabels()[0].get_window_extent().width
        ax.set_xlim(0.0, ax.bbox.width / (width + gap))
    assert not found(fig, "text-overlap")


def test_a_y_label_over_its_tick_labels_is_reported(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_ylim(0.0, 1.0)
    ax.yaxis.labelpad = 0  # The label touches the widest tick labels.
    assert not found(fig, "text-overlap")
    ax.yaxis.labelpad = -10
    assert "axes 0 y label 'Signal'" in subjects(fig, "text-overlap")


def test_a_legend_entry_over_a_text_is_reported(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    legend = ax.get_legend()
    assert legend is not None
    fig.draw_without_rendering()
    box = legend.get_texts()[0].get_window_extent()
    x, y = ax.transData.inverted().transform((box.x0, box.y0))
    ax.text(x, y, "over the legend", va="bottom")
    (issue,) = found(fig, "text-overlap")
    assert "legend label 'series'" in issue.message
    assert "'over the legend'" in issue.message


def test_rotated_texts_are_not_compared(clean: tuple[Figure, Axes]) -> None:
    # The bounding boxes of labels turned by 30 degrees overlap although the labels do not.
    fig, ax = clean
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0], ["alpha-one", "beta-two", "gamma", "delta", "eps"])
    ax.tick_params(axis="x", labelrotation=30)
    ax.set_xlabel("")
    assert not found(fig, "text-overlap")
    for label in ax.get_xticklabels():
        label.set_rotation(90)  # A quarter turn keeps the box exact.
    assert not found(fig, "text-overlap")


def test_clipped_and_hidden_texts_do_not_overlap(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.text(0.5, 0.5, "shown")
    ax.text(0.5, 0.5, "hidden", visible=False)
    ax.text(5.0, 5.0, "clipped away", clip_on=True)
    ax.text(5.0, 5.0, "clipped too", clip_on=True)
    assert not found(fig, "text-overlap")


def test_an_empty_figure_has_no_issue(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check, "_installed", lambda _family: False)
    mplplots.use()
    assert check_figure(plt.figure(figsize=(3.0, 2.0))) == []


def test_installed() -> None:
    assert check._installed("DejaVu Sans")
    assert not check._installed("No Such Font Family")


def test_ignore_accepts_a_single_rule_id(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Title", fontsize=10)
    assert "font-size" not in rules(check_figure(fig, ignore="font-size"))


def test_unknown_style_is_rejected(clean: tuple[Figure, Axes]) -> None:
    with pytest.raises(ValueError, match="GraphPadPrism, Personal"):
        check_figure(clean[0], style="Nope")


def test_style_error_lists_one_line_per_issue(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_title("Title", fontsize=10)
    ax.set_xlabel("Time (s)", fontweight="bold")
    with pytest.raises(StyleError) as raised:
        assert_figure(fig)
    lines = str(raised.value).splitlines()
    assert [line.split(": ", 1)[0] for line in lines] == ["font-size", "font-weight"]


def images_insets_and_tables() -> Figure:
    fig, ax = plt.subplots()
    ax.imshow([[0, 1], [1, 0]])
    fig.figimage([[0, 1], [1, 0]])
    ax.inset_axes((0.6, 0.6, 0.3, 0.3)).plot([0, 1], [0, 1])
    ax.secondary_xaxis("top")
    ax.table(cellText=[["1", "2"]], loc="bottom")
    ax.add_artist(AnchoredText("note", loc="upper left"))
    return fig


def subfigures_and_3d_text() -> Figure:
    fig = plt.figure()
    left, right = fig.subfigures(1, 2, squeeze=False)[0]
    left.suptitle("Left")
    left.add_subplot().plot([0, 1], [0, 1])
    ax3d = right.add_subplot(projection="3d")
    ax3d.text(0, 0, 0, "origin")
    ax3d.set_zlabel("z")
    return fig


def empty_log_axes() -> Figure:
    fig, ax = plt.subplots()
    ax.set_xscale("log")
    ax.set_yscale("log")
    return fig


def hidden_figure() -> Figure:
    fig, ax = plt.subplots()
    ax.set_title("Hidden", fontsize=20)
    fig.set_visible(False)
    return fig


@pytest.mark.parametrize(
    "build", [images_insets_and_tables, subfigures_and_3d_text, empty_log_axes, hidden_figure]
)
def test_more_unusual_figures_do_not_crash(build: Callable[[], Figure]) -> None:
    mplplots.use()
    assert isinstance(check_figure(build()), list)


def test_check_figure_leaves_3d_tick_labels_where_the_draw_put_them() -> None:
    mplplots.use()
    fig = plt.figure(figsize=(4.0, 3.0))
    ax = fig.add_subplot(projection="3d")
    ax.plot([0, 1], [0, 1], [0, 1], color="#4f9d58")
    fig.draw_without_rendering()
    before = [tick.label1.get_position() for tick in ax.xaxis.get_major_ticks()]
    issues = check_figure(fig)
    assert [tick.label1.get_position() for tick in ax.xaxis.get_major_ticks()] == before
    assert "off-canvas" not in rules(issues)
    # The recorder removes the wrapper it puts on each axis for the draw.
    assert "_update_ticks" not in vars(ax.xaxis)
    assert "_update_ticks" not in vars(ax.yaxis)


def test_secondary_and_inset_axes_are_checked(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.secondary_xaxis("top").set_xlabel("Frequency (Hz)", fontsize=10)
    inset = ax.inset_axes((0.1, 0.5, 0.3, 0.3))
    inset.set_title("Zoom", fontweight="bold")
    (size,) = found(fig, "font-size")
    assert size.message.startswith("axes 0 child 0 x label 'Frequency (Hz)': ")
    (weight,) = found(fig, "font-weight")
    assert weight.message.startswith("axes 0 child 1 title 'Zoom': ")
    assert not found(fig, "open-spines")


def test_an_axis_end_between_major_ticks_is_reported_by_its_limit(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    assert not found(fig, "axis-ends")
    ax.set_xlim(0.0, 1.1)
    ax.set_ylim(-0.03, 1.07)
    x_axis, y_axis = found(fig, "axis-ends")
    assert x_axis.message.startswith("axes 0 x axis: limit 1.1 is not at a major tick")
    assert y_axis.message.startswith("axes 0 y axis: limits -0.03 and 1.07 are not at a major tick")


# The clean axes are 2.2 in wide, 158.4 pt, and their x axis has a major tick at 1.
@pytest.mark.parametrize(("gap", "reported"), [(0.05, False), (0.2, True)])
def test_axis_ends_tolerates_a_tenth_of_a_point(
    clean: tuple[Figure, Axes], gap: float, reported: bool
) -> None:
    fig, ax = clean
    ax.set_xlim(0.0, 158.4 / (158.4 - gap))  # the axis runs `gap` points past the tick at 1
    assert bool(found(fig, "axis-ends")) is reported


def test_inverted_and_log_axes_end_on_major_ticks_too(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xlim(1.0, 0.0)
    ax.set_yscale("log")
    ax.set_ylim(1.0, 100.0)
    assert not found(fig, "axis-ends")
    ax.set_ylim(2.0, 1e6)
    (issue,) = found(fig, "axis-ends")
    assert issue.message.startswith("axes 0 y axis: limit 2 is not at a major tick")


def test_ticks_placed_by_hand_without_labels_are_still_numbers(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xlim(0.0, 1.0)
    ax.set_xticks([0.0, 0.5, 1.0])
    assert not found(fig, "axis-ends")
    ax.set_xlim(0.0, 1.2)
    assert len(found(fig, "axis-ends")) == 1


def test_axes_whose_tick_labels_name_items_may_end_between_ticks() -> None:
    mplplots.use()
    fig, (named, written, relabeled) = mplplots.grid_inches(1, 3, width=1.5, height=1.5)
    named.bar(["A", "B"], [1.0, 2.0], color="#c7e9c0")  # string categories
    written.bar([0, 1], [1.0, 2.0], color="#c7e9c0")
    written.set_xticks([0, 1], ["Reference", "Treated"])
    relabeled.bar([0, 1], [1.0, 2.0], color="#c7e9c0")
    relabeled.xaxis.set_major_locator(MultipleLocator(1.0))
    with pytest.warns(UserWarning, match="FixedLocator"):
        relabeled.set_xticklabels(["", "Reference", "Treated", ""])
    for ax in (named, written, relabeled):
        ax.set_xlim(-0.6, 1.6)
        ax.set_ylim(0.0, 2.0)
    assert not found(fig, "axis-ends")


def test_item_labels_hidden_with_tick_params_still_name_items() -> None:
    mplplots.use()
    fig, (hidden, emptied) = mplplots.grid_inches(1, 2, width=1.5, height=1.5)
    for ax in (hidden, emptied):
        ax.barh([0, 1, 2], [1.0, 2.0, 3.0], color="#c7e9c0")
        ax.set_xlim(0.0, 3.0)
    hidden.set_yticks([0, 1, 2], ["a", "b", "c"])
    hidden.tick_params(labelleft=False)
    emptied.set_yticks([0, 1, 2], [])  # An empty list leaves an axis of numbers without labels.
    for ax in (hidden, emptied):
        ax.set_ylim(-0.5, 2.5)
    assert subjects(fig, "axis-ends") == {"axes 1 y axis"}


def test_an_axis_that_draws_no_major_tick_has_no_end_to_check(clean: tuple[Figure, Axes]) -> None:
    fig, ax = clean
    ax.set_xlim(0.0, 1.1)
    ax.set_ylim(0.0, 1.1)
    ax.tick_params(axis="x", which="major", bottom=False, labelbottom=False)
    ax.set_yticks([])
    assert not found(fig, "axis-ends")


def test_hidden_axes_and_axes_without_an_axis_line_are_not_checked_for_their_ends(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.set_xlim(0.0, 1.1)
    ax.secondary_xaxis("top")  # takes its limits from its parent
    assert [issue.message.split(":")[0] for issue in found(fig, "axis-ends")] == ["axes 0 x axis"]
    ax.xaxis.set_visible(False)
    assert not found(fig, "axis-ends")
    ax.xaxis.set_visible(True)
    ax.axis("off")
    assert not found(fig, "axis-ends")
    for build in (polar, three_d):
        assert not found(build(), "axis-ends")


def test_an_axis_that_panels_share_is_reported_once() -> None:
    mplplots.use()
    fig, axes = mplplots.grid_inches(2, 2, width=1.5, height=1.0, sharex=True, sharey=True)
    axes[0].set(xlim=(0.0, 1.0), ylim=(0.0, 1.2))
    axes[0].yaxis.set_major_locator(MultipleLocator(0.5))
    (issue,) = found(fig, "axis-ends")
    assert issue.message.startswith("axes 0 y axis: limit 1.2 is not at a major tick")


def test_a_color_bar_keeps_the_range_of_its_data() -> None:
    mplplots.use()
    fig, (ax, cax) = mplplots.grid_inches(1, 2, width=[2.0, 0.1], height=2.0, wspace=0.1, right=0.6)
    points = ax.scatter([0.25, 0.75], [0.25, 0.75], c=[0.03, 4.06])
    ax.set(xlim=(0.0, 1.0), ylim=(0.0, 1.0))
    fig.colorbar(points, cax=cax)  # runs from 0.03 to 4.06, between its ticks
    assert not found(fig, "axis-ends")
    ax.set_xlim(0.0, 1.1)
    assert [issue.message.split(":")[0] for issue in found(fig, "axis-ends")] == ["axes 0 x axis"]


def test_a_figure_with_an_axis_that_counts_items_ignores_axis_ends(
    clean: tuple[Figure, Axes],
) -> None:
    fig, ax = clean
    ax.set_xlim(1, 129)  # 129 items: no tick beyond the last one
    ax.xaxis.set_major_locator(MultipleLocator(20))
    assert len(found(fig, "axis-ends")) == 1
    assert "axis-ends" not in rules(check_figure(fig, ignore={"axis-ends"}))


# Runs in a fresh interpreter, because Matplotlib caches font lookups per process. Removing
# every family of the style's list except DejaVu Sans from the font list before any lookup
# stands in for a machine without Arial and its metric clones.
FALLBACK_SCRIPT = r"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import mplplots
from mplplots.check import check_figure

hidden = set(sys.argv[1:])
fm.fontManager.ttflist[:] = [f for f in fm.fontManager.ttflist if f.name not in hidden]
matplotlib.rcdefaults()
mplplots.use()
fig = plt.figure(figsize=(3.0, 2.0))
ax = fig.add_axes((0.6 / 3.0, 0.4 / 2.0, 2.2 / 3.0, 1.4 / 2.0))
ax.plot([0, 1], [0, 1], color="#4f9d58", label="series")
ax.set_xlabel("$t$ (s)")
ax.set_ylabel("Signal")
ax.legend()
issues = check_figure(fig)
print(json.dumps({
    "text_font": fm.get_font(fm.findfont(ax.xaxis.label.get_fontproperties())).family_name,
    "issues": [[issue.rule, issue.severity] for issue in issues],
}))
"""


def test_without_arial_the_only_issue_is_one_font_fallback_warning() -> None:
    hidden = ["Arial", "Helvetica", "Liberation Sans", "Arimo", "Nimbus Sans"]
    result = subprocess.run(
        [sys.executable, "-c", FALLBACK_SCRIPT, *hidden],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
        env={**os.environ, "MPLBACKEND": "Agg"},
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout.strip().splitlines()[-1])
    assert report["text_font"] == "DejaVu Sans"
    assert report["issues"] == [["font-fallback", "warning"]]
