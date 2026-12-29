"""One module per flight, loaded by id.

`run_<run_id>` holds only what is specific to that flight (timeline, plan, keys,
figures); every statistic it calls lives in `usvlib.py`. Module names keep the
full run id, dashes included, so `grep -r 2026-12-26_1637 analysis/` finds the
file directly — hence `import_module` instead of an `import` statement.
"""
from importlib import import_module
from types import ModuleType

import paths as P


def load(run_id: str) -> ModuleType:
    if run_id not in P.RUN_IDS:
        raise KeyError(f'unknown run {run_id!r}; known: {", ".join(P.RUN_IDS)}')
    return import_module(f'runs.run_{run_id}')
