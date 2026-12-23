"""Arrange the ten Personal showcase SVGs in three rows on white.

Run after the showcase scripts. Each card keeps its source paths and scales only the
embedded raster layers for display. The original figures stay at full resolution.
The PDF and PNG copies of the banner are rendered from the assembled SVG with librsvg.
"""

import os
import shutil
import subprocess
from base64 import b64decode, b64encode
from io import BytesIO
from math import hypot
from xml.etree import ElementTree as ET

from _common import OUT
from PIL import Image

# The GraphPadPrism example belongs in the documentation only.
ROWS = (
    ("graphene", "contacts", "patterns"),
    ("genome", "landscape", "spectra", "cells"),
    ("diffusion", "neurons", "evolution"),
)
MARGIN = 0.1  # from the edge of the canvas to the cards, in inches
GAP = 0.15  # between two cards
INSET = 0.05  # from the edge of a card to its image, so the rounded corners cut nothing off
WIDTH = 10.25
CARD_RADIUS = 0.1
BORDER = "#d6dde2"
DPI = 160
SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
HREF = f"{{{XLINK}}}href"


def card_size(count: int) -> float:
    """Return the side of each of ``count`` square cards that fill one row, in inches."""
    return (WIDTH - 2 * MARGIN - (count - 1) * GAP) / count


def fit_raster(image: ET.Element, pixels_per_unit: float) -> None:
    """Downsample a Matplotlib image in place, retaining its exact SVG bounds."""
    width, height = float(image.attrib["width"]), float(image.attrib["height"])
    # Matplotlib uses a unit flip for ordinary images and an affine matrix for
    # unsampled images. Its first two columns map the horizontal and vertical units.
    transform = image.get("transform", "")
    if transform.startswith("matrix("):
        a, b, c, d, *_ = map(float, transform[7:-1].split())
        width *= hypot(a, b)
        height *= hypot(c, d)

    original = image.attrib[HREF]
    with Image.open(BytesIO(b64decode(original.split(",", 1)[1]))) as source:
        size = (
            min(source.width, max(1, round(width * pixels_per_unit))),
            min(source.height, max(1, round(height * pixels_per_unit))),
        )
        if size == source.size:
            return
        data = BytesIO()
        source.resize(size, Image.Resampling.LANCZOS).save(data, "PNG")
    url = "data:image/png;base64," + b64encode(data.getvalue()).decode("ascii")
    if len(url) < len(original):
        image.set(HREF, url)
        image.set("preserveAspectRatio", "none")


def read_tile(name: str, side: float) -> ET.Element:
    """Fit a complete figure inside a square of side ``side`` inches."""
    tile = ET.parse(OUT / f"showcase_{name}.svg").getroot()
    if (metadata := tile.find("{*}metadata")) is not None:
        tile.remove(metadata)
    scale = side * DPI / max(map(float, tile.attrib["viewBox"].split()[2:]))
    # Nested SVGs share one ID namespace. Prefix both definitions and references
    # so glyphs, markers and clipping paths always belong to the correct figure.
    prefix = name + "-"
    for node in tile.iter():
        if "id" in node.attrib:
            node.set("id", prefix + node.attrib["id"])
        if node.get(HREF, "").startswith("#"):
            node.set(HREF, "#" + prefix + node.attrib[HREF][1:])
        if "clip-path" in node.attrib:
            node.set("clip-path", node.attrib["clip-path"].replace("url(#", "url(#" + prefix))
        if "d" in node.attrib:
            node.set("d", " ".join(node.attrib["d"].split()))
        if node.tag == f"{{{SVG}}}image":
            fit_raster(node, scale)
    tile.set("id", name)
    tile.set("width", f"{side * 72:g}")
    tile.set("height", f"{side * 72:g}")
    return tile


def draw_banner() -> ET.Element:
    """Place square cards on the inch grid, using points for SVG coordinates."""
    sizes = [card_size(len(row)) for row in ROWS]
    height = 2 * MARGIN + sum(sizes) + (len(ROWS) - 1) * GAP
    root = ET.Element(
        f"{{{SVG}}}svg",
        width=f"{WIDTH * 72:g}pt",
        height=f"{height * 72:g}pt",
        viewBox=f"0 0 {WIDTH * 72:g} {height * 72:g}",
    )
    ET.SubElement(root, "title").text = "mplplots Personal gallery"
    ET.SubElement(root, "rect", width="100%", height="100%", fill="white")
    top = MARGIN
    for row, size in zip(ROWS, sizes, strict=True):
        for column, name in enumerate(row):
            left = MARGIN + column * (size + GAP)
            ET.SubElement(
                root,
                "rect",
                {"stroke-width": "0.8"},
                x=f"{left * 72:g}",
                y=f"{top * 72:g}",
                width=f"{size * 72:g}",
                height=f"{size * 72:g}",
                rx=f"{CARD_RADIUS * 72:g}",
                fill="white",
                stroke=BORDER,
            )
            tile = read_tile(name, size - 2 * INSET)
            tile.set("x", f"{(left + INSET) * 72:g}")
            tile.set("y", f"{(top + INSET) * 72:g}")
            root.append(tile)
        top += size + GAP
    return root


def save_banner() -> None:
    """Write the standalone SVG, then use rsvg-convert for the two companion files."""
    ET.register_namespace("", SVG)
    ET.register_namespace("xlink", XLINK)
    svg = OUT / "readme_banner.svg"
    ET.ElementTree(draw_banner()).write(svg, encoding="utf-8", xml_declaration=True)
    if shutil.which("rsvg-convert") is None:
        raise SystemExit("Wrote readme_banner.svg. Install librsvg's rsvg-convert for PDF and PNG.")
    # A fixed creation date makes repeated PDF exports identical.
    subprocess.run(
        ["rsvg-convert", "-f", "pdf", "-o", svg.with_suffix(".pdf"), svg],
        check=True,
        env={**os.environ, "SOURCE_DATE_EPOCH": "0"},
    )
    png = subprocess.check_output(["rsvg-convert", "--dpi-x", str(DPI), "--dpi-y", str(DPI), svg])
    with Image.open(BytesIO(png)) as image:
        image.save(svg.with_suffix(".png"), dpi=(DPI, DPI))


if __name__ == "__main__":
    save_banner()
