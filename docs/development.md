# Development

To work on mplplots itself, clone the repository, install it in editable mode with its
development dependencies, and run the checks:

```bash
git clone https://github.com/FridrichMethod/mplplots.git
cd mplplots
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

pre-commit run --all-files  # whitespace, YAML/TOML, ASCII, spelling, ruff lint + format, mypy
pytest
```

Both checks must pass before you commit. CI runs them on Python 3.12 and 3.13 for pushes and pull
requests to `main`, and runs the tests once more against the oldest supported versions (Python
3.12 with Matplotlib 3.8.1). Agent and contributor conventions are in [`AGENTS.md`](../AGENTS.md).

## Publishing a release to PyPI

Follow the [release steps](../AGENTS.md#changelog-and-releases) through the GitHub release
and its installation check. Publishing to PyPI is a separate, manual step. Configure a
[PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
for project `mplplots`, repository `FridrichMethod/mplplots`, workflow `publish.yml` and
environment `pypi`. Restrict the GitHub environment to release tags.

After checking the release tag, replace `vX.Y.Z` with that tag and run

```bash
gh workflow run publish.yml --ref vX.Y.Z
```

The workflow checks the tag and GitHub release, builds a wheel from the source distribution
and runs the checkout's tests against the installed wheel. Only the upload job can request
a PyPI token. After it succeeds, install `mplplots==X.Y.Z` from PyPI in a fresh environment
and run `mplplots --version` and `mplplots styles`.

## Trying a skill change

Use [the evaluation cases](../evals/evals.json) to try the installed skill in small projects.
The runner also needs pandas, seaborn and Plotly. For example, the `gallery-preview` case
tests whether the agent reuses a project's existing color and displays the exported SVG.

```bash
trial="$(mktemp -d)/project"
python evals/cases.py setup gallery-preview "$trial"
```

Give the printed request to a fresh agent in that project, with no personal mplplots skill
loaded. For a baseline, run the setup command again with `--no-skill` and a new directory.
After inspecting the generated code, run `python evals/cases.py score "$trial"`. It reruns
scripts and tests, checks live figures and lists outputs. Compare the figures at print
width, zoom in on the SVG and review the remaining assertions against the agent's reply.
