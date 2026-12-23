# mplplots

Make publication figures in Matplotlib. Set the size of each panel in inches, check the
finished figure for clipped labels and inconsistent styling, and save a PDF, SVG and
600 dpi PNG at the same size.

[![Ten Personal figures with simulated or computed data](https://raw.githubusercontent.com/FridrichMethod/mplplots/main/examples/assets/readme_banner.png)](https://github.com/FridrichMethod/mplplots/blob/main/docs/gallery.md#showcase)

## Installation

```bash
python -m pip install mplplots
```

Requires Python 3.12+ and Matplotlib 3.8.1+. The default Personal style uses Arial at
8 pt and falls back to a similar font when Arial is unavailable.

## Quick start

To restyle an existing plot, add these lines before creating the figure.

```python
import matplotlib.pyplot as plt

plt.style.use("mplplots.styles.Personal")
```

For a new figure, this example plots an exponential rise on axes 2.5 inches wide and
1.5 inches tall. The exported figure measures 3.3 by 2 inches including the margins.

```python
import numpy as np

import mplplots as mpp

mpp.use()
t = np.linspace(0, 5, 101)
signal = 1 - np.exp(-t)

fig, (ax,) = mpp.grid_inches(
    width=2.5, height=1.5
)
ax.plot(t, signal, color="#4f9d58")
mpp.auto_ticks(
    ax, left=0, right=5, bottom=0, top=1
)
ax.set(xlabel="Time (s)", ylabel="Signal")

mpp.assert_figure(fig)
mpp.save_figure(
    fig,
    "figures/signal",
    caption="Exponential rise over 5 s.",
)
```

The files in `figures/` share the stem `signal`. The caption is saved in `signal_caption.txt`.

Browse the [gallery and example scripts](https://github.com/FridrichMethod/mplplots/blob/main/docs/gallery.md)
or see the [documentation](https://github.com/FridrichMethod/mplplots/blob/main/docs/README.md)
for styles, palettes, multi-panel layouts and figure checks.
