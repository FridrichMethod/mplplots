## Figures

Use the `mplplots` skill for static Matplotlib and Seaborn figures in the Personal style.
Read `references/style-guide.md` in the skill or run `mplplots guide`. Preserve data, units
and statistics when restyling. Review only means reporting without edits.

1. `import mplplots as mpp` and call `mpp.use()` before creating the figure.
2. Reuse project `ColorPair` roles. For new colors, start with flat pastel fills and darker
   edges on white. Test named pairs with `check_palette`. Colormap-only figures need none.
3. Plan the final print width in inches with `mpp.grid_inches` or `mpp.add_axes_inches`.
4. Keep Arial Regular 8 pt and math text for variables. After plotting use `mpp.auto_ticks(ax)`
   on ordinary panels (L2, L10, L12). Keep labels as vectors above dense raster layers (L11).
5. Run `mpp.assert_figure(fig, warnings_as_errors=True)` for final figures. Explain any waiver.
6. Use `mpp.save_figure(fig, stem, caption=...)` for PNG, PDF and SVG. Check print size and
   zoom in on labels. Embed the SVG only when the task includes documentation.
