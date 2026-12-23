from colorsys import rgb_to_hls
from importlib import import_module
from pathlib import Path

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
