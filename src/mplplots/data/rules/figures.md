## Figures

Use the `mplplots` skill for static Matplotlib and Seaborn figures in the Personal style.
Preserve data, units and statistics when restyling. Review only means reporting without edits.

1. `import mplplots as mpp` and call `mpp.use()` before creating the figure.
2. Reuse the project's `ColorPair` palette or create one with a `check_palette` test for named
   colors. Colormap-only figures need no palette.
3. Plan the final print width in inches with `mpp.grid_inches` or `mpp.add_axes_inches`.
4. Keep Arial Regular 8 pt and math text for variables. Call `mpp.auto_ticks(ax)` after plotting
   ordinary panels. See L2, L10 and L12 for exceptions.
5. Run `mpp.assert_figure(fig, warnings_as_errors=True)` for final figures. Explain any waiver.
6. Use `mpp.save_figure(fig, stem, caption=...)` and inspect the PNG at print size.

The full rules are in the skill's `references/style-guide.md`, also printed by `mplplots guide`.
