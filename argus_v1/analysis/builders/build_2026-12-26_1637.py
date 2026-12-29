"""Build + execute the run-specific notebook for the 26 Dec 2026 16:37 four-waypoint run.

Mirrors analysis/builders/build_2026-12-26_1702.py: same kernelspec, same assertion on it, same
"section rationale -> code -> reading the output" pattern.

Out: notebooks/2026-12-26_1637.ipynb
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

cells.append(md("""# USV Log Analysis — 26 Dec 2026, **16h37 four-waypoint mission**
### ArduPilot DataFlash (`.BIN`) + QGroundControl (`.tlog`)

Run-specific adaptation of `templates/notebook.ipynb`, pre-configured for the
**26 Dec 2026, 16:37:30 → 16:43:10 UTC** block of the 74 log — the campaign's first **closed
four-waypoint mission**, in water with a measurable ~1 cm/s set.

| | |
|---|---|
| **DataFlash** | `data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (206.8 MB, 16:26:23 – 17:25:00) |
| **Telemetry** | `data/raw/2026-12-26/qgc_2026-12-26 17-26-02.tlog` (16:24:44 – 17:26:02) |
| **Firmware** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · Pixhawk 6C |
| **Report** | [`../reports/2026-12-26_1637_USV_4waypoint_report.md`](../reports/2026-12-26_1637_USV_4waypoint_report.md) — full field-test report (`USV-20261226-01`) |
| **Video** | “Autonomous USV – Four-Waypoint Mission in Open Water \\| Current Conditions” — <https://www.youtube.com/watch?v=rq8Lrq9q8xE> |
| **Metrics** | `metrics/2026-12-26_1637.json` (`uv run python analysis/metrics.py --run 2026-12-26_1637`) |

**Differences vs. the generic template**

* There is **no `XTRK` message** in this build — cross-track error is read from **`NTUN.XTrack`**.
* `ATT.DesYaw` is **not** populated in Rover `AUTO`, so heading error is referenced to the
  bearing-to-waypoint (`NTUN.WpBrg`); the *instrument* check uses `GPS.GCrs` instead (§5).
* `NTUN.Yaw` is in **centi-degrees**, `NTUN.WpBrg` in degrees.
* **One boot, three missions, one arming.** This `.BIN` contains blocks #1 (16:37, **this run**),
  #2 (17:02) and #3 (17:15). The vehicle was armed continuously for **36 min 23 s** and flew all
  three; the other two blocks have their own notebooks and are used here only as context and as
  repeatability evidence (12 legs, §7).
* The `.BIN` is parsed once and cached to CSV (`data/cache/2026-12-26/`) so cells re-run in seconds.

**How to read this notebook.** Every section opens with a short *what is studied and why* note,
filled with **this run's real numbers**: the quantity being measured, the failure mode it exposes,
and what the value we actually got means. Read the note first — it tells you which numbers carry
weight in the report and which are noise. Two sections decide the verdict: §4 shows that the
navigation result is the **best of the campaign**, and §5 shows that the **heading channel it was
measured with is not trustworthy**.
"""))

cells.append(md("## 0. Setup and run definition"))

cells.append(md("""**What is studied and why.** This cell computes nothing: it fixes the *frame of reference*
every later number depends on.

* **Absolute time.** `TimeUS` counts from boot, so `t = 0` is a power-on event, not a wall clock.
  The anchor is recovered by a least-squares fit of the GPS week/ms fields (`GWk`/`GMS`) in the
  `GPS` messages against `t`, giving
  `UTC = 2026-12-26 00:00 + (1.0000211·t + 59183.221) s` — `t = 0` at **16:26:23.2** — with a
  residual σ of **14 ms**. The slope matters: the `.BIN` clock runs 2.1e-5 fast, which is 74 ms over
  this log.
* **Phase constants.** `T_ARM`, `T_AUTO`, `T_WP1…T_WP4` are read off the firmware's own `MSG` lines
  (`Throttle armed`, `Mission: 1 WP`, `Reached waypoint #1…#4`, `Mission Complete`) at
  666.98 / 667.74 / 744.06 / 830.80 / 909.58 / 1007.58. Segmenting from events, not from eyeballing
  a plot, is what makes the run window defensible.
* **Two windows, deliberately.** `RUN0..RUN1` is the **armed** window (340.6 s) and `MOT0..MOT1` the
  **mission** window (339.8 s). They differ by only **0.78 s** because this run was armed *and*
  engaged almost simultaneously — the opposite of the 23 Dec block, where 20 s of armed idle sat
  between the two events. Quoting the wrong one on 23 Dec cost 9 % of the speed figure; here it is
  harmless, and it is worth seeing why.
* **The disarm is 10.7 min after the mission.** `T_DISARM = 2850.42` (17:13:53.7) — the vehicle sat
  in `AUTO` after `Mission Complete` and then flew the 17:02 mission on the same arming (§8, C4).

**What to look for.** The printed durations must come out at **340.6 s** armed, **339.8 s** of
mission and **0.8 s** between the two. If they do not, stop and fix the constants here.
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

BIN_PATH = 'data/raw/2026-12-26/pixhawk_6c_00000074.BIN'
CACHE    = 'data/cache/2026-12-26'
MSGS     = ['POS','GPS','ATT','BAT','RCOU','NTUN','THR','MODE','MSG','VIBE','CMD','ORGN','POWR']

# --- absolute-time anchor: UTC = 2026-12-26 00:00 + (slope*t + offset) s, fit residual ~14 ms
UTC_SLOPE, UTC_OFF = 1.0000211, 59183.221      # t = 0  ->  16:26:23.2
def to_utc(t):
    return pd.Timestamp('2026-12-26') + pd.to_timedelta(UTC_SLOPE * np.asarray(t) + UTC_OFF, unit='s')

# --- phase constants (boot-relative seconds), all read from MSG / MODE
T_ARM    = 666.98       # 16:37:30.2  Throttle armed
T_AUTO   = 667.74       # 16:37:31.0  Mission: 1 WP
T_WP1    = 744.06       # 16:38:47.3  Reached waypoint #1
T_WP2    = 830.80       # 16:40:14.0  Reached waypoint #2
T_WP3    = 909.58       # 16:41:32.8  Reached waypoint #3
T_WP4    = 1007.58      # 16:43:10.8  Reached #4 / Mission Complete
T_DISARM = 2850.42      # 17:13:53.7  Throttle disarmed  (after the 17:02 mission, same arming)
RUN0, RUN1 = T_ARM, T_WP4          # 340.6 s  armed
MOT0, MOT1 = T_AUTO, T_WP4         # 339.8 s  mission

# the two repeats inside the same boot (AUTO engage .. last waypoint), used in sections 2/7
REP = {'B': (2171.96, 2318.20, 2384.72, 2430.10, 2490.60),
       'C': (2930.74, 2988.42, 3031.78, 3082.68, 3129.28)}

for name, tt in [('armed', T_ARM), ('AUTO engaged', T_AUTO), ('WP1 reached', T_WP1),
                 ('WP2 reached', T_WP2), ('WP3 reached', T_WP3), ('WP4 / complete', T_WP4),
                 ('disarmed', T_DISARM)]:
    print(f'{name:16s} t={tt:7.2f}  {to_utc(tt):%H:%M:%S.%f}'[:-3])
print(f'armed {RUN1-RUN0:.1f} s | mission {MOT1-MOT0:.1f} s | arm->AUTO {MOT0-RUN0:.1f} s | '
      f'armed after completion {T_DISARM-T_WP4:.1f} s = {(T_DISARM-T_WP4)/60:.1f} min')
print('interpreter', sys.executable)"""))

cells.append(md("""### Reading this output

Seven lines, and each one is a claim the report makes:

| Line | Value | Why it matters |
|---|---|---|
| `armed` | 16:37:30.2 | the run starts here — an arming **inside** a 36 min armed session (§8) |
| `AUTO engaged` | 16:37:31.0 | `0.8 s` after arming: the operator armed *and* engaged in one movement |
| `WP1 … WP4` | 16:38:47.3 / 16:40:14.0 / 16:41:32.8 / 16:43:10.8 | four legs of **76.3 / 86.7 / 78.8 / 98.0 s** |
| `disarmed` | 17:13:53.7 | **30 min 43 s after this mission ended** — because the 17:02 mission came first |
| last line | `340.6 / 339.8 / 0.8 s` | armed, mission, and the gap between them |

The timestamps are within ±14 ms of true UTC (the fit residual). The *durations* — which is what
every metric uses — are exact to the ≈0.1 s sampling of `MSG`. Two decimal places on `16:37:31.00`
is honest only to ±14 ms; do not quote more.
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

**What to look for.** Three `AUTO` missions inside one boot: **16:37 (this run)**, 17:02 and 17:15.
Nothing is reloaded between them — one arming, three plans — which is why this log is the only place
in the campaign where the *same* vehicle, gains and battery produce **twelve** comparable legs. §7
uses all twelve; §4 uses the four of this run.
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
the intended fast path. They are shared with the 17:02 and 17:14 notebooks, so all three describe
the *same* parsed log and cannot drift apart in their time base.

**Second, the counts**, expressed as rates over the 3517 s session:

| Message | Count | Rate | Reading |
|---|---|---|---|
| `ATT` / `POS` | 171 370 | **≈ 49 Hz** | full-rate attitude and position ground truth |
| `GPS` | 17 136 | 4.9 Hz | healthy u-blox stream — but `Status = 3` for the first 116 s of this run (§6, C5) |
| `BAT` / `RCOU` / `NTUN` / `THR` | 34 274 | 9.7 Hz | one batch per control cycle |
| `VIBE` | 68 548 | 19.5 Hz | accelerometer health |
| `MODE` | 25 | — | mode changes; the failsafes carry `Rsn = 25`, GCS changes `Rsn = 2` |
| `MSG` | 99 | — | the event text log — the source of every phase constant above |
| `CMD` | 23 | — | a 4-item plan read from storage at boot, then **three** uploads (5, 9 and 5 items) |

**What is missing is informative too.** There is **no `XTRK` message** (Rover logs cross-track inside
`NTUN`), **no `CAM` message** (no camera backend was configured — that is finding D1 of the 17:02
report, not this run's problem), and `ATT.DesYaw` is not populated in `AUTO`, so there is no
"desired heading" to compare against. Every heading statement below is therefore referenced either
to the line-of-sight bearing (`NTUN.WpBrg`) or to the GNSS course (`GPS.GCrs`) — and §5 shows that
on this day those two disagreed by up to 45°.
"""))

cells.append(md("## 2. Mission plan and event timeline"))

cells.append(md("""**What is studied and why.** `CMD`, `MODE` and `MSG` together are the **audit trail**: what was
uploaded, what the autopilot was asked to do, and when it did it. This block is the *first* of three
in the log, so the audit trail also answers a question no single-run analysis can: **how the three
missions relate** — which arming carried them, which plans were uploaded when, and where the vehicle
was between them.

**What this run shows.**

* **5 items uploaded at 16:35:15.5** (`Flight plan received`) — 2 min 15 s before the arming.
  `CMD` carries them with `CTot = 5`: **sequence 0 is the home slot**, sequences 1–4 the four
  waypoints. **All five are `NAV_WAYPOINT` (`CId 16`)** — no `TAKEOFF`, no `RTL`, no camera command.
  The plan is a closed loop of four legs and nothing else.
* **The vehicle was armed at 16:37:30.2 and in `AUTO` 0.8 s later**, with `GUIDED` flickering for
  0.24 s in between (`MODE` 15 at 16:37:29.76). `Warning: Arming Checks Disabled` on the way in.
* **An earlier `AUTO` engagement while disarmed**: `Mission: 1 WP` at 16:36:15.7, disarm at
  16:36:36.5 — the operator armed the mission 1 min before the boat was ready. Nothing moved (it was
  disarmed), but it is the third arming-mode oddity of the two days (§8).
* **Four legs, then `Mission Complete` at 16:43:10.8** — and the mode **stays `AUTO`**: no `HOLD`, no
  disarm, no return. The vehicle sits armed at zero commanded speed for **19 min 10 s** until the
  next plan is uploaded (§8, C4).

**What to look for.** Read the `CId` column of the plan: five waypoints, no behaviour item. Then read
the gap between `Mission Complete` (16:43:10.8) and the next `Flight plan received` (17:02:20.4):
**19 min 10 s of an armed boat with nothing to do**. That gap is the C4 finding, and it is visible in
the audit trail before a single metric is computed.
"""))

cells.append(code("""cmd  = logs['CMD']
mode = logs['MODE'].copy()
ROVER = {0:'MANUAL',1:'ACRO',3:'STEERING',4:'HOLD',5:'LOITER',6:'FOLLOW',7:'SIMPLE',8:'DOCK',
         9:'CIRCLE',10:'AUTO',11:'RTL',12:'SMART_RTL',15:'GUIDED',16:'INITIALISING'}
mode['mode_name'] = mode['Mode'].map(ROVER).fillna(mode['Mode'].astype(str))

CIDS = {16:'NAV_WAYPOINT', 20:'NAV_RETURN_TO_LAUNCH', 22:'NAV_TAKEOFF', 206:'DO_SET_CAM_TRIG_DIST'}
# the announcements, with the item count of the plan written at that instant
fp = logs['MSG'][logs['MSG'].Message.str.contains('Flight plan received')]
for row in fp.itertuples():
    ctot = cmd[(cmd.t >= row.t - 0.1) & (cmd.t <= row.t + 1.0)].CTot
    print(f"Flight plan received {row.utc:%H:%M:%S.%f}"[:-3] + f"  ->  CTot = {sorted(set(ctot.astype(int)))}")
print('plus a 4-item plan read from storage at boot (CMD at t = 0), left there by the previous session')
plan = cmd[(cmd.CTot == 5) & (cmd.t < 1000)].copy()
plan['command'] = plan.CId.map(CIDS).fillna(plan.CId.astype(str))
display(plan[['CNum','command','Prm1','Prm2','Prm3','Lat','Lng','Frame']]
        .rename(columns={'CNum':'seq'}).reset_index(drop=True))

print('--- MODE for the first 1080 s of the boot (Rsn 2 = GCS, 25 = radio failsafe) ---')
m = mode[mode.t < 1080]
display(m[['t','utc','mode_name','ModeNum','Rsn']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]).reset_index(drop=True))

print('--- MSG from the boot to the end of this run ---')
ms = logs['MSG']
display(ms[ms.t < 1080][['utc','Message']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S')).to_string(index=False))"""))

cells.append(md("""### Reading this output

**The plan, in one line:** `home → WP1 → WP2 → WP3 → WP4`, four legs of 13.5 / 15.1 / 12.2 / 14.5 m,
**55.3 m planned**, all `NAV_WAYPOINT`. Sequence 0 is the home slot QGroundControl writes ahead of
the plan; the report numbers the items 1–4 from sequence 1, which is also what the firmware prints as
`Mission: N`.

**The timeline you can defend in the report:**

| Time | Mode | Event | `t` |
|---|---|---|---|
| 16:26:23 | — | autopilot boot (`ArduRover V4.7.3`); no reboot for the rest of the log | 0.0 |
| 16:26:44.6 | `MANUAL` | armed #1 — `Warning: Arming Checks Disabled` (all four armings carry it) | 21.4 |
| 16:31:35.6 | `HOLD` | `Radio Failsafe` → `HOLD` (mode 4), cleared **0.2 s later** (bench noise) | 312.4 |
| 16:32:26.8 → 16:32:54.6 | `MANUAL` | disarm / re-arm (setup) | 363.5 / 391.3 |
| **16:35:15.5** | `MANUAL` | **`Flight plan received`** — 5 items (home + 4 WPs) | 532.3 |
| 16:36:15.7 | `AUTO` | `Mission: 1 WP` **while disarmed**; disarm at 16:36:36.5 | 592.4 / 613.3 |
| **16:37:30.2** | `MANUAL` | **`Throttle armed`** (`GUIDED` 0.24 s earlier → `AUTO` 0.78 s later) | 666.98 |
| **16:37:31.0** | `MANUAL` → **`AUTO`** | **`Mission: 1 WP`** — the mission reported here starts | 667.74 |
| 16:38:47.3 | `AUTO` | `Reached waypoint #1` → `Mission: 2 WP` (leg 1: 76.3 s) | 744.06 |
| 16:40:14.0 | `AUTO` | `Reached waypoint #2` → `Mission: 3 WP` (leg 2: 86.7 s) | 830.80 |
| 16:41:32.8 | `AUTO` | `Reached waypoint #3` → `Mission: 4 WP` (leg 3: 78.8 s) | 909.58 |
| **16:43:10.8** | `AUTO` | **`Reached waypoint #4` / `Mission Complete`** — stays armed in `AUTO` (C4) | 1007.58 |
| 16:51:21 / 16:55:52 | `AUTO` | GCS re-connect re-sync (`New fence`, `GPS 1: probing`) — no mode change | 1498 / 1770 |
| 17:02:20.4 | `AUTO` | next `Flight plan received` — **19 min 10 s after completion** | 2157.18 |
| 17:13:53.7 | `AUTO` | `Throttle disarmed` — after the 17:02 mission, **36 min 23 s** after the arming | 2850.42 |

**Two things this table settles that the report's §3.1 states more loosely.**

1. **The plan arrived at 16:35:15.5, not at the arming.** The `CMD` rows carry the same timestamp as
   the `MSG` announcement here (they are written by the GCS upload, not re-sent), so the two agree —
   unlike the 23 Dec block, where the `CMD` store lagged the announcement by 52 s.
2. **The mode never left `AUTO` between `Mission Complete` and the next upload.** Not "the operator
   chose to stay": nothing changed the mode, because `MIS_DONE_BEHAVE = 1` produces no mode change
   in this build (§8).
"""))

cells.append(md("## 3. Trajectory (local ENU) and mission geometry"))

cells.append(md("""**What is studied and why.** `POS` (`Lat`/`Lng` → local East/North) is the cheapest honest check of
guidance: the line the hull *sailed*, overlaid on the line it was *told* to sail. For a *closed*
four-waypoint loop there are two extra questions the geometry answers immediately: whether the path
excess is cornering or wandering, and whether each leg is a **straight line** — which is what lets §5
argue that a 45° heading discrepancy is an instrument fault and not a crab.

**What this run shows.**

* **65.59 m of path** in the mission window against **55.38 m** planned ⇒ ratio **1.18×** (65.64 m
  over the armed window, 1.19× — the same, because arming and engagement were 0.8 s apart).
* The excess is **not wandering**: per leg, path/net = **1.14 / 1.10 / 1.33 / 1.34**. Legs 1 and 2
  are nearly straight (10–14 % over the plan); legs 3 and 4 pay for the two big direction changes
  (E → NW, NW → SW).
* **Every leg is a straight line** to a total-least-squares residual of **0.07–0.20 m rms**, on legs
  of 12–15 m. That is the quantitative form of "the hull did not crab".
* The block fits in **27.3 m × 8.5 m**; the whole session in **35.0 m × 25.8 m**. The video title's
  "open water" is not supported by the track extent — the boat never left the basin.

**What to look for.**

* **The asymmetry between the leg pairs.** 1.14/1.10 against 1.33/1.34 is not noise; it is the
  corners. Legs 1 and 2 run east on nearly the same heading (93.8° → 84.8°), legs 3 and 4 turn by
  ~220° and ~70° respectively.
* **It is a *closed loop*.** The flight ends **5.27 m** from where it began — WP4 was placed beside
  WP1, so the four legs enclose an area instead of describing a transit. That is the geometry a
  survey would need, and it is why this plan is the only one in the campaign that could have been
  flown as a strip.
* **A ratio of 1.19 overall is *low* for legs this short.** With a 0.9 m turn radius and legs of
  12–15 m, 1.3–1.4 is what the same vehicle produced on 8–15 m legs two days earlier; this plan is
  the first with legs long enough for the corner to stop dominating.
* **Scale discipline.** With `GPS.Status = 3` for the first 116 s and DGPS only afterwards (C5),
  every position here carries ~0.5–1 m of error. The drawing answers "did it go where it was told".
"""))

cells.append(code("""pos = logs['POS'].copy()
LAT0, LON0 = pos.Lat.mean(), pos.Lng.mean()
pos['N'] = (pos.Lat - LAT0) * 111320.0
pos['E'] = (pos.Lng - LON0) * 111320.0 * np.cos(np.radians(LAT0))

def dist_m(p, q):
    return float(np.hypot((q[0]-p[0])*111320.0, (q[1]-p[1])*111320.0*np.cos(np.radians(LAT0))))

# planned geometry straight from the uploaded plan: chain every item that carries a position
def planned_from(plan_df):
    pts = [(r.Lat, r.Lng) for r in plan_df.itertuples() if not (r.Lat == 0.0 and r.Lng == 0.0)]
    legs = [dist_m(pts[i], pts[i+1]) for i in range(len(pts)-1)]
    return legs

planned = planned_from(plan.sort_values('CNum'))          # home -> WP1 -> ... -> WP4
print('planned legs [m]', [round(x, 2) for x in planned], '-> total', round(sum(planned), 2))

run = pos[(pos.t >= RUN0) & (pos.t <= RUN1)]
mis = pos[(pos.t >= MOT0) & (pos.t <= MOT1)]
path = float(np.hypot(np.diff(run.E), np.diff(run.N)).sum())
misp = float(np.hypot(np.diff(mis.E), np.diff(mis.N)).sum())
disp = float(np.hypot(mis.E.iloc[-1]-mis.E.iloc[0], mis.N.iloc[-1]-mis.N.iloc[0]))

def tls_resid(d):
    M = np.column_stack([d.E.to_numpy(), d.N.to_numpy()]); Mc = M - M.mean(0)
    _, _, vt = np.linalg.svd(Mc, full_matrices=False)
    r = Mc @ vt[1]
    return float(r.std()), float(np.abs(r).max())

TB = (MOT0, T_WP1, T_WP2, T_WP3, T_WP4)
rows = []
for i in range(4):
    d = pos[(pos.t >= TB[i]) & (pos.t <= TB[i+1])]
    p_ = float(np.hypot(np.diff(d.E), np.diff(d.N)).sum())
    n_ = float(np.hypot(d.E.iloc[-1]-d.E.iloc[0], d.N.iloc[-1]-d.N.iloc[0]))
    sd_, mx_ = tls_resid(d)
    rows.append(dict(leg=i+1, dur_s=round(TB[i+1]-TB[i], 1), plan_m=round(planned[i], 2),
                     path_m=round(p_, 2), net_m=round(n_, 2), ratio=round(p_/n_, 2),
                     tls_sd=round(sd_, 3), tls_max=round(mx_, 3)))
legs_geo = pd.DataFrame(rows)
display(legs_geo)
print(f"armed window {RUN1-RUN0:.1f} s: path {path:.2f} m ({path/sum(planned):.2f}x)")
print(f"mission window {MOT1-MOT0:.1f} s: path {misp:.2f} m vs {sum(planned):.2f} m planned "
      f"({misp/sum(planned):.2f}x), displacement {disp:.2f} m")
allsess = pos[(pos.t >= 0) & (pos.t <= pos.t.max())]
print(f"extent: block E-W {mis.E.max()-mis.E.min():.1f} m, N-S {mis.N.max()-mis.N.min():.1f} m | "
      f"whole session E-W {allsess.E.max()-allsess.E.min():.1f} m, N-S {allsess.N.max()-allsess.N.min():.1f} m")

fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
ax = axes[0]
for rn, T in REP.items():
    s = pos[(pos.t >= T[0]) & (pos.t <= T[-1])]
    ax.plot(s.E, s.N, lw=1.1, alpha=.75,
            color='tab:gray' if rn == 'B' else 'tab:olive', label=f'repeat {rn} (session context)')
ax.plot(mis.E, mis.N, lw=2.2, color='tab:blue', label='16:37 - four-waypoint AUTO')
for k, (la, lo) in enumerate([(r.Lat, r.Lng) for r in plan.sort_values('CNum').itertuples()]):
    x, y = (lo-LON0)*111320*np.cos(np.radians(LAT0)), (la-LAT0)*111320
    ax.plot(x, y, 'o', ms=8, color='k', zorder=5)
    ax.annotate('home' if k == 0 else f'WP{k}', (x, y), textcoords='offset points', xytext=(7, 5), fontsize=9)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('The closed loop, with the two repeats for context'); ax.legend(fontsize=8)

ax = axes[1]
ax.scatter(mis.E, mis.N, c=mis.t, cmap='viridis', s=4)
for i in range(4):
    d = pos[(pos.t >= TB[i]) & (pos.t <= TB[i+1])]
    ax.plot(d.E, d.N, lw=.8, color='k', alpha=.35)
    ax.annotate(f'leg {i+1}  {planned[i]:.1f} m', (d.E.median(), d.N.median()), fontsize=8,
                bbox=dict(fc='w', alpha=.7, ec='none'))
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('This run, coloured by time — four straight legs, two hard turns')
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

**Path / plan = 65.59 / 55.38 = 1.18×, and the per-leg table explains every metre of it.**

| Leg | Planned | Path | Net | Path/net | TLS rms / max | Reading |
|---|---|---|---|---|---|---|
| 1: home → WP1 (E) | 13.57 m | 13.86 m | 12.14 m | **1.14** | 0.110 / 0.302 m | straight; the plan starts 1.4 m behind the boat |
| 2: WP1 → WP2 (E) | 15.10 m | 16.45 m | 14.96 m | **1.10** | 0.070 / 0.168 m | the cleanest leg of the campaign |
| 3: WP2 → WP3 (NW) | 12.19 m | 15.95 m | 12.03 m | **1.33** | 0.141 / 0.383 m | 220° turn — the corner is the cost |
| 4: WP3 → WP4 (SW) | 14.52 m | 19.33 m | 14.40 m | **1.34** | 0.195 / 0.536 m | 70° turn, plus the WP4-close-to-WP1 geometry |
| **total** | **55.38 m** | **65.59 m** | **5.27 m** | **1.18** | — | a *closed loop*: it ends 5.3 m from where it started |

The plan recomputed here from the `CMD` coordinates reproduces the `metrics/2026-12-26_1637.json` values
(13.57 / 15.10 / 12.19 / 14.52, **55.38 m**) exactly — the two scripts share the same projection, so
there is no rounding caveat to carry.

**Why the TLS column carries the argument of §5.** A hull crabbing 45° across a 12 m leg would
depart from its own straight line by metres — a lateral excursion of `12·tan 45°`. The measured
residuals are **0.07–0.20 m rms** (0.17–0.54 m max), i.e. *two orders of magnitude* too small. The
path is straight; only the *reported heading* is not. (The report's §4.3 quotes 0.110 m rms /
0.287 m max for leg 3 — the same order, from a different fit window and reference line.)

**Left panel.** Four legs, a closed loop, and the two repeats in grey/olive occupying a *different*
part of the basin — the 16:37 plan is the easternmost of the three. Nothing here is bigger than a
35 × 26 m patch of reservoir, which is the honest answer to the video's "open water".

**Right panel.** Legs 1 and 2 run nearly parallel to the east; leg 3 turns ~220° onto the north-west
and leg 4 ~70° onto the south-west. That is the *design* feature of this mission: four markedly
different headings in 5 min 40 s, which is what makes it usable as a test of the current (§7) and as
a test of the heading reference (§5).

**Do not read accuracy from here.** ~1 m of DGPS scatter (and a 3D fix for the first 116 s); §4
quantifies tracking with `NTUN.XTrack`.
"""))

cells.append(md("## 4. Guidance (L1): cross-track — a corner metric, not a quality score"))

cells.append(md("""**What is studied and why.** The outer loop is judged on **cross-track error**, and the campaign's
habit of ranking runs by that single number is the thing this section is designed to break. The
metric is split into two windows: the **whole leg** (corner to corner) and the **cruise** window (the
middle 40 % of each leg, clear of both corners). If the two disagree, the headline CTE is a corner
metric and says more about the *plan* than about the controller.

**What this run shows.**

* **CTE: mean −0.045 m, |mean| 0.118 m, RMS 0.174 m, max 0.643 m** — the lowest RMS of the campaign
  (0.240 m on one leg, 0.218 m on three, **0.174 m on four**).
* **And the RMS is not evenly distributed.** Legs 3 and 4 carry 0.238 / 0.222 m whole-leg RMS while
  their **cruise** CTE falls to **0.052 / 0.115 m**. Legs 1 and 2 sit at 0.144 / 0.098 whole-leg and
  0.067 / 0.119 cruise. Most of the headline number is acquired **during the two hard turns**.
* **The CTE is not a current artefact.** The ambient set is ≈ 0.010 m/s (§7) and the achieved-minus-
  commanded speed has no significant bearing dependence; a controller following a 1 cm/s drift
  cannot produce 0.2 m of cross-track in a 12 m leg.
* **Waypoint acceptance is at ~0.1 m**, not at the `WP_RADIUS = 3 m` in `PARM` — the same
  parameter-vs-behaviour discrepancy measured on 23 Dec (see `notebooks/2026-12-23_1654.ipynb`).

**What to look for.**

* **Rank runs on cruise CTE, never on whole-leg CTE.** This is the campaign's best run *and* the one
  with the most corners per metre; two runs cannot be ordered on a number that is dominated by
  corner density. The defensible statement is "cruise CTE 0.05–0.12 m on all four legs", not
  "0.174 m beats 0.218 m".
* **The corner cost is a *time* problem, not a *gain* problem at the corner.** `ATC_STR_RAT_*` is
  unchanged since 23 Dec and the transient lasts ~25 s; on a 12 m leg at 0.17 m/s (70 s) that is a
  third of the leg spent recovering.
* **`WpDist` reaching 0** at each handover is the geometric proof of arrival — and, in this build,
  it reaches ~0.1 m rather than the 3 m radius (§4 of the 23 Dec notebook has the full argument).
"""))

cells.append(code("""ntun = logs['NTUN']
ntun['yaw_deg'] = ntun.Yaw / 100.0
ntun['brg_deg'] = ntun.WpBrg
ntun['h_err'] = ((ntun.yaw_deg - ntun.brg_deg + 180) % 360) - 180
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()

g  = logs['GPS'][(logs['GPS'].t >= MOT0) & (logs['GPS'].t <= MOT1)]
t_ = logs['THR'][(logs['THR'].t >= MOT0) & (logs['THR'].t <= MOT1)]
r  = logs['RCOU'][(logs['RCOU'].t >= MOT0) & (logs['RCOU'].t <= MOT1)]

# reported heading vs GNSS course — the C1 metric, computed over the whole log for section 7 reuse
mc_all = pd.merge_asof(logs['GPS'][['t','GCrs','Spd']].sort_values('t'),
                       logs['ATT'][['t','Yaw']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.3)
mc_all['err'] = ((mc_all.Yaw - mc_all.GCrs + 180) % 360) - 180
mc_all = mc_all[mc_all.Spd > 0.13].copy()

print(f"CTE   mean {n.XTrack.mean():+.3f} m | |mean| {n.XTrack.abs().mean():.3f} | "
      f"RMS {np.sqrt((n.XTrack**2).mean()):.3f} | max {n.XTrack.abs().max():.3f} m  (n={len(n)})")

LEGS = [(MOT0, T_WP1, '1: home -> WP1'), (T_WP1, T_WP2, '2: WP1 -> WP2'),
        (T_WP2, T_WP3, '3: WP2 -> WP3'), (T_WP3, T_WP4, '4: WP3 -> WP4')]
legs = []
for t0, t1, lab in LEGS:
    d = t1 - t0
    w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]
    w = w[w.WpDist > 2.0]
    c = ntun[(ntun.t >= t0+0.35*d) & (ntun.t <= t0+0.75*d)]
    cc = mc_all[(mc_all.t >= t0+0.35*d) & (mc_all.t <= t0+0.75*d)]
    tt = logs['THR'][(logs['THR'].t >= t0+0.35*d) & (logs['THR'].t <= t0+0.75*d)]
    rr = logs['RCOU'][(logs['RCOU'].t >= t0+0.35*d) & (logs['RCOU'].t <= t0+0.75*d)]
    legs.append(dict(leg=lab, dur_s=round(d, 1), n=len(w),
                     brg=round(w.brg_deg.median(), 1),
                     h_mean_w=round(w.h_err.mean(), 1),
                     h_rms_w=round(float(np.sqrt((w.h_err**2).mean())), 1),
                     cte_rms_w=round(float(np.sqrt((w.XTrack**2).mean())), 3),
                     cte_max_w=round(w.XTrack.abs().max(), 3),
                     cte_rms_c=round(float(np.sqrt((c.XTrack**2).mean())), 3),
                     h_err_c=round(c.h_err.mean(), 1),
                     err_c=round(cc.err.mean(), 1),
                     tar_c=round(tt.DesSpeed.mean(), 3), act_c=round(tt.Speed.mean(), 3),
                     thr_c=round(tt.ThrOut.mean(), 2), diff_c=round(float((rr.C1-rr.C3).mean()), 1)))
legs_df = pd.DataFrame(legs).set_index('leg')
display(legs_df)

print(f"cruise CTE RMS per leg: " + ', '.join(f"{x:.3f}" for x in legs_df.cte_rms_c) + " m")
pm = legs_df.act_c - legs_df.tar_c
print(f"speed offset per leg (EKF - commanded), cruise window: mean {pm.mean():+.4f} m/s, sd {pm.std():.4f} m/s")

print('--- waypoint acceptance (same measurement as the 23 Dec block) ---')
acc = []
for lab, tw in (('WP1', T_WP1), ('WP2', T_WP2), ('WP3', T_WP3), ('WP4', T_WP4)):
    w = ntun[(ntun.t >= tw-1.0) & (ntun.t < tw)]
    acc.append(dict(handover=lab, wpdist_last_sample=round(float(w.WpDist.iloc[-1]), 2),
                    wpdist_after_switch=round(float(ntun[(ntun.t >= tw) & (ntun.t <= tw+0.6)].WpDist.max()), 2)))
display(pd.DataFrame(acc).set_index('handover'))

fig, axes = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True)
axes[0].plot(n.t, n.WpDist, color='tab:blue', lw=1.0)
axes[0].axhline(3.0, ls='--', c='tab:red', lw=1.0, label='WP_RADIUS = 3 m (the parametrised radius)')
axes[0].set_ylabel('WpDist [m]'); axes[0].legend(fontsize=8)
axes[0].set_title('Distance to the active waypoint — the legs run to ~0.1 m, not to 3 m')
axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
axes[1].set_ylabel('Cross-track [m]')
for i, (t0, t1, _) in enumerate(LEGS):
    d = t1 - t0
    axes[1].axvspan(t0+0.35*d, t0+0.75*d, color='tab:green', alpha=.12,
                    label='cruise window (mid 40 %)' if i == 0 else None)
axes[1].legend(fontsize=8)
axes[2].plot(g.t, g.Spd, color='tab:green', lw=.9, label='GPS speed (Doppler)')
axes[2].plot(t_.t, t_.DesSpeed, color='tab:red', lw=1.0, ls='--', label='commanded')
axes[2].plot(t_.t, t_.Speed, color='tab:blue', lw=.8, alpha=.7, label='EKF speed')
axes[2].set_ylabel('m/s'); axes[2].set_xlabel('t [s]  (boot-relative)'); axes[2].legend(fontsize=8)
for ax in axes:
    for tt in (T_WP1, T_WP2, T_WP3, T_WP4):
        ax.axvline(tt, color='gray', ls=':', lw=1)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Verdict |
|---|---|---|
| CTE mean / \\|mean\\| | **−0.045 / 0.118 m** | ✅ unbiased scatter, no accumulating crab |
| CTE RMS / max | **0.174 / 0.643 m** | ⚠️ at the DGPS floor — relative comparison only |
| **Cruise** CTE RMS, legs 1–4 | **0.067 / 0.119 / 0.052 / 0.115 m** | ✅ **0.05–0.12 m** — the real tracking number |
| Whole-leg CTE RMS, legs 3 / 4 | 0.238 / 0.222 m | ⚠️ corner-dominated: 3–4× the cruise value |
| Speed commanded / EKF / GPS | 0.146 / 0.155 / **0.165 m/s** | ✅ **−8 %** vs `WP_SPEED = 0.18` |
| Speed offset per leg (EKF − cmd) | **−0.0020 ± 0.0055 m/s** | ✅ the speed loop absorbs the current completely |
| Waypoint acceptance | **0.05 / 0.14 / 0.21 / 0.12 m** | ❌ not the 3 m in `WP_RADIUS` |

**The headline of this section is a negative result, and it is the most useful one in the campaign.**
Ranking the five flights by CTE RMS gives 0.174 (this one) < 0.210 < 0.218 < 0.240 — and that order
is an *artifact*, because the runs differ in legs per metre: this mission has 4 corners in 55 m, the
16:50 try-out has 1 corner in 10.45 m. On the metric that is actually comparable — **cruise CTE** —
every run sits at **0.05–0.12 m RMS**, i.e. *the same* controller, and the differences between runs
are differences of geometry. If a decision has to be taken from the CTE, it must be taken from the
cruise column, and the honest summary is: **the vehicle holds a straight line to ~0.1 m on every
flight of the campaign; it needs ~25 s to recover from a hard turn.**

**And a second, quieter result.** The per-leg speed offset averages **−0.0020 m/s** with a **0.0055
m/s** spread while the water is moving at 0.010 m/s: over four legs on four headings, the speed loop
absorbed the entire set to within a centimetre per second. That is what makes the CTE a *controller*
result rather than a drift result (§7 quantifies the set itself). (The report quotes **+0.0002 ±
0.0070 m/s**, computed from the *rounded* per-leg means in `metrics/2026-12-26_1637.json`; the unrounded values
here are −0.0020 ± 0.0055. Same conclusion, one rounding step apart — worth knowing if the two
documents are ever compared line by line.)
"""))

cells.append(md("## 5. The attitude reference (C8) and the heading channel (C1)"))

cells.append(md("""**What is studied and why.** Two anomalies that turned out to be one job. **C8** is a constant
attitude offset: the vehicle reports **+11.65° of roll and −2.18° of pitch** for the entire session,
with the thrusters at rest. **C1** is the reported heading disagreeing with the GNSS course by up to
45°. This section measures both and connects them, because a wrong roll reference rotates the
magnetometer into a wrongly-tilted horizontal plane and therefore injects a *heading* error of order
`atan(tan I · sin φ)`.

**What this run shows.**

* **The attitude offset is immovable and is not motion.** Roll median **11.66°** in the mission
  window with σ **0.06°**; the same value (±0.04°) in the pre-arm window, the unpowered drifts, and
  both later missions. Waves, thrust and heeling all produce scatter; this produces none.
* **It is not a parameter.** `AHRS_TRIM_X = AHRS_TRIM_Y = 0` on both days and the accelerometer
  calibration is bit-identical to 23 Dec — the offset **appeared in the hardware**, between sessions,
  as a **7.65°** step.
* **The heading channel is broken on this day.** `ATT.Yaw − GPS.GCrs` = **+3.2° mean, 19.4° sd**,
  |Δ| > 20° for **33.5 %** of cruise samples, peaks ±45°. On 23 Dec the same metric was **−0.9°,
  sd 9.0°, 1.4 %** — so the channel *regressed* between the two days, by a factor 2.2 in scatter.
* **The path is still straight** (§3, TLS 0.07–0.20 m), and a 45° crab would need a cross-flow of
  ≈ 0.17 m/s — **17×** the measured set (§7) — so the yaw estimate, not the boat, is the outlier.

**What to look for.**

* **The sine-wave shape of the error.** A tilt error varies as `sin(heading)`; the plot shows exactly
  that, with the sign flipping between east- and west-heading legs.
* **The corner transient is finite.** The per-handover heading error is −6.0 / +31.3 / +10.4° at
  12–15 s and −4.8 / −3.1 / +4.3° at 25–30 s: the loop settles, in about 25 s. On 12 m legs that is
  a third of the leg, which is the quantitative form of "the CTE is a corner metric" (§4).
* **The ramp within a leg.** The error also drifts *monotonically* while the throttle is constant —
  which a pure tilt cannot produce. That is the second mechanism: **uncompensated motor currents**
  (`COMPASS_PMOT_EN = 0`). Two contributors, one channel.
* **The predicted ratio.** `tan(11.65°)/tan(4.00°) = 2.95×` is the growth predicted for the scatter;
  the measured growth of the sd is **2.2×**. Same order, same direction — which is why "square the
  board and re-fly one mission" is the cheapest test available, and why it is action 1 of the report.
"""))

cells.append(code("""att = logs['ATT']
a = att[(att.t >= MOT0) & (att.t <= MOT1)]
yaw_u = np.unwrap(np.radians(a.Yaw.to_numpy()))
yaw_rate = np.degrees(np.gradient(yaw_u, a.t.to_numpy()))

print(f"yaw rate  RMS {np.sqrt((yaw_rate**2).mean()):.2f} deg/s | peak {np.abs(yaw_rate).max():.2f} deg/s"
      f"  = {100*np.sqrt((yaw_rate**2).mean())/120:.1f} % / {100*np.abs(yaw_rate).max()/120:.1f} % of ATC_STR_RAT_MAX (120)")

print('--- attitude by window: the offset is constant, the motion is not ---')
WINS = [('pre-arm', 300, T_ARM), ('mission A (this run)', MOT0, MOT1), ('idle after A', 1080, 2140),
        ('mission B (17:02)', REP['B'][0], REP['B'][-1]), ('mission C (17:15)', REP['C'][0], REP['C'][-1])]
rows = []
for lab, t0, t1 in WINS:
    w = att[(att.t >= t0) & (att.t <= t1)]
    rows.append(dict(window=lab, n=len(w), roll_med=round(w.Roll.median(), 2), roll_sd=round(w.Roll.std(), 2),
                     pitch_med=round(w.Pitch.median(), 2), pitch_sd=round(w.Pitch.std(), 2)))
display(pd.DataFrame(rows).set_index('window'))

mc = mc_all[(mc_all.t >= MOT0) & (mc_all.t <= MOT1)]
print('--- C1: reported heading vs GNSS course (cruise samples, speed > 0.13 m/s) ---')
print(f"mean {mc.err.mean():+.1f} deg | sd {mc.err.std():.1f} | p5 {np.percentile(mc.err,5):+.1f} | "
      f"p95 {np.percentile(mc.err,95):+.1f} | |err|>20 deg in {100*(mc.err.abs()>20).mean():.1f} % of {len(mc)} samples")
print(f"same metric on the 23 Dec log: mean -0.9 deg, sd 9.0 deg, 1.4 % beyond +-20 deg")

print('--- turn response at each handover ---')
aa = att[(att.t >= MOT0-5) & (att.t <= MOT1+10)]
ya = np.unwrap(np.radians(aa.Yaw.to_numpy())); yr = np.degrees(np.gradient(ya, aa.t.to_numpy()))
resp = []
for lab, tw in (('WP1 (~40 deg turn)', T_WP1), ('WP2 (~220 deg turn)', T_WP2), ('WP3 (~70 deg turn)', T_WP3)):
    m = (aa.t >= tw) & (aa.t <= tw+15)
    resp.append(dict(handover=lab, yawrate_peak=round(float(np.abs(yr[m]).max()), 1),
                     h_err_at_12_15s=round(float(n[(n.t >= tw+12) & (n.t <= tw+15)].h_err.mean()), 1),
                     h_err_at_25_30s=round(float(n[(n.t >= tw+25) & (n.t <= tw+30)].h_err.mean()), 1)))
display(pd.DataFrame(resp).set_index('handover'))

fig, axes = plt.subplots(3, 1, figsize=(11, 8.8), sharex=True)
axes[0].plot(n.t, n.brg_deg, color='tab:orange', lw=1.3, label='LOS bearing to WP (NTUN.WpBrg)')
axes[0].plot(a.t, a.Yaw, color='tab:blue', lw=.9, label='reported heading (ATT.Yaw)')
axes[0].plot(mc.t, mc.GCrs, color='tab:green', lw=1.0, alpha=.85, label='GNSS course (GPS.GCrs)')
axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8, ncol=3)
axes[0].set_title('C1: the reported heading ramps away from the course inside each leg')
axes[1].plot(mc.t, mc.err, color='tab:red', lw=.8)
axes[1].axhline(0, c='k', lw=.7, ls=':')
for y in (-20, 20):
    axes[1].axhline(y, c='gray', lw=.8, ls='--')
axes[1].set_ylabel('ATT.Yaw - GPS.GCrs [deg]')
axes[1].annotate(f'sd {mc.err.std():.1f} deg, {100*(mc.err.abs()>20).mean():.0f} % beyond +-20 deg',
                 (mc.t.iloc[len(mc)//6], mc.err.max()), textcoords='offset points', xytext=(0, -14), fontsize=9)
axes[2].plot(a.t, a.Roll, lw=.9, color='tab:purple', label='roll')
axes[2].plot(a.t, a.Pitch, lw=.9, color='tab:green', label='pitch')
axes[2].axhline(0, c='k', lw=.7, ls=':')
axes[2].set_ylabel('deg'); axes[2].set_xlabel('t [s]'); axes[2].legend(fontsize=8, loc='lower right')
axes[2].set_title('C8: a constant roll/pitch offset for the whole mission (sigma 0.06 / 0.07 deg)')
for ax in axes:
    for tt in (T_WP1, T_WP2, T_WP3, T_WP4):
        ax.axvline(tt, color='gray', ls=':', lw=1)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Reference |
|---|---|---|
| Roll offset, this mission | **+11.66°**, σ **0.06°** | 23 Dec: **+4.00°**, σ 0.05° — a 7.65° step |
| Roll offset, pre-arm / idle / B / C | 11.65 / 11.62 / 11.63 / 11.66° | constant to ±0.04° across the session |
| Pitch offset | **−2.19°**, σ 0.07° (report: −2.18°) | 23 Dec: −1.82° — pitch barely moved |
| `ATT.Yaw − GPS.GCrs` | **+3.2° mean, 19.4° sd**, p5/p95 **−34.1/+37.1°** | ✅ **33.5 %** of samples beyond ±20° |
| Same metric, 23 Dec | −0.9°, sd **9.0°**, 1.4 % | the channel **regressed 2.2× in scatter** |
| Yaw rate RMS / peak | 3.62 / 14.39 °/s | 3 % / 12 % of `ATC_STR_RAT_MAX = 120` |
| Turn peaks / residual at 12–15 s / at 25–30 s | 4.1 / 14.4 / 14.4 °/s → −6.0 / +31.3 / +10.4° → −4.8 / −3.1 / +4.3° | corner transient decays in ~25 s, unchanged since 23 Dec |

**C8 is a mounting error, and the notebook can say why.** The offset is (i) **constant** — σ 0.06°,
two orders of magnitude tighter than any heeling motion on a 0.47 m beam hull; (ii) **present with the
thrusters at rest** and in the pre-arm window, where there is no thrust at all; (iii) **absent from
the parameters** — `AHRS_TRIM` is zero on both days and the accel calibration is bit-identical across
a 940-parameter diff; and (iv) **a step in time** — 4.00° on 23 Dec, 11.65° on 26 Dec, with the boat's
behaviour unchanged. The operator's diagnosis (2026-12-29) is that the Pixhawk is mounted off-centre
to port on **straps that are not tight**, so the board does not sit square to the deck. That is
exactly the signature: a static tilt of the accelerometer frame, moving by however much the board was
re-strapped, mostly in roll.

**C1 is probably two mechanisms in one channel, and this is the argument.**

1. **The tilt.** A roll reference wrong by φ rotates the magnetic vector into a wrongly-tilted
   horizontal plane and biases yaw by up to `atan(tan I · sin φ)` ≈ **17°** at φ = 11.65° (I ≈ 57° for
   northern Portugal), ≈ 6° at the 4.00° of 23 Dec. It predicts both the *magnitude* and a *growth* of
   `tan 11.65/tan 4.00 = 2.95×`; the measured growth is **2.2×**.
2. **Motor interference.** A tilt error does **not** ramp *within* a leg, and the data do: the error
   drifts monotonically while the throttle is held constant, then snaps back at the handover. That is
   the signature of an uncompensated magnetometer offset (`COMPASS_PMOT_EN = 0`).

**What this costs, and what it does not.** Cross-track, speed, thruster PWM and every power figure are
GNSS- or actuator-derived and are **unaffected**. What is lost is the *steering* judgement: the
heading-error magnitudes in this report — and the A1/B1 magnitudes of the two 23 Dec reports, which
used the same channel — are **not trustworthy** until C1 is closed. The qualitative conclusion
("gain-limited, not authority-limited") survives because it rests on the yaw rate and the PWM
independently; the numbers do not.

**The free test.** Square the board on a rigid pad, confirm `ATT.Roll`/`ATT.Pitch` < 0.5° on a level
bench, re-fly one 3-waypoint mission and re-compute this metric. If the sd returns to ≤ 9° and the
within-leg ramp survives, mechanism 2 is isolated; if the ramp disappears, the mount was the whole
story. One session, no new hardware.
"""))

cells.append(md("## 6. Thrusters, power, energy and GNSS (C2, C3, C5)"))

cells.append(md("""**What is studied and why.** Three independent health questions at once, because they are cheap
and they bound everything else: **how much control margin** was used (`RCOU`), **what the run cost**
(`BAT`), and **how good the position fix** was (`GPS`) — the last one setting the accuracy floor for
every number above.

**What this run shows.**

* **Differential thrust `C1 − C3` = +70.6 µs mean** (σ 28.3, range −114…+158). This is the **third
  consecutive** measurement of the same asymmetry (+67 on 23 Dec 16:50, +71.7 on 23 Dec 16:54,
  +70.5 here), and across the twelve legs of the three missions the per-leg means stay within
  **±7 µs**. That is no longer a finding; it is a **constant of the vehicle**.
* **39.5 % of the ±400 µs authority used**; `ThrOut` between −14.0 and +19.8 % — far from
  `MOT_THR_MAX = 50 %`.
* **Pack 24.41 → 24.35 V, min 24.29 V** (4.05 V/cell — **fully charged**, unlike the 23.41 V of the
  previous session), **0.355 Wh** drawn at a reported **0.15 A mean**.
* **Efficiency 5.41 mWh/m = 2.08 mWh/(kg·m)** over 65.59 m — the third point on the campaign's
  energy-vs-distance curve (15.5 → 7.1 → **5.4** Wh/km).
* **GNSS: 17 / 18.8 / 20 satellites, HDOP 0.67–0.75** — healthy receiver, **but `Status = 3`
  (3D fix) for the first 116 s of the mission**, DGPS only from 16:39:26 (**C5**). The first leg,
  and part of the second, were flown on the coarser solution.
* **Vibration max 0.706, zero clipping** — a factor 1.6 higher than 23 Dec (0.442) but still far from
  the threshold.

**What to look for.**

* **The differential is heading-independent.** Per-leg means 84.7 / 83.8 / 68.6 / 74.6 µs on
  bearings 94° / 85° / 305° / 235°: no correlation with course, so it is not a current and not a
  turn. It is **thrust/drag mismatch between the two thrusters** (or `SERVO3` trim) — the mechanical
  constant C2, and the reason `ATC_STR_RAT_D` must be tuned *after* it is removed.
* **The energy figure is now a measurement, not a floor.** At the time of this run the 0.15 A reading
  looked impossible (0.15 A at 24 V driving two thrusters), hence the "lower bound" wording. It was
  later validated: the 17:15 flight drove both thrusters to their endpoints and drew **10.15 A with a
  1.74 V sag**, giving the same source resistance as the cruise readings (0.170 vs 0.174 Ω) — the
  sensor is correct and the cruise really draws ~3.9 W. **C3 is closed**; treat 5.41 mWh/m as
  measured.
* **`Status = 3` is a checklist item, not an analysis item.** The mission was launched before the
  receiver had converged. Nothing in the results changes (the fix upgraded 116 s in), but the
  pre-flight list now has one more line.
"""))

cells.append(code("""b  = logs['BAT'][(logs['BAT'].t >= MOT0) & (logs['BAT'].t <= MOT1)]
v  = logs['VIBE'][(logs['VIBE'].t >= MOT0) & (logs['VIBE'].t <= MOT1)]

print(f"PWM  C1 (right, SERVO1_FN=73) {r.C1.min():.0f} .. {r.C1.max():.0f} us  (mean {r.C1.mean():.1f})")
print(f"PWM  C3 (left,  SERVO3_FN=74) {r.C3.min():.0f} .. {r.C3.max():.0f} us  (mean {r.C3.mean():.1f})")
print(f"differential C1-C3  mean {(r.C1-r.C3).mean():+.1f} +- {(r.C1-r.C3).std():.1f} us "
      f"({(r.C1-r.C3).min():+.0f} .. {(r.C1-r.C3).max():+.0f}) = "
      f"{100*np.abs(r.C1-r.C3).max()/400:.1f} % of +-400 us")
print(f"throttle out {t_.ThrOut.min():+.1f} .. {t_.ThrOut.max():+.1f} % (mean |.| {t_.ThrOut.abs().mean():.1f} %)")
print('per-leg cruise differential:', dict(zip(legs_df.index, legs_df.diff_c)))
E = float(b.EnrgTot.iloc[-1] - b.EnrgTot.iloc[0])
print(f"pack {b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V (min {b.Volt.min():.2f}) | "
      f"current {b.Curr.mean():.2f} A mean / {b.Curr.max():.2f} A max")
print(f"energy {E:.3f} Wh over {MOT1-MOT0:.0f} s and {misp:.2f} m = {1e3*E/misp:.2f} mWh/m = "
      f"{1e3*E/misp/2.6:.2f} mWh/(kg.m)")
print(f"GNSS sats {g.NSats.min():.0f}/{g.NSats.mean():.1f}/{g.NSats.max():.0f}, "
      f"HDOP {g.HDop.min():.2f}-{g.HDop.max():.2f}, status {sorted(set(g.Status.astype(int)))}")
first4 = logs['GPS'][(logs['GPS'].t > MOT0) & (logs['GPS'].Status == 4)].t.min()
print(f"DGPS acquired at {to_utc(first4):%H:%M:%S} = {first4-MOT0:.1f} s after AUTO engaged (C5)")
print(f"vibration max {v[['VibeX','VibeY','VibeZ']].max().max():.3f}, clipping {int(v.Clip.sum())}")

fig, axes = plt.subplots(3, 1, figsize=(11, 7.8), sharex=True)
w = logs['RCOU'][(logs['RCOU'].t >= MOT0-15) & (logs['RCOU'].t <= RUN1+15)]
axes[0].plot(w.t, w.C1, lw=1.0, label='C1 — right thruster')
axes[0].plot(w.t, w.C3, lw=1.0, label='C3 — left thruster')
axes[0].axhline(1500, c='gray', ls='--', lw=.9, label='neutral 1500 us')
axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8, ncol=3)
axes[0].set_title('Actuators, power and GNSS — 16:37 four-waypoint run')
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
    for tt in (T_WP1, T_WP2, T_WP3, T_WP4):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Verdict |
|---|---|---|
| PWM C1 / C3 | 1454–1604 / 1445–1568 µs (means 1552.3 / 1481.7) | ✅ nowhere near the 1100/1900 µs rails |
| Differential | **+70.6 µs ± 28.3**, range −114…+158 | ❌ **C2** — third measurement, now a vehicle constant |
| Per-leg differential | 84.7 / 83.8 / 68.6 / 74.6 µs on 94/85/305/235° | ✅ heading-independent ⇒ mechanical, not current |
| Authority used | **39.5 %** of ±400 µs | ✅ not saturation-limited |
| Throttle out | −14.0 … +19.8 % (mean \\|·\\| 9.2 %) | ✅ far from `MOT_THR_MAX = 50` |
| Pack | 24.41 → 24.35 V, min 24.29 (4.05 V/cell) | ✅ **fully charged** pack |
| Current / energy | **0.15 A mean**, 0.355 Wh | ✅ **C3 closed later** — this is a measurement |
| Efficiency | **5.41 mWh/m = 2.08 mWh/(kg·m)** | ✅ third point of 15.5 → 7.1 → **5.4** Wh/km |
| GNSS | 17–20 sats, HDOP ≤ 0.75, `status [3, 4]` | ⚠️ **C5**: 3D fix for the first 115.5 s |
| Vibration | max 0.706, **0 clips** | ✅ 1.6× the 23 Dec level, still far from the threshold |

**C2, as a calibrated constant.** +67 / +71.7 / +70.5 µs across three flights and twelve legs, with
±7 µs of spread and no dependence on heading (94° and 235° give 84.7 and 74.6 µs). A current, a turn
or a mounting error would all vary with course or attitude; this does not. Read it as a
**thrust/drag mismatch between the two thrusters** or a `SERVO3` trim offset, and fix it on the bench
before touching `ATC_STR_RAT_D` — a `D` term cannot remove a bias, it can only be masked by
integrator wind-up, and a bias and a damping deficit are indistinguishable in the channel C1 has
just invalidated.

**C3, closed — but not by this log.** 0.15 A mean at 24.4 V looked impossible for two thrusters, and
the report correctly called every Wh figure a lower bound. The closure came later, from the manual
segment of the 17:15 flight: both thrusters at their PWM endpoints, **10.15 A with a 1.74 V sag**,
giving a source resistance of **0.170 Ω** — the *same* as the 0.174 Ω implied by the 0.16 A cruise
readings. Two readings three orders of magnitude apart on the same shunt, agreeing on the internal
resistance, is the proof that the sensor is right. Keep both statements in the notebook: the number
was a lower bound *when it was taken*, and it is a measurement *now*.

**C5, a one-line fix.** `Status = 3` at launch, DGPS at 16:39:26 (**115.5 s** after `AUTO`, quoted as
116 s in the report). The first leg and 30 s of the second were flown on a 3D fix. Nothing in the results changes — but the next
pre-flight checklist gets "`GPS.Status = 4` before `AUTO`".
"""))

cells.append(md("## 7. The ambient set — two independent methods (report §6)"))

cells.append(md("""**What is studied and why.** The test was announced as a check of behaviour "*in current conditions*".
The water is not instrumented, so the set has to be inferred **from the vehicle itself, by two methods
that share no data**: with the thrusters at neutral the hull is a drifter, and its displacement is the
water's (method A); and at equal *commanded* speed, a heading-dependent throttle demand is the
signature of a push (method B). If both agree in magnitude and direction, the number is worth quoting.

**What this run shows.**

* **Method A — free drift.** Four usable quiet windows totalling **441 s** give a duration-weighted
  vector mean of **≈ 1.0 cm/s toward 266° (W)**. Individual windows scatter (0.6–1.5 cm/s,
  259–288°) but the *directions* are coherent — unlike the 23 Dec windows, which disagreed.
* **Method B — thrust vs bearing.** Over the **twelve legs of the three missions**, at equal commanded
  speed:
  `throttle_out[%] = 9.89 + 1.04·sin(bearing) − 0.00·cos(bearing)`, **R² ≈ 0.86–0.87**, residual 0.31 %.
  Heading **east costs +1.04 %** of throttle and west the same amount less: a push to the **west**.
  Through `thrust ∝ (water speed)²` that is an equivalent set of **≈ 0.008 m/s**.
* **Two methods, no shared data, agree to 25 % in magnitude and in direction.**
* **And the loop absorbs it.** The per-leg offset between achieved and commanded speed is
  **+0.0002 ± 0.0070 m/s** (§4) with no bearing dependence — the boat did not drift sideways.

**What to look for.**

* **Why this run cannot do method B alone.** Its four legs point E, E, NW, SW — only three distinct
  headings, and two of them nearly parallel. Four points cannot separate a current from a thruster
  bias. The fit needs the twelve legs of the whole session, which is why §7 reaches outside this
  block (and why the campaign's other note books do the same).
* **Why 1 cm/s is small.** It is **6 %** of the 0.165 m/s mission speed: over the 340 s of this
  mission the water moves ~3.4 m, i.e. less than one leg. It cannot produce 0.2 m of cross-track and
  it cannot produce a 45° heading error (that would need ≈ 0.17 m/s, 17× more).
* **The honest caveat.** Both methods assume a steady, uniform field. Neither can separate a real
  set from a heading-dependent thrust nonlinearity. A paddlewheel would end the argument; until then
  this is a cross-validated *inference*, and the report says so.
"""))

cells.append(code("""# ---- method A: free drift in the quiet windows (both thrusters at / near trim) ----
DRIFT = [(310, 360, 'pre-session'), (421, 592, 'pre-session'), (1920, 2100, 'inter-mission'),
         (2862, 2900, 'pre-run C (rejected: POS gap)'), (3380, 3420, 'post-run C')]
rows = []
for t0, t1, lab in DRIFT:
    s_ = pos[(pos.t >= t0) & (pos.t <= t1)]
    if len(s_) < 50 or (s_.t.iloc[-1] - s_.t.iloc[0]) < 30:
        print(f'  skipped {lab}: {s_.t.iloc[-1]-s_.t.iloc[0]:.1f} s of POS data (needs >= 30 s)')
        continue
    dt = float(s_.t.iloc[-1] - s_.t.iloc[0])
    ve = float((s_.E.iloc[-1] - s_.E.iloc[0]) / dt)
    vn = float((s_.N.iloc[-1] - s_.N.iloc[0]) / dt)
    rr = logs['RCOU'][(logs['RCOU'].t >= t0) & (logs['RCOU'].t <= t1)]
    rows.append(dict(window=lab, utc=f'{to_utc(t0):%H:%M:%S}', dur_s=round(dt),
                     ve_cm_s=round(100*ve, 2), vn_cm_s=round(100*vn, 2),
                     drift_cm_s=round(100*np.hypot(ve, vn), 2),
                     dir_deg=round(float((np.degrees(np.arctan2(ve, vn)) + 360) % 360)),
                     pwm_c1=round(float(rr.C1.mean())), pwm_c3=round(float(rr.C3.mean()))))
drift = pd.DataFrame(rows)
display(drift)
w_ = drift.dur_s.to_numpy()
ve_w = float(np.sum(drift.ve_cm_s.to_numpy() * w_) / w_.sum())
vn_w = float(np.sum(drift.vn_cm_s.to_numpy() * w_) / w_.sum())
print(f"vector mean (duration-weighted): {np.hypot(ve_w, vn_w):.2f} cm/s toward "
      f"{(np.degrees(np.arctan2(ve_w, vn_w)) + 360) % 360:.0f} deg over {len(drift)} windows, {w_.sum():.0f} s")

# ---- method B: throttle required vs leg bearing, over the twelve legs of the three missions ----
alllegs = []
for rn, T in [('A', (MOT0, T_WP1, T_WP2, T_WP3, T_WP4))] + list(REP.items()):
    for i in range(4):
        t0, t1 = T[i], T[i+1]
        d = t1 - t0
        w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]
        w = w[w.WpDist > 2.0]
        tt = logs['THR'][(logs['THR'].t >= t0+0.35*d) & (logs['THR'].t <= t0+0.75*d)]
        rr = logs['RCOU'][(logs['RCOU'].t >= t0+0.35*d) & (logs['RCOU'].t <= t0+0.75*d)]
        alllegs.append(dict(run=rn, leg=i+1, brg=float(w.brg_deg.median()),
                            thr=float(tt.ThrOut.mean()), tar=float(tt.DesSpeed.mean()),
                            act=float(tt.Speed.mean()), diff=float((rr.C1-rr.C3).mean())))
dl = pd.DataFrame(alllegs)

def fit(y):
    X = np.column_stack([np.ones(len(dl)), np.sin(np.radians(dl.brg)), np.cos(np.radians(dl.brg))])
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ c
    return c, float(1 - res.var()/y.var()), float(res.std())

c_thr, r2_thr, sd_thr = fit(dl.thr.values)
print(f"thrust vs bearing: thr[%] = {c_thr[0]:.2f} {c_thr[1]:+.2f}*sin {c_thr[2]:+.2f}*cos   "
      f"R2 {r2_thr:.2f}, residual sd {sd_thr:.2f} %   (n = {len(dl)} legs)")
c_spd, r2_spd, sd_spd = fit((dl.act - dl.tar).values)
print(f"speed error vs bearing: {c_spd[1]:+.3f}*sin {c_spd[2]:+.3f}*cos m/s   R2 {r2_spd:.2f}, "
      f"residual sd {sd_spd:.4f} m/s")
implied = 0.5 * abs(c_thr[1]) / dl.thr.mean() * dl.act.mean()
print(f"implied set from method B: {implied:.4f} m/s  ({100*implied:.1f} mm/s), "
      f"mean throttle {dl.thr.mean():.2f} %, mean achieved speed {dl.act.mean():.3f} m/s")

fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.9))
ax = axes[0]
sc = ax.scatter(dl.brg, dl.thr, c=dl.act, cmap='viridis', s=70, edgecolor='k', lw=.4)
for _, l in dl.iterrows():
    ax.annotate(f'{l.run}{l.leg}', (l.brg, l.thr), textcoords='offset points', xytext=(5, 4), fontsize=7)
bb = np.linspace(0, 360, 181)
ax.plot(bb, c_thr[0] + c_thr[1]*np.sin(np.radians(bb)) + c_thr[2]*np.cos(np.radians(bb)),
        color='tab:red', lw=1.4, label=f"fit: {c_thr[1]:+.2f} sin, R2 {r2_thr:.2f}")
ax.set_xlabel('leg bearing [deg]'); ax.set_ylabel('mean throttle out [%]')
ax.set_title('Thrust required vs heading (mid-leg, 12 legs of 3 missions)')
ax.legend(fontsize=8); ax.grid(alpha=.3)
plt.colorbar(sc, ax=ax, label='achieved speed [m/s]')

ax = axes[1]
for _, row in drift.iterrows():
    th = np.radians(row.dir_deg)
    ax.arrow(0, 0, row.drift_cm_s*np.sin(th), row.drift_cm_s*np.cos(th),
             head_width=.06, length_includes_head=True, alpha=.8,
             label=f"{row.window} {row.utc}  {row.drift_cm_s} cm/s @ {row.dir_deg:.0f}")
ax.set_xlabel('East [cm/s]'); ax.set_ylabel('North [cm/s]'); ax.set_aspect('equal')
ax.axhline(0, c='k', lw=.6); ax.axvline(0, c='k', lw=.6)
ax.set_title('Free drift over the four quiet windows (0.6-1.5 cm/s)')
ax.legend(fontsize=7, loc='lower left')
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading this output

| Window | UTC | Duration | Drift | Direction | Idle PWM C1 / C3 |
|---|---|---|---|---|---|
| pre-session | 16:31:33 | 50 s | 0.60 cm/s | 272° | 1500 / 1500 |
| pre-session | 16:33:24 | 171 s | 1.49 cm/s | 259° | 1502 / 1502 |
| inter-mission | 16:58:23 | 180 s | 0.73 cm/s | 270° | 1506 / 1520 |
| post-run C | 17:22:43 | 40 s | 1.01 cm/s | 288° | 1539 / 1539 |
| **weighted mean** | — | **441 s** | **1.02 cm/s** | **266°** | — |

**Two independent estimates of the same water:**

| Method | Independent data | Magnitude | Direction |
|---|---|---|---|
| A — free drift, 441 s | `POS` of a hull with both thrusters at trim | **0.010 m/s** | 266° |
| B — thrust vs bearing, 12 legs | `THR`/`RCOU` at equal commanded speed | **0.008 m/s** | 266° (west) |

**They agree to 25 % in magnitude and in direction, and they share no data.** That is the licence for
one number: **the ambient set on 26 Dec 2026 was ≈ 1 cm/s toward ≈ 266° (W)**, i.e. **6 % of the
0.18 m/s mission speed**.

**Three consequences, and they matter more than the number.**

1. **The speed loop absorbs it completely.** The achieved-minus-commanded speed has no significant
   bearing dependence (`+0.005 sin`, R² 0.34, residual 0.005 m/s), so the vehicle did not drift
   sideways: the CTE of §4 is a *controller* result.
2. **It cannot explain anything large.** A 1 cm/s set produces at most a **3–4°** crab at mission
   speed — an order of magnitude too small to explain the 20–45° of C1, and far too small to explain
   the corner overshoot.
3. **It is still below the resolution of a single measurement.** A 40 s window with 0.5–1 m of DGPS
   error fakes ~2.5 cm/s on its own. Only the *aggregation* (441 s) plus the independent 12-leg fit
   produces a defensible number — which is exactly why the notebook quotes two methods and not one.

**The honest caveat, stated once.** Both methods assume a steady, uniform field; neither separates a
real set from a heading-dependent thrust nonlinearity. Method B also inherits C2: the +70.5 µs bias is
heading-independent, so it lands in the *offset* (9.89 %) and not in the first harmonic — which is
why the fit is usable at all. A paddlewheel would settle it; until then this is inference, and the
report labels it as such.
"""))

cells.append(md("## 8. Termination and procedure — C4, C6, C7"))

cells.append(md("""**What is studied and why.** Every mission-termination mechanism available to this vehicle failed in
this session, and none of them failed *dynamically*. This section reconstructs the arming/disarming
accounting and the failsafe behaviour, because the report's safety verdict rests on them and because
they are the only findings in the campaign that repeated **every single run**.

**What this run shows.**

* **One arming carried three missions.** Armed at 16:37:30.2, the vehicle flew this mission, sat in
  `AUTO` at zero commanded speed for **19 min 10 s**, flew the 17:02 mission, sat again, and was
  disarmed at **17:13:53.7** — **36 min 23 s** of continuous armed time (**C4**).
* **`Mission Complete` changed nothing.** `MIS_DONE_BEHAVE = 1` produced no `HOLD`, no disarm and no
  mode change; the boat simply stopped advancing the plan (C4).
* **The RC failsafe produced `HOLD` (mode 4), not the configured `RTL`** — twice in this session
  (16:31:35.6, cleared 0.2 s later; and 17:24:11.3), with `FS_ACTION = 2` (**C6**). Same discrepancy
  as A5/B5.
* **A naming correction that runs through all four reports.** The reports call this event *`LOITER`*,
  which is the **Copter** name for mode 5; in the **Rover** enum mode 4 is **`HOLD`** and mode 5 is
  `LOITER`. The log says `ModeNum = 4` on both failsafes, so the correct name is `HOLD`.
* **All four armings of the session carried `Warning: Arming Checks Disabled`** (**C7**) — 16:26:44.6,
  16:32:54.6, 16:37:30.2 and 17:14:47.0.
* **The log ends with the vehicle still armed**, in `HOLD`, after the second failsafe.

**What to look for.**

* **The difference between "did not disarm" and "did not stop".** The vehicle *did* stop: `ThrOut` is
  zero after completion. What it did not do is leave a state in which a fault has a clean fallback —
  the point §9.3 of the report makes about a 36 min arming.
* **`HOLD` on a boat is not obviously wrong.** It is a defensible response to RC loss (hold position
  rather than motor home), and `MIS_DONE_BEHAVE = 1` is *supposed* to mean hold as well. The finding
  is that the *parameter* says `RTL` for the failsafe, so the recovery procedure cannot be written
  from the parameter list — the same class as the `WP_RADIUS` measurement of §4.
* **The 19 min of "sitting still" were not free.** With the mission complete and the commanded speed
  at zero, `ThrOut` still averaged **−2.12 %** with peaks of **17.6 %** — the controller was actively
  station-keeping against the 1 cm/s set of §7. The boat was armed, in `AUTO` and *under power* for
  the whole interval, which is the strongest form of the C4 argument.
* **The arming count is the audit trail's own proof.** Four `Throttle armed` lines and four
  `Arming Checks Disabled` lines in 58.6 min: the checks were not "sometimes" off.
"""))

cells.append(code("""ms = logs['MSG']
armed_ev = ms[ms.Message.str.contains('Throttle armed')]
disarm_ev = ms[ms.Message.str.contains('Throttle disarmed')]
chk_ev = ms[ms.Message.str.contains('Arming Checks')]
fs_ev = ms[ms.Message.str.contains('Radio Failsafe')]
print(f"armings {len(armed_ev)} | disarms {len(disarm_ev)} | 'Arming Checks Disabled' {len(chk_ev)} | "
      f"radio failsafe messages {len(fs_ev)}")
_aw = pd.Series(armed_ev.utc.dt.strftime('%H:%M:%S.%f').str[:-3].values, name='armed')
_dw = pd.Series(list(disarm_ev.utc.dt.strftime('%H:%M:%S.%f').str[:-3]) + ['-'], name='disarmed')
display(pd.concat([_aw, _dw], axis=1))

print('--- every radio failsafe of the session, with the mode it produced ---')
for t_fs in fs_ev.t:
    mt = mode[(mode.t >= t_fs) & (mode.t <= t_fs+1.0)]
    lab = ', '.join(f'{r.mode_name} (Rsn {int(r.Rsn)})' for r in mt.itertuples())
    print(f'  {to_utc(t_fs):%H:%M:%S.%f}'[:-3] + f'  ->  {lab or "no mode change"}')

print('--- the third mission ended with the vehicle armed ---')
last = logs['POS'].iloc[-1]
print(f'log ends {last.utc:%H:%M:%S} with mode {mode.iloc[-1].mode_name}, still armed '
      f'(last MSG: {ms.iloc[-1].Message!r} at {ms.iloc[-1].utc:%H:%M:%S})')

print('--- armed accounting ---')
print(f"arming at 16:37:30.2 -> disarm 17:13:53.7 = {T_DISARM-T_ARM:.1f} s = "
      f"{(T_DISARM-T_ARM)//60:.0f} min {(T_DISARM-T_ARM)%60:.0f} s")
gap = 2157.18 - T_WP4
print(f"this mission's completion -> next plan uploaded = {gap:.1f} s = {gap/60:.1f} min (armed, in AUTO, zero throttle)")

# what the throttle was doing while it sat
idle = logs['THR'][(logs['THR'].t >= T_WP4) & (logs['THR'].t <= 2157.18)]
print(f"during those {gap/60:.0f} min: ThrOut mean {idle.ThrOut.mean():+.2f} %, "
      f"max |.| {idle.ThrOut.abs().max():.2f} % -> holding station, not moving")

fig, ax = plt.subplots(figsize=(11, 3.8))
tl = logs['THR'][(logs['THR'].t >= 600) & (logs['THR'].t <= 2900)]
ax.plot(tl.t, tl.ThrOut, lw=.8, color='tab:blue')
ax.axhline(0, c='k', lw=.7, ls=':')
ax.set_ylabel('throttle out [%]'); ax.set_xlabel('t [s]  (boot-relative)')
ax.set_title('One arming, three missions, 36 min 23 s — and no automatic termination anywhere')
for tt, lab in ((T_ARM,'arm'), (T_WP4,'mission A complete'), (REP['B'][0],'mission B'), (REP['C'][0],'mission C'),
                (T_DISARM,'disarm')):
    ax.axvline(tt, color='gray', ls=':', lw=.9)
    ax.annotate(lab, (tt, ax.get_ylim()[1]), rotation=90, fontsize=7, va='top', ha='right')
ax.axvspan(T_WP4, 2157.18, color='tab:red', alpha=.08)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading this output

| Finding | Measured here | What the configuration promises |
|---|---|---|
| **C4** armed after completion | **19 min 10 s** in `AUTO` at zero throttle; **36 min 23 s** total armed | `MIS_DONE_BEHAVE = 1` ⇒ a mode change at `Mission Complete` — none occurred |
| **C6** failsafe action | **`HOLD`** (mode 4) at 16:31:35.6 and 17:24:11.3 | `FS_ACTION = 2` ⇒ `RTL` |
| **C7** arming checks | **4 / 4 armings** with `Arming Checks Disabled` | checks enabled |
| Ending state | log ends **armed**, in `HOLD`, after a radio failsafe | disarmed, or at least in a defined recovery mode |

**This is the only part of the campaign that did not improve.** Guidance and speed control got better
across the five flights (CTE 0.240 → 0.174 whole-leg, cruise ~0.1 m throughout); the differential is a
stable constant; energy is now measured. The termination behaviour is *identical* in all five runs,
and this log is the worst of them: one arming, three missions, 36 minutes, and a final state of "armed
in `HOLD` after an RC failsafe".

**Why it is a finding and not a preference.** `HOLD` is arguably the *right* thing for a boat to do
on RC loss — which is exactly why the parameter should say so instead of `RTL`. The problem is that
neither is what the parameter says, so a written recovery procedure cannot be derived from the
configuration — and the checks that would catch an asymmetric thruster or a badly mounted compass
before launch were off on every single arming of both sessions.

**What closes it, and how fast.** `MIS_DONE_BEHAVE` and the failsafe action are SITL-verifiable on the
replay of this log in an afternoon — no water time, no hardware. The arming checks are a checklist
line. All three are P1 in the report and none of them depends on any measurement above.
"""))

cells.append(md("## 9. Summary table for the report"))

cells.append(md("""**What is studied and why.** Everything above, condensed into the rows that go into the report's
executive summary and metadata, so that a reader who trusts *only* this cell still reaches the
report's verdict.

**What to look for.** The table separates **navigation** (excellent), **instrumentation** (broken on
one channel), **energy** (measured) and **termination** (failed) — because the report's conclusion is
exactly that split: *"the best-performing run of the campaign and the least trustworthy to
interpret."*

**The one asymmetry to keep in mind.** Nine of the fourteen rows are good, one is unmeasurable and
three are bad — and the bad three are not about the boat. The vehicle is ready for more missions; the
*instrumentation and the procedure* are not yet ready to judge them.
"""))

cells.append(code("""summary = pd.DataFrame({'Metric': [
    'Armed / mission / arm-to-AUTO windows',
    'Planned path (4 legs)',
    'Flown path / path-net ratio',
    'Waypoints reached (radius at which)',
    'Cross-track RMS / max (whole leg)',
    'Cross-track RMS (cruise, mid 40 %)',
    'Heading vs course: mean / sd / beyond +-20 deg',
    'Speed commanded / EKF / GPS',
    'Speed offset per leg (EKF - commanded)',
    'Differential thrust C1 - C3',
    'Authority / throttle used',
    'Pack voltage, energy',
    'Energy per metre and per kg.m',
    'GNSS sats / HDOP / fix',
    'Yaw rate RMS / peak (share of 120 deg/s)',
    'Attitude offset (roll / pitch, sigma)',
    'Ambient set (two methods)',
    'Failsafes during the mission',
    'State at Mission Complete / at log end'],
  'Value': [
    f'{RUN1-RUN0:.1f} / {MOT1-MOT0:.1f} / {MOT0-RUN0:.1f} s',
    f'{sum(planned):.2f} m in 4 legs',
    f'{misp:.2f} m ({misp/sum(planned):.2f}x)',
    f"4 / 4, at {min(x['wpdist_last_sample'] for x in acc):.2f}-{max(x['wpdist_last_sample'] for x in acc):.2f} m",
    f'{np.sqrt((n.XTrack**2).mean()):.3f} / {n.XTrack.abs().max():.3f} m',
    ' / '.join(f'{x:.3f}' for x in legs_df.cte_rms_c) + ' m',
    f'{mc.err.mean():+.1f} deg / {mc.err.std():.1f} deg / {100*(mc.err.abs()>20).mean():.1f} %',
    f'{t_.DesSpeed.mean():.3f} / {t_.Speed.mean():.3f} / {g.Spd.mean():.3f} m/s',
    f'{pm.mean():+.4f} +- {pm.std():.4f} m/s',
    f'{(r.C1-r.C3).mean():+.1f} +- {(r.C1-r.C3).std():.1f} us',
    f'{100*np.abs(r.C1-r.C3).max()/400:.1f} % / {t_.ThrOut.abs().mean():.1f} %',
    f'{b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V, {E:.3f} Wh',
    f'{1e3*E/misp:.2f} mWh/m / {1e3*E/misp/2.6:.2f} mWh/(kg.m)',
    f'{g.NSats.mean():.1f} / {g.HDop.max():.2f} / status {sorted(set(g.Status.astype(int)))} (3D for 116 s)',
    f'{np.sqrt((yaw_rate**2).mean()):.2f} / {np.abs(yaw_rate).max():.2f} deg/s ({100*np.abs(yaw_rate).max()/120:.0f} %)',
    f'{a.Roll.median():+.2f} / {a.Pitch.median():+.2f} deg (sigma {a.Roll.std():.2f} / {a.Pitch.std():.2f})',
    f'drift {np.hypot(ve_w, vn_w)/100:.3f} m/s @ {(np.degrees(np.arctan2(ve_w, vn_w)) + 360) % 360:.0f} deg | fit {implied:.3f} m/s',
    'none during AUTO (first failsafe 16:31:35, before the mission)',
    'armed, in AUTO, no disarm (C4) / armed in HOLD (C6)']})
display(summary.set_index('Metric'))

print('Report mapping:  Sec 1 metadata <- this table;  Sec 3 timeline <- section 2;')
print('                 Sec 4.1 guidance <- section 4 (CTE cruise vs whole leg);')
print('                 Sec 4.2/4.3 <- section 5 (C8 mount + C1 heading channel);')
print('                 Sec 5 power <- section 6 (C2 constant, C3 closed, C5 DGPS gate);')
print('                 Sec 6 current <- section 7 (two independent methods);')
print('                 Sec 7/8 termination <- section 8 (C4, C6, C7).')
print('                 Verdict: navigation qualified, steering unqualified (C1),')
print('                 safety unqualified (C4/C6/C7), energy measured (C3 closed).')"""))

cells.append(md("""### Reading this output — hand-off to the report

| Report section | Fed by | Headline |
|---|---|---|
| §1 metadata | §0, §2 | 5 items, 55.3 m planned, armed 340.6 s, 16:35:15 upload |
| §2 criteria | §3–§8 | 4/4 WPs ☑ · CTE 0.174 m ☑ · speed −8 % ☑ · heading-vs-course ☐ (C1) · ending state ☐ (C4) |
| §3 timeline | §2 | `AUTO` 16:37:31.0 → 16:38:47.3 / 16:40:14.0 / 16:41:32.8 / 16:43:10.8 |
| §4 GNC | §3–§5 | path 65.59 m (1.19×) · CTE **0.174 m** whole-leg, **0.05–0.12 m** cruise · C1 sd 19.4° |
| §5 power | §6 | **+70.5 µs** (C2) · 0.355 Wh (C3 closed later) · 5.41 mWh/m · 3D fix for 116 s (C5) |
| §6 current | §7 | **0.010 m/s @ 266°** by drift, **0.008 m/s** by thrust-vs-bearing |
| §7 anomalies | §4–§8 | C1–C8 all present; **C8 diagnosed** as the mount; C3 closed by a later flight |
| §9 conclusion | all | **best run of the campaign, least trustworthy to interpret** |

**The three sentences the report can defend from this notebook:**

1. A closed **four-waypoint** mission executed autonomously with **0.174 m RMS** whole-leg
   cross-track, and **0.05–0.12 m** in the cruise windows — the vehicle holds a straight line to a
   tenth of a metre on every leg, and the headline CTE is a **corner** metric.
2. The ambient set was **≈ 1 cm/s toward 266°**, measured by two methods that share no data (441 s of
   free drift and a 12-leg thrust-vs-bearing fit at R² 0.86), and the speed loop absorbed it to
   **+0.0002 ± 0.0070 m/s** per leg.
3. The steering judgement is **withheld**: the reported heading departs from the GNSS course by up to
   45° (sd 19.4°, 33.5 % beyond ±20°) while the path is straight to 0.07–0.20 m — an **instrument**
   fault, best explained by the +11.65° mounting tilt (C8) plus uncompensated motor currents.

**What would change the verdict.** Re-seat the Pixhawk square and re-fly one mission (closes C8 and
tests most of C1) · measure the static thrust asymmetry on the bench (C2) · SITL-verify
`MIS_DONE_BEHAVE` and `FS_ACTION` (C4/C6) · restore arming checks (C7) · gate `AUTO` on
`GPS.Status = 4` (C5) · RTK and a paddlewheel before any accuracy or repeatability claim. The first
four cost no water time.

---
**Back to the report →** [`../reports/2026-12-26_1637_USV_4waypoint_report.md`](../reports/2026-12-26_1637_USV_4waypoint_report.md)
(`USV-20261226-01`) — every figure in this notebook is reproduced there as Figures 1–6 with the
measurements stated in engineering units and the anomalies numbered (C1–C8).
"""))

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata['kernelspec'] = {'display_name': 'Python 3 (argus_v1 .venv)', 'language': 'python',
                             'name': 'python3'}
nb.metadata['language_info'] = {'name': 'python', 'version': '3.12'}

out = P.NOTEBOOKS / '2026-12-26_1637.ipynb'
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
