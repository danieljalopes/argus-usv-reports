"""Every reported number and figure, one run at a time.

    uv run python analysis/metrics.py --list
    uv run python analysis/metrics.py --run 2026-12-26_1637
    uv run python analysis/metrics.py --all

This file is the entry point and nothing else: it owns the CLI, the run registry
(`paths.RUN_IDS`) and where output goes — `metrics/<run_id>.json` and
`figures/<run_id>/`. The flight-specific assembly is in `runs/run_<run_id>.py`,
the statistics in `usvlib.py`, the paths in `paths.py`.

Outputs are byte-stable: a second run gives the same JSON, and the same JSON as
the reports quote.
"""
from __future__ import annotations

import argparse
import json
import sys

import paths as P
from runs import load


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--run', action='append', default=None,
                    help='run id, e.g. 2026-12-26_1637 (repeatable)')
    ap.add_argument('--all', action='store_true', help='every run in the campaign')
    ap.add_argument('--list', action='store_true', help='list the run ids')
    args = ap.parse_args(argv)

    if args.list:
        for rid in P.RUN_IDS:
            print(rid)
        return 0

    ids = list(P.RUN_IDS) if (args.all or not args.run) else args.run
    unknown = [i for i in ids if i not in P.RUN_IDS]
    if unknown:
        print(f'unknown run(s): {", ".join(unknown)}; known: {", ".join(P.RUN_IDS)}',
              file=sys.stderr)
        return 2

    P.METRICS.mkdir(parents=True, exist_ok=True)
    for rid in ids:
        M = load(rid).run()
        out = P.METRICS / f'{rid}.json'
        with open(out, 'w') as f:
            json.dump(M, f, indent=2)
        n_fig = len(list((P.FIG / rid).glob('*.png'))) if (P.FIG / rid).is_dir() else 0
        print(f'{rid}: {P.rel(out)}  |  {n_fig} figures in figures/{rid}/')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
