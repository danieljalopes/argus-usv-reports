"""The only place a figure is written to disk.

Figures are addressed by run: `figures/<run_id>/<n>_<name>.png`. The run id is
the directory, so the basename does not repeat it — before, five naming schemes
(fig1..fig5, 3wp_*, 4wp_*, 17h02_*, 17h14_*) told the same run three times.
"""
import matplotlib
matplotlib.use('Agg')                      # headless: `make figures` must not need a display
import matplotlib.pyplot as plt

import paths as P


def save_fig(fig, name, run_id):
    """Write `fig` to figures/<run_id>/<name> (140 dpi) and free it."""
    out = P.FIG / run_id
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out / name, dpi=140)
    plt.close(fig)
