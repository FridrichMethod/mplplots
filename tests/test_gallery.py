import itertools
import re
import xml.etree.ElementTree as ET
from colorsys import rgb_to_hls
from importlib import import_module
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgb
from matplotlib.transforms import Bbox

import mplplots as mpp
from mplplots import palettes

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "examples/scripts"
ASSETS = ROOT / "examples/assets"


def test_color_pairs_show_the_gallery_colors_at_their_actual_opacity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    pairs = import_module("_common").SHOWCASE_PAIRS
    assert not mpp.check_palette(pairs)
    root = ET.parse(ASSETS / "color_pairs.svg")
    styles = [
        dict(item.split(": ", 1) for item in node.attrib["style"].split("; "))
        for node in root.iter()
        if "style" in node.attrib
    ]
    for fill, edge in pairs.values():
        bands = [s for s in styles if s.get("fill") == fill]
        lines = [s for s in styles if s.get("stroke") == edge]
        assert any(float(s.get("fill-opacity", 1)) == mpp.BAND_ALPHA for s in bands)
        assert any(float(s.get("stroke-opacity", 1)) == mpp.LINE_ALPHA for s in lines)
        assert {float(s.get("fill-opacity", 1)) for s in bands if s.get("stroke") == edge} == {
            mpp.SCATTER_ALPHA,
            1,
        }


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


@pytest.mark.parametrize(
    ("module", "scale", "direction"),
    [
        ("showcase_cells", "PSEUDOTIME", 1),
        ("showcase_cells", "EXPRESSION", -1),
        ("showcase_contacts", "CONFIDENCE", -1),
        ("showcase_contacts", "ERROR", -1),
        ("showcase_contacts", "BETWEEN", -1),
        ("showcase_diffusion", "DENSITY_MAP", -1),
        ("showcase_evolution", "ACTIVITY_MAP", 1),
        ("showcase_genome", "LINKAGE_MAP", -1),
        ("showcase_genome", "OPEN_MAP", -1),
        ("showcase_landscape", "ENERGY_MAP", 1),
        ("showcase_landscape", "PROGRESS_MAP", -1),
        ("showcase_patterns", "CONCENTRATION", -1),
    ],
)
def test_showcase_scale_keeps_its_grayscale_order(
    monkeypatch: pytest.MonkeyPatch, module: str, scale: str, direction: int
) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    ramp = getattr(import_module(module), scale)
    rgb = ramp(np.arange(ramp.N))[:, :3]
    levels = [mpp.relative_luminance(color) for color in rgb]
    assert (direction * np.diff(levels) > 0).all()
    # Eight-bit export can merge adjacent shades but should never reverse their order.
    for quantize in (np.round, np.floor):
        levels = [mpp.relative_luminance(color) for color in quantize(255 * rgb) / 255]
        assert (direction * np.diff(levels) >= 0).all()


@pytest.mark.parametrize(
    ("module", "scale"),
    [
        ("showcase_graphene", "ENERGY_CMAP"),
        ("showcase_graphene", "HALL_RAMP"),
        ("showcase_spectra", "ABSORPTION"),
    ],
)
def test_signed_scales_lighten_toward_zero(
    monkeypatch: pytest.MonkeyPatch, module: str, scale: str
) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    ramp = getattr(import_module(module), scale)
    levels = np.array([mpp.relative_luminance(color) for color in ramp(np.arange(ramp.N))])
    zero = ramp.N // 2
    assert levels[zero] == pytest.approx(1.0)
    assert (np.diff(levels[: zero + 1]) > 0).all()
    assert (np.diff(levels[zero:]) < 0).all()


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


def test_readme_logo_uses_paths_without_external_fonts_or_images() -> None:
    logo = ET.parse(ASSETS / "readme_logo.svg")
    assert logo.findtext("{*}title") == "mplplots"
    assert logo.find(".//{*}path") is not None
    assert logo.find(".//{*}text") is None
    assert logo.find(".//{*}image") is None


def test_logo_curves_are_evenly_offset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    mpp.use()
    fig = import_module("readme_logo").draw_logo()
    curves = [patch.get_path().vertices for patch in fig.axes[0].patches[:3]]
    shifts = np.diff(curves, axis=0)
    step = shifts[0, 0]
    assert (step > 0).all()  # The logo's drawing coordinates increase right and down.
    assert np.allclose(shifts, step)


def test_banner_fits_each_personal_showcase_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    banner = import_module("readme_banner")
    root = banner.draw_banner()
    tiles = root.findall("{*}svg")
    expected = [
        path.stem.removeprefix("showcase_")
        for path in SCRIPTS.glob("showcase_*.py")
        if path.stem != "showcase_seedlings"
    ]
    assert sorted(tile.attrib["id"] for tile in tiles) == sorted(expected)
    _, _, width, height = map(float, root.attrib["viewBox"].split())
    boxes = []
    for tile in tiles:
        assert tile.find(".//{*}path") is not None
        box = Bbox.from_bounds(*(float(tile.attrib[k]) for k in ("x", "y", "width", "height")))
        assert 0 < box.x0 < box.x1 < width
        assert 0 < box.y0 < box.y1 < height
        assert box.width / width * 850 >= 180  # at the README's typical display width
        boxes.append(box)
    for first, second in itertools.combinations(boxes, 2):
        assert not first.overlaps(second)


def test_banner_svg_is_self_contained() -> None:
    root = ET.parse(ASSETS / "readme_banner.svg").getroot()
    ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
    assert len(ids) == len(set(ids))
    tiles = root.findall("{*}svg")
    assert {tile.attrib["id"] for tile in tiles} == {
        path.stem.removeprefix("showcase_")
        for path in ASSETS.glob("showcase_*.svg")
        if path.stem != "showcase_seedlings"
    }
    for tile in tiles:
        source = ET.parse(ASSETS / f"showcase_{tile.attrib['id']}.svg")
        assert len(tile.findall(".//{*}path")) == len(source.findall(".//{*}path")) > 0
        # Referencing another tile's clip or glyph can silently change a figure.
        local = {node.get("id") for node in tile.iter()}
        for node in tile.iter():
            href = node.get("{http://www.w3.org/1999/xlink}href")
            if href is not None:
                assert href.startswith("data:image/png;base64,") or (
                    href.startswith("#") and href[1:] in local
                )
            if clip := node.get("clip-path"):
                assert clip.removeprefix("url(#").removesuffix(")") in local


def test_documentation_embeds_svg_and_links_to_local_files() -> None:
    images: dict[str, set[Path]] = {}
    for page in ("README.md", "docs/gallery.md", "docs/colors.md"):
        source = ROOT / page
        text = source.read_text(encoding="utf-8")
        links = re.findall(r'(?:src="|href="|\]\()((?:\.\./)?examples/[^")]+)', text)
        for link in links:
            assert (source.parent / link).exists(), link
        embedded = re.findall(r'<img src="((?:\.\./)?examples/[^"]+)"', text)
        images[page] = {(source.parent / path).resolve() for path in embedded}
        assert all(path.parent == ASSETS and path.suffix == ".svg" for path in images[page])

    assert set.union(*images.values()) == set(ASSETS.glob("*.svg"))
    for svg in ASSETS.glob("*.svg"):
        for fmt in mpp.FORMATS:
            assert svg.with_suffix("." + fmt).is_file()


def test_readme_shows_personal_and_matches_the_gallery() -> None:
    image = re.compile(
        r'<img src="(?:\.\./)?examples/assets/([^"]+)\.svg" alt="([^"]+)" width="([^"]+)">'
    )
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    gallery = (ROOT / "docs/gallery.md").read_text(encoding="utf-8")
    featured = {name: (alt, width) for name, alt, width in image.findall(readme)}
    references = {name: (alt, width) for name, alt, width in image.findall(gallery)}
    assert featured.pop("readme_logo") == ("mplplots", "350")
    assert "readme_banner" in featured
    assert sum(name.startswith("showcase_") for name in featured) == 4
    assert "showcase_seedlings" in references
    for name, description in featured.items():
        if name == "readme_banner":
            continue
        assert name.startswith(("personal_", "showcase_")) and name != "showcase_seedlings"
        assert description == references[name]
