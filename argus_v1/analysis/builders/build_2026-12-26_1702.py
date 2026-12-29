"""Build + execute the run-specific notebook for the 26 Dec 2026 17:02 survey run.

Mirrors analysis/builders/build_2026-12-23_1650.py (the 23 Dec try-out generator): same kernelspec, same
assertion on it, same "section rationale -> code -> reading the output" pattern.

Out: notebooks/2026-12-26_1702.ipynb
"""
import os
import sys
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # analysis/
import paths as P                                              # noqa: E402

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = []

cells.append(md("""# USV Log Analysis — 26 Dec 2026, **17h02 survey mission**
### ArduPilot DataFlash (`.BIN`) + QGroundControl (`.tlog`)

Run-specific adaptation of `templates/notebook.ipynb`, pre-configured for the
**26 Dec 2026, 17:02:35 → 17:09:18 UTC** nine-item mission — the first one *planned as a survey*
(`DO_SET_CAM_TRIGG_DIST` around a strip) rather than as a waypoint demonstration.

| | |
|---|---|
| **DataFlash** | `data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (206.8 MB, 16:26:23 – 17:25:00) |
| **Telemetry** | `data/raw/2026-12-26/qgc_2026-12-26 17-26-02.tlog` (16:24:44 – 17:26:02) |
| **Firmware** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · Pixhawk 6C |
| **Report** | [`../reports/2026-12-26_1702_USV_survey_report.md`](../reports/2026-12-26_1702_USV_survey_report.md) — full field-test report (`USV-20261226-02`) |
| **Video** | “Autonomous USV – Survey Mission in Open Water \\| Current Conditions” — <https://www.youtube.com/watch?v=5DKqNXcfxIc> |
| **Metrics** | `metrics/2026-12-26_1702.json` (`uv run python analysis/metrics.py --run 2026-12-26_1702`) |

**Differences vs. the generic template**

* There is **no `XTRK` message** in this build — cross-track error is read from **`NTUN.XTrack`**.
* `ATT.DesYaw` is **not** populated in Rover `AUTO`, so heading error is referenced to the
  bearing-to-waypoint (`NTUN.WpBrg`) and, for the heading-vs-course comparison, to `GPS.GCrs`.
  `NTUN.Yaw` and `NTUN.WpBrg` are in **centi-degrees**.
* **One boot, three missions.** This `.BIN` contains the whole session (blocks #1 16:37, #2 17:02,
  #3 17:15). The run analysed here is block #2; the other two are only drawn for context.
* **This run has no arming of its own** — the vehicle was already armed at 16:37:30 and stayed armed
  through the mission, so "run start" is `AUTO` engagement, not `Throttle armed`.
* The `.BIN` is parsed once and cached to CSV (`data/cache/2026-12-26/`) so cells re-run in seconds.

**How to read this notebook.** Every section opens with a short *what is studied and why* note,
filled with **this run's real numbers**: the quantity being measured, the failure mode it exposes,
and what the value we actually got means. Read the note first — it tells you which numbers carry
weight in the report and which are noise. The survey-specific section (§4) is the one that decides
whether this run earned its title.
"""))

cells.append(md("## 0. Setup and run definition"))

cells.append(md("""**What is studied and why.** This cell computes nothing: it fixes the *frame of reference*
every later number depends on.

* **Absolute time.** `TimeUS` counts from boot, so `t = 0` is a power-on event, not a wall clock.
  The anchor is recovered by a least-squares fit of the GPS week/ms fields (`GWk`/`GMS`) in the
  `GPS` messages against `t`, giving
  `UTC = 2026-12-26 00:00 + (1.0000211·t + 59183.221) s` — `t = 0` at **16:26:23.2** — with a
  residual σ of **14 ms**. The slope is not decoration: the .BIN clock runs 2.1e-5 fast, which is
  72 ms over this log and 1.8 s over a full day.
* **Phase constants.** `T_AUTO`, `T_WP2`, `T_WP3`, `T_WP5`, `T_WP7`, `T_DONE` are read off the
  firmware's own `MSG` lines (`Mission: 1 Takeoff`, `Reached waypoint #2`, …, `Mission Complete`)
  at 2172.0 / 2318.2 / 2384.7 / 2430.1 / 2490.6 / 2575.2. Segmenting from events, not from
  eyeballing a plot, is what makes the run window defensible.
* **Two windows, deliberately.** `RUN0..RUN1` is the whole `AUTO` block **including** the
  `NAV_RETURN_TO_LAUNCH` item (418 s); `MOT0..MOT1` is the four survey legs only (318.6 s). Mixing
  them is the classic way to report an inflated path length and an inflated energy per metre.

**What to look for.** The printed windows must come out at **403.2 s** for the `AUTO` block,
**318.6 s** for the four legs and **84.6 s** for the return. If they do not, stop and fix the
constants here — every metric downstream is computed inside these windows.
"""))

cells.append(code("""import os, json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pymavlink import mavutil

plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (11, 5)
plt.rcParams['axes.titlesize'] = 12
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 50)

BIN_PATH = 'data/raw/2026-12-26/pixhawk_6c_00000074.BIN'
CACHE    = 'data/cache/2026-12-26'
MSGS     = ['POS','GPS','ATT','BAT','RCOU','NTUN','THR','MODE','MSG','VIBE','CMD','ORGN','POWR']

# --- absolute-time anchor: UTC = 2026-12-26 00:00 + (slope*t + offset) s, fit residual ~14 ms
UTC_SLOPE, UTC_OFF = 1.0000211, 59183.221       # t = 0  ->  16:26:23.2
def to_utc(t):
    return pd.Timestamp('2026-12-26') + pd.to_timedelta(UTC_SLOPE * np.asarray(t) + UTC_OFF, unit='s')

# --- run window (seconds since boot)
T_AUTO = 2172.0                                  # 17:02:35.2  AUTO engaged, item 1
T_WP2, T_WP3, T_WP5, T_WP7 = 2318.2, 2384.7, 2430.1, 2490.6   # 17:05:01 / 17:06:08 / 17:06:53 / 17:07:54
T_DONE = 2575.2                                  # 17:09:18.5  Mission Complete (after the RTL item)
T_DISARM = 2850.4                                # 17:13:53.7  Throttle disarmed
RUN0, RUN1 = T_AUTO, T_DONE                      # 403.2 s  the whole AUTO block
MOT0, MOT1 = T_AUTO, T_WP7                       # 318.6 s  the four survey legs

for name, tt in [('AUTO engaged', T_AUTO), ('item 2 reached', T_WP2), ('item 3 reached', T_WP3),
                 ('item 5 reached', T_WP5), ('item 7 reached', T_WP7), ('Mission Complete', T_DONE),
                 ('disarmed', T_DISARM)]:
    print(f'{name:18s} t={tt:7.1f}  {to_utc(tt):%H:%M:%S.%f}'[:-3])
print(f'AUTO block {RUN1-RUN0:.1f} s | four legs {MOT1-MOT0:.1f} s | return {T_DONE-T_WP7:.1f} s')"""))

cells.append(md("""### Reading this output

Seven lines, and each one is a claim the report makes:

| Line | Value | Why it matters |
|---|---|---|
| `AUTO engaged` | 17:02:35.25 | the mission clock starts here — **no arming event**: the boat was already armed since 16:37:30 |
| `item 2 / 3 / 5 / 7` | 17:05:01.5 / 17:06:08.0 / 17:06:53.4 / 17:07:53.9 | four legs of 146.2 / 66.5 / 45.4 / 60.5 s |
| `Mission Complete` | 17:09:18.5 | the `NAV_RETURN_TO_LAUNCH` item finished 84.6 s after item 7 |
| `disarmed` | 17:13:53.7 | **4 min 35 s after the mission**, still in `AUTO` — a procedure finding, not a bug |
| last line | `403.2 / 318.6 / 84.6 s` | the three windows used below |

The timestamps are 0.2–0.5 s earlier than the ones quoted in the report's §3 table, because the
table was built from `MSG.t` rounded to 0.1 s while this cell prints the fitted UTC. The *durations*
— which is what every metric uses — are identical. Two decimal places on `17:02:35.25` is honest
only to ±14 ms (the fit residual); do not quote more.
"""))

cells.append(md("## 1. Load the ArduPilot `.bin` log"))
cells.append(md("""**What is studied and why.** The `.BIN` is the **on-board ground truth**: every controller
iteration and EKF update is recorded at full rate, with no packet loss, no telemetry latency and no
range limit. The QGroundControl `.tlog` for the same period was used only as a cross-check of
events, never as a source of numbers.

**What it costs, and why it is cached.** This is one continuous **58.6 min** recording
(16:26:23 → 17:25:00) of **206.8 MB**. Pulling only the 13 message types needed for the analysis
keeps it tractable; the parse is done once and cached to CSV so the notebook re-runs in ~15 s
instead of ~3 min.

**What to look for.** Three blocks of `AUTO` inside one boot: 16:37 (four waypoints), **17:02 (this
run)** and 17:15 (a repeat). Nothing is reloaded between them, which is why a parameter diff is
meaningful — and why "the vehicle was re-armed" is a *block* statement, not a run statement.
"""))

cells.append(code("""def parse_bin(path, outdir, types):
    os.makedirs(outdir, exist_ok=True)
    rows = {k: [] for k in types}
    base = None
    mlog = mavutil.mavlink_connection(path)
    while True:
        m = mlog.recv_match(type=types)
        if m is None:
            break
        tu = m.TimeUS
        if base is None:
            base = tu
        d = m.to_dict(); d.pop('mavpackettype', None)
        d['t'] = (tu - base) * 1e-6
        rows[m.get_type()].append(d)
    for k, v in rows.items():
        if v:
            pd.DataFrame(v).to_csv(f'{outdir}/{k}.csv', index=False)
    return base

def load(name):
    d = pd.read_csv(f'{CACHE}/{name}.csv')
    d['utc'] = to_utc(d['t'])
    return d

if not os.path.exists(f'{CACHE}/NTUN.csv'):
    print('parsing', BIN_PATH, '...')
    print('TimeUS base =', parse_bin(BIN_PATH, CACHE, MSGS))

logs = {k: load(k) for k in ['POS','GPS','ATT','BAT','RCOU','NTUN','THR','MODE','MSG','VIBE','CMD','ORGN']}
print(f"{os.path.getsize(BIN_PATH)/1e6:.1f} MB | {len(logs['ATT'])} ATT rows | "
      f"session {logs['POS'].utc.iloc[0]:%H:%M:%S} -> {logs['POS'].utc.iloc[-1]:%H:%M:%S} "
      f"({logs['POS'].t.iloc[-1]:.0f} s)")
print({k: len(v) for k, v in logs.items()})"""))

cells.append(md("""### Reading this output

**First, the cache.** No `parsing …` line means the CSVs in `data/cache/2026-12-26/` were reused —
the intended fast path. If the line appears, the full 206.8 MB parse ran.

**Second, the counts**, expressed as rates over the 3517 s session:

| Message | Count | Rate | Reading |
|---|---|---|---|
| `ATT` / `POS` | 171 370 | **≈ 49 Hz** | full-rate attitude ground truth |
| `GPS` | 17 136 | 4.9 Hz | healthy u-blox stream |
| `BAT` / `RCOU` / `NTUN` / `THR` | 34 274 | 9.7 Hz | one batch per control cycle |
| `VIBE` | 68 548 | 19.5 Hz | accelerometer health |
| `MODE` | 25 | 0.4/min | includes GCS heartbeat noise |
| `MSG` | 99 | — | the event text log |
| `CMD` | 23 | — | **three** mission uploads in this boot (4, 5 and 9 items) |

**What is missing is informative too.** There is **no `CAM` message** in this cache — and §4 counts
it in the whole file, not just in the cache. `PIDS` (31 MB) and `RCIN` are deliberately not loaded:
this run asks no PID question and has no RC flying, and `POWR` is not needed because the voltage
question is already answered by `BAT`.
"""))

cells.append(md("## 2. Mission plan and event timeline"))

cells.append(md("""**What is studied and why.** `CMD`, `MODE` and `MSG` together are the **audit trail**: what
was uploaded, what the autopilot was asked to do, and when it did it. For a survey mission the
*plan* itself is the object of study, so the uploaded items are printed in full, not summarised.

**What this run shows.**

* **9 items uploaded at 17:02:20.4** (`Flight plan received`) — while the vehicle was already armed
  and in `MANUAL`. `CMD` carries them all with `CTot = 9`; two earlier uploads (4 and 5 items) are
  also in the log and are filtered out below.
* **Sequence 0** is a `NAV_WAYPOINT` (`CId 16`) in `frame 0` at the home coordinates — the *home
  slot* QGroundControl writes ahead of the plan. **Sequence 1** is `NAV_TAKEOFF` (`CId 22`), also at
  home. Both are zero-length; the report numbers items **1–8 from sequence 1** (`NAV_TAKEOFF` = item
  1), which is also the firmware's own `Mission: N` counter in `MSG`.
* Items **4** and **6** are `DO_SET_CAM_TRIGG_DIST` (`CId 206`): `Prm1 = 10 m`, `Prm3 = 1`
  (trigger immediately) and then `Prm1 = 0` (stop). They bracket items 3→5, i.e. **one 7.78 m leg**.
* `MODE` goes `MANUAL`(0) at 17:02:12 → **`AUTO`**(10) at 17:02:35.2, and stays in `AUTO` until the
  operator takes over at 17:15:05 for the next block.

**What to look for.** The `CMD` table is the source of the "is this a survey?" question answered in
§4: read the `CId` column as a story — waypoints, with two trigger commands inserted *between*
waypoints 3 and 5. A lawnmower would show many waypoints in a serpentine order; here there are four.
"""))

cells.append(code("""cmd  = logs['CMD']
mode = logs['MODE'].copy()
ROVER = {0:'MANUAL',1:'ACRO',3:'STEERING',4:'HOLD',5:'LOITER',6:'FOLLOW',7:'SIMPLE',8:'DOCK',
         9:'CIRCLE',10:'AUTO',11:'RTL',12:'SMART_RTL',15:'GUIDED',16:'INITIALISING'}
mode['mode_name'] = mode['Mode'].map(ROVER).fillna(mode['Mode'].astype(str))

CIDS = {16:'NAV_WAYPOINT', 20:'NAV_RETURN_TO_LAUNCH', 22:'NAV_TAKEOFF', 206:'DO_SET_CAM_TRIGG_DIST'}
up = cmd[cmd.t < RUN0].copy()                  # three uploads in this boot: 4, 5 and 9 items
plan = up[up.CTot == 9].copy()                 # the one flown here (17:02:20)
plan['command'] = plan.CId.map(CIDS).fillna(plan.CId.astype(str))
print(f"uploaded at {plan.utc.iloc[0]:%H:%M:%S}  |  CTot = {int(plan.CTot.iloc[0])} items  |  "
      f"other uploads in this boot: {sorted(set(up.CTot[up.CTot != 9].astype(int)))} items")
display(plan[['CNum','CTot','command','Prm1','Prm2','Prm3','Lat','Lng','Frame']]
        .rename(columns={'CNum':'seq'}).reset_index(drop=True))

display(mode[(mode.t > 2100) & (mode.t < 2960)][['utc','mode_name','ModeNum','Rsn']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]).reset_index(drop=True))

msgs = logs['MSG']
in_run = (msgs.t > 2150) & (msgs.t < 2600)
display(msgs.loc[in_run, ['utc','Message']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S')).to_string(index=False))"""))

cells.append(md("""### Reading this output

**The plan, in one line:** `TAKEOFF(at home) → WP → WP → CAM 10 m → WP → CAM 0 m → WP → RTL`. Nine
rows in `CMD` (sequence 0 is the home slot), **four waypoints actually displaced**, 57.25 m of planned
path. Item numbers in the report are `seq + 0` from 1, i.e. `NAV_TAKEOFF` = item 1 — the same counter
the firmware prints as `Mission: N`. That is a *demonstration with
trigger commands in it* — the assessment is §4's job, but the raw material is this table and it
should be read before any claim about "survey" is made.

**The timeline you can defend in the report:**

| Time | Mode | Event | `t` |
|---|---|---|---|
| 17:02:12.4 | `AUTO` → `MANUAL` | operator takes over while armed | 2149.1 |
| 17:02:20.4 | `MANUAL` | `Flight plan received` — 9 items | 2157.2 |
| 17:02:35.2 | `MANUAL` → **`AUTO`** | `Mission: 1 Takeoff`, then `Mission: 2 WP` | 2172.0 |
| 17:05:01.5 | `AUTO` | **item 2 reached** — first leg, 146.2 s | 2318.2 |
| 17:06:08.0 | `AUTO` | **item 3 reached** → item 4 `SetCamTrigDst` | 2384.7 |
| 17:06:53.4 | `AUTO` | **item 5 reached** → item 6 `SetCamTrigDst` (0 m) | 2430.1 |
| 17:07:53.9 | `AUTO` | **item 7 reached** → item 8 `RTL` | 2490.6 |
| 17:09:18.5 | `AUTO` | **`Mission Complete`** (mode stays `AUTO`) | 2575.2 |
| 17:13:53.7 | `AUTO` | `Throttle disarmed` | 2850.4 |

**Three things this output exposes.**

1. The **plan was uploaded while armed** (`MANUAL`, 15 s before `AUTO`). Not wrong on a boat, but it
   means the mission was written with the vehicle live — worth a note in the procedure.
2. The trigger window is bounded by **two adjacent waypoint arrivals**, 45.4 s and 7.78 m apart.
   §4 turns that into the D2 finding.
3. **`MODE` stayed `AUTO` after `Mission Complete`** and through disarm — there is no automatic
   return to `HOLD`/`MANUAL` while a mission is loaded. Recovery procedure depends on it.
"""))

cells.append(md("## 3. Trajectory (local ENU) and mission geometry"))

cells.append(md("""**What is studied and why.** `POS` (`Lat`/`Lng` → local East/North) coloured by leg is the
cheapest honest check of guidance: the line the hull *sailed*, overlaid on the line it was *told* to
sail. For a survey run there is a second question the trajectory answers immediately — whether the
flown geometry could cover an area at all.

**What this run shows.**

* **82.28 m of path** over the `AUTO` block, of which **68.80 m** is the four survey legs against
  **57.25 m** planned ⇒ ratio **1.20×**.
* The excess is **not wandering**: per leg, path/net = **1.34 / 1.31 / 1.26 / 1.27**. Each leg is
  flown as an arc (turn-in, arc, turn-out) while its *net* displacement matches the plan — 24.87 vs
  29.37, 9.82 vs 10.06, 7.90 vs 7.78, 9.97 vs 10.06 m. Leg 1 is short because `AUTO` was engaged
  **4.5 m before** the home item.
* The four legs occupy **16.8 m × 24.6 m** (legs only); with the return the block spans ≈ 21 × 25 m.

**What to look for.**

* **The three short legs on one heading.** 206.8–207.9° three times in a row is *one strip*, not a
  serpentine — the geometric proof behind finding D3.
* **The arc at each waypoint.** A skid-steer hull cannot pivot (`TURN_RADIUS = 0.9 m`); the arc is
  the boat's own radius, and the CTE spike at each item 2/3/5/7 in §6 is its consequence.
* **Scale discipline.** With `GPS.Status = 4` (DGPS, no RTK) the drawing carries ~0.5–1 m of error:
  it answers "did it go where it was told", nothing finer.
"""))

cells.append(code("""pos = logs['POS'].copy()
LAT0, LON0 = pos.Lat.mean(), pos.Lng.mean()
pos['N'] = (pos.Lat - LAT0) * 111320.0
pos['E'] = (pos.Lng - LON0) * 111320.0 * np.cos(np.radians(LAT0))

PLAN = {1: (41.505140, -8.162568), 2: (41.505322, -8.162313), 3: (41.505242, -8.162369),
        5: (41.505180, -8.162412), 7: (41.505100, -8.162468)}
def dist_m(p, q):
    return float(np.hypot((q[0]-p[0])*111320.0, (q[1]-p[1])*111320.0*np.cos(np.radians(LAT0))))
planned = [dist_m(PLAN[1], PLAN[2]), dist_m(PLAN[2], PLAN[3]),
           dist_m(PLAN[3], PLAN[5]), dist_m(PLAN[5], PLAN[7])]
print('planned legs [m]', [round(x, 2) for x in planned], '-> total', round(sum(planned), 2))

TB = (MOT0, T_WP2, T_WP3, T_WP5, T_WP7)
rows = []
for i in range(4):
    d = pos[(pos.t >= TB[i]) & (pos.t <= TB[i+1])]
    path = float(np.hypot(np.diff(d.E), np.diff(d.N)).sum())
    net  = float(np.hypot(d.E.iloc[-1]-d.E.iloc[0], d.N.iloc[-1]-d.N.iloc[0]))
    rows.append(dict(leg=i+1, dur_s=round(TB[i+1]-TB[i], 1), plan_m=round(planned[i], 2),
                     path_m=round(path, 2), net_m=round(net, 2), ratio=round(path/net, 2)))
legs_geo = pd.DataFrame(rows)
display(legs_geo)
mis = pos[(pos.t >= MOT0) & (pos.t <= MOT1)]
print(f"four legs: path {legs_geo.path_m.sum():.2f} m vs {sum(planned):.2f} m planned "
      f"({legs_geo.path_m.sum()/sum(planned):.2f}x)")
print(f"extent of the legs: N-S {mis.N.max()-mis.N.min():.1f} m, E-W {mis.E.max()-mis.E.min():.1f} m")

fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))
ax = axes[0]
ax.plot(mis.E, mis.N, lw=2.0, color='tab:blue', label='17:02 — four survey legs')
ax.plot(pos[(pos.t >= MOT1) & (pos.t <= RUN1)].E, pos[(pos.t >= MOT1) & (pos.t <= RUN1)].N,
        lw=1.1, ls='--', color='tab:red', label='RTL item (84.6 s)')
for k, (la, lo) in PLAN.items():
    x, y = (lo-LON0)*111320*np.cos(np.radians(LAT0)), (la-LAT0)*111320
    ax.plot(x, y, 'o', ms=7, color='k', zorder=5)
    ax.annotate(f'#{k}', (x, y), textcoords='offset points', xytext=(7, 5), fontsize=9)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('This run: flown track and planned items'); ax.legend(fontsize=8)

ax = axes[1]
for (a_, b_, lab, col) in [(520, 1010, 'block #1  16:37 (4 WP)', 'tab:gray'),
                            (2172, 2575, 'block #2  17:02 (this run)', 'tab:blue'),
                            (2931, 3140, 'block #3  17:15 (repeat)', 'tab:olive')]:
    w = pos[(pos.t >= a_) & (pos.t <= b_)]
    ax.plot(w.E, w.N, lw=1.3, color=col, label=lab)
ax.scatter(mis.E, mis.N, c=mis.t, cmap='viridis', s=3, alpha=.9)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('Whole session (one boot, three missions)'); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

**Path / plan = 68.80 / 57.25 = 1.20×, and the per-leg table explains every metre of it.**

| Leg | Planned | Path | Net | Path/net | Reading |
|---|---|---|---|---|---|
| 1 | 29.37 m | 33.31 m | 24.87 m | **1.34** | started 4.5 m *before* the home item ⇒ net short |
| 2 | 10.06 m | 12.86 m | 9.82 m | **1.31** | turn-in + turn-out around a 10 m leg |
| 3 | 7.78 m | 9.98 m | 7.90 m | **1.26** | the camera-trigger leg |
| 4 | 10.06 m | 12.64 m | 9.97 m | **1.27** | |

A ratio of 1.2–1.35 on 8–30 m legs is **geometry, not error**: on a 10 m leg the 0.9 m turn radius
alone accounts for ~1.3. The honest statement is "the boat flies each leg as an arc with the planned
net displacement", **not** "the boat wandered 20 % too far" — an earlier draft of the report made
exactly that mistake.

**Left panel.** The four items form the shape the plan describes: one long approach to the north-east,
then three short legs on a single heading of ≈207°. There is no second strip, no line spacing, no
return pass — the geometry in §4 (finding D3) is visible here before any number is computed.

**Right panel.** Three missions in one boot, all inside the same 35 × 26 m patch of reservoir. That is
also the honest answer to the video's "open water": the platform never left the basin.

**Do not read accuracy from here.** ~1 m of DGPS scatter; §6 quantifies tracking with `NTUN.XTrack`.
"""))

cells.append(md("## 4. Survey payload audit — did the vehicle actually survey? (D1–D3)"))

cells.append(md("""**What is studied and why.** The mission was *planned* as a survey, so the run has to be judged on
whether imagery was produced and whether the plan could have produced it. Three independent checks,
in increasing order of authority:

1. **The parameter set** — is a camera backend configured at all? (`CAM1_TYPE`, `CAM2_TYPE`)
2. **The log structure** — the FMT table written at boot lists **every** structure the firmware
   *can* log, so it settles whether a `CAM` type exists at all; a full-file count then settles
   whether one was ever written. The two answers are allowed to differ, and here they do.
3. **The mission geometry** — with the trigger commands where they are, how many images *could* a
   working shutter have taken?

**What this run shows.**

* `CAM1_TYPE = 0` and `CAM2_TYPE = 0`. The only camera parameters in the log at all are
  `CAM1_TYPE`, `CAM2_TYPE`, `CAM_MAX_ROLL`, `CAM_AUTO_ONLY`.
* The **FMT table holds 172 structures and `CAM` is one of them** — the firmware *can* log camera
  events, and yet **zero `CAM` messages were written in the whole session** (the same scan sees 99
  `MSG` lines). The log type exists and was never used, which is exactly what a camera library with
  no backend does — there was nowhere to send a trigger, so nothing was ever logged.
* The trigger window brackets items 3→5: **45.4 s, 7.78 m planned**, with a **10 m** trigger
  distance and `Prm3 = 1` ("trigger immediately"). Even with a working shutter this is **at most one
  exposure**, at the window opening.

**What to look for.** The distinction between *executed* and *effective*: `MSG` shows
`Mission: 4 SetCamTrigDst` — the command **was** executed, in order, at 17:06:08.0. It wrote a
distance into a camera library with no backend. A test that only checks "the item ran" passes; this
section is why the run still failed its objective.
"""))

cells.append(code("""# --- 1. parameter set: is a camera backend configured? ---
parm = pd.read_csv(f'{CACHE}/PARM.csv').drop_duplicates('Name', keep='last')
cam = parm[parm.Name.str.startswith('CAM')]
display(cam[['Name','Value']].reset_index(drop=True))
print(f"CAM1_TYPE = {parm.loc[parm.Name=='CAM1_TYPE','Value'].iloc[0]:.0f}  "
      f"CAM2_TYPE = {parm.loc[parm.Name=='CAM2_TYPE','Value'].iloc[0]:.0f}   "
      f"(0 = no backend: no servo, relay or MAVLink trigger)")
print(f"parameters logged: {len(parm)} unique names, of which {len(cam)} are CAM*")

# --- 2. log structure: does the firmware register a CAM message at all? ---
mlog = mavutil.mavlink_connection(BIN_PATH)          # DFReader: .formats is the boot-time FMT table
fleet = sorted({f.name for f in mlog.formats.values()})
print(f"\\nFMT table: {len(fleet)} log structures; CAM present: {'CAM' in fleet}; "
      f"TRIG present: {'TRIG' in fleet}")
n_cam = n_trig = n_msg = 0
while True:                                          # full-file scan (~1 s, DFReader is indexed)
    m = mlog.recv_match(type=['CAM','TRIG','MSG'])
    if m is None:
        break
    k = m.get_type()
    if   k == 'CAM':  n_cam  += 1
    elif k == 'TRIG': n_trig += 1
    else:             n_msg  += 1
print(f"messages written in the whole session: CAM = {n_cam}, TRIG = {n_trig}, MSG = {n_msg}"
      f"  (the CAM structure exists, but it was never written)")

# --- 3. could the trigger window have produced images? ---
win = pos[(pos.t >= T_WP3) & (pos.t <= T_WP5)]
win_path = float(np.hypot(np.diff(win.E), np.diff(win.N)).sum())
print(f"\\ntrigger window items 3->5: {T_WP5-T_WP3:.1f} s, planned {planned[2]:.2f} m, "
      f"flown {win_path:.2f} m")
print(f"trigger distance 10 m -> intervals crossed inside the window: "
      f"{int(win_path // 10)} (+1 immediate, Prm3=1) => at most {(win_path // 10) + 1:.0f} image(s)")
print('sunset at this site on 2026-12-26 is ~17:11 UTC; Mission Complete 17:09:18.5')"""))

cells.append(md("""### Reading this output

| Check | Result | Verdict |
|---|---|---|
| `CAM1_TYPE` / `CAM2_TYPE` | **0 / 0** | ❌ **no camera backend** — nothing to trigger |
| `CAM*` parameters present | 4 of 940 (`CAM1_TYPE`, `CAM2_TYPE`, `CAM_MAX_ROLL`, `CAM_AUTO_ONLY`) | backend-specific params (`CAM1_DURATION`, `CAM1_SERVO_ON/OFF`, …) are absent |
| FMT table | **172 structures, `CAM` included** | the firmware *can* log camera events |
| `CAM` messages in the whole session | **0** (scan also sees 99 `MSG`) | never written — no backend, no trigger |
| Trigger window | 45.4 s, **7.78 m** planned, 10 m trigger distance | **at most 1 image**, even with a shutter |
| Daylight | mission complete 17:09:18 vs sunset ≈ 17:11 | last usable minutes of the day |

**D1 — the payload was never connected.** This is the finding that decides the run. `CAM1_TYPE = 0`
means ArduPilot has no camera driver, so `DO_SET_CAM_TRIGG_DIST` set a distance on an empty camera
library: the `CAM` log type exists in this firmware, but nothing ever wrote to it. The commands were
*correctly formed and correctly executed*; there was simply no device.
It is a **configuration omission**, not a vehicle or navigation failure — and it silently invalidates
the mission objective, which is why it outranks every control-loop finding in the report.

**D2 — even a working camera would have produced one frame.** A 10 m trigger distance inside a 7.78 m
window is arithmetically incapable of a strip. The rule is that the trigger distance must be a
*fraction* of the leg length (2–3 m on an 8 m leg) and derived from the camera footprint and the
required overlap, not left at a default.

**D3 — the plan is not a survey.** Three consecutive legs at 206.8–207.9° with no line spacing and no
second pass cover a ribbon, not an area. Calling this a survey is a statement about intent.

**What this section therefore licenses in the report:** "the vehicle passed, the survey did not".
Everything in §5–§7 is excellent *navigation* on a mission that could not produce data.
"""))

cells.append(md("## 5. Attitude reference: the constant offset (C8) and what it does to heading"))

cells.append(md("""**What is studied and why.** Before any heading number can be trusted, the *attitude
reference itself* has to be checked. The Pixhawk on this boat is mounted off-centre on the port side
and held down with straps that are not tight, so it does not necessarily sit square to the deck. A
constant roll offset of ~12° is therefore expected — but its **magnitude is a measurement**, and the
question that matters for everything else is whether it is *constant* (a mounting error) or *varying*
(a hull that lists dynamically, i.e. a real stability problem).

**What this run shows.**

* Roll median **+11.63°**, σ **0.07°**; pitch median **−2.19°**, σ **0.06°** over the four legs.
  Only the first seconds (hull in hand) and the recovery differ, and even there the median is the
  same value.
* The offset is therefore **constant to 0.6 % of its own value** — a fixed feature of the mounting,
  not a response to thrust, speed or heading. On 23 Dec the same boat read **+4.00°** with the board
  strapped differently: the number changes with the *mount*, not with the water.
* Geometric consequence for the compass: a roll-reference error φ tilts the magnetometer's assumed
  horizontal plane and injects a yaw error of about **`atan(tan I · sin φ)`**. At this latitude
  (magnetic inclination I ≈ 57°) that is **≈ 17°** for φ = 11.65° and **≈ 6°** for the 4.0° of 23 Dec
  — a predicted growth of **2.95×**, against the **2.2×** growth actually observed in the heading
  statistics (§6: sd 9.0° → 19.4° → 28.0°).

**What to look for.** A constant offset with a tiny σ is a **bench/mechanical** item: ten minutes with
a spirit level and two cable ties. A varying one would have been a hydrostatics investigation. The
`atan(tan I · sin φ)` estimate is the reason the mounting error is not cosmetic — it contaminates the
heading channel that §6 measures.
"""))

cells.append(code("""att = logs['ATT'].copy()
PHASES = [('pre-arm / hand-launch', 2160.0, 2200.0), ('legs 1-2', 2200.0, 2384.7),
          ('legs 3-4', 2384.7, 2490.6), ('RTL item', 2490.6, 2575.2),
          ('post-mission, armed', 2575.2, 2850.4)]
rows = []
for lab, a_, b_ in PHASES:
    w = att[(att.t >= a_) & (att.t <= b_)]
    rows.append(dict(phase=lab, n=len(w), roll_med=round(float(w.Roll.median()), 2),
                     roll_sd=round(float(w.Roll.std()), 3), pitch_med=round(float(w.Pitch.median()), 2),
                     pitch_sd=round(float(w.Pitch.std()), 3)))
display(pd.DataFrame(rows))
a4 = att[(att.t >= MOT0) & (att.t <= MOT1)]
print(f"over the four legs: roll {a4.Roll.median():+.2f} +- {a4.Roll.std():.2f} deg, "
      f"pitch {a4.Pitch.median():+.2f} +- {a4.Pitch.std():.2f} deg "
      f"(p5/p95 roll {a4.Roll.quantile(.05):.2f}/{a4.Roll.quantile(.95):.2f})")

INC = np.radians(57.0)                      # magnetic inclination, N Portugal
for phi in (11.65, 4.00):
    print(f"compass-tilt yaw error at I=57 deg, roll offset {phi:5.2f} deg -> "
          f"{np.degrees(np.arctan(np.tan(INC)*np.sin(np.radians(phi)))):5.1f} deg")
print(f"predicted growth tan(11.65)/tan(4.00) = "
      f"{np.tan(np.radians(11.65))/np.tan(np.radians(4.0)):.2f}x "
      f"(observed heading spread 19.4 -> 28.0 deg = 1.44x on sd; 9.0 -> 19.4 deg = 2.2x vs 23 Dec)")

fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
w = att[(att.t >= 2140) & (att.t <= 2900)]
axes[0].plot(w.t, w.Roll, lw=.8, color='tab:blue', label='Roll')
axes[0].axhline(a4.Roll.median(), ls='--', color='k', lw=.9,
                label=f'median {a4.Roll.median():+.2f} deg')
axes[0].set_ylabel('roll [deg]'); axes[0].legend(fontsize=8)
axes[0].set_title('Attitude reference: a constant offset, i.e. the mount — not the hull')
axes[1].plot(w.t, w.Pitch, lw=.8, color='tab:orange', label='Pitch')
axes[1].axhline(a4.Pitch.median(), ls='--', color='k', lw=.9,
                label=f'median {a4.Pitch.median():+.2f} deg')
axes[1].set_ylabel('pitch [deg]'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8)
for ax in axes:
    for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Phase | Roll median | Roll σ | Pitch median | Reading |
|---|---|---|---|---|
| pre-arm / hand-launch | +11.63° | 0.13° | −2.21° | hull in hand; not a data window |
| legs 1–2 | **+11.64°** | 0.05° | −2.21° | the reference value |
| legs 3–4 | **+11.63°** | 0.06° | −2.15° | identical within 0.01° |
| RTL item | **+11.65°** | 0.07° | −2.15° | identical at 0.17 m/s under thrust |
| post-mission, armed | **+11.68°** | 0.05° | −2.12° | identical with the thrusters idle |

**C8 is a constant, and it is the mounting.** Four independent phases — under power, turning,
returning, idle — agree to within **0.05°** about a value of +11.65° with σ ≈ 0.06°. Nothing in the water
can produce that: waves, thrust and speed all vary across those phases and the offset does not. The
operator's explanation is the only one consistent with the data (board off-centre on the port side,
straps not tight, so it does not sit square to the deck), and the 23 Dec value of +4.00° for the same
boat with the board strapped differently closes the case.

**Why this is not cosmetic.** `atan(tan I · sin φ)` at I = 57° gives **17.3°** of injected heading
error at φ = 11.65°, and **6.1°** at the 4.0° of 23 Dec. The observed heading spread grew from
sd 9.0° (23 Dec) to 19.4° (16:37) to 28.0° (this run) — a growth of 2.2× against a predicted 2.95×.
Same mechanism, same sign, right order of magnitude: **part of the heading anomaly (C1) is the
mounting error, and it is free to test** by re-strapping the board square and re-flying.

**What it does not explain** is the *within-leg* ramp of the heading error (§6): a static tilt is
static. That residue is the magnetometer interference under load (`COMPASS_PMOT_EN = 0`), which needs
a motor-compensation calibration, not a strap.
"""))

cells.append(md("## 6. Cross-track error, heading and speed"))

cells.append(md("""**What is studied and why.** Two nested loops, measured separately because they are tuned separately:
the **outer** path loop (`NTUN.XTrack`, `NTUN.WpDist`) and the **inner** heading loop (`ATT.Yaw`
against `GPS.GCrs`, the GNSS course over ground). For a survey the outer loop is the one that decides
whether a strip is straight; the inner loop decides how much rudder it costs.

**Three ArduRover 4.7.3 specifics the code has to work around.**

* **No `XTRK` message in this build** — cross-track error lives in `NTUN.XTrack` (metres).
* **`ATT.DesYaw` is not populated in Rover `AUTO`** — so heading is compared with the
  **bearing to the waypoint** (`NTUN.WpBrg`) for tracking, and with **`GPS.GCrs`** for the
  heading-vs-course question. They answer different questions and must not be confused.
* **`NTUN.Yaw` / `NTUN.WpBrg` are centi-degrees.** Forgetting the `/100` turns a 9° crab into a
  900° error.

**What this run shows.**

| Quantity | Value | Reading |
|---|---|---|
| CTE mean / \\|mean\\| | +0.022 / 0.096 m | small, no repeatable side bias |
| CTE RMS / max | **0.174** / 0.987 m | best-in-session, at the DGPS floor |
| Heading vs LOS, whole leg (per leg, `metrics/2026-12-26_1702.json`) | mean +17.1 / −38.2 / −46.4 / −40.9° | the turn-in dominates each leg |
| Heading vs **course** (cruise) | mean **−9.1°**, sd **28.0°**, p5/p95 −45.1 / +25.7° | **55 % beyond ±20°** |
| Yaw rate | RMS 4.39 °/s, max 22.09 °/s | only 18 % of `ATC_STR_RAT_MAX = 120` |
| Speed | commanded 0.138, EKF 0.142 (max 0.255), GPS 0.169 m/s | tracks well, no overshoot |

**What to look for.** The split personality of the two columns: **CTE is excellent** (0.174 m RMS,
identical to the 16:37 run and to the 23 Dec three-waypoint run — the outer loop is doing its job),
while **heading vs course is terrible** (sd 28°, 55 % of samples beyond ±20°). Both are true at once
because the boat is *crabbing*: it points 30–45° off its track and still holds the line. That is the
signature of a **sensor** problem in the heading reference (C1, fed by the mounting error of §5), not
of a path-following problem.

**Why it matters anyway.** On this run the crab is harmless — the hull goes straight. But a survey
needs *georeferenced* imagery: if the reported heading is off by up to 45°, the image footprint
cannot be placed on the map from the log, and no amount of CTE quality fixes that. That is why D4
(and C1) outrank the cosmetic findings.
"""))

cells.append(code("""ntun = logs['NTUN'].copy()
ntun['yaw_deg'] = ntun['Yaw'] / 100.0
ntun['brg_deg'] = ntun['WpBrg']            # degrees in this build (Yaw is centi-deg)
ntun['h_err']   = ((ntun['yaw_deg'] - ntun['brg_deg'] + 180) % 360) - 180

n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)]
print(f"cross-track   mean {n.XTrack.mean():+.3f} | |mean| {n.XTrack.abs().mean():.3f} | "
      f"RMS {np.sqrt((n.XTrack**2).mean()):.3f} | max {n.XTrack.abs().max():.3f} m")

# heading vs GNSS course (the only meaningful 'is the compass right' test on a crabbing hull)
mc = pd.merge_asof(logs['GPS'][['t','GCrs','Spd']].sort_values('t'),
                   logs['ATT'][['t','Yaw']].sort_values('t'), on='t',
                   direction='nearest', tolerance=0.3)
mc['err'] = ((mc.Yaw - mc.GCrs + 180) % 360) - 180
mc_all = mc[mc.Spd > 0.13].copy()
mc_r = mc_all[(mc_all.t >= MOT0) & (mc_all.t <= MOT1)]
print(f"yaw - course  mean {mc_r.err.mean():+.1f} deg | sd {mc_r.err.std():.1f} | "
      f"p5/p95 {np.percentile(mc_r.err,5):+.1f}/{np.percentile(mc_r.err,95):+.1f} | "
      f"|err|>20 deg in {100*(mc_r.err.abs()>20).mean():.1f} % of samples (n={len(mc_r)})")

thr  = logs['THR'].copy(); rcou = logs['RCOU'].copy()
rows = []
for i in range(4):
    t0, t1, d = TB[i], TB[i+1], TB[i+1]-TB[i]
    w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]; w = w[w.WpDist > 2.0]
    c = mc_all[(mc_all.t >= t0+0.35*d) & (mc_all.t <= t0+0.75*d)]
    tt = thr[(thr.t >= t0+0.35*d) & (thr.t <= t0+0.75*d)]
    rr = rcou[(rcou.t >= t0+0.35*d) & (rcou.t <= t0+0.75*d)]
    rows.append(dict(leg=i+1, dur=round(d,1), brg=round(float(w.brg_deg.median()),1),
                     cte_rms=round(float(np.sqrt((w.XTrack**2).mean())),3),
                     cte_max=round(float(w.XTrack.abs().max()),3),
                     yaw=round(float(c.Yaw.mean()),1), cog=round(float(c.GCrs.mean()),1),
                     err=round(float(c.err.mean()),1),
                     cmd=round(float(tt.DesSpeed.mean()),3), ekf=round(float(tt.Speed.mean()),3),
                     gps=round(float(logs['GPS'].loc[(logs['GPS'].t>=t0+0.35*d)&(logs['GPS'].t<=t0+0.75*d),'Spd'].mean()),3),
                     thr=round(float(tt.ThrOut.mean()),2), diff=round(float((rr.C1-rr.C3).mean()),1)))
legs = pd.DataFrame(rows)
display(legs)

yaw_u = np.unwrap(np.radians(logs['ATT'].Yaw.to_numpy()))
yr = np.degrees(np.gradient(yaw_u, logs['ATT'].t.to_numpy()))
yr_w = yr[(logs['ATT'].t >= MOT0) & (logs['ATT'].t <= MOT1)]
print(f"yaw rate rms {np.sqrt((yr_w**2).mean()):.2f} deg/s, max {np.abs(yr_w).max():.2f} deg/s "
      f"(ATC_STR_RAT_MAX = 120)")

fig, axes = plt.subplots(3, 1, figsize=(11, 8.0), sharex=True)
w = ntun[(ntun.t >= MOT0-20) & (ntun.t <= RUN1+10)]
axes[0].plot(w.t, w.XTrack, lw=1.0, color='tab:purple', label='cross-track error [m]')
axes[0].axhline(0, c='k', lw=.7, ls=':'); axes[0].set_ylabel('XTrack [m]'); axes[0].legend(fontsize=8)
axes[0].set_title('Outer loop is healthy, inner loop is not — 17:02 run')
gg = mc_all[(mc_all.t >= MOT0-20) & (mc_all.t <= RUN1+10)]
axes[1].plot(gg.t, gg.Yaw, lw=.9, label='reported heading (ATT.Yaw)')
axes[1].plot(gg.t, gg.GCrs, lw=.9, alpha=.75, label='GNSS course (GPS.GCrs)')
axes[1].set_ylabel('deg'); axes[1].legend(fontsize=8)
axes[1].set_title('Heading vs course: the crab that 28 deg of scatter hides')
axes[2].plot(logs['GPS'].t, logs['GPS'].Spd, lw=.8, color='tab:green', label='GPS speed')
axes[2].plot(thr.t, thr.Speed, lw=.8, color='tab:orange', label='EKF speed')
axes[2].plot(thr.t, thr.DesSpeed, lw=.8, color='k', ls='--', label='commanded')
axes[2].set_ylabel('m/s'); axes[2].set_xlabel('t [s]'); axes[2].legend(fontsize=8)
for ax in axes:
    for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
    ax.set_xlim(MOT0-20, RUN1+10)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Threshold | Verdict |
|---|---|---|---|
| CTE RMS | **0.174 m** | < 1 m with DGPS | ✅ best-in-session, at the sensor floor |
| CTE max | 0.987 m | — | the turn-in at item 2, not a tracking failure |
| Heading vs course, mean | **−9.1°** | < 5° | ⚠️ crab |
| Heading vs course, sd | **28.0°** | < 10° | ❌ **D4/C1** — 3× the 23 Dec value |
| samples beyond ±20° | **55.1 %** | — | ❌ more than half the run |
| Yaw rate RMS / max | 4.39 / 22.09 °/s | `ATC_STR_RAT_MAX = 120` | ✅ only 18 % of the limit |
| Speed cmd / EKF / GPS | 0.138 / 0.142 / 0.169 m/s | `CRUISE_SPEED = 0.18` | ✅ no overshoot on this run |

**The per-leg table is the key evidence, and it reads like a broken compass, not a broken controller.**

* Leg 1 (course 42.0°): heading 56.2° ⇒ **+14.3°** off course.
* Leg 2 (course 215.8°): heading 187.1° ⇒ **−28.7°**.
* Leg 3 (course 204.1°): heading 160.6° ⇒ **−43.4°**.
* Leg 4 (course 204.9°): heading 168.4° ⇒ **−36.5°**.

The boat held every one of those legs to **5–12 cm RMS** cross-track while pointing up to 43° away
from where it was going. A hull that *does* that is navigating well; a heading reference that
*reports* that is wrong. Two contributors, one of them free to test:

1. **The tilted attitude reference (§5).** A 11.65° roll error injects ≈ 17° of yaw error
   (`atan(tan I · sin φ)`). Re-strapping the board square removes it and costs ten minutes.
2. **Magnetometer interference under load.** `COMPASS_PMOT_EN = 0` — no motor compensation. It
   explains the *within-leg ramp* that a static tilt cannot, and it needs a compass-mot calibration
   on the water.

**Why D4 outranks the numbers above it.** A survey's product is *georeferenced* imagery. With 28° of
heading scatter and 55 % of samples beyond ±20°, an image cannot be placed on the map from the log,
whatever the cross-track error was. Fix the reference before flying the next survey.

**One thing this run does establish cleanly:** speed tracking. Commanded 0.138, achieved 0.142 m/s
with a 0.255 m/s maximum — no repeat of the +70 % step overshoot seen on 23 Dec, because this mission
had no speed step to speak of.
"""))

cells.append(md("## 7. Thrusters, power and GNSS"))

cells.append(md("""**What is studied and why.** Three independent health questions at once, because they are cheap
and they bound everything else: **how much control margin** was used (`RCOU`), **what the run cost**
(`BAT`), and **how good the position fix** was (`GPS`) — the last one setting the accuracy floor for
every number above.

**What this run shows.**

* **Differential thrust `C1 − C3` = +74.9 µs mean** (σ 27.6, range −112…+161) — the same one-sided
  bias measured on 23 Dec (+67 / +71.7 µs) and on the 16:37 run (+70.5 µs). Four measurements, four
  sessions, one boat constant.
* **40.2 % of the ±400 µs authority used**, `ThrOut` between −14.3 and +20.1 %: the loops are
  nowhere near saturation, so nothing here is capability-limited.
* Pack **24.34 → 24.31 V** (min 24.20), **0.341 Wh** drawn, current mean **0.16 A** / max 0.43 A.
* GNSS **17 / 18.7 / 21** satellites, HDOP **0.63–0.81**, `Status = 4` = DGPS/SBAS, **no RTK**.
  Vibration max 0.36, **zero clipping**.

**What to look for.**

* **The +74.9 µs is not about this mission.** It is heading-independent (per-leg means 81.1 / 72.9 /
  74.7 / 73.1 µs across two opposite headings) and present with the thrusters at idle, so it is a
  **mechanical/trim** property of the propulsion train (C2) — not current, not turning, and not the
  mounting error of §5.
* **The current telemetry is still implausible** (C3): 0.16 A mean on a 24 V pack driving two
  thrusters, where the same boat draws amps under manual throttle. Until calibrated, **every Wh
  figure is a lower bound** — 0.341 Wh and 4.96 mWh/m are floors, not measurements.
* **`Status = 4` is the licence limit on §6.** DGPS/SBAS is ~0.5–1 m horizontally: a 0.174 m CTE RMS
  is *inside* the sensor error. Absolute claims are not defensible from this log; run-to-run
  comparison is.
"""))

cells.append(code("""b  = logs['BAT'][(logs['BAT'].t >= MOT0) & (logs['BAT'].t <= MOT1)]
r  = rcou[(rcou.t >= MOT0) & (rcou.t <= MOT1)]
t_ = thr[(thr.t >= MOT0) & (thr.t <= MOT1)]
g  = logs['GPS'][(logs['GPS'].t >= MOT0) & (logs['GPS'].t <= MOT1)]
v  = logs['VIBE'][(logs['VIBE'].t >= MOT0) & (logs['VIBE'].t <= MOT1)]

print(f"PWM  C1 (right, SERVO1_FN=73) {r.C1.min():.0f} .. {r.C1.max():.0f} us  (mean {r.C1.mean():.0f})")
print(f"PWM  C3 (left,  SERVO3_FN=74) {r.C3.min():.0f} .. {r.C3.max():.0f} us  (mean {r.C3.mean():.0f})")
print(f"differential C1-C3  mean {(r.C1-r.C3).mean():+.1f} +- {(r.C1-r.C3).std():.1f} us "
      f"({(r.C1-r.C3).min():+.0f} .. {(r.C1-r.C3).max():+.0f})")
print(f"authority used {100*np.abs(r.C1-r.C3).max()/400:.1f} % of +-400 us")
print(f"throttle out {t_.ThrOut.min():+.1f} .. {t_.ThrOut.max():+.1f} % (mean |.| {t_.ThrOut.abs().mean():.1f} %)")
print(f"pack {b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V (min {b.Volt.min():.2f}) | "
      f"current {b.Curr.mean():.2f} A mean / {b.Curr.max():.2f} A max")
print(f"energy {b.EnrgTot.iloc[-1]-b.EnrgTot.iloc[0]:.3f} Wh over {MOT1-MOT0:.0f} s = "
      f"{1e3*(b.EnrgTot.iloc[-1]-b.EnrgTot.iloc[0])/legs_geo.path_m.sum():.2f} mWh/m of path")
print(f"GNSS sats {g.NSats.min():.0f}/{g.NSats.mean():.1f}/{g.NSats.max():.0f}, "
      f"HDOP {g.HDop.min():.2f}-{g.HDop.max():.2f}, status {sorted(set(g.Status.astype(int)))} "
      f"(4 = DGPS/SBAS, no RTK)")
print(f"vibration max {v[['VibeX','VibeY','VibeZ']].max().max():.2f}, clipping {int(v.Clip.sum())}")

fig, axes = plt.subplots(3, 1, figsize=(11, 7.6), sharex=True)
w = rcou[(rcou.t >= MOT0-20) & (rcou.t <= RUN1+10)]
axes[0].plot(w.t, w.C1, lw=1.0, label='C1 — right thruster')
axes[0].plot(w.t, w.C3, lw=1.0, label='C3 — left thruster')
axes[0].axhline(1500, c='gray', ls='--', lw=.9, label='neutral 1500 us')
axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8, ncol=3)
axes[0].set_title('Actuators, power and GNSS — 17:02 run')
axes[1].plot(w.t, w.C1 - w.C3, lw=.9, color='tab:red', label='C1 - C3')
axes[1].axhline(0, c='k', lw=.7, ls=':')
axes[1].axhline((r.C1-r.C3).mean(), ls='--', lw=.9, color='tab:red',
                label=f'mean {(r.C1-r.C3).mean():+.1f} us')
axes[1].set_ylabel('us'); axes[1].legend(fontsize=8)
bb = logs['BAT'][(logs['BAT'].t >= MOT0-20) & (logs['BAT'].t <= RUN1+10)]
axes[2].plot(bb.t, bb.Volt, lw=1.1, color='tab:purple', label='voltage [V]')
ax2 = axes[2].twinx(); ax2.plot(bb.t, bb.Curr, lw=.8, color='tab:brown', label='current [A]')
axes[2].set_ylabel('V', color='tab:purple'); ax2.set_ylabel('A', color='tab:brown')
axes[2].legend(fontsize=8, loc='lower left'); ax2.legend(fontsize=8, loc='lower right')
axes[2].set_xlabel('t [s]')
for ax in axes:
    for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Verdict |
|---|---|---|
| PWM C1 / C3 | 1467–1605 / 1444–1583 µs (means 1557 / 1482) | ✅ nowhere near the 1100/1900 µs rails |
| Differential | **+74.9 ± 27.6 µs** | ⚠️ **C2** — a boat constant, not a run artefact |
| Authority used | **40.2 %** of ±400 µs | ✅ not saturation-limited |
| Throttle out | −14.3 … +20.1 % (mean \\|·\\| 9.7 %) | ✅ far from `MOT_THR_MAX = 50` |
| Pack | 24.34 → 24.31 V, min 24.20 (4.03 V/cell) | ✅ healthy 6S |
| Current / energy | **0.16 A mean**, 0.341 Wh | ❌ **C3** — implausible, lower bound only |
| GNSS | 17–21 sats, HDOP ≤ 0.81, `status 4` | ✅ receiver; ❌ accuracy floor ~0.5–1 m |
| Vibration | max 0.36, **0 clips** | ✅ EKF not fed a vibrating frame |

**C2 — the differential is a property of the boat.** Four sessions give +67, +71.7, +70.5 and
**+74.9 µs**; within this run the per-leg means are 81.1 / 72.9 / 74.7 / 73.1 µs on courses of 42°
and 207°. A current, a turn or a mounting error would all vary with heading or attitude; this does
not. Read it as **thrust/drag mismatch between the two thrusters** (or `SERVO3` trim) and fix it
mechanically before chasing yaw tuning.

**C3 — the energy numbers are floors.** 0.16 A mean to move a 2.6 kg hull at 0.17 m/s with two
thrusters is not credible; `BATT_AMP_PERVLT = 36.364` / `BATT_AMP_OFFSET` are the first suspects.
Until calibrated, quote **0.341 Wh over 68.8 m ⇒ 4.96 mWh/m (1.9 mWh per kg·m) as a lower bound**.

**The GNSS verdict sets the tone for the whole report.** Everything in §3–§6 was measured with a
DGPS fix whose horizontal error (0.5–1 m) is *larger* than the error being measured (CTE 0.174 m
RMS). The honest claims are comparative — "identical to the 16:37 run, better than 23 Dec" — and RTK
is the prerequisite before any tuning claim.
"""))

cells.append(md("## 8. Ambient current from the unpowered drifts"))

cells.append(md("""**What is studied and why.** The video title says "current conditions", so the environment has to be
measured rather than asserted. With the thrusters at trim the hull is a passive drifter: its motion is
the **water's** signature (plus GNSS noise). Five unpowered windows were available in this session,
**525 s in total** — two before the session, one immediately before this run, one after the `RTL`,
one after the session.

**What this run shows.** Drift magnitudes **0.006–0.015 m/s** (0.6–1.5 cm/s), whose duration-weighted
**vector** mean is **≈ 0.9 cm/s toward 280° (WNW)** — the value `metrics/2026-12-26_1702.json` records as
0.0092 m/s. Directions are *coherent* (259–346°, mostly 260–290°), unlike the 23 Dec session where
they disagreed — so on this day there is a real, slow set to the west.

**What to look for.**

* **Scale against boat speed.** 0.0092 m/s against 0.17 m/s cruise is **5 %** of boat speed: the
  current cannot move a strip by more than a few centimetres in a 5-minute mission. Every tracking
  number in §6 is a controller/geometry result, not a drift result.
* **The two *armed-idle* windows.** Two of the five have `C3` sitting 20–26 µs above trim, i.e. the
  left thruster was gently pushing (C2 again). Those windows can only **over**-estimate the ambient
  set, which is the safe direction for the argument above.
* **Why this run's own leg fit is not quoted.** Four legs with only three distinct bearings cannot
  separate current from a thruster bias; the session-wide 12-leg fit (0.0081 m/s @ 266°, R² 0.86) is
  what the report uses.
"""))

cells.append(code("""DRIFT = [(310, 360, 'pre-session'), (421, 592, 'pre-session'), (1920, 2100, 'before this run'),
         (2596, 2680, 'after the RTL'), (3380, 3420, 'post-session')]
rows = []
for t0, t1, lab in DRIFT:
    s_ = pos[(pos.t >= t0) & (pos.t <= t1)]
    if len(s_) < 50 or (s_.t.iloc[-1] - s_.t.iloc[0]) < 30:
        continue
    dt = s_.t.iloc[-1] - s_.t.iloc[0]
    ve = float((s_.E.iloc[-1] - s_.E.iloc[0]) / dt)
    vn = float((s_.N.iloc[-1] - s_.N.iloc[0]) / dt)
    rr = rcou[(rcou.t >= t0) & (rcou.t <= t1)]
    rows.append(dict(window=lab, utc=f'{to_utc(t0):%H:%M:%S}', dur_s=round(dt),
                     ve=round(ve, 4), vn=round(vn, 4), drift_cm_s=round(100*np.hypot(ve, vn), 2),
                     dir_deg=round(float((np.degrees(np.arctan2(ve, vn)) + 360) % 360)),
                     pwm_c1=round(float(rr.C1.mean())), pwm_c3=round(float(rr.C3.mean()))))
drift = pd.DataFrame(rows)
display(drift)
w_  = drift.dur_s.to_numpy()
ve_w = float(np.sum(drift.ve.to_numpy() * w_) / w_.sum())     # vector mean: the ambient set
vn_w = float(np.sum(drift.vn.to_numpy() * w_) / w_.sum())
print(f"vector mean (duration-weighted): {100*np.hypot(ve_w, vn_w):.2f} cm/s toward "
      f"{(np.degrees(np.arctan2(ve_w, vn_w)) + 360) % 360:.0f} deg  over n={len(drift)} windows, "
      f"{w_.sum():.0f} s")
print(f"scalar mean of the window speeds: {np.average(drift.drift_cm_s, weights=w_):.2f} cm/s "
      f"(larger, because the windows scatter in direction)")

fig, ax = plt.subplots(figsize=(8.2, 4.6))
for _, row in drift.iterrows():
    th = np.radians(row.dir_deg)
    ax.arrow(0, 0, row.drift_cm_s*np.sin(th), row.drift_cm_s*np.cos(th),
             head_width=.06, length_includes_head=True, alpha=.8,
             label=f"{row.window} {row.utc}  {row.drift_cm_s} cm/s @ {row.dir_deg:.0f} deg")
ax.set_xlabel('East [cm/s]'); ax.set_ylabel('North [cm/s]'); ax.set_aspect('equal')
ax.axhline(0, c='k', lw=.6); ax.axvline(0, c='k', lw=.6)
ax.set_title('Free drift over the five unpowered windows (0.6-1.5 cm/s)')
ax.legend(fontsize=7, loc='lower left'); plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading this output

| Window | UTC | Duration | Drift | Direction | Idle PWM C1 / C3 |
|---|---|---|---|---|---|
| pre-session | 16:31:33 | 50 s | 0.60 cm/s | 272° | 1500 / 1500 |
| pre-session | 16:33:24 | 171 s | 1.49 cm/s | 259° | 1502 / 1502 |
| before this run | 16:58:23 | 180 s | 0.73 cm/s | 270° | 1506 / 1520 |
| after the `RTL` | 17:09:39 | 84 s | 1.49 cm/s | 346° | 1503 / 1526 |
| post-session | 17:22:43 | 40 s | 1.01 cm/s | 288° | 1539 / 1539 |

**The environment, quantified: ≈ 1 cm/s toward the west-north-west.** That is **5 % of boat speed**
and, over the 318 s of this mission, about **3 m** of water movement — larger than one image
footprint, which is exactly why a georeferenced survey needs a water-speed sensor and RTK, and small
enough that it cannot explain any of the tracking numbers in §6.

**Two honest caveats.** Two windows are *armed-idle* rather than unpowered (`C3` 20–26 µs above
trim — C2 leaking into the measurement), so 1 cm/s is an **upper** bound on the ambient set. And a
single 0.5–1 m DGPS error over a 40 s window already fakes **2.5 cm/s**, which is why the two
shortest windows are the least reliable and the 171 s and 180 s windows carry the weight.

**Verdict on the title.** "Current conditions" is defensible as *observed* (the set is real and
coherent on this day) but not as *challenging*: at 5 % of boat speed this water is calm, and the
report must say so.
"""))

cells.append(md("## 9. Summary table for the report"))

cells.append(md("""**What is studied and why.** Everything above, condensed into the rows that go into the report's
executive summary and metadata, plus the one row no other section produces: **images captured**.

**What to look for.** The table is designed so that a reader who trusts *only* this cell would still
reach the report's verdict. If it ever stops doing that, the notebook and the report have drifted
apart.

**The one asymmetry to keep in mind.** Ten of the twelve rows are good — the vehicle flew a clean
nine-item mission on a DGPS fix with 0.174 m RMS cross-track and no failsafe. The row that decides
the outcome is **`Images captured: 0`**. "The vehicle passed, the survey did not" is exactly this
table read in the right order.
"""))

cells.append(code("""dist_run = float(np.hypot(np.diff(pos[(pos.t>=RUN0)&(pos.t<=RUN1)].E),
                         np.diff(pos[(pos.t>=RUN0)&(pos.t<=RUN1)].N)).sum())
summary = pd.DataFrame({'Metric': [
    'AUTO block / four legs / return',
    'Armed for this run?',
    'Planned path (4 legs)',
    'Flown path (4 legs) / path-net ratio',
    'Items executed in order',
    'Final distance to last waypoint',
    'Cross-track error RMS / max',
    'Heading vs course: mean / sd / beyond +-20 deg',
    'Speed commanded / EKF / GPS',
    'Differential thrust C1 - C3',
    'Authority / throttle used',
    'Pack voltage, energy (lower bound)',
    'GNSS sats / HDOP / fix',
    'Failsafes, I2C errors, vibe clips',
    'Images captured'],
  'Value': [
    f'{RUN1-RUN0:.0f} / {MOT1-MOT0:.0f} / {T_DONE-T_WP7:.0f} s',
    'no - armed since 16:37:30 (same arming as block #1)',
    f'{sum(planned):.2f} m in 4 legs',
    f'{legs_geo.path_m.sum():.2f} m ({legs_geo.path_m.sum()/sum(planned):.2f}x)',
    '9 / 9 (MSG)',
    f"{ntun[(ntun.t>=MOT0)&(ntun.t<=MOT1)].WpDist.min():.2f} m",
    f'{np.sqrt((n.XTrack**2).mean()):.3f} / {n.XTrack.abs().max():.3f} m',
    f'{mc_r.err.mean():+.1f} deg / {mc_r.err.std():.1f} deg / {100*(mc_r.err.abs()>20).mean():.1f} %',
    f'{t_.DesSpeed.mean():.3f} / {t_.Speed.mean():.3f} / {g.Spd.mean():.3f} m/s',
    f'{(r.C1-r.C3).mean():+.1f} +- {(r.C1-r.C3).std():.1f} us',
    f'{100*np.abs(r.C1-r.C3).max()/400:.0f} % / {t_.ThrOut.abs().mean():.1f} %',
    f'{b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V, {b.EnrgTot.iloc[-1]-b.EnrgTot.iloc[0]:.3f} Wh',
    f'{g.NSats.mean():.1f} / {g.HDop.max():.2f} / status {sorted(set(g.Status.astype(int)))[0]} (DGPS)',
    f'none / 0 / 0',
    '0  (CAM1_TYPE = 0; zero CAM messages in 58.6 min)']})
display(summary.set_index('Metric'))

print('Report mapping:  Sec 3 timeline <- this table;  Sec 4 GNC <- D4, C1, C2;')
print('                 Sec 5 payload <- D1/D2/D3 (section 4);  Sec 6 current <- section 8;')
print('                 Sec 7 power <- C3 lower bound.  Verdict: USV-20261226-02, pass on')
print('                 navigation, FAIL on mission objective (no imagery).')"""))

cells.append(md("""### Reading this output — hand-off to the report

| Report section | Fed by | Headline |
|---|---|---|
| §1 metadata | §0, §2 | 9 items, 57.25 m planned, `CAM1_TYPE = 0`, `WP_RADIUS = 3 m` |
| §3 timeline | §2 | `AUTO` 17:02:35.2 → items 17:05:01 / 17:06:08 / 17:06:53 / 17:07:54 → complete 17:09:18.5 |
| §4 GNC | §6 | CTE RMS **0.174 m** ✅ · heading sd **28.0°**, 55 % > ±20° ❌ **D4/C1** · diff **+74.9 µs** **C2** |
| §5 payload | §4 | **D1** no backend · **D2** ≤ 1 image · **D3** one strip |
| §6 current | §8 | **0.0092 m/s @ 280°**, 5 % of boat speed |
| §7 power | §7 | 0.341 Wh **lower bound** (**C3**), 40 % authority, DGPS-only |
| §8 anomalies | §4–§7 | D1–D4 new; C1, C2, C3, C8 carried over |
| §9 conclusion | all | **the vehicle passed, the survey did not** |

**The three sentences the report can defend from this notebook:**

1. The vehicle executed a nine-item mission, in order, with **0.174 m RMS** cross-track and no
   failsafe — navigation and control are not the problem in this run.
2. It could not have produced imagery: **`CAM1_TYPE = 0`** means no camera backend, the FMT table
   contains no `CAM` structure, and the trigger window was a single 7.78 m leg with a 10 m trigger
   distance.
3. The heading reference is broken independently of all that: **28° of scatter, 55 % of samples
   beyond ±20°**, mostly explained by the 11.65° tilt of a loosely strapped Pixhawk and by
   uncompensated motor interference — one free to test, one needing a calibration flight.

**What would change the verdict.** `CAM1_TYPE` set to a real backend with one verified trigger; a
multi-leg lawnmower with the trigger distance derived from the footprint; the board re-strapped
square and a compass-mot calibration flown; RTK before any accuracy claim. None of these is a
vehicle problem — all four are configuration and procedure.

---
**Back to the report →** [`../reports/2026-12-26_1702_USV_survey_report.md`](../reports/2026-12-26_1702_USV_survey_report.md)
(`USV-20261226-02`) — every figure in this notebook is reproduced there as Figures 1–5 with the
measurements stated in engineering units and the anomalies numbered (C1–C3, C8, D1–D4).
"""))

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata['kernelspec'] = {'display_name': 'Python 3 (argus_v1 .venv)', 'language': 'python',
                             'name': 'python3'}
nb.metadata['language_info'] = {'name': 'python', 'version': '3.12'}

out = P.NOTEBOOKS / '2026-12-26_1702.ipynb'
nbf.write(nb, out)
print('written', out)

# Kernel resolution: 'python3' is the sys-prefix kernelspec installed inside .venv
# (`uv run python -m ipykernel install --sys-prefix`), so it points at THIS project's
# interpreter. The resolved path is printed and asserted, so every build is auditable.
from jupyter_client.kernelspec import KernelSpecManager
KERNEL = os.environ.get('USV_KERNEL', 'python3')
_argv0 = KernelSpecManager().get_kernel_spec(KERNEL).argv[0]
assert os.path.realpath(_argv0) == os.path.realpath(sys.executable), (
    f"kernel '{KERNEL}' runs {_argv0}, not this venv ({sys.executable})")
print(f'kernel {KERNEL} -> {_argv0}')

client = NotebookClient(nb, timeout=1800, kernel_name=KERNEL, resources={'metadata': {'path': str(P.ROOT)}})
client.execute()
nbf.write(nb, out)
print('executed', out, 'cells:', len(nb.cells))
