"""Every path in the repository, resolved from this file — never from the cwd.

Layout (each output tree is keyed by the same `run_id`, e.g. `2026-12-26_1637`):

    argus_v1/
    ├── data/raw/<date>/          .BIN + .tlog, immutable, tracked
    ├── data/cache/<date>/        one CSV per message type, regenerable
    ├── analysis/                 paths.py (this file), usvlib.py, plotutil.py,
    │                             metrics.py, check.py, runs/, builders/
    ├── metrics/<run_id>.json     numbers the reports quote
    ├── figures/<run_id>/*.png    figures the reports embed
    ├── notebooks/<run_id>.ipynb  the executable narrative
    └── reports/*.md              the document a human reads

Rule: no module builds a path with string concatenation or `..`; if a directory
moves, it moves here and nowhere else.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / 'data'
RAW = DATA / 'raw'
CACHE = DATA / 'cache'

ANALYSIS = ROOT / 'analysis'
RUNS = ANALYSIS / 'runs'
BUILDERS = ANALYSIS / 'builders'

METRICS = ROOT / 'metrics'
FIG = ROOT / 'figures'
NOTEBOOKS = ROOT / 'notebooks'
REPORTS = ROOT / 'reports'
TEMPLATES = ROOT / 'templates'

# run ids, in campaign order — the single list the CLI, `make` and `check.py` share
RUN_IDS = [
    '2026-12-23_1650',
    '2026-12-23_1654',
    '2026-12-26_1637',
    '2026-12-26_1702',
    '2026-12-26_1714',
]


def rel(p) -> str:
    """Path relative to ROOT, for printing."""
    return str(Path(p).resolve().relative_to(ROOT))
