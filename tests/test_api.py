import re
import subprocess
import sys
from importlib import import_module
from importlib.resources import files
from pathlib import Path
from types import ModuleType

import matplotlib.pyplot as plt
import numpy as np
import pytest

import mplplots as mpp
from mplplots import check, colors, export, layout, plots, styles

PUBLIC = (
    "BAND_ALPHA", "COLUMN_WIDTHS", "DEFAULT_STYLE", "LINE_ALPHA", "REFERENCE_LINE",
    "SCATTER_ALPHA", "SECONDARY_LINESTYLE", "STYLES", "STYLE_PATH", "ColorPair", "Issue",
    "StyleError", "StyleWarning", "add_axes_inches", "add_custom_fonts", "add_shared_ylabel",
    "align_legends_left", "align_ylabels", "assert_figure", "auto_ticks", "box_axes",
    "check_figure", "check_palette", "context", "contrast_ratio", "darken", "figure_size",
    "get_colors", "grid_inches", "legend_inches", "lighten", "plot_distribution",
    "plot_mean_sem", "prism_style", "save_figure", "set_palette", "significance_stars",
    "style_path", "suptitle_inches", "use",
)  # fmt: skip
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.MULTILINE | re.DOTALL)
TOOLKIT_MODULES = (styles, colors, layout, export, plots, check)


def test_public_names() -> None:
    assert set(PUBLIC) <= set(mpp.__all__)
    assert all(hasattr(mpp, name) for name in PUBLIC)


@pytest.mark.parametrize("module", TOOLKIT_MODULES, ids=lambda module: module.__name__)
def test_every_toolkit_name_is_exported(module: ModuleType) -> None:
    for name in module.__all__:
        assert name in mpp.__all__, name
        assert getattr(mpp, name) is getattr(module, name), name


def test_all_names_resolve_once() -> None:
    assert len(set(mpp.__all__)) == len(mpp.__all__)
    assert all(hasattr(mpp, name) for name in mpp.__all__)
    assert "__version__" in mpp.__all__


def test_importing_mplplots_leaves_rcparams_alone() -> None:
    script = (
        "import matplotlib; before = dict(matplotlib.rcParams); "
        "import mplplots; assert dict(matplotlib.rcParams) == before"
    )
    subprocess.run([sys.executable, "-c", script], check=True)


def test_importing_mplplots_does_not_load_pyplot() -> None:
    # pyplot picks a GUI backend on import, which a library should leave to the caller.
    script = "import sys, mplplots; assert 'matplotlib.pyplot' not in sys.modules"
    subprocess.run([sys.executable, "-c", script], check=True)


def test_a_personal_figure_from_the_toolkit_checks_clean_and_saves(tmp_path: Path) -> None:
    mpp.use()
    pair = mpp.ColorPair(fill="#c7e9c0", edge="#4f9d58")
    x = np.linspace(0, 10, 50)
    fig, axes = mpp.grid_inches(1, 2, width=2.0, height=1.5)
    for ax in axes:
        mpp.plot_mean_sem(
            ax, x, np.sin(x), np.full_like(x, 0.1), fill=pair.fill, edge=pair.edge, label="Mean"
        )
        ax.axhline(0.0, **mpp.REFERENCE_LINE)
        # Autoscaled, the x axis ends at 12.5, whose label overhangs the 0.1 in right margin.
        ax.set_xlim(0.0, 10.0)
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Signal")
        ax.legend()
    issues = mpp.check_figure(fig)
    assert {issue.rule for issue in issues} <= {"font-fallback"}
    paths = mpp.save_figure(fig, tmp_path / "demo", caption="A demo figure.")
    assert [path.name for path in paths] == [
        "demo.png", "demo.pdf", "demo.svg", "demo_caption.txt",
    ]  # fmt: skip


def run_documented_examples(document: str, namespace: dict[str, object]) -> None:
    text = (files("mplplots") / "data" / "skills" / "mplplots" / document).read_text("utf-8")
    blocks = PYTHON_BLOCK.findall(text)
    assert blocks
    for block in blocks:
        exec(compile(block, document, "exec"), namespace)


def test_style_guide_examples_run_in_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    namespace: dict[str, object] = {"plt": plt, "np": np, "mpp": mpp}
    run_documented_examples("references/style-guide.md", namespace)
    # The installed guide travels without the gallery. Keep the illustrated pairs in sync.
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "examples/scripts"))
    assert namespace["SWATCHES"] == import_module("_common").SHOWCASE_PAIRS


@pytest.mark.parametrize("page", ["colors.md", "saving.md"])
def test_color_and_export_examples_run_independently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, page: str
) -> None:
    monkeypatch.chdir(tmp_path)
    source = Path(__file__).resolve().parents[1] / "docs" / page
    blocks = PYTHON_BLOCK.findall(source.read_text(encoding="utf-8"))
    assert blocks
    for block in blocks:
        with plt.rc_context():
            exec(compile(block, str(source), "exec"), {})
            plt.close("all")


@pytest.mark.parametrize("filename", ["README.md", "PYPI.md"])
def test_readme_quick_start(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, filename: str) -> None:
    monkeypatch.chdir(tmp_path)
    readme = Path(__file__).resolve().parents[1] / filename
    for block in PYTHON_BLOCK.findall(readme.read_text(encoding="utf-8")):
        exec(compile(block, str(readme), "exec"), {})
    figures = tmp_path / "figures"
    assert plt.imread(figures / "signal.png").shape[:2] == (1200, 1980)
    for name in ("signal.pdf", "signal.svg", "signal_caption.txt"):
        assert (figures / name).stat().st_size > 0


def test_skill_example_stands_alone_and_saves_at_single_column_width(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    # The agent should be able to copy the example into a fresh script without a preamble.
    run_documented_examples("SKILL.md", {})
    (png,) = (tmp_path / "figures").glob("*.png")
    assert plt.imread(png).shape[1] == mpp.COLUMN_WIDTHS["single"] * 600
    for suffix in (".pdf", ".svg"):
        assert png.with_suffix(suffix).stat().st_size > 0
    assert png.with_name(f"{png.stem}_caption.txt").read_text(encoding="utf-8").strip()
