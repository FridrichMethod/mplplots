# For coding agents

The [mplplots skill](../src/mplplots/data/skills/mplplots/SKILL.md) helps Codex and Claude Code
make and review static Matplotlib and Seaborn figures in the Personal style. It includes a
working single-column example and a [style guide](../src/mplplots/data/skills/mplplots/references/style-guide.md)
with rule IDs for typography, marks, color, layout, statistics and export.

## Personal installation

On a host using [FridrichMethod dotfiles](https://github.com/FridrichMethod/dotfiles),
run `dotfiles sync mplplots` to install or refresh the skill for both clients.
To use the same installer independently, download
[install_skill.py](https://raw.githubusercontent.com/FridrichMethod/mplplots/main/install_skill.py)
into a private directory. Review it and run it there with Git and Python 3.11 or newer.

```bash
python3 -I -B install_skill.py --client all
```

On Windows use `python -I -B install_skill.py --client all`. Choose `--client codex` or
`--client claude` to install just one. Each run resolves `main` once and downloads `SKILL.md`
and `references/style-guide.md` from that commit. The installer writes ordinary files in
`~/.agents/skills/mplplots/` for Codex and `~/.claude/skills/mplplots/` for Claude Code. You can
remove the downloaded installer afterward. No clone, plotting environment or project instructions
are needed to install the skill.

Each directory contains a `.mplplots.json` receipt with the source commit and file hashes.
An unchanged copy stays in place. A rerun repairs missing documents. The installer checks
all destinations for conflicts before updating them, then switches each client separately.
If an update fails, rerun it after resolving the cause.

- Exit 3 reports local edits, extra files, unmanaged directories or links. Review the named
  path and move the conflicting files or skill directory elsewhere before retrying.
- Exit 75 reports that another installer is running. Let it finish. Its lock ends with its
  process, so leave the empty `.mplplots-install.lock` files in `~/.agents/` and `~/.claude/`
  in place.

After an interruption, run the installer again. It removes an unfinished copy and continues.
If the interruption came while it was switching copies, it exits 3 and names the `previous`
copy in `.mplplots-install/`. Move that copy back to `skills/mplplots/` if nothing is there.
Otherwise move `.mplplots-install/` aside. Then rerun the installer.

## Project installation and rules

From the project where you draw figures, use the Python environment that has
[mplplots installed](../README.md#installation). For Codex alone, run

```bash
python -m mplplots install-skill --project . --client codex
python -m mplplots install-skill --project . --client codex --check
```

This installs `.agents/skills/mplplots/SKILL.md` and `references/style-guide.md` beside it.
Use `--client claude` for `.claude/skills/mplplots/` or omit `--client` for both. To add the
optional project rules, merge the output of `mplplots rules` into `AGENTS.md` once for Codex.
For Claude Code, `--rules` writes `.claude/rules/mplplots.md`. The installer leaves `AGENTS.md`
alone.

Repeat the same client and rules options with `--check`. It compares the selected files with
the installed package without writing and exits 1 for missing or stale copies. After an upgrade,
rerun the install command to refresh them. This replaces local edits to the installed copies.
Keep project-specific colors and conventions in the project palette and agent instructions.

Skip the project copy if the personal skill meets your needs. Claude Code uses a personal skill
over a project skill of the same name, so the project copy takes effect there only without
`~/.claude/skills/mplplots/`. Codex may list both. `--check` only checks project copies. Each
project's Python environment still needs mplplots to draw figures.

## Asking for a figure

In Codex, try one of these requests with your own paths and measurements.

> `$mplplots` Make a single-column time course from `results/summary.csv`. Draw the mean and
> SEM for each condition. Use the replicate counts in the table and save under `figures/`.

> `$mplplots` Restyle `plot_summary.py` for a two-column paper. Preserve the values, group order,
> units and error bars. Check the exported figure at print size.

> `$mplplots` Use our existing reference color. For the new groups, take inspiration from
> `figures/overview.svg`. Compare the color choices on the same plot at column width and
> embed the selected figure in the README.

> `$mplplots` Review `plot_summary.py` and `figures/summary.svg` against Personal. Report the
> affected panels and rule IDs without editing files.

## What the skill checks

The agent starts with the project's role colors. For a new palette it can use the
[six sample pairs](colors.md#color-pairs) as a starting point. A reference figure conveys
the balance of strong edges and light fills. Ask for exact hex values when a match matters.
Keep the project's palette in the project so that plotting does not depend on the reference
repository.

The agent plans the layout at print size, [checks the figure](checking.md) and
[saves](saving.md) the PNG, PDF, SVG and caption. It reviews the PNG at print width and
zooms in on the vector labels in SVG or PDF. A README can display the exported SVG directly.
Final Personal figures need [Arial Regular and Italic](styles.md#fonts).

## The `mplplots` command

`mplplots guide` prints the complete guide and `mplplots styles` lists the
[packaged styles](styles.md#packaged-styles) and their files. `mplplots --version` prints the
installed version. `python -m mplplots` runs the same command.
