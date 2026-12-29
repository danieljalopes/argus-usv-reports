"""Build + execute the run-specific notebook for the 23 Dec 2026 16:54 three-waypoint run.

Mirrors analysis/builders/build_2026-12-26_1702.py: same kernelspec, same assertion on it, same
"section rationale -> code -> reading the output" pattern.

Out: notebooks/2026-12-23_1654.ipynb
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

cells.append(md("""# USV Log Analysis — 23 Dec 2026, **16h54 three-waypoint mission**
### ArduPilot DataFlash (`.BIN`) + QGroundControl (`.tlog`)

Run-specific adaptation of `templates/notebook.ipynb`, pre-configured for the
**23 Dec 2026, 16:54:24 → 16:58:15 UTC** block of the 73 log — the first mission of the
campaign with **more than one leg** (home → WP1 → WP2 → WP3).

| | |
|---|---|
| **DataFlash** | `data/raw/2026-12-23/pixhawk_6c_00000073.BIN` (139.7 MB, 16:09:19 – 17:03:14) |
| **Telemetry** | `data/raw/2026-12-23/qgc_2026-12-23 16-59-55.tlog` (16:42:39 – 16:59:55) |
| **Firmware** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · Pixhawk 6C |
| **Report** | [`../reports/2026-12-23_1654_USV_3waypoint_report.md`](../reports/2026-12-23_1654_USV_3waypoint_report.md) — full field-test report (`USV-20261223-02`) |
| **Video** | “Autonomous USV – Successful Three-Waypoint Mission” — <https://www.youtube.com/watch?v=6yVbjQYW9pE> |
| **Metrics** | `metrics/2026-12-23_1654.json` (`uv run python analysis/metrics.py --run 2026-12-23_1654`) |

**Differences vs. the generic template**

* There is **no `XTRK` message** in this build — cross-track error is read from **`NTUN.XTrack`**.
* `ATT.DesYaw` is **not** populated in Rover `AUTO`, so heading error is referenced to the
  bearing-to-waypoint (`NTUN.WpBrg`). `NTUN.Yaw` is in **centi-degrees**, `NTUN.WpBrg` in degrees.
* **One boot, five mission blocks.** This `.BIN` contains the whole 23 Dec session; the block
  analysed here is **#5**. The 16:50 try-out (block #4) has its own notebook; blocks #1–#3 were
  bench/setup arming with no mission flown.
* The block has its **own arming** (16:54:24.5) — unlike the 26 Dec runs, where one 36 min arming
  carried three missions — but the arming happened with the mode still reading `AUTO`, 20 s
  before the mission was actually engaged (§2).
* The `.BIN` is parsed once and cached to CSV (`data/cache/2026-12-23/`) so cells re-run in seconds.

**How to read this notebook.** Every section opens with a short *what is studied and why* note,
filled with **this run's real numbers**: the quantity being measured, the failure mode it exposes,
and what the value we actually got means. Read the note first — it tells you which numbers carry
weight in the report and which are noise. The section that decides the verdict is §7: the mission
was executed cleanly, and everything that went wrong happened *after* `Mission Complete`.
"""))

cells.append(md("## 0. Setup and run definition"))

cells.append(md("""**What is studied and why.** This cell computes nothing: it fixes the *frame of reference*
every later number depends on.

* **Absolute time.** `TimeUS` counts from boot, so `t = 0` is a power-on event, not a wall clock.
  The anchor is recovered by a least-squares fit of the GPS week/ms fields (`GWk`/`GMS`) in the
  `GPS` messages against `t`, giving
  `UTC = 2026-12-23 00:00 + (1.000023·t + 58159.627) s` — `t = 0` at **16:09:19.6** — with a
  residual σ of **13 ms**.
* **Phase constants.** `T_ARM`, `T_AUTO`, `T_WP1`, `T_WP2`, `T_WP3` are read off the firmware's own
  `MSG` lines (`Throttle armed`, `Mission: 1 WP`, `Reached waypoint #1..#3`, `Mission Complete`) at
  2704.78 / 2724.82 / 2793.66 / 2846.26 / 2935.20. Segmenting from events, not from eyeballing a
  plot, is what makes the run window defensible.
* **Two windows, deliberately.** `RUN0..RUN1` is the **armed** window (230.4 s) — it contains the
  20 s between arming and `AUTO`, during which the vehicle sat still. `MOT0..MOT1` is the
  **mission** window (210.4 s). Every GNC and power figure below is computed in the mission window;
  quoting the armed window instead would add 20 s of zero-speed, zero-current idle to the averages
  and dilute the speed figure by 9 %.
* **Two more events, for §7.** `T_FS` / `T_FSCLR` are the radio failsafe of 16:58:40.9 and its
  clearance at 17:00:15.8 — the 95.0 s the vehicle spent in `HOLD` **after** the mission, still armed.

**What to look for.** The printed durations must come out at **230.4 s** armed and **210.4 s** of
mission. If they do not, stop and fix the constants here — every metric downstream is computed
inside these windows.
"""))

cells.append(code("""import os, sys, json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pymavlink import mavutil

plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (11, 5)
plt.rcParams['axes.titlesize'] = 12
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 50)

BIN_PATH = 'data/raw/2026-12-23/pixhawk_6c_00000073.BIN'
CACHE    = 'data/cache/2026-12-23'
MSGS     = ['POS','GPS','ATT','BAT','RCOU','NTUN','THR','MODE','MSG','VIBE','CMD','ORGN','ERR']

# --- absolute-time anchor: UTC = 2026-12-23 00:00 + (slope*t + offset) s, fit residual ~13 ms
UTC_SLOPE, UTC_OFF = 1.000023, 58159.627        # t = 0  ->  16:09:19.6
def to_utc(t):
    return pd.Timestamp('2026-12-23') + pd.to_timedelta(UTC_SLOPE * np.asarray(t) + UTC_OFF, unit='s')

# --- phase constants (boot-relative seconds), all read from MSG / MODE
T_ARM    = 2704.78      # 16:54:24.5  Throttle armed  (the arming this block is measured from)
T_AUTO   = 2724.82      # 16:54:44.5  Mission: 1 WP
T_WP1    = 2793.66      # 16:55:53.4  Reached waypoint #1
T_WP2    = 2846.26      # 16:56:46.0  Reached waypoint #2
T_WP3    = 2935.20      # 16:58:14.9  Reached #3 / Mission Complete
T_FS     = 2961.18      # 16:58:40.9  Radio Failsafe -> HOLD   (Rsn 25)
T_FSCLR  = 3056.14      # 17:00:15.8  Radio Failsafe Cleared
T_REINIT = 3061.82      # 17:00:21.5  firmware banner in HOLD
T_MAN    = 3105.76      # 17:01:05.5  HOLD -> MANUAL
RUN0, RUN1 = T_ARM, T_WP3          # 230.4 s  armed
MOT0, MOT1 = T_AUTO, T_WP3         # 210.4 s  mission

for name, tt in [('armed #2', T_ARM), ('AUTO engaged', T_AUTO), ('WP1 reached', T_WP1),
                 ('WP2 reached', T_WP2), ('WP3 / complete', T_WP3), ('radio failsafe', T_FS),
                 ('failsafe cleared', T_FSCLR), ('firmware banner', T_REINIT),
                 ('back to MANUAL', T_MAN)]:
    print(f'{name:16s} t={tt:7.2f}  {to_utc(tt):%H:%M:%S.%f}'[:-3])
print(f'armed {RUN1-RUN0:.1f} s | mission {MOT1-MOT0:.1f} s | '
      f'armed-in-AUTO after completion {T_FS-T_WP3:.1f} s | held {T_FSCLR-T_FS:.1f} s')
print('interpreter', sys.executable)"""))

cells.append(md("""### Reading this output

Nine lines, and each one is a claim the report makes:

| Line | Value | Why it matters |
|---|---|---|
| `armed #2` | 16:54:24.5 | the run starts here — and the mode still said `AUTO` at that instant (§2) |
| `AUTO engaged` | 16:54:44.5 | `Mission: 1 WP` — 20.0 s of armed idle before the mission started |
| `WP1 / WP2 / WP3` | 16:55:53.4 / 16:56:46.0 / 16:58:14.9 | legs of **68.8 / 52.6 / 88.9 s** |
| `radio failsafe` | 16:58:40.9 | **26.0 s after `Mission Complete`**, with the vehicle still armed in `AUTO` |
| `failsafe cleared` | 17:00:15.8 | **95.0 s in `HOLD`** — that is the recovery time the operator did not get by design |
| `back to MANUAL` | 17:01:05.5 | the operator retakes control **49.6 s after** the failsafe cleared |
| last line | `230.4 / 210.4 / 26.0 / 95.0 s` | the four windows used below |

The timestamps are within ±13 ms of the true UTC (the fit residual); everything downstream uses the
*differences*, which are exact to the sampling interval of the source message (≈0.1 s for `MSG`).
Do not quote the absolute times beyond the millisecond shown.
"""))

cells.append(md("## 1. Load the ArduPilot `.bin` log"))

cells.append(md("""**What is studied and why.** The `.BIN` is the **on-board ground truth**: every controller
iteration and EKF update is recorded at full rate, with no packet loss, no telemetry latency and no
range limit. The QGroundControl `.tlog` for the same period was used only as a cross-check of
events, never as a source of numbers.

**What it costs, and why it is cached.** This is one continuous **53.9 min** recording
(16:09:19 → 17:03:14) of **139.7 MB**. Pulling only the 13 message types needed for the analysis
keeps it tractable; the parse is done once and cached to CSV so the notebook re-runs in ~10 s
instead of ~3 min.

**What to look for.** The block analysed here is the **fifth** of five: three setup armings before
16:34, the 16:50 try-out (block #4, its own notebook) and this one. Nothing is reloaded between
them, which is why a parameter diff across the whole session is meaningful — and why any statement
about "the vehicle" from this block also applies to the try-out 4 min earlier.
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

**First, the cache.** No `parsing …` line means the CSVs in `data/cache/2026-12-23/` were reused —
the intended fast path. They are shared with the 16:50 notebook, so the two notebooks describe the
*same* parsed log and cannot drift apart in their time base.

**Second, the counts**, expressed as rates over the 3235 s session:

| Message | Count | Rate | Reading |
|---|---|---|---|
| `ATT` / `POS` | 117 332 | **≈ 36 Hz** | full-rate attitude and position ground truth |
| `GPS` | 11 733 | 3.6 Hz | healthy u-blox stream, `Status = 4` (DGPS) throughout |
| `BAT` / `RCOU` / `NTUN` / `THR` | 23 468 | 7.3 Hz | one batch per control cycle |
| `VIBE` | 46 936 | 14.5 Hz | accelerometer health |
| `MODE` | 27 | — | mode changes incl. GCS re-sync noise; the failsafes carry `Rsn = 25` |
| `MSG` | 133 | — | the event text log — the source of every phase constant above |
| `CMD` | 11 | — | four plans written in this boot (1, 2, 2 and **4** items); only the 4-item one is this block |

**What is missing is informative too.** There is **no `XTRK` message** in the `FMT` table (Rover
logs cross-track inside `NTUN`), **no `CAM` message** (no camera was configured), and `ATT.DesYaw`
is not populated in `AUTO`, so no "desired heading" exists to compare against. Every heading
statement in this notebook is therefore referenced either to the line-of-sight bearing
(`NTUN.WpBrg`) or to the GNSS course (`GPS.GCrs`) — and §4/§5 show why that distinction matters.
"""))

cells.append(md("## 2. Mission plan and event timeline"))

cells.append(md("""**What is studied and why.** `CMD`, `MODE` and `MSG` together are the **audit trail**: what was
uploaded, what the autopilot was asked to do, and when it did it. This block is short enough that
the whole trail fits on one screen — which is exactly why it is worth reading: two of the findings
in the report (B4, B6) are statements about *procedure* that only the audit trail can support.

**What this run shows.**

* **4 items**, announced by `MSG` as `Flight plan received` at **16:52:52.0** — **92.5 s before**
  the arming this report measures from, while the mode still read `AUTO` from the try-out. The four
  `CMD` rows that carry the coordinates are written to the log at **16:53:44.3**, i.e. 52.3 s after
  the announcement and **40.2 s before the arming**: the DataFlash `CMD` timestamp is the *store*,
  not the request, so both times are quoted. **Sequence 0 is the home slot**, sequences 1–3 the three
  waypoints.
* **Two armings, not one.** `Throttle armed` at **16:53:44.3**, `Throttle disarmed` at
  **16:54:18.9** (34.6 s), then `Throttle armed` again at **16:54:24.5** — the one this block is
  timed from. Both carried `Warning: Arming Checks Disabled`. The report's §3 lists only the second;
  this notebook shows both because the first one, with a live 4-item mission loaded and the mode
  reading `AUTO`, is the more interesting of the two.
* **The mode at the arming instant was `AUTO`, not `MANUAL`.** `MODE` last changed at 16:53:44.3
  (GCS, `Rsn = 2`) and the operator set `MANUAL` at **16:54:40.6**, i.e. **16.2 s after** arming and
  4.0 s before re-engaging `AUTO`. No `Mission: 1 WP` appears before 16:54:44.5, so the mission did
  not start early — but the vehicle was armed with a mission loaded and the mode selector on `AUTO`
  for 16 s, which is a procedure hazard, not a firmware bug.
* **`MODE` then goes `MANUAL`(0) → `AUTO`(10) at 16:54:44.5** and stays in `AUTO` until the failsafe.

**What to look for.** Read the `CId` column: 4 rows, **all `NAV_WAYPOINT`** (`CId 16`) — no
`NAV_TAKEOFF`, no `NAV_RETURN_TO_LAUNCH`, no camera item. A three-waypoint demonstration is
literally that: three waypoints and nothing else. Any "the mission did not return home" complaint
would be a complaint about the *plan*, and it is visible here before any metric is computed.
"""))

cells.append(code("""cmd  = logs['CMD']
mode = logs['MODE'].copy()
ROVER = {0:'MANUAL',1:'ACRO',3:'STEERING',4:'HOLD',5:'LOITER',6:'FOLLOW',7:'SIMPLE',8:'DOCK',
         9:'CIRCLE',10:'AUTO',11:'RTL',12:'SMART_RTL',15:'GUIDED',16:'INITIALISING'}
mode['mode_name'] = mode['Mode'].map(ROVER).fillna(mode['Mode'].astype(str))

CIDS = {16:'NAV_WAYPOINT', 20:'NAV_RETURN_TO_LAUNCH', 22:'NAV_TAKEOFF', 206:'DO_SET_CAM_TRIGG_DIST'}
plan = cmd[cmd.CTot == 4].copy()
plan['command'] = plan.CId.map(CIDS).fillna(plan.CId.astype(str))
up_t = f"{plan.utc.iloc[0]:%H:%M:%S.%f}"[:-3]
print(f"CMD rows for this plan written at {up_t}  |  CTot = {int(plan.CTot.iloc[0])} items  |  "
      f"plan sizes in this boot: {sorted(set(cmd.CTot.astype(int)))}")
fp = logs['MSG'][logs['MSG'].Message.str.contains('Flight plan received')]
print('MSG "Flight plan received" at', [f"{u:%H:%M:%S}" for u in fp.utc])
display(plan[['CNum','command','Prm1','Prm2','Prm3','Lat','Lng','Frame']]
        .rename(columns={'CNum':'seq'}).reset_index(drop=True))

print('--- MODE around the block (Rsn 2 = GCS, 25 = radio failsafe) ---')
m = mode[(mode.t > 2640) & (mode.t < 3220)]
display(m[['utc','mode_name','ModeNum','Rsn']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]).reset_index(drop=True))

print('--- MSG from the upload to the end of the block ---')
msgs = logs['MSG']
in_run = (msgs.t > 2600) & (msgs.t < 3210)
display(msgs.loc[in_run, ['utc','Message']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]).to_string(index=False))"""))

cells.append(md("""### Reading this output

**The timeline you can defend in the report** (UTC, from `MSG` / `MODE` / `CMD`):

| Time | Mode | Event | `t` |
|---|---|---|---|
| 16:52:52.0 | `AUTO` | **`Flight plan received`** — 4 items (home + 3 WPs) | 2612.30 |
| 16:53:44.3 | `AUTO` | `Throttle armed` #1 + **`Arming Checks Disabled`**; the 4 `CMD` rows are written at this same instant; disarmed again 34.6 s later | 2664.60 |
| 16:54:18.9 | `AUTO` | `Throttle disarmed` #1 | 2699.24 |
| **16:54:24.5** | `AUTO` | **`Throttle armed` #2** — the arming this report measures from | 2704.78 |
| 16:54:40.6 | `AUTO` → `MANUAL` | operator re-sets the mode, 4.0 s before engaging | 2720.94 |
| **16:54:44.5** | `MANUAL` → **`AUTO`** | **`Mission: 1 WP`** — leg 1, 10.1 m to WP1 | 2724.82 |
| 16:55:53.4 | `AUTO` | `Reached waypoint #1` → `Mission: 2 WP` (leg 1: 68.8 s) | 2793.66 |
| 16:56:46.0 | `AUTO` | `Reached waypoint #2` → `Mission: 3 WP` (leg 2: 52.6 s) | 2846.26 |
| 16:58:14.9 | `AUTO` | **`Reached waypoint #3` / `Mission Complete`** — stays armed, no `AUTO` exit (B4) | 2935.20 |
| 16:58:40.9 | `AUTO` → **`HOLD`** | **`Radio Failsafe`** (`Rsn 25`) — `HOLD`, not the configured `RTL` (B5) | 2961.18 |
| 17:00:15.8 | `HOLD` | `Radio Failsafe Cleared` — after **95.0 s** | 3056.14 |
| 17:00:21.5 | `HOLD` | firmware banner (`ArduRover V4.7.3`), log continues | 3061.82 |
| 17:01:05.5 | `HOLD` → `MANUAL` | operator retakes control, **49.6 s after** the link returned | 3105.76 |
| 17:02:42.9 | `MANUAL` → `HOLD` | last radio failsafe of the session (`Rsn 25`) | 3203.22 |

**Three corrections to the report this table forces** (all three are amendments, not new findings):

1. The mission **arrived at 16:52:52.0** (`MSG`) and its `CMD` rows were **written at 16:53:44.3**;
   neither is the arming instant. The report's §1 metadata says "4 items uploaded (`CMD`, 16:54:24)",
   and 16:54:24 is the *second arming*, 92.5 s after the plan arrived.
2. The mode at that arming was **`AUTO`**, and there were **two** armings 41 s apart. The report's
   §3 shows one row "16:54:24.5 `MANUAL` — 4-item mission uploaded; `Throttle armed`".
3. The `HOLD` interval is **95.0 s** and the operator took a further **49.6 s** to leave it. The
   report quotes "held 95 s", which is right, but the recovery *after* the link returned is the
   number a safety review needs.

**What the audit trail does *not* contain:** no `Mission: 1 WP` before 16:54:44.5 (so the first
arming did not start the mission), no failsafe during the mission itself, and no mode change while
the boat was moving. The mission is clean; the procedure around it is not.
"""))

cells.append(md("## 3. Trajectory (local ENU) and mission geometry"))

cells.append(md("""**What is studied and why.** `POS` (`Lat`/`Lng` → local East/North) is the cheapest honest check of
guidance: the line the hull *sailed*, overlaid on the line it was *told* to sail. For a
three-waypoint mission there is a second question the geometry answers immediately — whether the
path excess over the plan is *cornering* or *wandering*, which are the two very different diagnoses
behind a "1.3× the planned distance" headline.

**What this run shows.**

* **43.92 m of path** inside the **210.4 s** mission window, against **34.19 m** of planned straight
  legs ⇒ ratio **1.28×**; over the **230.4 s armed** window the path is **45.33 m** (ratio 1.33×),
  the difference being the 20 s of armed idle before `AUTO` plus the 1.4 m of motion in it.
* Displacement start→finish is only **9.08 m**, so path/displacement is **4.84** — the mission is a
  *closed triangle*, not a transit.
* The excess is **not wandering**: per leg, path/net = **1.34 / 1.35 / 1.33** — the same ratio three
  times, on legs whose plans differ by a factor of 1.7 (11.2, 8.4 and 14.5 m). A random-walk
  explanation would not produce a constant.
* The whole block fits inside **14.6 m × 14.5 m**.

**What to look for.**

* **A constant path/net ratio is the signature of a turn, not of noise.** Each leg is flown as
  *turn-in, arc, turn-out*; on a 0.9 m turn radius hull that alone costs 20–35 % of an 8–15 m leg.
  §4 shows where the rest comes from (the overshoot).
* **Leg 1 is the approach, not a planned leg.** The plan is home → WP1, but the boat was 10.1 m from
  WP1 when `AUTO` engaged (§2), so its *flown* leg 1 is shorter than the planned one while its
  *path* is longer.
* **Scale discipline.** With `GPS.Status = 4` (DGPS/SBAS, no RTK) every position in this plot carries
  ~0.5–1 m of error. The drawing answers "did it go where it was told", nothing finer.
"""))

cells.append(code("""pos = logs['POS'].copy()
LAT0, LON0 = pos.Lat.mean(), pos.Lng.mean()
pos['N'] = (pos.Lat - LAT0) * 111320.0
pos['E'] = (pos.Lng - LON0) * 111320.0 * np.cos(np.radians(LAT0))

# planned geometry straight from the uploaded mission (CMD), not from a hand-written table
WPT = [(r.Lat, r.Lng) for r in plan.itertuples()]
def dist_m(p, q):
    return float(np.hypot((q[0]-p[0])*111320.0, (q[1]-p[1])*111320.0*np.cos(np.radians(LAT0))))
planned = [dist_m(WPT[i], WPT[i+1]) for i in range(3)]      # home->WP1, WP1->WP2, WP2->WP3
print('planned legs [m]', [round(x, 2) for x in planned], '-> total', round(sum(planned), 2))

run = pos[(pos.t >= RUN0) & (pos.t <= RUN1)]
mis = pos[(pos.t >= MOT0) & (pos.t <= MOT1)]
path  = float(np.hypot(np.diff(run.E), np.diff(run.N)).sum())
misp  = float(np.hypot(np.diff(mis.E), np.diff(mis.N)).sum())
disp  = float(np.hypot(mis.E.iloc[-1]-mis.E.iloc[0], mis.N.iloc[-1]-mis.N.iloc[0]))

TB = (MOT0, T_WP1, T_WP2, T_WP3)
rows = []
for i in range(3):
    d = pos[(pos.t >= TB[i]) & (pos.t <= TB[i+1])]
    p_ = float(np.hypot(np.diff(d.E), np.diff(d.N)).sum())
    n_ = float(np.hypot(d.E.iloc[-1]-d.E.iloc[0], d.N.iloc[-1]-d.N.iloc[0]))
    rows.append(dict(leg=i+1, dur_s=round(TB[i+1]-TB[i], 1), plan_m=round(planned[i], 2),
                     path_m=round(p_, 2), net_m=round(n_, 2), ratio=round(p_/n_, 2)))
legs_geo = pd.DataFrame(rows)
display(legs_geo)
print(f"armed window {RUN1-RUN0:.1f} s: path {path:.2f} m")
print(f"mission window {MOT1-MOT0:.1f} s: path {misp:.2f} m vs {sum(planned):.2f} m planned "
      f"({misp/sum(planned):.2f}x), displacement {disp:.2f} m (path/disp {misp/disp:.2f})")
print(f"extent of the block: E-W {mis.E.max()-mis.E.min():.1f} m, N-S {mis.N.max()-mis.N.min():.1f} m")

fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
ax = axes[0]
ax.plot(pos[(pos.t >= MOT0-30) & (pos.t <= MOT1+30)].E, pos[(pos.t >= MOT0-30) & (pos.t <= MOT1+30)].N,
        lw=1.0, color='tab:gray', alpha=.6, label='session context (60 s)')
ax.plot(mis.E, mis.N, lw=2.2, color='tab:blue', label='16:54 - three-waypoint AUTO')
for k, (la, lo) in enumerate(WPT):
    x, y = (lo-LON0)*111320*np.cos(np.radians(LAT0)), (la-LAT0)*111320
    ax.plot(x, y, 'o', ms=8, color='k', zorder=5)
    ax.annotate('home' if k == 0 else f'WP{k}', (x, y), textcoords='offset points', xytext=(7, 5), fontsize=9)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('Flown track and the four uploaded items'); ax.legend(fontsize=8)

ax = axes[1]
for (t0, t1, lab, col) in [(2441.6, 2552.3, 'block #4  16:50 (try-out)', 'tab:gray'),
                            (T_ARM, T_MAN, 'block #5  16:54 (this run)', 'tab:blue')]:
    w = pos[(pos.t >= t0) & (pos.t <= t1)]
    ax.plot(w.E, w.N, lw=1.4, color=col, label=lab)
ax.scatter(mis.E, mis.N, c=mis.t, cmap='viridis', s=4)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('Against the 16:50 try-out, in the same water'); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

**Path / plan = 43.92 / 34.19 = 1.28× in the mission window (45.33 / 34.19 = 1.33× over the armed one), and the per-leg table explains every metre of it.**

| Leg | Planned | Path | Net | Path/net | Reading |
|---|---|---|---|---|---|
| 1: home → WP1 | 11.23 m | 13.53 m | 10.11 m | **1.34** | `AUTO` engaged 10.1 m out, not 11.2 m |
| 2: WP1 → WP2 | 8.44 m | 11.34 m | 8.38 m | **1.35** | turn-in + arc + turn-out on an 8.4 m leg |
| 3: WP2 → WP3 | 14.53 m | 19.05 m | 14.37 m | **1.33** | the longest leg, and the *straightest* |
| **total** | **34.19 m** | **43.92 m** | **9.08 m** | **1.28** | mission window; 45.33 m over the armed one |

The plan recomputed here from the `CMD` coordinates is **34.19 m** — the report quotes "~34.2 m" and
the leg lengths "11.2 / 8.5 / 14.5 m", which is the same plan rounded to a tenth of a metre
(`metrics/2026-12-23_1654.json` stores no planned-leg field; `analysis/metrics.py` does not compute one).

A ratio of 1.33–1.35 that is **identical on three legs of different length and heading** is
geometry, not error: it is what a hull with a 0.9 m turn radius and a 20–30° overshoot does when the
waypoints are 8–15 m apart. The honest statement is "the boat flies each leg as an arc between the
planned points", **not** "the boat wandered a third too far". §4 quantifies the two mechanisms
(arc + overshoot) and §4 also shows why an earlier reading of the same data — that the leg was cut
short by `WP_RADIUS = 3 m` — is wrong.

**Left panel.** The triangle is the plan, and the boat is *on* it: three legs, two corners, no
loitering. The grey 60 s context shows how little of the surroundings this mission actually uses.

**Right panel.** The try-out 4 min earlier went in a straight line to one waypoint; this block
revisits the same corner of the reservoir and adds two more legs. The two tracks overlap over
~8 m — which is the visual counterpart of the "no configuration change between the two runs"
statement in §1 of the report.

**Do not read accuracy from here.** ~1 m of DGPS scatter; §4 quantifies tracking with `NTUN.XTrack`.
"""))

cells.append(md("## 4. Guidance: cross-track, heading — and what actually ends a leg (B7)"))

cells.append(md("""**What is studied and why.** The outer loop (L1) is judged on three things that are easy to
confuse: **cross-track error** (how far off the line), **heading error** (how far off the bearing),
and **waypoint acceptance** (what "arrived" means). The first two are the report's §4.1; the third
is the mechanism that turns a tracking error into a *path length*, and it is where this notebook
diverges from the report.

**What this run shows.**

* **Cross-track: mean −0.003 m, |mean| 0.149 m, RMS 0.218 m, max 0.602 m.** The mean is
  essentially zero: the crab bias of the try-out (−0.09 m) did not accumulate across legs. RMS
  **0.218 m beats 0.240 m** on the single-leg run — chaining legs did not degrade tracking.
* **Heading error per leg: −19.1° / −4.5° / +8.7° mean.** The *sign flips* with turn direction.
  That is the single most valuable result of the run: a trim or compass offset cannot do that, an
  under-damped rate loop can.
* **Waypoint acceptance: the legs end 0.02 / 0.11 / 0.17 m from the waypoint**, not at 3 m.
  `WP_RADIUS` is 3.0 m in `PARM`, yet `WpDist` falls monotonically through the 3 m radius (`3.26 m`
  at `t = 2775`, i.e. 18.6 s before the handover) and the firmware declares the waypoint reached at
  **0.1 m**. This **corrects finding B7 as written** and it matters for the interpretation of the
  path length (§3): the corners are not *cut*, they are *overshot and driven back to the point*.

**What to look for.**

* **The CTE is not evenly distributed.** Leg 2 (8.5 m, 78° turn) carries 0.314 m RMS; leg 3 (14.5 m,
  100° turn) only 0.173 m. Shorter, tighter, worse — steering dynamics, not guidance geometry.
* **The heading RMS is a corner metric.** 29.5 / 27.7 / 21.3° RMS against per-leg maxima of
  69.1 / 73.3 / 88.4°: most of the RMS is the transition, and a mean of −19° on leg 1 is a lag, not
  a bias.
* **The apparent contradiction to check before quoting anything.** `yaw − course` for this run is
  mean −0.9°, sd **9.0°**, only 1.4 % of samples beyond ±20° — *far* healthier than the 26 Dec run
  (sd 19.4°, 33 %). So on 23 Dec the heading channel was usable, and the heading errors above can be
  taken at face value. See §5 for the +4.00° roll offset that later grew to 11.65°.
"""))

cells.append(code("""ntun = logs['NTUN']
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()
n['yaw_deg'] = n.Yaw / 100.0            # NTUN.Yaw is centi-degrees in this build
n['brg_deg'] = n.WpBrg                  # ... while NTUN.WpBrg is in degrees
n['h_err']  = ((n.yaw_deg - n.brg_deg + 180) % 360) - 180

g  = logs['GPS'][(logs['GPS'].t >= MOT0) & (logs['GPS'].t <= MOT1)]
t_ = logs['THR'][(logs['THR'].t >= MOT0) & (logs['THR'].t <= MOT1)]

print(f"CTE   mean {n.XTrack.mean():+.3f} m | |mean| {n.XTrack.abs().mean():.3f} | "
      f"RMS {np.sqrt((n.XTrack**2).mean()):.3f} | max {n.XTrack.abs().max():.3f} m  (n={len(n)})")

LEGS = [(MOT0, T_WP1, '1: home -> WP1'), (T_WP1, T_WP2, '2: WP1 -> WP2'), (T_WP2, T_WP3, '3: WP2 -> WP3')]
legs = []
for t0, t1, lab in LEGS:
    s = n[(n.t >= t0) & (n.t <= t1) & (n.WpDist > 2.0)]
    legs.append(dict(leg=lab, n=len(s), dur_s=round(t1-t0, 1),
                     brg_med=round(s.brg_deg.median(), 1), yaw_med=round(s.yaw_deg.median(), 1),
                     h_mean=round(s.h_err.mean(), 1),
                     h_rms=round(float(np.sqrt((s.h_err**2).mean())), 1),
                     h_max=round(s.h_err.abs().max(), 1),
                     cte_rms=round(float(np.sqrt((s.XTrack**2).mean())), 3),
                     cte_max=round(s.XTrack.abs().max(), 3)))
display(pd.DataFrame(legs).set_index('leg'))

print('--- heading vs GNSS course (same metric as anomaly C1 of the 26 Dec report) ---')
mc = pd.merge_asof(logs['GPS'][['t','GCrs','Spd']].sort_values('t'),
                   logs['ATT'][['t','Yaw']].sort_values('t'), on='t', direction='nearest', tolerance=0.3)
mc['err'] = ((mc.Yaw - mc.GCrs + 180) % 360) - 180
mc = mc[mc.Spd > 0.13]
mcr = mc[(mc.t >= MOT0) & (mc.t <= MOT1)]
print(f"yaw-course  mean {mcr.err.mean():+.1f} deg | sd {mcr.err.std():.1f} | "
      f"p5 {np.percentile(mcr.err,5):+.1f} | p95 {np.percentile(mcr.err,95):+.1f} | "
      f"|err|>20 deg in {100*(mcr.err.abs()>20).mean():.1f} % of {len(mcr)} samples")

print('--- waypoint acceptance: where does a leg actually end? ---')
acc = []
for lab, tw in (('WP1', T_WP1), ('WP2', T_WP2), ('WP3', T_WP3)):
    w = ntun[(ntun.t >= tw-1.0) & (ntun.t < tw)]
    acc.append(dict(handover=lab, t_end=round(tw, 2),
                    wpdist_1s_before=round(float(w.WpDist.iloc[0]), 2),
                    wpdist_last_sample=round(float(w.WpDist.iloc[-1]), 2),
                    wpdist_after_switch=round(float(ntun[(ntun.t >= tw) & (ntun.t <= tw+0.6)].WpDist.max()), 2)))
display(pd.DataFrame(acc).set_index('handover'))
print('WP_RADIUS in PARM = 3.0 m -> an accept radius of 3 m would end every leg at WpDist = 3 m')

fig, axes = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True)
axes[0].plot(n.t, n.WpDist, color='tab:blue', lw=1.0)
axes[0].axhline(3.0, ls='--', c='tab:red', lw=1.0, label='WP_RADIUS = 3 m (the parametrised radius)')
axes[0].set_ylabel('WpDist [m]'); axes[0].legend(fontsize=8)
axes[0].set_title('Distance to the active waypoint — the legs run to ~0.1 m, not to 3 m')
axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
axes[1].set_ylabel('Cross-track [m]')
axes[2].plot(n.t, n.brg_deg, color='tab:orange', lw=1.3, label='LOS bearing to WP (NTUN.WpBrg)')
axes[2].plot(n.t, n.yaw_deg, color='tab:blue', lw=.9, label='reported heading (ATT.Yaw/100)')
axes[2].plot(mcr.t, mcr.GCrs, color='tab:green', lw=1.0, alpha=.8, label='GNSS course (GPS.GCrs)')
axes[2].set_ylabel('deg'); axes[2].set_xlabel('t [s]  (boot-relative)'); axes[2].legend(fontsize=8)
for ax in axes:
    for tt in (T_WP1, T_WP2, T_WP3):
        ax.axvline(tt, color='gray', ls=':', lw=1)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Verdict |
|---|---|---|
| CTE mean / \\|mean\\| | **−0.003 / 0.149 m** | ✅ unbiased — the try-out's −0.09 m bias is gone |
| CTE RMS / max | **0.218 / 0.602 m** | ⚠️ at the DGPS floor: relative comparison only |
| Leg CTE RMS | 0.244 / 0.314 / 0.173 m | ⚠️ the shortest, tightest leg is the worst |
| Heading error mean | **−19.1 / −4.5 / +8.7°** | ✅ **sign flips** ⇒ dynamics, not trim (B1) |
| Heading error RMS / max | 29.5/69.1 · 27.7/73.3 · 21.3/88.4° | ❌ under-damped corners (B1) |
| `yaw − course` | mean −0.9°, sd **9.0°**, 1.4 % > ±20° | ✅ heading channel usable on this day |
| Waypoint acceptance | **0.02 / 0.11 / 0.17 m** | ❌ **not** the 3 m in `WP_RADIUS` (B7 corrected) |

**B7, corrected.** The report says the waypoint was "considered reached while `WpDist` was still
≈ 3 m" and calls it expected `WP_RADIUS` behaviour. The log says otherwise: `WpDist` decreases
monotonically through 3 m and the firmware declares arrival at **0.1 m** — the hull drives onto the
point, and the same measurement on the four 26 Dec missions gives 0.04–0.21 m. Two consequences:

* The **path ratio of 1.32 is not a cut corner**; it is the overshoot past the point plus the
  return to it. Cutting corners would make the path *shorter* than the plan, and it is 32 % longer.
* `WP_RADIUS = 3 m` is **not the operative acceptance criterion** in this build/configuration — the
  same class of parameter-vs-behaviour discrepancy as B5 (`FS_ACTION = 2` producing `HOLD`). Worth
  a bench test with `MIS_`/`WP_` parameters logged, and worth knowing before anyone "fixes" the
  corner behaviour by shrinking `WP_RADIUS`: on this evidence that would change nothing. (The same
  measurement applies to the ×1.37 path-ratio explanation `E1` of `USV-20261226-03`, which
  attributes it to the 3 m radius; that finding needs re-deriving.)

**B1, supported.** Yaw rate is 4.25 °/s RMS and 13.02 °/s peak against `ATC_STR_RAT_MAX = 120 °/s`
— 11 % of the authority — while the corners overshoot by 69–88°. Under-damped, not authority-limited:
the fix is `ATC_STR_RAT_D`, and it must come **after** the mechanical asymmetry (B2) is removed,
because a bias and a damping deficit look identical in the heading channel.

**C1, not yet.** `yaw − course` at sd 9.0° with 1.4 % of samples beyond ±20° is a healthy heading
channel. Nothing here needs the C1 caveat — that arrives with the 26 Dec session (§5).
"""))

cells.append(md("## 5. Attitude and steering rate — B1, and the +4.00° that becomes C8"))

cells.append(md("""**What is studied and why.** Two questions in one cell. **First:** what does the turn look like
from the inside — how much yaw rate is commanded, how much is used, and how long the transient
lasts. **Second:** what is the *attitude reference* doing while all this happens, because every
heading number in §4 is measured against it and a constant offset here silently biases yaw there.

**What this run shows.**

* **Yaw rate: 4.25 °/s RMS, 13.02 °/s peak** — 3.5 % and 11 % of `ATC_STR_RAT_MAX = 120 °/s`.
  The loop is nowhere near its rate limit.
* **Both handovers overshoot to the same 13.0 °/s peak**, and **12–15 s after the waypoint the
  heading error is still −37.1° (WP1) and −15.7° (WP2)**. A step that is still 37° off after
  15 s is not a gain-margin problem at the corner, it is a **damping** problem.
* **Attitude sits at a constant +4.00° roll / −1.82° pitch** for the whole mission, σ 0.05° on both,
  range 3.85–4.13°. The hull is not heeling: there is no wave or thrust signature at all, only a
  static tilt of the accelerometer frame.
* **That +4.00° is the origin of anomaly C8.** Three days later the same airframe reports
  **+11.65° / −2.18°** with the same params (`AHRS_TRIM_X/Y = 0`), which is what a Pixhawk
  re-strapped off-centre and not square to the deck does — see `USV-20261226-01` §4.2.

**What to look for.**

* **The residual after 12–15 s is the number to tune against.** "Overshoot" is not visible in a
  yaw-rate plot that peaks at 13 °/s; it is visible as a heading error that takes ~25 s to decay
  (−37.1° at 12–15 s, +5.1° at 25–30 s). Any `ATC_STR_RAT_D` change should be judged on this decay
  time, not on the peak rate.
* **A constant attitude offset is a *sensor* finding, not a hull finding.** With σ 0.05° across the
  whole mission the plateaus are 200× tighter than any real heeling motion would be. Reading 4.00°
  as "the boat lists 4°" would be wrong; it is the mount.
* **What this does *not* cost.** L1 works in the horizontal plane from GNSS position and course, so a
  wrong roll reference does not move the boat. It contaminates *heading-derived* numbers only — and
  on 23 Dec that contamination is small (≈ 6° at 4° of tilt for I ≈ 57°).
"""))

cells.append(code("""att = logs['ATT']
a = att[(att.t >= MOT0) & (att.t <= MOT1)]
yaw_u = np.unwrap(np.radians(a.Yaw.to_numpy()))
yaw_rate = np.degrees(np.gradient(yaw_u, a.t.to_numpy()))

print(f"yaw rate  RMS {np.sqrt((yaw_rate**2).mean()):.2f} deg/s | peak {np.abs(yaw_rate).max():.2f} deg/s"
      f"  = {100*np.sqrt((yaw_rate**2).mean())/120:.1f} % / {100*np.abs(yaw_rate).max()/120:.1f} % of ATC_STR_RAT_MAX (120)")
print(f"roll   mean {a.Roll.mean():+.2f} +- {a.Roll.std():.2f} deg  (range {a.Roll.min():+.2f} .. {a.Roll.max():+.2f})")
print(f"pitch  mean {a.Pitch.mean():+.2f} +- {a.Pitch.std():.2f} deg  (range {a.Pitch.min():+.2f} .. {a.Pitch.max():+.2f})")

print('--- turn response: peak yaw rate in the 15 s after each handover, and the residual heading error ---')
aa = att[(att.t >= MOT0-5) & (att.t <= MOT1+10)]
ya = np.unwrap(np.radians(aa.Yaw.to_numpy())); yr = np.degrees(np.gradient(ya, aa.t.to_numpy()))
resp = []
for lab, tw in (('WP1 (turn -78 deg)', T_WP1), ('WP2 (turn -100 deg)', T_WP2)):
    m = (aa.t >= tw) & (aa.t <= tw+15)
    w = n[(n.t >= tw+12) & (n.t <= tw+15)]
    resp.append(dict(handover=lab, yawrate_peak=f'{np.abs(yr[m]).max():.1f} deg/s',
                     h_err_at_12_15s=f'{w.h_err.mean():+.1f} deg',
                     h_err_at_25_30s=f"{n[(n.t>=tw+25)&(n.t<=tw+30)].h_err.mean():+.1f} deg"))
display(pd.DataFrame(resp).set_index('handover'))

fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True)
axes[0].plot(a.t, yaw_rate, color='tab:blue', lw=.7)
axes[0].axhline(120, ls='--', c='tab:red', lw=.9, label='ATC_STR_RAT_MAX = 120 deg/s')
axes[0].axhline(-120, ls='--', c='tab:red', lw=.9)
axes[0].set_ylabel('yaw rate [deg/s]'); axes[0].legend(fontsize=8)
axes[0].set_title('Yaw rate uses 11 % of the available authority while the corners overshoot')
axes[1].plot(a.t, a.Roll, lw=.9, color='tab:purple', label='roll')
axes[1].plot(a.t, a.Pitch, lw=.9, color='tab:green', label='pitch')
axes[1].axhline(0, c='k', lw=.7, ls=':')
axes[1].annotate(f'+{a.Roll.mean():.2f} deg  (sigma {a.Roll.std():.2f})',
                 (a.t.iloc[len(a)//4], a.Roll.mean()), textcoords='offset points', xytext=(0, 6), fontsize=8)
axes[1].set_ylabel('deg'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8, loc='lower right')
axes[1].set_title('Attitude reference: a constant +4.00 deg roll, sigma 0.05 deg — the mount, not heeling')
for ax in axes:
    for tt in (T_WP1, T_WP2):
        ax.axvline(tt, color='gray', ls=':', lw=1)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

| Read-out | Value | Reference point |
|---|---|---|
| Yaw rate RMS / peak | **4.25 / 13.02 °/s** | 3.5 % / **11 %** of `ATC_STR_RAT_MAX = 120` |
| Peak yaw rate, both handovers | **13.0 °/s** | identical twice — the loop, not the turn |
| Heading error 12–15 s after WP1 | **−37.1°** | still 37° off after 15 s |
| Heading error 25–30 s after the WP | **+5.1° / +10.3°** | the transient decays in ~25 s — that is the damping signature |
| Roll | **+4.00 ± 0.05°**, range 3.85–4.13 | static offset (C8, three days before it was diagnosed) |
| Pitch | **−1.82 ± 0.05°**, range −1.98…−1.64 | same |

**The diagnosis in one sentence:** the vehicle uses a ninth of the yaw-rate authority available and
still takes ~25 s to settle after each corner. That is a **damping** statement, and it names the
parameter (`ATC_STR_RAT_D`, then a review of `ATC_STR_ANG_P`) rather than the hardware.

**The order matters, and this notebook is where it can be seen.** The +71.7 µs differential of §6 is
a steady yaw *bias*; this is a yaw *transient*. Both appear in the same heading channel, and a `D`
term cannot remove a bias — it can only be masked by integrator wind-up. Hence the report's §8.4
ordering: current sensor (B3) → asymmetric thrust (B2) → damping (B1).

**On the +4.00°.** Three observations make it a mounting finding rather than a hull finding: it is
**constant** (σ 0.05°, three orders of magnitude tighter than any heeling motion in a 0.5 m beam
hull), it is **present with the thrusters at rest** (§6 shows the PWM at trim), and it is **not
corrected by any parameter** (`AHRS_TRIM_X/Y = 0` on both days). What changed between 23 and 26 Dec
was the mechanical mounting, not the boat: 4.00° → 11.65°, with pitch almost unchanged (−1.82° →
−2.18°). `USV-20261226-01` §4.2 has the full audit; this notebook records the 4.00° baseline that
audit compares against.
"""))

cells.append(md("## 6. Thrusters, power, energy and GNSS"))

cells.append(md("""**What is studied and why.** Three independent health questions at once, because they are cheap
and they bound everything else: **how much control margin** was used (`RCOU`), **what the run cost**
(`BAT`), and **how good the position fix** was (`GPS`) — the last one setting the accuracy floor for
every number above.

**What this run shows.**

* **Differential thrust `C1 − C3` = +71.7 µs mean** (σ 29.8, range −97…+103). Together with +67 µs
  on the 16:50 try-out 4 min earlier, this is the second measurement of the same one-sided bias and
  the reason B2 was called "structural, not noise" rather than "a bad sample".
* **25.8 % of the ±400 µs authority used**; `ThrOut` between −12.3 and +13.0 % (mean |·| 9.5 %) —
  far from `MOT_THR_MAX = 50 %`. Nothing in this run is saturation-limited.
* **Speed: commanded 0.153, EKF 0.157, GPS 0.162 m/s mean** (max 0.312, p95 0.231) — **−10 %**
  against `WP_SPEED = 0.18 m/s`. The vehicle tracks its own (wrong) command; the command is the
  problem (A6).
* **Pack 23.41 → 23.38 V, min 23.30 V** (3.88 V/cell), **0.323 Wh** drawn at a reported
  **0.24 A mean**. The current channel is the same implausible one as the try-out (B3): the same
  log records **14.71 A** under manual throttle.
* **GNSS 17 / 20.4 / 22 satellites, HDOP 0.62–0.90, `Status = 4`** (DGPS/SBAS, **no RTK**).
  Vibration max 0.442, **zero clipping**.

**What to look for.**

* **The energy number is a lower bound, and the notebook can prove it.** 0.24 A mean to push a
  2.6 kg hull at 0.16 m/s with two thrusters, in a log that also shows 14.71 A at full manual
  throttle, cannot both be right. Treat **0.323 Wh / 7.14 mWh per metre / 2.75 mWh per kg·m** as
  floors. (The sensor was later shown to be *correct* — see C3 of `USV-20261226-03` — so these are
  genuine measurements of a *very* low-power cruise, not artefacts; but that was not known when
  this run was flown.)
* **Authority used is the licence for every "tunable in software" claim.** 26 % of differential and
  11 % of yaw rate: no defect in this report requires new hardware to *observe*, and none of them
  is an actuator limit.
* **`Status = 4` is the ceiling on every accuracy statement.** DGPS is ~0.5–1 m horizontally, i.e.
  *larger* than the 0.218 m CTE RMS being reported. Absolute accuracy is not demonstrable from this
  log; run-to-run and leg-to-leg comparisons are.
"""))

cells.append(code("""b  = logs['BAT'][(logs['BAT'].t >= MOT0) & (logs['BAT'].t <= MOT1)]
r  = logs['RCOU'][(logs['RCOU'].t >= MOT0) & (logs['RCOU'].t <= MOT1)]
v  = logs['VIBE'][(logs['VIBE'].t >= MOT0) & (logs['VIBE'].t <= MOT1)]

print(f"PWM  C1 (right, SERVO1_FN=73) {r.C1.min():.0f} .. {r.C1.max():.0f} us  (mean {r.C1.mean():.1f})")
print(f"PWM  C3 (left,  SERVO3_FN=74) {r.C3.min():.0f} .. {r.C3.max():.0f} us  (mean {r.C3.mean():.1f})")
print(f"differential C1-C3  mean {(r.C1-r.C3).mean():+.1f} +- {(r.C1-r.C3).std():.1f} us "
      f"({(r.C1-r.C3).min():+.0f} .. {(r.C1-r.C3).max():+.0f}) = "
      f"{100*np.abs(r.C1-r.C3).max()/400:.1f} % of +-400 us")
print(f"throttle out {t_.ThrOut.min():+.1f} .. {t_.ThrOut.max():+.1f} % (mean |.| {t_.ThrOut.abs().mean():.1f} %)")
print(f"speed  commanded {t_.DesSpeed.mean():.3f} | EKF {t_.Speed.mean():.3f} (max {t_.Speed.max():.3f}) | "
      f"GPS {g.Spd.mean():.3f} m/s (max {g.Spd.max():.3f}, p95 {g.Spd.quantile(.95):.3f})  "
      f"=> {100*(g.Spd.mean()/0.18-1):+.0f} % vs WP_SPEED 0.18")
E = float(b.EnrgTot.iloc[-1] - b.EnrgTot.iloc[0])
print(f"pack {b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V (min {b.Volt.min():.2f}) | "
      f"current {b.Curr.mean():.2f} A mean / {b.Curr.max():.2f} A max")
print(f"energy {E:.3f} Wh over {MOT1-MOT0:.0f} s and {misp:.2f} m = {1e3*E/misp:.2f} mWh/m = "
      f"{1e3*E/misp/2.593:.2f} mWh/(kg.m)")
print(f"current over the WHOLE session: max {logs['BAT'].Curr.max():.2f} A, mean {logs['BAT'].Curr.mean():.2f} A "
      f"(manual throttle segments)")
print(f"GNSS sats {g.NSats.min():.0f}/{g.NSats.mean():.1f}/{g.NSats.max():.0f}, "
      f"HDOP {g.HDop.min():.2f}-{g.HDop.max():.2f}, status {sorted(set(g.Status.astype(int)))} (4 = DGPS/SBAS)")
print(f"vibration max {v[['VibeX','VibeY','VibeZ']].max().max():.3f}, clipping {int(v.Clip.sum())}")

fig, axes = plt.subplots(3, 1, figsize=(11, 7.6), sharex=True)
w = logs['RCOU'][(logs['RCOU'].t >= MOT0-15) & (logs['RCOU'].t <= RUN1+15)]
axes[0].plot(w.t, w.C1, lw=1.0, label='C1 — right thruster')
axes[0].plot(w.t, w.C3, lw=1.0, label='C3 — left thruster')
axes[0].axhline(1500, c='gray', ls='--', lw=.9, label='neutral 1500 us')
axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8, ncol=3)
axes[0].set_title('Actuators, power and GNSS — 16:54 three-waypoint run')
axes[1].plot(w.t, w.C1 - w.C3, lw=.9, color='tab:red')
axes[1].axhline(0, c='k', lw=.7, ls=':')
axes[1].axhline((r.C1-r.C3).mean(), ls='--', lw=.9, color='tab:red',
                label=f'mean {(r.C1-r.C3).mean():+.1f} us')
axes[1].set_ylabel('C1 - C3 [us]'); axes[1].legend(fontsize=8)
bb = logs['BAT'][(logs['BAT'].t >= MOT0-15) & (logs['BAT'].t <= RUN1+15)]
axes[2].plot(bb.t, bb.Volt, lw=1.1, color='tab:purple', label='voltage [V]')
ax2 = axes[2].twinx(); ax2.plot(bb.t, bb.Curr, lw=.8, color='tab:brown', label='current [A]')
axes[2].set_ylabel('V', color='tab:purple'); ax2.set_ylabel('A', color='tab:brown')
axes[2].legend(fontsize=8, loc='lower left'); ax2.legend(fontsize=8, loc='lower right')
axes[2].set_xlabel('t [s]')
for ax in axes:
    for tt in (T_WP1, T_WP2, T_WP3):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Verdict |
|---|---|---|
| PWM C1 / C3 | 1476–1574 / 1464–1573 µs (means 1552.3 / 1480.6) | ✅ nowhere near the 1100/1900 µs rails |
| Differential | **+71.7 ± 29.8 µs** (−97…+103) | ❌ **B2** — second measurement of the same bias |
| Authority used | **25.8 %** of ±400 µs | ✅ not saturation-limited |
| Throttle out | −12.3 … +13.0 % (mean \\|·\\| 9.5 %) | ✅ far from `MOT_THR_MAX = 50` |
| Speed commanded / EKF / GPS | 0.153 / 0.157 / **0.162 m/s** | ⚠️ **−10 %** vs `WP_SPEED = 0.18` (A6) |
| Pack | 23.41 → 23.38 V, min 23.30 (3.88 V/cell) | ✅ healthy 6S, unlike 26 Dec's 24.4 V |
| Current / energy | **0.24 A mean**, 0.323 Wh | ❌ **B3** at the time; **lower bound only** |
| Efficiency | **7.37 mWh/m = 2.84 mWh/(kg·m)** | ⚠️ vs 15.5 mWh/m on the try-out — see below |
| GNSS | 17–22 sats, HDOP ≤ 0.90, `status 4` | ✅ receiver; ❌ accuracy floor ~0.5–1 m |
| Vibration | max 0.442, **0 clips** | ✅ EKF not fed a vibrating frame |

**Why the efficiency figure halves and why it is not yet a finding.** 0.323 Wh over the 43.92 m of
the mission window is **7.37 mWh/m**, against 15.5 mWh/m for the 16:50 try-out — "twice as efficient
per metre". (The report's 7.1 mWh/m divides the same energy by the 45.33 m of the *armed* window; the
3 % difference is the 20 s of armed idle. Use either, but say which.) The reason is
almost entirely the **start/stop cost**: a one-waypoint run spends most of its energy accelerating
from rest and stopping, while a three-leg run spends its time at cruise. That is a real effect and
it is the beginning of the campaign's energy-vs-distance curve (15.5 → 7.1 → 5.4 → 4.1 Wh/km across
the five flights), but with two points and an uncalibrated current sensor it is a **hypothesis**.
The mass-normalised form, 2.75 mWh/(kg·m), is the one that survives a hull or ballast change and
should be the number carried forward.

**B3, as it stood at the time.** 0.24 A mean in `AUTO`, 14.71 A peak under manual throttle in the
same log: one of the two must be wrong. It turned out to be neither — `USV-20261226-03` §7.2 drove
both thrusters to their PWM endpoints and measured **10.15 A with 1.74 V of sag**, giving the same
source resistance as the 0.16 A cruise readings (0.170 vs 0.174 Ω), and closed C3: the sensor is
correct and the cruise really does draw ~4 W. That closure is *later evidence*; this notebook keeps
the lower-bound wording because that is what the data supported on 23 Dec.
"""))

cells.append(md("## 7. After `Mission Complete` — armed in `AUTO`, failsafe, `HOLD` (B4, B5, B6)"))

cells.append(md("""**What is studied and why.** The mission ends at 16:58:14.9 and the *interesting* part starts
there. Criterion 6 of the report's §2 — "disarmed by the operator, no failsafe during `AUTO`" — is
the only criterion with safety content, and it is the one that failed. This cell reconstructs
exactly what the vehicle did between `Mission Complete` and the operator regaining control, because
the answer is a chain of *missing* configuration, not a fault.

**What this run shows.**

* **The vehicle stayed armed in `AUTO`** after `Mission Complete` and kept station for **26.0 s**
  until the RC link dropped (`MIS_DONE_BEHAVE = 1` is "hold", but no mode change and no disarming
  occurred — **B4**).
* **The failsafe produced `HOLD`, not `RTL`**, although `FS_ACTION = 2` (**B5**). `HOLD` is a
  perfectly safe response for a boat and a defensible one for the firmware to choose; the finding is
  that the *parameter says something else*, so the recovery procedure cannot be written from the
  parameter list.
* **The vehicle then sat in `HOLD` for 95.0 s** until the link returned, and **49.6 s more** until
  the operator moved it to `MANUAL` — **144.6 s of armed, unattended, stationary boat** between
  `Mission Complete` and human control.
* **Recovery of the drift question.** Those 95.0 s are also the cleanest *current* measurement in the
  log: with both thrusters at trim (PWM 1500/1500) the hull drifted **3.3 cm/s toward 292°**.
* **Every arming in this session carried `Warning: Arming Checks Disabled`** (**B6**) — including
  the 16:53:44 one that happened with a live mission loaded and the mode on `AUTO` (§2).

**What to look for.**

* **The clock, not the modes.** The report quotes "held 95 s"; the number that matters for a safety
  review is 16:58:14.9 → 17:01:05.5 = **170.6 s** from mission end to human control.
* **`HOLD` is an *armed* mode.** The boat is not drifting to a stop; the controller is actively
  holding position. That is why the drift window has to be checked against `RCOU` before it is
  believed, and why "unattended" is worse here than it sounds.
* **A firmware banner at 17:00:21.5**, in the middle of the `HOLD`. The log continues, so it is a
  re-initialisation of a subsystem, not a reboot — the third such banner in this session (16:29:21,
  16:43:04, 17:00:21).
"""))

cells.append(code("""print('--- mode and arming timeline around the end of the mission ---')
mm = mode[(mode.t >= T_WP3 - 30) & (mode.t <= 3210)].copy()
mm['utc'] = mm.utc.dt.strftime('%H:%M:%S.%f').str[:-3]
display(mm[['t','utc','mode_name','ModeNum','Rsn']].reset_index(drop=True))
ms = logs['MSG']
sm = ms[(ms.t >= T_WP3) & (ms.t <= 3210)].copy()
sm['utc'] = sm.utc.dt.strftime('%H:%M:%S.%f').str[:-3]
display(sm[['t','utc','Message']].to_string(index=False))

print(f"armed in AUTO after Mission Complete : {T_FS-T_WP3:.1f} s  (B4)")
print(f"in HOLD until the link returned      : {T_FSCLR-T_FS:.1f} s")
print(f"HOLD -> MANUAL after the link        : {T_MAN-T_FSCLR:.1f} s")
print(f"mission complete -> human control    : {T_MAN-T_WP3:.1f} s = {(T_MAN-T_WP3)/60:.1f} min")
print(f"arming banners 'Arming Checks Disabled' in the whole session: "
      f"{int((ms.Message.str.contains('Arming Checks')).sum())}")

# the HOLD window is the cleanest current measurement of the block: both thrusters at trim
hold = pos[(pos.t >= T_FS) & (pos.t <= T_FSCLR)]
rh   = logs['RCOU'][(logs['RCOU'].t >= T_FS) & (logs['RCOU'].t <= T_FSCLR)]
dt_h = float(hold.t.iloc[-1] - hold.t.iloc[0])
ve   = float((hold.E.iloc[-1] - hold.E.iloc[0]) / dt_h)
vn   = float((hold.N.iloc[-1] - hold.N.iloc[0]) / dt_h)
print(f"drift during HOLD: {dt_h:.1f} s, {100*np.hypot(ve,vn):.2f} cm/s toward "
      f"{(np.degrees(np.arctan2(ve, vn)) + 360) % 360:.0f} deg, "
      f"PWM {rh.C1.mean():.0f}/{rh.C3.mean():.0f} us")

fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
tl = logs['THR'][(logs['THR'].t >= T_WP3-20) & (logs['THR'].t <= 3210)]
rr = logs['RCOU'][(logs['RCOU'].t >= T_WP3-20) & (logs['RCOU'].t <= 3210)]
axes[0].plot(rr.t, rr.C1, lw=1.0, label='C1 right'); axes[0].plot(rr.t, rr.C3, lw=1.0, label='C3 left')
axes[0].axhline(1500, c='gray', ls='--', lw=.9)
axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8, ncol=3)
axes[0].set_title('After Mission Complete: thrusters at trim, armed, in AUTO then HOLD')
axes[1].plot(tl.t, tl.ThrOut, lw=1.0, color='tab:blue')
axes[1].axhline(0, c='k', lw=.7, ls=':')
axes[1].set_ylabel('throttle out [%]'); axes[1].set_xlabel('t [s]')
for ax in axes:
    for tt, lab in ((T_WP3,'Mission Complete'), (T_FS,'Radio Failsafe -> HOLD'),
                    (T_FSCLR,'failsafe cleared'), (T_MAN,'HOLD -> MANUAL')):
        ax.axvline(tt, color='gray', ls=':', lw=.9)
        ax.annotate(lab, (tt, ax.get_ylim()[1]), rotation=90, fontsize=7, va='top', ha='right')
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading this output

| Interval | Duration | What the vehicle was doing |
|---|---|---|
| `Mission Complete` → radio failsafe | **26.0 s** | **armed, in `AUTO`, holding station** (B4) |
| radio failsafe → failsafe cleared | **95.0 s** | in `HOLD` — armed, unattended, thrusters at trim (B5) |
| failsafe cleared → `HOLD` → `MANUAL` | **49.6 s** | still in `HOLD`, link already back |
| **`Mission Complete` → human control** | **170.6 s** | **2 min 51 s** of armed, unattended boat after the mission was over |

**B4 and B5 are one story with two parameters.** `MIS_DONE_BEHAVE = 1` and `FS_ACTION = 2` both read
as "do something sensible at the end", and the log shows the vehicle doing something else: staying
in `AUTO` after completion, and entering `HOLD` (not `RTL`) on RC loss. Neither is dangerous *for a
boat in a reservoir* — `HOLD` is arguably the safer of the two — but the parameters cannot be used
to predict behaviour, and that is what makes them findings rather than preferences.

**B6 is the one that compounds.** `Warning: Arming Checks Disabled` appears on **all 10 armings** of
this 53.9 min log, including the 16:53:44 one that happened with a live 4-item mission and the mode
selector on `AUTO` (§2). The checks that would have flagged an asymmetric thruster or an inconsistent
compass/mount *before launch* were off on every single arming of both sessions.

**The drift measurement is a by-product, and it is worth keeping.** 3.3 cm/s toward 292° over 95.0 s
with both thrusters at exactly 1500 µs is the cleanest unpowered window in the 23 Dec log. Set
against the 0.162 m/s mission speed it is **2 %** — an order of magnitude too small to explain
anything in §4, which is the same conclusion the 26 Dec session reaches with four windows and 441 s
(`USV-20261226-01` §6: ≈ 1 cm/s toward 266°).

**What would have made this section empty.** A `MIS_DONE_BEHAVE` that disarms or holds *with a mode
change*, and an `FS_ACTION` that matches what the firmware actually does. Both are SITL-verifiable in
one afternoon and cost nothing to fly again.
"""))

cells.append(md("## 8. Summary table for the report"))

cells.append(md("""**What is studied and why.** Everything above, condensed into the rows that go into the report's
executive summary and metadata, so that a reader who trusts *only* this cell still reaches the
report's verdict.

**What to look for.** The table is deliberately organised as **execution first, then quality, then
termination** — because that is the order in which the run's result should be read: the mission was
flown, the tracking was as good as the sensors can tell, and the safety behaviour failed.

**The one asymmetry to keep in mind.** Eight of the twelve rows are good: 3/3 waypoints, CTE
0.218 m RMS, speed within 10 %, authority at 26 %, a clean DGPS fix and no failsafe *during* the
mission. The rows that decide the verdict are the last two — `armed through Mission Complete` and
`HOLD instead of RTL` — and they are procedural, not dynamical.
"""))

cells.append(code("""summary = pd.DataFrame({'Metric': [
    'Armed / mission / after-completion windows',
    'Planned path (3 legs)',
    'Flown path / path-net ratio',
    'Waypoints reached (and radius at which)',
    'Cross-track error RMS / max',
    'Heading error mean, legs 1 / 2 / 3',
    'Heading vs GNSS course: mean / sd / beyond +-20 deg',
    'Speed commanded / EKF / GPS',
    'Differential thrust C1 - C3',
    'Authority / throttle used',
    'Pack voltage, energy (lower bound)',
    'Energy per metre and per kg.m',
    'GNSS sats / HDOP / fix',
    'Yaw rate RMS / peak (share of 120 deg/s)',
    'Attitude offset (roll / pitch, sigma)',
    'Failsafes during the mission',
    'State at Mission Complete',
    'Failsafe action observed / parametrised'],
  'Value': [
    f'{RUN1-RUN0:.1f} / {MOT1-MOT0:.1f} / {T_FS-T_WP3:.1f} s',
    f'{sum(planned):.2f} m in 3 legs',
    f'{misp:.2f} m ({misp/sum(planned):.2f}x)',
    f"3 / 3, at {min(x['wpdist_last_sample'] for x in acc):.2f}-{max(x['wpdist_last_sample'] for x in acc):.2f} m",
    f'{np.sqrt((n.XTrack**2).mean()):.3f} / {n.XTrack.abs().max():.3f} m',
    ' / '.join(f"{l['h_mean']:+.1f} deg" for l in legs),
    f'{mcr.err.mean():+.1f} deg / {mcr.err.std():.1f} deg / {100*(mcr.err.abs()>20).mean():.1f} %',
    f'{t_.DesSpeed.mean():.3f} / {t_.Speed.mean():.3f} / {g.Spd.mean():.3f} m/s',
    f'{(r.C1-r.C3).mean():+.1f} +- {(r.C1-r.C3).std():.1f} us',
    f'{100*np.abs(r.C1-r.C3).max()/400:.1f} % / {t_.ThrOut.abs().mean():.1f} %',
    f'{b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V, {E:.3f} Wh',
    f'{1e3*E/misp:.2f} mWh/m / {1e3*E/misp/2.593:.2f} mWh/(kg.m)',
    f'{g.NSats.mean():.1f} / {g.HDop.max():.2f} / status {sorted(set(g.Status.astype(int)))[0]} (DGPS)',
    f'{np.sqrt((yaw_rate**2).mean()):.2f} / {np.abs(yaw_rate).max():.2f} deg/s ({100*np.abs(yaw_rate).max()/120:.0f} %)',
    f'{a.Roll.mean():+.2f} / {a.Pitch.mean():+.2f} deg (sigma {a.Roll.std():.2f} / {a.Pitch.std():.2f})',
    'none during AUTO (first failsafe 26.0 s after completion)',
    'armed, in AUTO, no disarm (B4)',
    f"HOLD on RC loss (B5); FS_ACTION = 2 = RTL"]})
display(summary.set_index('Metric'))

print('Report mapping:  Sec 1 metadata <- this table;  Sec 3 timeline <- section 2;')
print('                 Sec 4 GNC <- sections 3-5 (B1, B7 corrected);  Sec 5 power <- section 6;')
print('                 Sec 6 anomalies <- B1/B2/B3 here, B4/B5/B6 in section 7;')
print('                 Sec 8.4 order: B3 -> B2 -> B1, then B4/B5, then B6, then RTK.')"""))

cells.append(md("""### Reading this output — hand-off to the report

| Report section | Fed by | Headline |
|---|---|---|
| §1 metadata | §0, §2 | 4 items, 34.19 m planned, announced 16:52:52, two armings before `AUTO` |
| §2 criteria | §4, §7 | 3/3 WPs ☑ · CTE 0.218 m ☑ · speed −10 % ☑ · handover overshoot ⚠️ · ending state ☐ |
| §3 timeline | §2 | `AUTO` 16:54:44.5 → 16:55:53.4 / 16:56:46.0 / 16:58:14.9 → failsafe 16:58:40.9 |
| §4 GNC | §3–§5 | path 45.33 m (1.32×) · CTE **0.218 m RMS** · heading −19.1/−4.5/+8.7° (B1) · 11 % of yaw authority |
| §5 power | §6 | **+71.7 µs** (B2) · 0.24 A (B3, lower bound) · 7.14 mWh/m · DGPS only |
| §6 anomalies | §4–§7 | B1–B3 in §4/§6, B4–B6 in §7, **B7 corrected in §4** |
| §8 conclusion | all | **objective achieved, qualification deferred** |

**The three sentences the report can defend from this notebook:**

1. The vehicle executed a **three-leg** mission end to end with **0.218 m RMS** cross-track and a
   **−0.003 m** mean error — chaining legs did not degrade guidance relative to the single-leg run.
2. The residual heading error **changes sign with turn direction** (−19.1° / −4.5° / +8.7°) while
   only **11 %** of the available yaw rate is used: the steering loop is **under-damped, not
   authority-limited**, and the fix is `ATC_STR_RAT_D`.
3. Everything that failed in this block is **configuration and procedure**: armed in `AUTO` after
   completion (B4), `HOLD` where `FS_ACTION = 2` promises `RTL` (B5), arming checks off on every
   arming (B6) — and the one reported mechanism that is *not* real, the 3 m `WP_RADIUS` acceptance
   (B7), which the log replaces with an acceptance at **0.1 m**.

**What would change the verdict.** Current-sensor calibration (B3), a static thrust-asymmetry
measurement (B2), `ATC_STR_RAT_D` tuned against the 12–15 s residual of §5 *after* B2 is removed,
`MIS_DONE_BEHAVE`/`FS_ACTION` verified in SITL, arming checks restored, and RTK before any absolute
accuracy claim. None of them is a vehicle problem — all six are software, bench work or a checklist.

---
**Back to the report →** [`../reports/2026-12-23_1654_USV_3waypoint_report.md`](../reports/2026-12-23_1654_USV_3waypoint_report.md)
(`USV-20261223-02`) — every figure in this notebook is reproduced there as Figures 1–5 with the
measurements stated in engineering units and the anomalies numbered (B1–B7).
"""))

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata['kernelspec'] = {'display_name': 'Python 3 (argus_v1 .venv)', 'language': 'python',
                             'name': 'python3'}
nb.metadata['language_info'] = {'name': 'python', 'version': '3.12'}

out = P.NOTEBOOKS / '2026-12-23_1654.ipynb'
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
