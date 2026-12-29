# ARGUS USV — field-test reports

Flight-test documentation for **ARGUS**, a 2.6 kg skid-steer unmanned surface vehicle running
`ArduRover V4.7.3 (d9c5097c)` on a Pixhawk 6C. This repository holds the first campaign: **five
flights over two days** at the Queimadela reservoir (Portugal), logged, parsed, quantified and
written up so that every number in every report can be recomputed from the raw `.BIN`.

The point is not the five reports. It is that the chain

```
.BIN → CSV cache → metrics/*.json → figures/*.png → notebook → report
```

runs end to end, from the data, without manual steps and without a single number being typed by hand.

---

## Start here

| | |
|---|---|
| **The campaign synthesis** | [`argus_v1/reports/2026-12-29_USV_campaign_synthesis.md`](argus_v1/reports/2026-12-29_USV_campaign_synthesis.md) — what the five flights establish together, what was withdrawn, what remains to be measured |
| **The working repository** | [`argus_v1/README.md`](argus_v1/README.md) — layout, the five runs, quick start, the rules the code follows |
| **One report, if you read only one** | [`2026-12-26_1714_USV_smartrtl_report.md`](argus_v1/reports/2026-12-26_1714_USV_smartrtl_report.md) — the last flight: 4 waypoints out, `SMART_RTL` back, both parts passed |

---

## The campaign in four lines

| | |
|---|---|
| **Scale** | 5 flights, 27.5 min armed, **287 m** of ground track, **1.65 Wh** — under 2 % of one 6S pack |
| **Navigation** | mission CTE RMS **0.174 – 0.240 m**, reproducible to ±0.03 m across five different missions; on the straight (cruise-window) sections it is **0.05 – 0.12 m** |
| **Energy** | **4.1 – 15.5 Wh/km**, falling steadily as the missions got longer — the first flight was overhead-dominated |
| **The weak spot** | safety behaviour is the only area with **no improvement** across the campaign: four of five flights ended still armed, arming checks were disabled on every arming, and `FS_ACTION = 2` (RTL) was never observed to behave like RTL |

Full detail, including the six findings that only appear when the reports are read together and the
three experiments that would settle the open questions, is in the
[synthesis](argus_v1/reports/2026-12-29_USV_campaign_synthesis.md).

---

## Repository map

```
argus-usv-reports/
├── .gitattributes      *.BIN, *.bin, *.tlog → Git LFS
└── argus_v1/           the 23 & 26 December 2026 campaign  ← everything tracked here
    ├── data/raw/       .BIN + .tlog, versioned (Git LFS, ≈ 400 MB)
    ├── data/cache/     per-message CSV, regenerable, gitignored
    ├── analysis/       paths, metrics, plots, validators, per-run scripts and notebook builders
    ├── metrics/        one JSON per run — the numbers the reports quote
    ├── figures/        one folder per run — the PNGs the reports embed
    ├── notebooks/      the executable narrative, outputs included
    ├── reports/        the documents a human reads
    └── docs/           environment and methodology
```

Everything is keyed by a single identity, `run_id = <date>_<UTC hour of arming>` (`2026-12-26_1637`),
and five folders are indexed by it. The folder name already says which flight it is, so no
`fig1_`, `3wp_` or `17h02_` prefixes repeat that information elsewhere.

---

## The flights, with video

Every event in every report carries a `[mm:ss]` column into the corresponding footage, anchored on
one unambiguous moment per flight (the arming, or the mission start), so a reader can jump from a log
line to the exact second of video. The timebase — offset, its ±2 s uncertainty and the cross-checks —
is stated in each report.

| `run_id` | Mission | Video | Report |
|---|---|---|---|
| `2026-12-23_1650` | 1 waypoint (try-out) | [First Successful Waypoint Navigation Test](https://youtu.be/m2_xMYtwEAM) | [report](argus_v1/reports/2026-12-23_1650_USV_tryout_report.md) |
| `2026-12-23_1654` | 3 waypoints | [Successful Three-Waypoint Mission](https://www.youtube.com/watch?v=6yVbjQYW9pE) | [report](argus_v1/reports/2026-12-23_1654_USV_3waypoint_report.md) |
| `2026-12-26_1637` | 4 waypoints, closed loop | [Four-Waypoint Mission in Open Water](https://www.youtube.com/watch?v=rq8Lrq9q8xE) | [report](argus_v1/reports/2026-12-26_1637_USV_4waypoint_report.md) |
| `2026-12-26_1702` | 9-item survey + RTL | [Survey Mission in Open Water](https://www.youtube.com/watch?v=5DKqNXcfxIc) | [report](argus_v1/reports/2026-12-26_1702_USV_survey_report.md) |
| `2026-12-26_1714` | 4 waypoints + `SMART_RTL` | [4-Waypoint Mission with SmartRTL](https://www.youtube.com/watch?v=8AZxJsH2ujw) | [report](argus_v1/reports/2026-12-26_1714_USV_smartrtl_report.md) |

---

## Running it

The raw logs are versioned with **Git LFS**, so a plain clone gets 134-byte pointers instead of data:

```bash
git lfs install            # once per machine
git clone git@github.com:danieljalopes/argus-usv-reports.git
cd argus-usv-reports/argus_v1
uv sync --frozen           # .venv exactly as uv.lock specifies

make                       # metrics → figures → notebooks, all five runs
make check                 # links, markdown tables, run_id coverage
```

`make clean && make` rebuilds the whole cache from 400 MB of `.BIN` in about 30 s and is expected to
produce byte-identical JSON, notebooks and figures — that reproducibility is the property the
repository is built around. Requirements, kernels and troubleshooting: [`argus_v1/docs/environment.md`](argus_v1/docs/environment.md).
Provenance and sha256 of every raw file: [`argus_v1/data/README.md`](argus_v1/data/README.md).

> **LFS quota.** The free GitHub allowance is 1 GB of storage and 1 GB/month of transfer; this
> repository already occupies ≈ 400 MB of each. Avoid gratuitous re-clones on a machine that has a
> working copy.

---

## What is still open

The synthesis carries the deduplicated action list (§6). The four that matter most:

1. **The path-length estimator is biased.** `usvlib.path_len` sums |Δposition| at 50 Hz and therefore
   also sums position noise — 19 % on a track this slow. Every distance ratio in the campaign inherits
   that bias. The fix is to integrate `GPS.Spd` (Doppler).
2. **The Pixhawk is not seated flat.** Roll offset went from +4.0° on 23 Dec to +11.65° on 26 Dec; that
   mount error contaminates the heading conclusions of three reports. Re-seat, re-fly one 3-waypoint
   mission, re-measure.
3. **The thruster asymmetry is a law** — 8.05 µs of differential per % of throttle, R² 0.99996 across
   8 legs — so it is one bench calibration and a mechanical fix, not a tuning problem.
4. **Safety is behind the rest.** Arming checks are disabled, the end-of-mission behaviour and the
   failsafe action were never verified; the next campaign should not fly with that gap open.

---

## Conventions

- **English throughout** — reports, notebooks, `docs/`, code comments and commit messages. The only
  Portuguese is quoted source material where the original wording matters.
- **One metric, one definition.** Every quantity the reports quote has exactly one implementation, in
  `argus_v1/analysis/usvlib.py`.
- **Byte-stable outputs.** Running the pipeline twice produces identical files, so `git status` stays
  clean and a diff always means a real change.
- **Raw data is evidence, derived data is not.** `data/raw/` is versioned; `data/cache/` is
  regenerable and ignored.

*Licence: proprietary — **all rights reserved**, © 2026 Daniel Lopes. No reuse of the reports,
figures, code or raw logs is granted without written permission. See [`LICENSE`](LICENSE).*
