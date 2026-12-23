# Saving figures

One call to `save_figure` writes a 600 dpi PNG under either packaged style, a PDF and an
SVG at the same physical size. Choose the file for its destination.

| Destination | File | What to inspect |
| --- | --- | --- |
| README, documentation or gallery | SVG | View at the page width, then zoom in on labels and thin lines. |
| Manuscript or vector editor | PDF | Check the final column width and the embedded TrueType fonts. |
| Raster submission or print preview | PNG | Check the dimensions and how the marks read at print size. |

```python
import mplplots as mpp

mpp.use()
fig, (ax,) = mpp.grid_inches(width=2.0, height=1.5)
ax.plot([0, 1, 2], [0, 1, 4], color="#4f9d58", linewidth=1.2)
mpp.auto_ticks(ax, left=0, right=2, bottom=0, top=5)
ax.set(xlabel="Time (s)", ylabel="Signal (a.u.)")
mpp.assert_figure(fig)
paths = mpp.save_figure(fig, "figures/fig01", caption="Signal after the pulse.")
# figures/fig01.png, figures/fig01.pdf, figures/fig01.svg, figures/fig01_caption.txt
```

To show the example in a README next to `figures/`, use
`![Signal after the pulse](figures/fig01.svg)`. The web page can use the SVG while all
three exports stay together.

## Keeping labels sharp

An SVG or PDF can combine vector paths with raster layers. Keep heat maps and other images
at their intended resolution. For a dense scatter, set `rasterized=True` on the scatter
alone. All points contribute, while the axes, ticks, annotations and legend stay sharp.
See the [diffusion snapshots](gallery.md#diffusion-models) and their
[drawing code](../examples/scripts/showcase_diffusion.py).

If several layers must be rasterized together, give the dense marks low `zorder` values
and keep both axis objects, text and legends strictly above the cutoff. For example, with
`ax.set_rasterization_zorder(2)`, use `ax.xaxis.set_zorder(3)` and `ax.yaxis.set_zorder(3)`.
The parent axis draws its tick labels as a group. Raising individual tick labels cannot
move them out of a rasterized axis.

[`check_figure`](checking.md#rules) can flag rasterized text before saving. Inspect the
actual file too. A label baked into an input image is invisible to the checker.

## Export options

- `path` is the output path without an extension. Missing directories are created.
  `formats` defaults to `("png", "pdf", "svg")` (`mpp.FORMATS`).
- The files have the figure's exact size, whatever `savefig.bbox` your `matplotlibrc` sets.
  `crop=True` trims them to the drawn content with a 0.02 in margin instead.
- Raster files use `rcParams["savefig.dpi"]` (600 under both styles) unless you pass `dpi`.
- Compare repeated exports with the same inputs, fonts and library versions. PDF and SVG omit
  save dates. PNG, TIFF, JPEG, WebP and PGF are reproducible too. SVGZ, PS and EPS record
  the save time. Before Matplotlib 3.10, an SVG with an artist
  clipped to a shape, such as anything in polar axes, can get new clip ids at each save.
- SVG stores text as paths so glyphs look the same on a machine without Arial.
  `editable_svg_text=True` keeps it as text and requires matching fonts on the reader's machine.
  Both styles set `pdf.fonttype: 42` for editable TrueType text in PDF.
- A `caption` that is not blank is written, stripped and newline-terminated, to
  `<path>_caption.txt`. The figure is closed afterward unless
  `close=False`. It returns the written paths, in the order of `formats`, then the caption file.
