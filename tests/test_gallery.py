import xml.etree.ElementTree as ET
from colorsys import rgb_to_hls
from importlib import import_module
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgb

import mplplots as mpp
from mplplots import palettes

SCRIPTS = Path(__file__).resolve().parents[1] / "examples" / "scripts"


def test_pastel_outlines_preserve_hue_and_saturation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    common = import_module("_common")
    for colors in (palettes.CUSTOM, palettes.OCEAN, palettes.ROSE, palettes.FOREST, palettes.CORAL):
        pairs = {fill: mpp.ColorPair(fill, common.pastel_edge(fill)) for fill in colors}
        assert not mpp.check_palette(pairs)
        for fill, edge in pairs.values():
            hue, _, saturation = rgb_to_hls(*to_rgb(fill))
            h, _, s = rgb_to_hls(*to_rgb(edge))
            # The hex output rounds each RGB channel to eight bits.
            assert (h, s) == pytest.approx((hue, saturation), abs=0.01)


def test_diffusion_snapshots_keep_vector_labels(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    diffusion = import_module("showcase_diffusion")
    mpp.use()
    fig = plt.figure(figsize=(diffusion.WIDTH, diffusion.HEIGHT))
    states = np.zeros((len(diffusion.FILM_TIMES), 20, 2))
    diffusion.draw_film(fig, "SDE", diffusion.SDE, diffusion.SDE_BOTTOM, states)
    (path,) = mpp.save_figure(
        fig, tmp_path / "snapshots", formats=("svg",), editable_svg_text=True, dpi=50
    )

    # An image per snapshot, with independent text for the row, ticks and axis title.
    svg = ET.parse(path)
    assert len(svg.findall(".//{*}image")) == len(diffusion.FILM_TIMES)
    # Math text can wrap every character in its own tspan, separated by XML whitespace.
    labels = ["".join("".join(node.itertext()).split()) for node in svg.findall(".//{*}text")]
    assert "SDE" in labels
    assert all(f"{t:.1f}" in labels for t in diffusion.FILM_TIMES)
    assert "Diffusiontimet" in labels
