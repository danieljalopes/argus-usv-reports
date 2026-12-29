# ARGUS USV — trials of 23 and 26 December 2026

Analysis of the unmanned surface vehicle trials on **`ArduRover V4.7.3 (d9c5097c)`** firmware running
on ChibiOS on a Pixhawk 6C, skid-steer (`SERVO1_FUNCTION=73` / `SERVO3_FUNCTION=74`,
`MOT_THR_MAX=50 %`, `CRUISE_SPEED=0.18 m/s`). Five runs, two days, a single toolchain: the
autopilot's `.BIN` → CSV cache → JSON metrics → figures → notebook → report.

The document that synthesises the campaign is
[`reports/2026-12-29_USV_campaign_synthesis.md`](reports/2026-12-29_USV_campaign_synthesis.md): what
stands, what was withdrawn, and what remains to be measured.

---

## 1. Layout

One **identity per run** — `run_id = <date>_<UTC hour of arming>`, e.g. `2026-12-26_1637` — and five
folders indexed by it. There are no `fig1_`, `3wp_` or `17h02_` prefixes repeating the same
information in different places: the folder name already says which flight it is.

```
argus_v1/
├── README.md · Makefile · pyproject.toml · uv.lock · requirements.lock.txt · .python-version
│
├── data/
│   ├── README.md                    provenance: sha256, sizes, time windows
│   ├── raw/2026-12-23/              pixhawk_6c_00000073.BIN + 5 × .tlog      (170 MB, versioned)
│   ├── raw/2026-12-26/              pixhawk_6c_00000074.BIN + 1 × .tlog      (227 MB, versioned)
│   └── cache/2026-12-23, 2026-12-26 one CSV per message type                (141 MB, gitignored)
│
├── analysis/
│   ├── paths.py                     every path, resolved from this file
│   ├── usvlib.py                    UTC anchors, geometry, cache and ALL metrics
│   ├── plotutil.py                  the only place a PNG is written
│   ├── metrics.py                   CLI: --list | --run <id> | --all
│   ├── check.py                     validator: links, tables, run_id coverage
│   ├── runs/<run_id>.py             what is specific to the flight: timeline, plan, keys, figures
│   ├── builders/build_<run_id>.py   generates AND executes notebooks/<run_id>.ipynb
│   ├── builders/nbk.py              the shared plumbing: stable ids, kernel, no timings
│   └── _archive/                    three single-use scripts, already served their purpose
│
├── metrics/<run_id>.json            the numbers the reports quote
├── figures/<run_id>/1..n_*.png      the figures the reports embed
├── notebooks/<run_id>.ipynb         the executable narrative (outputs included)
├── reports/<run_id>_USV_<name>.md   the document a human reads
└── templates/                       report.md · notebook.ipynb
```

## 2. The five runs

| `run_id` | Trial | Report | Notebook |
|---|---|---|---|
| `2026-12-23_1650` | 1 waypoint (try-out) | [`2026-12-23_1650_USV_tryout_report.md`](reports/2026-12-23_1650_USV_tryout_report.md) | [`2026-12-23_1650.ipynb`](notebooks/2026-12-23_1650.ipynb) |
| `2026-12-23_1654` | 3 waypoints | [`2026-12-23_1654_USV_3waypoint_report.md`](reports/2026-12-23_1654_USV_3waypoint_report.md) | [`2026-12-23_1654.ipynb`](notebooks/2026-12-23_1654.ipynb) |
| `2026-12-26_1637` | 4 waypoints | [`2026-12-26_1637_USV_4waypoint_report.md`](reports/2026-12-26_1637_USV_4waypoint_report.md) | [`2026-12-26_1637.ipynb`](notebooks/2026-12-26_1637.ipynb) |
| `2026-12-26_1702` | survey mission (camera trigger) | [`2026-12-26_1702_USV_survey_report.md`](reports/2026-12-26_1702_USV_survey_report.md) | [`2026-12-26_1702.ipynb`](notebooks/2026-12-26_1702.ipynb) |
| `2026-12-26_1714` | 4 waypoints + **SmartRTL** (two parts) | [`2026-12-26_1714_USV_smartrtl_report.md`](reports/2026-12-26_1714_USV_smartrtl_report.md) | [`2026-12-26_1714.ipynb`](notebooks/2026-12-26_1714.ipynb) |

Every report opens with a link to its notebook and every notebook closes with a link back to the
report; the links are relative (`../reports/…`, `../notebooks/…`), so they work on GitHub, in the
editor and locally. The notebooks are **generated** by `analysis/builders/` — hand edits are lost on
the next build.

## 3. Quick start

```bash
cd argus_v1
uv sync --frozen        # .venv exactly as uv.lock says

make                    # metrics → figures → notebooks for all five runs
make check              # links, markdown tables and run_id coverage
```

Individual targets:

```bash
make metrics RUN=2026-12-26_1637   # one JSON plus that run's figures
make notebooks                     # rebuild and re-execute the five notebooks
make clean                         # delete data/cache (rebuilt from the .BIN in ~30 s)
```

The raw commands underneath `make` are listed in [`docs/methodology.md`](docs/methodology.md) §8.

## 4. Rules the repository follows

- **One metric, one definition.** `analysis/usvlib.py` is the single implementation of `cte`,
  `path_len`, `pwm`, `battery`, `gnss`, `vibe`, `drift_windows`, `harmonic_fit`, `legs_table`.
  Previously there were three to four verbatim copies, and they were the origin of the numerical
  divergences corrected on 2026-12-29.
- **No `cwd` dependency.** Every path comes from `analysis/paths.py`, which resolves them from its
  own location. Any command runs from the root or from any other directory.
- **Byte-stable outputs.** `make metrics` twice yields identical JSON; the 2026-12-29 refactor was
  accepted with **1 026 keys, 0 divergences** against the previous version. `make notebooks` is the
  same: cell *ids* are a hash of the text (not random) and the nbclient *timings* are stripped, so
  rebuilding does not dirty `git status`.
- **The cache is disposable.** `make clean && make metrics` rebuilds `data/cache/` from the `.BIN`
  in ~30 s (`usvlib.load` calls `build_cache` on its own when a CSV is missing).
- **Raw data versioned, derived data not.** `data/raw/` is in git (it is immutable and it is the
  evidence); `data/cache/` is regenerable and sits in `.gitignore`.

## 5. Documentation

| Where | What |
|---|---|
| [`docs/environment.md`](docs/environment.md) | `uv`, environments, kernels, ways of running the notebooks, common problems |
| [`docs/methodology.md`](docs/methodology.md) | what each notebook computes and why, message cache, reference results |
| [`data/README.md`](data/README.md) | provenance of the `.BIN`/`.tlog` files (sha256, windows, how to recompute the cache) |
| [`reports/2026-12-29_USV_campaign_synthesis.md`](reports/2026-12-29_USV_campaign_synthesis.md) | the campaign synthesis and the list of open actions |

*Language:* the whole repository — reports, notebooks, `docs/`, `data/README.md`, code comments and
commit messages — is in English. The only Portuguese remaining is quoted source material where the
original wording matters (e.g. the operator's own notes).
