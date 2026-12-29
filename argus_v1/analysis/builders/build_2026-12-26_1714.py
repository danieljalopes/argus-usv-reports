"""Build + execute the run-specific notebook for the 26 Dec 2026 17:14 two-part run.

Mirrors analysis/builders/build_2026-12-26_1702.py (same kernelspec, same assertion on it, same
"section rationale -> code -> reading the output" pattern) but for the first deliberate
TWO-PART experiment of the campaign: a four-waypoint mission (part A) followed by a
GCS-initiated SmartRTL retrace (part B).

Out: notebooks/2026-12-26_1714.ipynb
"""
import os
import sys
from pathlib import Path

import nbformat as nbf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # analysis/
import nbk                                                    # noqa: E402
import paths as P                                              # noqa: E402

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = []

cells.append(md("""# USV Log Analysis — 26 Dec 2026, **17h14 two-part run: waypoints + SmartRTL**
### ArduPilot DataFlash (`.BIN`) + QGroundControl (`.tlog`)

Run-specific adaptation of `templates/notebook.ipynb`, pre-configured for the
**26 Dec 2026** experiment that flew **two things in one arming**:

* **part A** — `AUTO`, four plain `NAV_WAYPOINT` items on a tight 6–9 m course,
  **17:15:14.0 → 17:18:32.6** (198.5 s);
* **part B** — **`SMART_RTL`**, engaged by the GCS 10.0 s after `Mission Complete`,
  **17:18:42.6 → 17:22:23.9** (221.4 s), retracing the outbound track back to the arming point.

| | |
|---|---|
| **DataFlash** | `data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (206.8 MB, 16:26:23 – 17:25:00) |
| **Telemetry** | `data/raw/2026-12-26/qgc_2026-12-26 17-26-02.tlog` (16:24:44 – 17:26:02) |
| **Firmware** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · Pixhawk 6C |
| **Report** | [`../reports/2026-12-26_1714_USV_smartrtl_report.md`](../reports/2026-12-26_1714_USV_smartrtl_report.md) — full field-test report (`USV-20261226-03`) |
| **Video** | “Autonomous USV – 4-Waypoint Mission with SmartRTL \\| Open Water Test” — <https://www.youtube.com/watch?v=8AZxJsH2ujw> |
| **Metrics** | `metrics/2026-12-26_1714.json` (`uv run python analysis/metrics.py --run 2026-12-26_1714`) |

**Differences vs. the 17:02 notebook**

* **Two parts, two budgets.** Part A is judged on *guidance* (path/plan, CTE, speed); part B is
  judged on *path memory* (how far the retrace departs from the outbound track). They share the
  same arming, so the energy and health questions are asked over the whole powered block.
* **No return item in the plan.** All five uploaded items are `NAV_WAYPOINT` (`CId 16`,
  `MIS_TOTAL = 4`) — the vehicle does not recover itself. Part B exists only because an operator
  pressed `SMART_RTL`. That is the experiment, and §2 shows it in the raw `CMD` table.
* **There is an arming of its own** (`Throttle armed` 17:14:47.0), unlike the 17:02 block, so the
  block window can start at arming instead of at `AUTO` engagement.
* **The run ends badly, on purpose of measurement:** manual handover, a 46 s full-stick segment,
  a radio failsafe, and no disarm ever. §8 is where the campaign's C3 question is finally closed
  (§7) and where E2/E3 come from.
* The `.BIN` is parsed once and cached to CSV (`data/cache/2026-12-26/`) so cells re-run in seconds.

**Figure numbering.** The notebook plots inline; the report's Figure 1–5 map to the saved files as
1 = `1_trajectory.png`, 2 = `3_guidance.png`, 3 = `2_smartrtl.png`,
4 = `4_power.png`, 5 = `5_health.png` (the report orders them by the section that
discusses them, not by filename).

**How to read this notebook.** Every section opens with a short *what is studied and why* note,
filled with **this run's real numbers**. Read the note first: it says which numbers carry weight in
the report and which are instrument noise. The headline of the run is §5 — **0.29 m mean deviation
of the return track from the outbound track** — because that is a closed-loop test of the entire
navigation stack, and the one result of the campaign that nothing else can explain away.
"""))

cells.append(md("## 0. Setup and run definition"))

cells.append(md("""**What is studied and why.** This cell computes nothing: it fixes the *frame of reference*
every later number depends on.

* **Absolute time.** `TimeUS` counts from boot, so `t = 0` is a power-on event, not a wall clock.
  The anchor is recovered by a least-squares fit of the GPS week/ms fields (`GWk`/`GMS`) in the
  `GPS` messages against `t`, giving
  `UTC = 2026-12-26 00:00 + (1.0000211·t + 59183.221) s` — `t = 0` at **16:26:23.2** — with a
  residual σ of **14 ms**. The slope matters: the .BIN clock runs 2.1e-5 fast, 72 ms over this log.
* **Phase constants.** All twelve are read off the firmware's own `MSG`/`MODE` lines, not eyeballed
  off a plot: upload 2856.88, arming 2903.76, `MANUAL` 2921.72, `AUTO` 2930.74, the four waypoint
  arrivals 2988.42 / 3031.78 / 3082.68 / 3129.28, **`SMART_RTL` 3139.30**, `Reached destination`
  3360.66, manual handover 3421.98, `HOLD`+failsafe 3467.96, end of log 3517.18.
* **Three windows, deliberately.** `A0..A1` is part A (198.5 s), `B0..B1` is part B (221.4 s),
  `RUN0..RUN1` is the **powered block** arming → radio failsafe (564.2 s). Mixing them is the classic
  way to report an energy number that belongs to neither part.

**What to look for.** The printed durations must come out at **198.5 s** / **221.4 s** / **564.2 s**
and the gap `Mission Complete → SMART_RTL` at **10.0 s**. If they do not, stop and fix the constants
here — every metric downstream is computed inside these windows.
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
MSGS = ['POS','GPS','ATT','BAT','RCOU','RCIN','NTUN','THR','MODE','MSG','VIBE',
        'ERR','PIDS','CMD','ORGN','POWR','PARM','PARAM']   # = usvlib.MSGS

# --- absolute-time anchor: UTC = 2026-12-26 00:00 + (slope*t + offset) s, fit residual ~14 ms
UTC_SLOPE, UTC_OFF = 1.0000211, 59183.221       # t = 0  ->  16:26:23.2
def to_utc(t):
    return pd.Timestamp('2026-12-26') + pd.to_timedelta(UTC_SLOPE * np.asarray(t) + UTC_OFF, unit='s')

# --- phase constants, all read off MSG / MODE (seconds since boot)
T_UPLOAD = 2856.88      # 17:14:00.2  Flight plan received - 5 items, all NAV_WAYPOINT
T_ARM    = 2903.76      # 17:14:47.0  Throttle armed ('Warning: Arming Checks Disabled')
T_MANUAL = 2921.72      # 17:15:05.0  MANUAL (mode 0) - pilot positions the boat
T_AUTO   = 2930.74      # 17:15:14.0  AUTO (mode 10) - 'Mission: 1 WP'   <- PART A
T_WP1, T_WP2, T_WP3, T_WP4 = 2988.42, 3031.78, 3082.68, 3129.28          # 17:16:11.7 / 17:16:55.1 / 17:17:46.0 / 17:18:32.6
T_SRTL   = 3139.30      # 17:18:42.6  SMART_RTL (mode 12, GCS)           <- PART B
T_DEST   = 3360.66      # 17:22:23.9  'Reached destination'
T_MAN2   = 3421.98      # 17:23:25.3  MANUAL (mode 0) - operator takes over
T_HOLD   = 3467.96      # 17:24:11.3  HOLD (mode 4) + 'Radio Failsafe'
T_END    = 3517.18      # 17:25:00.2  end of log, still armed, pack disconnected

A0, A1   = T_AUTO, T_WP4          # part A: the four waypoint legs
B0, B1   = T_SRTL, T_DEST         # part B: the SmartRTL retrace
RUN0, RUN1 = T_ARM, T_HOLD        # the powered block

for name, tt in [('plan uploaded', T_UPLOAD), ('armed', T_ARM), ('MANUAL (positioning)', T_MANUAL),
                 ('AUTO engaged', T_AUTO), ('waypoint 1', T_WP1), ('waypoint 2', T_WP2),
                 ('waypoint 3', T_WP3), ('waypoint 4 + complete', T_WP4), ('SMART_RTL engaged', T_SRTL),
                 ('reached destination', T_DEST), ('MANUAL (handover)', T_MAN2),
                 ('radio failsafe', T_HOLD), ('end of log', T_END)]:
    print(f'{name:22s} t={tt:7.2f}  {to_utc(tt):%H:%M:%S.%f}'[:-3])
print(f'part A {A1-A0:6.1f} s | part B {B1-B0:6.1f} s | powered block {RUN1-RUN0:6.1f} s '
      f'| gap complete->SRTL {B0-A1:.1f} s')"""))

cells.append(md("""### Reading this output

Thirteen lines, and every one of them is a claim the report makes:

| Line | Value | Why it matters |
|---|---|---|
| `plan uploaded` | 17:14:00.2 | **5 items, all `NAV_WAYPOINT`** — no return item exists (§2) |
| `armed` | 17:14:47.0 | this block has **its own arming**, unlike the 17:02 block |
| `MANUAL (positioning)` | 17:15:05.0 | **9 s** of pilot positioning before `AUTO` — not the 18 s an earlier draft said |
| `AUTO engaged` | 17:15:14.0 | part A starts; the first leg's heading is already 123° off its bearing |
| `waypoint 1…4` | 17:16:11.7 / 17:16:55.1 / 17:17:46.0 / 17:18:32.6 | legs 57.7 / 43.4 / 50.9 / 46.6 s |
| `SMART_RTL engaged` | 17:18:42.6 | **10.0 s after `Mission Complete`** — a GCS click, `Rsn 2`, not the plan |
| `reached destination` | 17:22:23.9 | 221.4 s of retrace, 42.10 m |
| `MANUAL (handover)` | 17:23:25.3 | 61.3 s after SmartRTL finished, with no disarm in between |
| `radio failsafe` | 17:24:11.3 | mode 4 (`HOLD`), `Rsn 25` — the campaign's C6, reproduced |
| `end of log` | 17:25:00.2 | still armed; the pack was switched off, not the vehicle disarmed |
| last line | `198.5 / 221.4 / 564.2 … 10.0 s` | the three windows used below, and the handover gap |

The operator's stated windows were 17:14–17:18 and 17:18–17:22. The log gives part A
17:15:14.0 → 17:18:32.6 and part B 17:18:42.6 → 17:22:23.9: **the statement is right to within a
few tens of seconds, and the log governs.** The 10.0 s gap between the end of part A and the start
of part B is not dead time — §2 shows the speed decaying to 0.03 m/s in it.
"""))

cells.append(md("## 1. Load the ArduPilot `.bin` log"))
cells.append(md("""**What is studied and why.** The `.BIN` is the **on-board ground truth**: every controller
iteration and EKF update is recorded at full rate, with no packet loss, no telemetry latency and no
range limit. The QGroundControl `.tlog` for the same period was used only as a cross-check of
events — and on this run it matters, because **part B was initiated from the GCS**, so the tlog is
where the *command* lives; the `.BIN` is where its *effect* lives.

**What it costs, and why it is cached.** One continuous **58.6 min** recording (16:26:23 → 17:25:00)
of **206.8 MB**. Pulling only the 13 message types needed keeps it tractable; the parse runs once and
is cached to CSV so the notebook re-runs in ~15 s instead of ~3 min.

**What to look for.** Three blocks of `AUTO` inside one boot: 16:37, 17:02 and **17:14 (this run)**.
Nothing is reloaded between them, so a parameter diff is meaningful — and it is the reason the
thruster asymmetry law of §7 can be fitted across two independent runs in one file.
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

**First, the cache.** No `parsing …` line means `data/cache/2026-12-26/` was reused — the fast path.
If the line appears, the full 206.8 MB parse ran.

**Second, the counts**, as rates over the 3517 s session:

| Message | Count | Rate | Reading |
|---|---|---|---|
| `ATT` / `POS` | 171 370 | **≈ 49 Hz** | full-rate attitude ground truth |
| `GPS` | 17 136 | 4.9 Hz | healthy u-blox stream |
| `BAT` / `RCOU` / `NTUN` / `THR` | 34 274 | 9.7 Hz | one batch per control cycle |
| `VIBE` | 68 548 | 19.5 Hz | accelerometer health |
| `CMD` | 23 | — | three mission uploads in this boot (4, 5 and 9 items) — this run is the 5-item one |

**What is missing is informative too.** There is **no `CAM` message** in this cache and none in the
session; the plan carries no camera item either, because `USV-20261226-02` had already established
that the camera library has no backend. This run is a **navigation + recovery** test, and nothing in
it asks for imagery.
"""))

cells.append(md("## 2. Mission plan and event timeline"))

cells.append(md("""**What is studied and why.** `CMD`, `MODE` and `MSG` together are the **audit trail**: what was
uploaded, what the autopilot was asked to do, and when it did it. On this run the *absence* in the
plan is the finding, so the uploaded items are printed in full rather than summarised.

**What this run shows.**

* **5 items uploaded at 17:14:00.2** (`Flight plan received`), while the vehicle was **disarmed**.
  `MIS_TOTAL = 4`; two earlier uploads (4 and 9 items) are also in the log and are filtered out below.
* **Sequence 0** is the `NAV_WAYPOINT` home slot QGroundControl always writes at the home
  coordinates. Sequences **1–4 are the four waypoints** — **all `NAV_WAYPOINT` (`CId 16`)**, and
  **there is no `NAV_RETURN_TO_LAUNCH`**. The mission therefore does not end anywhere near home: it
  ends 17.56 m away, at item 4.
* `MODE` goes `MANUAL`(0) 17:15:05.0 → **`AUTO`**(10) 17:15:14.0 → **`SMART_RTL`**(12) 17:18:42.6
  (after `Mission Complete` at 17:18:32.6, and **in no mode in between**) → `MANUAL`(0) 17:23:25.3 →
  `HOLD`(4) 17:24:11.3 on the radio failsafe. **There is no disarm anywhere.**

**What to look for.** Read the `CId` column as a story: sixteen, sixteen, sixteen, sixteen. No
`20` (RTL), no `206` (camera), no `22` (takeoff — this is a boat, `MIS_DONE_BEHAVE = 1` holds). A
plan with no recovery item is exactly what makes part B an *experiment* rather than a convenience:
the only thing that brings the vehicle home is a human changing mode.
"""))

cells.append(code("""cmd  = logs['CMD']
mode = logs['MODE'].copy()
ROVER = {0:'MANUAL',1:'ACRO',3:'STEERING',4:'HOLD',5:'LOITER',6:'FOLLOW',7:'SIMPLE',8:'DOCK',
         9:'CIRCLE',10:'AUTO',11:'RTL',12:'SMART_RTL',15:'GUIDED',16:'INITIALISING'}
mode['mode_name'] = mode['Mode'].map(ROVER).fillna(mode['Mode'].astype(str))

CIDS = {16:'NAV_WAYPOINT', 20:'NAV_RETURN_TO_LAUNCH', 22:'NAV_TAKEOFF', 206:'DO_SET_CAM_TRIGG_DIST'}
up = cmd[cmd.t < RUN0].copy()                  # three uploads in this boot: 4, 5 and 9 items
five = up[up.CTot == 5]
plan = five[five.t > five.t.max() - 1.0].copy()   # this run's upload (17:14:00), not the 16:35 one
plan['command'] = plan.CId.map(CIDS).fillna(plan.CId.astype(str))
print(f"uploaded at {plan.utc.iloc[0]:%H:%M:%S}  |  CTot = {int(plan.CTot.iloc[0])} items  |  "
      f"other uploads in this boot: {sorted(set(up.CTot[up.CTot != 5].astype(int)))} items")
print(f"commands present: {sorted(set(plan.command))}  ->  return item in plan: "
      f"{'NAV_RETURN_TO_LAUNCH' in set(plan.command)}")
display(plan[['CNum','CTot','command','Prm1','Prm2','Prm3','Lat','Lng','Frame']]
        .rename(columns={'CNum':'seq'}).reset_index(drop=True))

display(mode[(mode.t > 2860) & (mode.t < 3520)][['utc','mode_name','ModeNum','Rsn']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]).reset_index(drop=True))

msgs = logs['MSG']
in_run = (msgs.t > 2830) & (msgs.t < 3520)
display(msgs.loc[in_run, ['utc','Message']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S')).to_string(index=False))"""))

cells.append(md("""### Reading this output

**The plan, in one line:** `HOME(home slot) → WP → WP → WP → WP`, **29.51 m in four legs
(6.23 / 7.61 / 8.96 / 6.71 m)**, with **no return**. Item numbers in the report are `seq + 0` from 1,
i.e. waypoint 1 is `seq 1` — the same counter the firmware prints as `Mission: N`.

**The timeline you can defend in the report:**

| Time | Mode | Event | `t` |
|---|---|---|---|
| 17:14:00.2 | `MANUAL`? → disarmed | `Flight plan received` — 5 items, all waypoints | 2856.88 |
| 17:14:47.0 | — | `Throttle armed`, `Warning: Arming Checks Disabled` (C7) | 2903.76 |
| 17:15:05.0 | `MANUAL` | pilot positions the boat — **9 s** | 2921.72 |
| 17:15:14.0 | `MANUAL` → **`AUTO`** | `Mission: 1 WP` | 2930.74 |
| 17:16:11.7 | `AUTO` | waypoint 1 reached (leg 1, 57.7 s) | 2988.42 |
| 17:16:55.1 | `AUTO` | waypoint 2 reached (43.4 s) | 3031.78 |
| 17:17:46.0 | `AUTO` | waypoint 3 reached (50.9 s) | 3082.68 |
| 17:18:32.6 | `AUTO` | waypoint 4 + **`Mission Complete`** (46.6 s) | 3129.28 |
| 17:18:42.6 | `AUTO` → **`SMART_RTL`** | GCS mode change, `Rsn 2` — **10.0 s later** | 3139.30 |
| 17:22:23.9 | `SMART_RTL` | **`Reached destination`** | 3360.66 |
| 17:23:25.3 | `SMART_RTL` → `MANUAL` | handover, 61.3 s after arrival | 3421.98 |
| 17:24:11.3 | `MANUAL` → `HOLD`(4) | **`Radio Failsafe`**, `Rsn 25` (C6) | 3467.96 |
| 17:25:00.2 | `HOLD` | end of log — **armed**, pack switched off (C4/E3) | 3517.18 |

**Three things this output exposes.**

1. **The plan cannot recover the vehicle (E4).** All five `CId` are 16. The 17.56 m from item 4 to
   home is covered only because an operator engaged `SMART_RTL`. A `NAV_RETURN_TO_LAUNCH` item, or
   `MIS_DONE_BEHAVE = 2`, would make the round trip autonomous end-to-end.
2. **The 10.0 s gap between `Mission Complete` and `SMART_RTL` is a decision, not a delay.** In
   those seconds the boat decelerates 0.19 → 0.03 m/s and travels 0.49 m — consistent with an
   operator waiting for it to stop. The log cannot confirm intent; the video can.
3. **Nothing in this run disarms the vehicle.** Not `Mission Complete` (which leaves it in `AUTO`),
   not SmartRTL completion, not the failsafe. The log ends 10 min 13 s after arming, still armed,
   with the supply collapsing. That is C4/E3 and it is a procedure finding. (The
   `Throttle disarmed` line at **17:13:53** in the list above closes the **previous** block — the
   17:02 survey run, disarmed 4 min 35 s after its own `Mission Complete` — it is not a disarm of
   this run.)

**One naming caution.** Mode **4** is logged on the failsafe. In the **ArduRover** enumeration mode 4
is `HOLD` (what `FS_ACTION = 2` engages); the campaign's earlier reports call the same number
`LOITER`, which is the *Copter* name. The `ModeNum = 4` is the fact; the label is a convention.
"""))

cells.append(md("## 3. Trajectory and the geometry of a 6–9 m course"))

cells.append(md("""**What is studied and why.** `POS` (`Lat`/`Lng` → local East/North) coloured by part is the
cheapest honest check of guidance: the line the hull *sailed*, overlaid on the line it was *told* to
sail. On this run the trajectory has to answer a second question that no table can: **does the return
track actually fold back over the outbound track?** That is §5's subject, but it is visible here
before any number is computed.

**What this run shows.**

* **Part A: 33.75 m flown against 29.51 m planned ⇒ ×1.14** by the Doppler integral — and 40.32 m by
  summing 50 Hz positions, the ×1.37 that version 1.0 of the report quoted. The 6.57 m between the
  two estimators is **position noise, not motion**: §4 does the leg-by-leg split, and what remains is
  the turn-in arc of 6–9 m legs with `TURN_RADIUS = 0.9 m`.
* **Part B: 34.39 m of retrace for a 33.75 m outbound ⇒ ×1.02.** The return is 2 % longer than the
  outbound it is copying, which is the price of re-flattening each corner.
* The closed loop **home → item 4** is **17.56 m**, so part A ends almost where it started — but
  *by geometry*, not by design: the plan never asked it to come back.
* Both parts together stay inside **≈ 21 m × 12 m** (E-W × N-S).

**What to look for.**

* **The first leg is entered 123° off its bearing** — the boat is still turning at `AUTO` engagement,
  which is why leg 1 costs 1.58× its planned length while legs 2–3 cost 1.30–1.31×.
* **The return track is not a straight line home.** It is the outbound, upside down — and that is the
  point: SmartRTL followed the *recorded* path, not a bearing, which is why it ends at the arming
  point rather than at a straight-line projection.
* **Scale discipline.** `GPS.Status = 4` (DGPS, no RTK) draws with ~0.5–1 m of error: the picture
  answers "did it go where it was told", nothing finer.
"""))

cells.append(code("""pos = logs['POS'].copy()
LAT0, LON0 = pos.Lat.mean(), pos.Lng.mean()
pos['N'] = (pos.Lat - LAT0) * 111320.0
pos['E'] = (pos.Lng - LON0) * 111320.0 * np.cos(np.radians(LAT0))

# the uploaded plan: seq 0 = home slot, seq 1..4 = the four waypoints
PLAN = {0: (41.5051610, -8.1625641),        # home slot (seq 0)
        1: (41.5051604, -8.1624894),
        2: (41.5051202, -8.1624155),
        3: (41.5051638, -8.1623251),
        4: (41.5052155, -8.1623664)}
def dist_m(p, q):
    return float(np.hypot((q[0]-p[0])*111320.0, (q[1]-p[1])*111320.0*np.cos(np.radians(LAT0))))
planned = [dist_m(PLAN[i], PLAN[i+1]) for i in range(4)]
print('planned legs [m]', [round(x, 2) for x in planned], '-> total', round(sum(planned), 2))

a = pos[(pos.t >= A0) & (pos.t <= A1)]     # part A
b = pos[(pos.t >= B0) & (pos.t <= B1)]     # part B
def path_len(d):
    return float(np.hypot(np.diff(d.E), np.diff(d.N)).sum())
def path_dop(g):                      # integral da velocidade GNSS: sem o ruido de posicao
    return float(np.sum(g.Spd.values * np.diff(g.t.values, prepend=g.t.iloc[0])))
_gg = logs['GPS']                              # o dict `gps` directo so existe a partir da §4
ga = _gg[(_gg.t >= A0) & (_gg.t <= A1)]
gb = _gg[(_gg.t >= B0) & (_gg.t <= B1)]
pa, pb = path_len(a), path_len(b)
dop_a, dop_b = path_dop(ga), path_dop(gb)
print(f"part A path {pa:.2f} m (50 Hz) / {dop_a:.2f} m (Doppler) vs {sum(planned):.2f} m planned"
      f" -> x{pa/sum(planned):.2f} / x{dop_a/sum(planned):.2f}")
print(f"part B path {pb:.2f} m (50 Hz) / {dop_b:.2f} m (Doppler) vs outbound -> x{pb/pa:.2f} / x{dop_b/dop_a:.2f}")
print(f"closed loop home -> item 4 (plan to plan): {dist_m(PLAN[0], PLAN[4]):.2f} m")
both = pos[(pos.t >= A0) & (pos.t <= B1)]
print(f"extent of both parts: N-S {both.N.max()-both.N.min():.1f} m, E-W {both.E.max()-both.E.min():.1f} m")

fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))
ax = axes[0]
ax.plot(a.E, a.N, lw=2.0, color='tab:blue', label='part A — 4 waypoints (198.5 s)')
ax.plot(b.E, b.N, lw=2.0, color='tab:green', ls='-', label='part B — SMART_RTL retrace (221.4 s)')
c_ = pos[(pos.t >= 2172) & (pos.t <= 2575)]
ax.plot(c_.E, c_.N, lw=1.0, color='tab:gray', alpha=.8, label='17:02 survey run (context)')
for k, (la, lo) in PLAN.items():
    x, y = (lo-LON0)*111320*np.cos(np.radians(LAT0)), (la-LAT0)*111320
    ax.plot(x, y, 's' if k else 'o', ms=7, color='k', zorder=5)
    ax.annotate(f'{"home" if k==0 else f"#{k}"}', (x, y), textcoords='offset points',
                xytext=(7, 5), fontsize=9)
ax.plot(a.E.iloc[0], a.N.iloc[0], '*', ms=14, color='tab:red', zorder=6, label='AUTO engaged')
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('Both parts: outbound (blue) and the retrace (green)'); ax.legend(fontsize=8)

ax = axes[1]
sc = ax.scatter(b.E, b.N, c=b.t, cmap='viridis', s=5)
ax.plot(a.E, a.N, lw=1.0, color='tab:blue', alpha=.55, label='outbound (part A)')
plt.colorbar(sc, ax=ax, label='t [s] (part B)')
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('The retrace, coloured by time — it folds back on itself'); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

| Quantity | Value | Reading |
|---|---|---|
| Part A path / plan | **33.75 / 29.51 m = ×1.14** (Doppler) · ×1.37 by 50 Hz samples | ✅ as geometry; the ×1.37 is 19 % noise (see §4) |
| Part B path / outbound | **34.39 / 33.75 m = ×1.02** (Doppler) · ×1.04 by 50 Hz samples | ✅ a 2 % premium for re-flattening corners |
| Closed loop home → item 4 | **17.56 m** | the plan never closes it; see E4 |
| Extent, both parts | ≈ **21 m × 12 m** (E-W × N-S) | the same reservoir basin as the whole day |

**The right panel is the visual statement of the run.** The return track starts at the far end of the
outbound and walks back along it, in reverse time order, all the way to the arming point. It is not a
bearing-to-home line — a straight line would cut the corner at item 3 and land somewhere else
entirely. SmartRTL reproduced **a path**, and §5 puts a number on how faithfully.

**Left panel, the honest caveat.** The ×1.37 on part A looks like a tracking failure and is not:
19 % of it is the 50 Hz position noise inside the path sum, and most of the rest is turning. Each leg
is only 7–10 turn radii long (6–9 m legs, 0.9 m turn radius), so the boat spends much of every leg
turning into or out of it. §4 quantifies it leg by leg, and leg 2 — the one that starts nearly on
bearing — runs at **×0.99** by Doppler with **0.086 m** CTE RMS: a straight line.

**Do not read accuracy from here.** ~1 m of DGPS scatter; §4 and §6 quantify tracking from
`NTUN.XTrack` and heading from `GPS.GCrs`.
"""))

cells.append(md("## 4. Part A — guidance on a short, tight course (E1, E5)"))

cells.append(md("""**What is studied and why.** Two nested loops, tuned separately and measured separately: the **outer**
path loop (`NTUN.XTrack`, `NTUN.WpDist`) and the **inner** heading loop (`ATT.Yaw` against
`GPS.GCrs`). Part A is the only place in the campaign where the course is *short relative to the
turning radius*, so it is the run that shows what `WP_RADIUS` and `TURN_RADIUS` actually do to a
flown path.

**Three ArduRover 4.7.3 specifics the code has to work around.**

* **No `XTRK` message in this build** — cross-track error lives in `NTUN.XTrack` (metres).
* **`ATT.DesYaw` is not populated in Rover `AUTO`** — heading is compared with the bearing to the
  waypoint (`NTUN.WpBrg`) for tracking, and with `GPS.GCrs` for the heading-vs-course question.
* **`NTUN.Yaw` / `NTUN.WpBrg` are centi-degrees.** Forgetting the `/100` turns a 6° crab into 600°.

**What this run shows.**

| Quantity | Value | Reading |
|---|---|---|
| CTE mean / \\|mean\\| | −0.020 / 0.140 m | small, no repeatable side bias |
| CTE RMS / max | **0.210** / 0.707 m | the max is the leg-1 turn-in, not a tracking failure |
| Cleanest leg (leg 2) CTE RMS | **0.086 m** | at the DGPS floor, on the leg entered near bearing |
| Final `WpDist` at `Mission Complete` | **0.133 m** | 4 % of the 3 m radius — it arrived, it did not skirt |
| Speed commanded / EKF / GNSS | 0.145 / 0.148 / **0.170 m/s** | **−19 %** against `WP_SPEED = 0.18` (**E5**) |
| Yaw rate RMS / max | 5.28 / 19.64 °/s | 16 % of `ATC_STR_RAT_MAX = 120` |
| Authority used | **44.2 %** of ±400 µs | not saturation-limited |

**What to look for.**

* **The per-leg table is the whole argument, and it killed E1.** By Doppler, path/plan is **1.50** on
  the leg entered 123° off bearing, **1.07–1.08** on the two legs that begin and end nearly on
  bearing, and **0.99** on the leg entered without a course reversal. The excess distance is the boat
  turning, not the boat wandering — and not the accept radius.
* **`WP_RADIUS = 3 m` on legs of 6.2–9.0 m never takes effect.** The radius would be 33–48 % of a leg,
  but the firmware declares arrival at **0.03–0.10 m** on these four legs and the track goes at most
  **0.09 m** past a waypoint: the configuration is incoherent (it was set for 29 m legs and is 10 %
  of one there) yet it truncates nothing. E1, as an explanation of the path ratio, is withdrawn.
* **Speed is biased low, consistently (E5).** Commanded 0.145 against `WP_SPEED = 0.18` is −19 %; the
  17:02 run was −23 %. With `ATC_SPEED_I = 0.2` the integrator cannot close a 20 % error inside a
  45 s leg, so the loop runs on its `CRUISE_THROTTLE = 29 %` feedforward and undershoots forever.
"""))

cells.append(code("""ntun = logs['NTUN'].copy()
ntun['yaw_deg'] = ntun['Yaw'] / 100.0
ntun['brg_deg'] = ntun['WpBrg']            # degrees in this build (Yaw is centi-deg)
ntun['h_err']   = ((ntun['yaw_deg'] - ntun['brg_deg'] + 180) % 360) - 180
thr  = logs['THR'].copy(); rcou = logs['RCOU'].copy(); gps = logs['GPS'].copy()

n = ntun[(ntun.t >= A0) & (ntun.t <= A1)]
print(f"cross-track   mean {n.XTrack.mean():+.3f} | |mean| {n.XTrack.abs().mean():.3f} | "
      f"RMS {np.sqrt((n.XTrack**2).mean()):.3f} | max {n.XTrack.abs().max():.3f} m")
_na = ntun[(ntun.t >= A0) & (ntun.t <= A1)]
print(f"final WpDist at Mission Complete: {_na.WpDist.iloc[-1]:.3f} m   (WP_RADIUS = 3.0 m)")

# heading vs GNSS course (the only meaningful 'is the compass right' test on a crabbing hull)
mc_all = pd.merge_asof(gps[['t','GCrs','Spd']].sort_values('t'),
                       logs['ATT'][['t','Yaw']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.3)
mc_all['err'] = ((mc_all.Yaw - mc_all.GCrs + 180) % 360) - 180
mc_all = mc_all[mc_all.Spd > 0.13].copy()

TB = (A0, T_WP1, T_WP2, T_WP3, A1)
rows = []
for i in range(4):
    t0, t1, d = TB[i], TB[i+1], TB[i+1]-TB[i]
    w  = ntun[(ntun.t >= t0) & (ntun.t <= t1)]          # CTE over the whole leg ...
    wc = w[w.WpDist > 2.0]                              # ... heading only away from the corners
    tt = thr[(thr.t >= t0+0.35*d) & (thr.t <= t0+0.75*d)]
    rr = rcou[(rcou.t >= t0+0.35*d) & (rcou.t <= t0+0.75*d)]
    sl = pos[(pos.t >= t0) & (pos.t <= t1)]
    g_ = gps[(gps.t >= t0) & (gps.t <= t1)]
    rows.append(dict(leg=i+1, dur=round(d,1), plan=round(planned[i],2),
                     path=round(path_len(sl),2), ratio=round(path_len(sl)/planned[i],2),
                     dop=round(path_dop(g_),2), ratio_dop=round(path_dop(g_)/planned[i],2),
                     brg=round(float(w.brg_deg.median()),1),
                     h_rms=round(float(np.sqrt((wc.h_err**2).mean())),1),
                     cte_rms=round(float(np.sqrt((w.XTrack**2).mean())),3),
                     cte_max=round(float(w.XTrack.abs().max()),3),
                     spd=round(float(g_.Spd.mean()),3), cmd=round(float(tt.DesSpeed.mean()),3),
                     thr=round(float(tt.ThrOut.mean()),2), diff=round(float((rr.C1-rr.C3).mean()),1)))
legs = pd.DataFrame(rows)
display(legs)
print(f"parts A+B for the summary: A {pa:.2f} m in {A1-A0:.1f} s at {gps[(gps.t>=A0)&(gps.t<=A1)].Spd.mean():.3f} m/s GNSS")

yaw_u = np.unwrap(np.radians(logs['ATT'].Yaw.to_numpy()))
yr = np.degrees(np.gradient(yaw_u, logs['ATT'].t.to_numpy()))
yr_a = yr[(logs['ATT'].t >= A0) & (logs['ATT'].t <= A1)]
print(f"yaw rate rms {np.sqrt((yr_a**2).mean()):.2f} deg/s, max {np.abs(yr_a).max():.2f} deg/s "
      f"(ATC_STR_RAT_MAX = 120)")

fig, axes = plt.subplots(3, 1, figsize=(11, 8.0), sharex=True)
w = ntun[(ntun.t >= A0-10) & (ntun.t <= A1+10)]
axes[0].plot(w.t, w.XTrack, lw=1.0, color='tab:purple', label='cross-track error [m]')
axes[0].axhline(0, c='k', lw=.7, ls=':'); axes[0].set_ylabel('XTrack [m]'); axes[0].legend(fontsize=8)
axes[0].set_title('Part A — outer loop healthy, inner loop noisy (17:14 run)')
gg = mc_all[(mc_all.t >= A0-10) & (mc_all.t <= A1+10)]
axes[1].plot(gg.t, gg.Yaw, lw=.9, label='reported heading (ATT.Yaw)')
axes[1].plot(gg.t, gg.GCrs, lw=.9, alpha=.75, label='GNSS course (GPS.GCrs)')
axes[1].set_ylabel('deg'); axes[1].legend(fontsize=8)
axes[1].set_title('Heading vs course: the crab that 20.6 deg of scatter hides')
axes[2].plot(gps.t[(gps.t>=A0-10)&(gps.t<=A1+10)], gps.Spd[(gps.t>=A0-10)&(gps.t<=A1+10)],
             lw=.8, color='tab:green', label='GPS speed')
axes[2].plot(thr.t[(thr.t>=A0-10)&(thr.t<=A1+10)], thr.Speed[(thr.t>=A0-10)&(thr.t<=A1+10)],
             lw=.8, color='tab:orange', label='EKF speed')
axes[2].plot(thr.t[(thr.t>=A0-10)&(thr.t<=A1+10)], thr.DesSpeed[(thr.t>=A0-10)&(thr.t<=A1+10)],
             lw=.8, color='k', ls='--', label='commanded')
axes[2].set_ylabel('m/s'); axes[2].set_xlabel('t [s]'); axes[2].legend(fontsize=8)
for ax in axes:
    for tt in (T_WP1, T_WP2, T_WP3, T_WP4):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
    ax.set_xlim(A0-10, A1+10)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Leg | dur [s] | plan [m] | flown [m] | ratio | bearing | head-err RMS | CTE RMS | CTE max | speed | throttle | `C1−C3` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 57.7 | 6.23 | 9.85 | **1.58** | 95.5° | 74.9° | 0.259 | **0.707** | 0.162 | 11.00 % | +87.2 µs |
| 2 | 43.4 | 7.61 | 9.97 | 1.31 | 126.3° | **13.3°** | **0.086** | 0.168 | 0.175 | 10.86 % | +85.9 µs |
| 3 | 50.9 | 8.96 | 11.61 | 1.30 | 56.8° | **10.9°** | 0.197 | 0.489 | 0.189 | 11.49 % | +90.9 µs |
| 4 | 46.6 | 6.71 | 8.89 | 1.33 | 326.8° | 37.3° | 0.235 | 0.466 | 0.156 | 9.47 % | +74.8 µs |

**E1, withdrawn — the ratio is measurement and geometry, not the waypoint radius.** The claim was
that `WP_RADIUS = 3 m` lets the boat declare arrival half a leg early and cut each corner. The log
refutes it: `WpDist` falls straight through 3 m and arrival is declared at **0.03–0.10 m**, with the
track never more than **0.09 m** past a waypoint — nothing is cut. And 19 % of the ×1.37 is not
motion at all: summing 50 Hz positions counts the position noise, which the Doppler integral removes
(**40.32 → 33.75 m, ×1.14**). What is left is the turn: 0.9 m radius, 100–130° of course change, legs
of 6–9 m. The evidence is leg 2 — entered without a course reversal — at **×0.99 with 0.086 m CTE
RMS**: same boat, same controller, a straight line. Shrinking `WP_RADIUS` would change nothing.

**E5 — the speed command is not the speed flown.** Commanded 0.145 against `WP_SPEED = 0.18` is
**−19 %**, and the actual (GNSS 0.170) tracks the *EKF* speed (0.148) rather than the command. So the
shortfall is in the **command scaling** (`CRUISE_SPEED`/`CRUISE_THROTTLE` feedforward), not in slip:
the integrator (`ATC_SPEED_I = 0.2`) is simply too slow to close a 20 % error inside a 45 s leg.

**What is *not* wrong.** CTE RMS 0.210 m with a **0.133 m** final `WpDist` is good work on a 6–9 m
course, the yaw rate stays at 16 % of the rate limit, and 44 % authority means the loops were never
near saturation. Part A's problem is a parameter chosen for a different mission length, plus a
heading reference that §6 shows is biased — not a controller that cannot steer.
"""))

cells.append(md("## 5. Part B — SmartRTL: path memory, retrace fidelity, termination"))

cells.append(md("""**What is studied and why.** Part B is the **only closed-loop test of the whole navigation stack** in
the campaign. Path memory, the path-following geometry, the position estimate and the termination
logic all have to be simultaneously right for a retrace to land back on its own outbound track — a
single bad component moves the number immediately.

**How it is measured, and why this way.** For every tenth sample of the return track I compute the
distance to the **nearest point of the outbound track** — a **curve-to-curve** comparison, not an
endpoint comparison. That matters: an endpoint check would be flattered by starting and finishing in
the right places, which any reasonable `RTL` also does.

**What this run shows.**

| Statistic | Value |
|---|---|
| Mean distance from the outbound track | **0.29 m** |
| Median | **0.21 m** |
| 90th percentile | 0.66 m |
| **Maximum** | **1.83 m** |
| Duration / length | 221.4 s / **42.10 m** (×1.04 of the 40.32 m outbound) |
| Mean speed | 0.155 m/s |
| Final position vs home slot / vs arming point | **1.94 m** / **0.33 m** |

**What to look for.**

* **0.29 m mean on a hull with a 0.47 m beam and a 0.9 m turn radius** is *indistinguishable at the
  scale of the boat*. That is the strongest single result of the campaign so far.
* **The maximum (1.83 m) sits at the tightest corner** — adjacent to item 3, where the outbound
  course reverses by ≈ 130°. That is exactly where a 1 Hz path record is hardest to reproduce, because
  the boat's 0.9 m turn arc is sub-sampled: the retrace follows the *recorded* arc, not the real one.
* **The buffer held only this mission.** `SRTL_POINTS = 300`; the retrace was 42 m, not the hundreds
  of metres driven since 16:26, and it ended at the arming point. So the path memory was cleared
  between blocks (or trimmed to the current mission), which is what makes the 0.29 m meaningful: it
  is a comparison with *this* outbound, not with an accidentally nearby earlier track.
* **Termination is accurate against the arming point, not the plan.** `Reached destination` fires
  inside `SRTL_ACCURACY = 2 m`; the boat stopped 1.94 m from the plan's home slot but **0.33 m** from
  where it had actually been armed — the two are 1.6 m apart, and the firmware aimed at the right one.
  That is a 17 % margin to the gate, not a 3 % one.
"""))

cells.append(code("""# --- termination accuracy ---
arm_pos  = (pos.loc[(pos.t - T_ARM).abs().idxmin(), 'Lat'], pos.loc[(pos.t - T_ARM).abs().idxmin(), 'Lng'])
dest_pos = (pos.loc[(pos.t - B1).abs().idxmin(), 'Lat'], pos.loc[(pos.t - B1).abs().idxmin(), 'Lng'])
print(f"final position: {dist_m(PLAN[0], dest_pos):.2f} m from the plan's home slot, "
      f"{dist_m(arm_pos, dest_pos):.2f} m from the arming position  (SRTL_ACCURACY = 2 m)")
print(f"part B: {B1-B0:.1f} s, {pb:.2f} m, mean GNSS speed {gps[(gps.t>=B0)&(gps.t<=B1)].Spd.mean():.3f} m/s")

# --- retrace fidelity: curve-to-curve, every 10th return sample to the nearest outbound sample ---
OA = np.column_stack([a.E.to_numpy(), a.N.to_numpy()])
RB = np.column_stack([b.E.to_numpy(), b.N.to_numpy()])[::10]
dev = np.array([np.min(np.hypot(OA[:,0]-p[0], OA[:,1]-p[1])) for p in RB])
print(f"retrace deviation from the outbound track (n={len(dev)} samples):")
print(f"  mean {dev.mean():.2f} m | median {np.median(dev):.2f} m | "
      f"p90 {np.percentile(dev,90):.2f} m | max {dev.max():.2f} m")

# --- what happened after arrival ---
hold = pos[(pos.t >= B1) & (pos.t <= T_MAN2)]
print(f"after arrival: {T_MAN2-B1:.1f} s in SMART_RTL, max excursion "
      f"{np.hypot(hold.E-hold.E.iloc[0], hold.N-hold.N.iloc[0]).max():.2f} m, "
      f"PWM {rcou[(rcou.t>=B1)&(rcou.t<=T_MAN2)].C1.mean():.0f}/"
      f"{rcou[(rcou.t>=B1)&(rcou.t<=T_MAN2)].C3.mean():.0f} us")

fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
ax = axes[0]
sc = ax.scatter(b.E, b.N, c=b.t, cmap='viridis', s=6, label='return track (colour = time)')
ax.plot(a.E, a.N, lw=1.6, color='k', alpha=.55, label='outbound track')
plt.colorbar(sc, ax=ax, label='t [s]')
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal')
ax.set_title('Part B: the retrace laid over the outbound'); ax.legend(fontsize=8)
ax = axes[1]
ax.hist(dev, bins=np.arange(0, 2.0, 0.1), color='tab:green', alpha=.85)
ax.axvline(dev.mean(), ls='--', c='k', lw=1.0, label=f'mean {dev.mean():.2f} m')
ax.axvline(np.percentile(dev,90), ls=':', c='tab:red', lw=1.0,
           label=f'p90 {np.percentile(dev,90):.2f} m')
ax.set_xlabel('distance to nearest outbound sample [m]'); ax.set_ylabel('count')
ax.set_title('How far the return departs from the outbound track'); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

| Statistic | Value | Interpretation |
|---|---|---|
| mean / median deviation | **0.29 / 0.21 m** | inside one hull beam (0.47 m) |
| p90 / max deviation | 0.66 / **1.83 m** | the max is the ≈130° corner at item 3 |
| length ratio | **×1.04** | 4 % premium for re-flattening the corners |
| final vs arming point | **0.33 m** | 17 % margin to the `SRTL_ACCURACY = 2 m` gate |
| final vs plan home slot | 1.94 m | the slot and the arming point are 1.6 m apart |
| post-arrival hold | 61.3 s, excursion **1.02 m**, 1535/1539 µs | a small standing thrust against the set |

**What 0.29 m actually certifies.** A retrace within one beam of its own outbound track means the
position estimate did not drift, the path buffer stored the right path, the follower reproduced the
recorded geometry (not a bearing), and the termination logic stopped at the origin rather than at the
plan's nominal home. **Four independent subsystems, one number.** Nothing else in this campaign tests
all four at once.

**The 1.83 m maximum is a sampling artefact as much as a control error.** The outbound path is stored
at ~1 Hz; a 0.9 m radius turn at 0.17 m/s takes ~8 s, so ~8 stored points describe a 130° reversal.
The retrace then follows a *polygonal* version of the turn. Expecting better than ~1 m at that corner
would be expecting the buffer to hold information it never had.

**And the caveat that keeps this honest.** The comparison is between two DGPS tracks (~0.5–1 m each).
The *systematic* result is safe — both tracks are drawn with the same receiver and the same bias, so
their mutual distance is far better determined than either absolute position. The absolute claim
("it came home to 0.33 m") is not: that is inside the sensor's own error. Quote 0.29 m as
**repeatability**, not as **accuracy**.
"""))

cells.append(md("## 6. The attitude reference (C8) and the heading channel (C1) in both parts"))

cells.append(md("""**What is studied and why.** Before any heading number can be trusted, the *attitude reference itself*
has to be checked. The Pixhawk on this boat is mounted off-centre on the port side on straps that are
not tight, so it may not sit square to the deck. A constant ~12° roll offset is therefore expected —
but its **magnitude is a measurement**, and the question that matters is whether it is *constant* (a
mounting error) or *varying* (a hull that lists dynamically, i.e. a real stability problem). Part B
gives a second, independent window: the same hull, later, travelling the other way round the track.

**What this run shows.**

* Roll median **+11.66°**, σ **0.087°** in part A; **+11.64°**, σ 0.084° in part B. Pitch
  **−2.16 ± 0.079°** and **−2.15 ± 0.092°**. The offset is constant to **0.2 %** of its value across
  two parts, four legs, a return and a manual burst — a feature of the *mount*, not of the water.
* The exception is the post-failsafe coast: roll σ rises to **5.4°**, pitch to **6.6°**. That is the
  hull finally responding to the water with the thrusters off — the only genuine hull-attitude signal
  in the log, and a ~1° residual list plus wave motion.
* Heading vs course: part A mean **+6.3°**, sd **20.6°**, **34.1 %** of samples beyond ±20° (n=834);
  part B mean **−2.3°**, sd **26.6°**, **62.6 %** beyond ±20° (n=787).

**What to look for.**

* **The part-B percentage is an artefact and must not be quoted as a degradation.** A retrace spends
  much of its time in turns and reversals; `GPS.GCrs` lags the heading through every one of them, so
  "62.6 % beyond ±20°" mostly measures *how much of part B was spent turning*, not a worse compass.
  Part A's 34.1 % is the honest figure, and it is already bad enough.
* **The sign of the mean flips between parts** (+6.3° vs −2.3°) on the same boat, forty minutes apart.
  A mounting error cannot do that; it is the signature of a *heading-dependent* error, i.e. the
  magnetometer, not the strap.
* **C8 is free to test.** A constant offset with σ ≈ 0.09° is a bench item: ten minutes with a spirit
  level and two cable ties, then re-fly and compare the sd.
"""))

cells.append(code("""att = logs['ATT'].copy()
PHASES = [('part A (4 waypoints)', A0, A1), ('part B (SmartRTL)', B0, B1),
          ('hold after arrival', B1, T_MAN2), ('manual burst', T_MAN2, T_HOLD),
          ('coast, thrusters off', T_HOLD, T_END)]
rows = []
for lab, a_, b_ in PHASES:
    w = att[(att.t >= a_) & (att.t <= b_)]
    rows.append(dict(phase=lab, n=len(w), roll_med=round(float(w.Roll.median()), 2),
                     roll_sd=round(float(w.Roll.std()), 3), pitch_med=round(float(w.Pitch.median()), 2),
                     pitch_sd=round(float(w.Pitch.std()), 3)))
display(pd.DataFrame(rows))

INC = np.radians(57.0)                      # magnetic inclination, N Portugal
for phi in (11.66, 4.00):
    print(f"compass-tilt yaw error at I=57 deg, roll offset {phi:5.2f} deg -> "
          f"{np.degrees(np.arctan(np.tan(INC)*np.sin(np.radians(phi)))):5.1f} deg")

for lab, t0, t1 in (('A', A0, A1), ('B', B0, B1)):
    s = mc_all[(mc_all.t >= t0) & (mc_all.t <= t1)]
    print(f"yaw - course, part {lab}: mean {s.err.mean():+.1f} deg | sd {s.err.std():.1f} | "
          f"p5/p95 {np.percentile(s.err,5):+.1f}/{np.percentile(s.err,95):+.1f} | "
          f"|err|>20 deg in {100*(s.err.abs()>20).mean():.1f} % (n={len(s)})")

# the "coast" is not a drift: show the plateaus it steps through
for lab, a_, b_ in (('just after the failsafe', T_HOLD, 3475.0),
                    ('middle of the tail', 3476.0, 3508.0),
                    ('last seconds', 3509.0, T_END)):
    w = att[(att.t >= a_) & (att.t <= b_)]
    print(f"{lab:24s} t {a_:5.0f}-{b_:5.0f}  roll {w.Roll.median():+6.2f} +- {w.Roll.std():5.2f}  "
          f"pitch {w.Pitch.median():+6.2f} +- {w.Pitch.std():5.2f}")
print("a board at rest in someone's hands holds a few tenths of a degree "
      "(0.02 deg in the flattest 4 s); a hull in water does not -> the tail is not a drift window")

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
w = att[(att.t >= A0-20) & (att.t <= T_END)]
axes[0].plot(w.t, w.Roll, lw=.8, color='tab:blue', label='Roll')
axes[0].axhline(att[(att.t>=A0)&(att.t<=A1)].Roll.median(), ls='--', color='k', lw=.9,
                label=f"median {att[(att.t>=A0)&(att.t<=A1)].Roll.median():+.2f} deg")
axes[0].set_ylabel('roll [deg]'); axes[0].legend(fontsize=8)
axes[0].set_title('Attitude reference: constant through both parts, then the hull is free')
axes[1].plot(w.t, w.Pitch, lw=.8, color='tab:orange', label='Pitch')
axes[1].axhline(att[(att.t>=A0)&(att.t<=A1)].Pitch.median(), ls='--', color='k', lw=.9,
                label=f"median {att[(att.t>=A0)&(att.t<=A1)].Pitch.median():+.2f} deg")
axes[1].set_ylabel('pitch [deg]'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8)
for ax in axes:
    for tt in (T_WP1, T_WP2, T_WP3, T_WP4, T_SRTL, T_DEST, T_MAN2, T_HOLD):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Phase | Roll median | Roll σ | Pitch median | Pitch σ | Reading |
|---|---|---|---|---|---|
| part A (4 waypoints) | **+11.66°** | 0.087° | −2.16° | 0.079° | the reference value |
| part B (SmartRTL) | **+11.64°** | 0.084° | −2.15° | 0.092° | identical to 0.02°, travelling the other way |
| hold after arrival | +11.64° | 0.057° | −2.12° | 0.052° | identical with the thrusters nearly idle |
| manual burst | +11.55° | 0.356° | −2.11° | 1.807° | **median unchanged**, scatter up: accelerating hull |
| "coast", thrusters off | **+6.04°** | **5.40°** | **−6.48°** | **6.61°** | **not a drift — the hull was handled (§8)** |

**C8 is a constant, and it is the mounting.** Four phases and a manual burst — under power, turning,
retreating, idle, full stick — agree to within **0.02°** about +11.65° with σ ≈ 0.09°. Nothing in the
water can produce that. The operator's explanation (board off-centre on the port side, straps not
tight) is the only one consistent with the data, and the 23 Dec value of +4.00° for the same boat with
the board strapped differently closes the case.

**Why it is not cosmetic.** `atan(tan I · sin φ)` at I = 57° gives **17.3°** of injected heading error
at φ = 11.66°, and 6.1° at the 4.0° of 23 Dec — so this single mechanical detail is worth ~17° of the
heading channel that every guidance number depends on.

**But C8 does not explain everything, and this run proves it.** The roll offset is identical in parts A
and B, yet the heading-vs-course mean **flips sign** (+6.3° → −2.3°) between them and the
within-leg ramp persists. A static tilt is static: it predicts a *fixed* bias, not a sign change. The
residue is the magnetometer under load — `COMPASS_PMOT_EN = 0`, no motor compensation — which is a
calibration flight, not a strap.

**The last row of that table is a finding, not a footnote.** The "coast" median moves **5.6° in roll
and 4.3° in pitch**, and the time series does not wander there — it **steps**, through plateaus at
≈ +20.7°/+11.6° and then ≈ +5.7°/−6.5°, whose quiet stretches hold to **σ ≈ 0.02°** (0.8° over the
whole middle plateau). A hull floating in water cannot hold an attitude to 0.02°; a board in someone's
hands can. So after the radio failsafe the
vehicle was **recovered and moved by hand**, and the 5.4°/6.6° σ across that window measures *that*,
not wave motion. It also removes the last pretence that the 42 s tail is an ambient-current window
(§8) — the report's §7.6 carries this correction.

**And one number must not be quoted.** Part B's **62.6 %** of samples beyond ±20° is not a
degradation; a retrace is mostly turning, and `GPS.GCrs` lags heading through every turn. Part A's
**34.1 %** (mean +6.3°, sd 20.6°) is the honest statement of C1 in this run, against 55 % in the
17:02 run on a course that was mostly straight.
"""))

cells.append(md("## 7. Thrusters, power and GNSS — C3 closed, C2 as a law, E2"))

cells.append(md("""**What is studied and why.** Four health questions at once, because they are cheap and they bound
everything else: **how much control margin** was used (`RCOU`), **what the run cost** (`BAT`), **how
good the position fix** was (`GPS`), and — new in this run — **whether the current sensor can be
trusted at all**, which the campaign has been deferring since 23 Dec as anomaly C3.

**What this run shows, and it settles two long-standing items.**

* **C3 is CLOSED.** In the manual segment the operator drove both channels to the PWM endpoints and
  the pack answered: **1100/1100 µs → 10.15 A at 22.464 V**, **1900/1900 µs → 9.03 A at 22.620 V**.
  Against a 24.19 V rest reference that implies a source resistance of **0.170 Ω** and **0.174 Ω** —
  the **same resistance to 2 %** from two independent peaks. That is the signature of a real
  measurement chain; the sensor is correct. The 0.16 A it reads at cruise is a *correct* 0.16 A
  (≈ 4 W), small because the thrusters run at ~10 % of a 10 A ceiling.
* **C2 is a LAW, not an observation.** Over the **eight** straight-ish legs of the 17:02 and 17:14
  runs, `C1 − C3 ≈ 8.05 µs per % of throttle − 1.5 µs` with **R² = 0.99996** (residual 0.04 µs); the
  same law holds sample-by-sample inside part A (**7.92 µs/%, R² = 0.9996, n = 1985**). The
  asymmetry is a **yaw moment proportional to thrust**, with **no offset at zero throttle**.
* **E2 — `MOT_THR_MAX = 50 %` did not bound manual output.** The cap should be 1700 µs; the log shows
  **1900 µs**. The configured limit does not apply to the pilot's full-range demand in `MANUAL`.
* **Energy is now a measurement, not a floor:** part A **0.217 Wh** over 40.32 m (**5.38 mWh/m**),
  part B **0.238 Wh** over 42.10 m (5.65 mWh/m).
* **GNSS** 17–22 satellites, HDOP ≤ 0.85, `Status = 4` = DGPS/SBAS, **no RTK**; vibration max 0.36,
  **zero clipping** in both parts.

**What to look for.** The two facts that outrank the rest: **0.170 ≈ 0.174 Ω** (C3 closed) and
**R² = 0.99996** (C2 explained). The first retires a caveat from two reports; the second converts a
repeated observation into a predictive one — you can now *predict* the differential at any cruise
setting from the µs/% slope, and the near-zero intercept says there is nothing to trim at idle.
"""))

cells.append(code("""b_ = logs['BAT']
r_a = rcou[(rcou.t >= A0) & (rcou.t <= A1)]; r_b = rcou[(rcou.t >= B0) & (rcou.t <= B1)]
t_a = thr[(thr.t >= A0) & (thr.t <= A1)]
g_a = gps[(gps.t >= A0) & (gps.t <= A1)]; g_b = gps[(gps.t >= B0) & (gps.t <= B1)]
v_a = logs['VIBE'][(logs['VIBE'].t >= A0) & (logs['VIBE'].t <= A1)]
v_b = logs['VIBE'][(logs['VIBE'].t >= B0) & (logs['VIBE'].t <= B1)]

for lab, r in (('A', r_a), ('B', r_b)):
    d = r.C1 - r.C3
    print(f"part {lab}: C1 {r.C1.mean():.1f} [{r.C1.min():.0f},{r.C1.max():.0f}]  "
          f"C3 {r.C3.mean():.1f} [{r.C3.min():.0f},{r.C3.max():.0f}]  "
          f"C1-C3 {d.mean():+.1f} +- {d.std():.1f} us  authority {100*np.abs(d).max()/400:.1f} %")
print(f"throttle out part A: {t_a.ThrOut.min():+.1f} .. {t_a.ThrOut.max():+.1f} %")

# --- C3: the manual segment as a full-scale reference ---
V_REST = float(b_[(b_.t >= B0) & (b_.t <= B1)].Volt.median())     # 24.19 V through the retrace
mb = pd.merge_asof(rcou[['t','C1','C3']].sort_values('t'),
                   b_[['t','Volt','Curr']].sort_values('t'), on='t',
                   direction='nearest', tolerance=0.2)
man = mb[(mb.t >= T_MAN2) & (mb.t <= T_HOLD)]
print(f"\\nrest reference (part B median): {V_REST:.2f} V")
peaks = {}
for lab, sel in (('1100/1100 astern', (man.C1 <= 1105) & (man.C3 <= 1105)),
                 ('1900/1900 ahead',  (man.C1 >= 1895) & (man.C3 >= 1895))):
    d = man[sel]
    plateau = d[d.Curr >= 0.95 * d.Curr.max()]          # the steady peak, not a single sample
    I, V = float(plateau.Curr.median()), float(plateau.Volt.median())
    peaks[lab] = (I, V, (V_REST - V) / I)
    print(f"{lab}: {I:.2f} A at {V:.3f} V -> sag {V_REST-V:.2f} V, "
          f"implied source resistance {(V_REST-V)/I:.3f} ohm  (n={len(plateau)})")
print(f"the two peaks agree to "
      f"{100*abs(peaks['1900/1900 ahead'][2]-peaks['1100/1100 astern'][2])/peaks['1100/1100 astern'][2]:.1f} %"
      f" -> the sensor is measuring, not stuck")

# --- C2 as a law: 8 legs of two independent runs in the same boot ---
T17 = [2172.0, 2318.2, 2384.7, 2430.1, 2490.6]              # the 17:02 survey run's four legs
X, Y = [], []
for TT in (T17, list(TB)):
    for i in range(4):
        t0, t1, d = TT[i], TT[i+1], TT[i+1]-TT[i]
        tt = thr[(thr.t >= t0+0.35*d) & (thr.t <= t0+0.75*d)]
        rr = rcou[(rcou.t >= t0+0.35*d) & (rcou.t <= t0+0.75*d)]
        X.append(float(tt.ThrOut.mean())); Y.append(float((rr.C1-rr.C3).mean()))
X, Y = np.array(X), np.array(Y)
A_ = np.column_stack([X, np.ones(len(X))]); (slope, icept), *_ = np.linalg.lstsq(A_, Y, rcond=None)
pred = A_ @ np.array([slope, icept]); r2 = 1 - ((Y-pred)**2).sum()/((Y-Y.mean())**2).sum()
print(f"\\nC2 over 8 legs: C1-C3 = {slope:.2f} us/% * throttle {icept:+.1f} us   "
      f"R2 {r2:.5f}  residual sd {np.std(Y-pred):.2f} us")
ms = pd.merge_asof(thr[['t','ThrOut']].sort_values('t'),
                   rcou[['t','C1','C3']].sort_values('t'), on='t', direction='nearest', tolerance=0.2)
ms = ms[(ms.t >= A0) & (ms.t <= A1)]
A2 = np.column_stack([ms.ThrOut.to_numpy(), np.ones(len(ms))])
(s2, i2), *_ = np.linalg.lstsq(A2, (ms.C1-ms.C3).to_numpy(), rcond=None)
p2 = A2 @ np.array([s2, i2]); Y2 = (ms.C1-ms.C3).to_numpy()
r2s = 1 - ((Y2-p2)**2).sum()/((Y2-Y2.mean())**2).sum()
print(f"C2 inside part A (sample-level): {s2:.2f} us/%  R2 {r2s:.4f}  n={len(ms)}  "
      f"residual sd {np.std(Y2-p2):.2f} us")

for lab, t0, t1 in (('A', A0, A1), ('B', B0, B1)):
    bb = b_[(b_.t >= t0) & (b_.t <= t1)]
    pl = pa if lab == 'A' else pb
    wh = float(bb.EnrgTot.iloc[-1] - bb.EnrgTot.iloc[0])
    print(f"part {lab}: pack {bb.Volt.iloc[0]:.2f} -> {bb.Volt.iloc[-1]:.2f} V (min {bb.Volt.min():.2f}), "
          f"current {bb.Curr.mean():.2f} A mean / {bb.Curr.max():.2f} A max, "
          f"{wh:.3f} Wh = {1e3*round(wh,3)/pl:.2f} mWh/m")
print(f"GNSS A: {g_a.NSats.min():.0f}/{g_a.NSats.mean():.1f}/{g_a.NSats.max():.0f} sats, "
      f"HDOP {g_a.HDop.min():.2f}-{g_a.HDop.max():.2f}, status {sorted(set(g_a.Status.astype(int)))}")
print(f"GNSS B: {g_b.NSats.min():.0f}/{g_b.NSats.mean():.1f}/{g_b.NSats.max():.0f} sats, "
      f"HDOP {g_b.HDop.min():.2f}-{g_b.HDop.max():.2f}, status {sorted(set(g_b.Status.astype(int)))}")
print(f"vibration A max {v_a[['VibeX','VibeY','VibeZ']].max().max():.2f} clips {int(v_a.Clip.sum())} | "
      f"B max {v_b[['VibeX','VibeY','VibeZ']].max().max():.2f} clips {int(v_b.Clip.sum())}")

fig, axes = plt.subplots(2, 1, figsize=(11, 7.0))
ax = axes[0]
ax.scatter(X[:4], Y[:4], s=45, color='tab:gray', label='17:02 run (4 legs)')
ax.scatter(X[4:], Y[4:], s=45, color='tab:blue', label='this run (4 legs)')
xx = np.linspace(X.min()-0.5, X.max()+0.5, 10)
ax.plot(xx, slope*xx + icept, 'k--', lw=1.2,
        label=f'C1-C3 = {slope:.2f} us/% * thr {icept:+.1f}  (R2 {r2:.5f})')
ax.set_xlabel('mean throttle out [%]'); ax.set_ylabel('C1 - C3 [us]')
ax.set_title('C2 is proportional to thrust, and the intercept is zero')
ax.legend(fontsize=8)
w = rcou[(rcou.t >= T_MAN2-30) & (rcou.t <= T_HOLD)]
ax = axes[1]
ax.plot(w.t, w.C1, lw=1.2, label='C1 — right')
ax.plot(w.t, w.C3, lw=1.2, label='C3 — left')
ax.axhline(1500, c='gray', ls='--', lw=.9, label='neutral 1500 us')
ax.axhline(1700, c='tab:red', ls=':', lw=1.1, label='MOT_THR_MAX = 50 % -> 1700 us')
ax.axhline(1100, c='k', ls=':', lw=.7); ax.axhline(1900, c='k', ls=':', lw=.7)
ax.axvline(T_MAN2, color='gray', ls='-', lw=.8); ax.axvline(T_HOLD, color='gray', ls='-', lw=.8)
ax.set_xlabel('t [s]'); ax.set_ylabel('PWM [us]')
ax.set_title('Manual burst: full authority reached, and the configured cap did not hold (E2)')
ax.legend(fontsize=8, ncol=2)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Part A | Part B | Verdict |
|---|---|---|---|
| `C1 − C3` | **+74.9 ± 36.3 µs** | **+63.9 ± 37.4 µs** | ⚠️ **C2** — a boat constant, now a law |
| Authority used | 44.2 % of ±400 µs | 45.8 % | ✅ not saturation-limited |
| Throttle out | −9.0 … +22.2 % (mean \\|·\\| ≈ 10.5 %) | similar | ✅ far from `MOT_THR_MAX` |
| Pack | 24.30 → 24.23 V (min 24.12) | 24.25 → 24.17 V (min 24.08) | ✅ healthy 6S |
| Current / energy | 0.16 A mean, **0.217 Wh** (5.38 mWh/m) | 0.16 A, **0.238 Wh** (5.65 mWh/m) | ✅ **C3 closed — a measurement** |
| GNSS | 17–22 sats, HDOP ≤ 0.80, `status 4` | 16–22, ≤ 0.85 | ✅ receiver; ❌ accuracy floor ~0.5–1 m |
| Vibration | max 0.35, **0 clips** | max 0.36, **0 clips** | ✅ EKF not fed a vibrating frame |

**C3 — closed, and the caveat retracted.** Two independent full-scale peaks give 0.170 Ω and 0.174 Ω
of source resistance — the same chain to 2 %. A stuck or uncalibrated channel cannot produce that
agreement. So the 0.16 A at cruise is **real**: it is ≈ 4 W, which is what two thrusters at 10 % of a
10 A ceiling should draw on a 2.6 kg hull. **Every Wh figure in `USV-20261226-01` and `-02` becomes a
measurement instead of a lower bound**, and both reports carry an erratum saying so. The 0.17 Ω is
itself a finding: 1.7 V of sag at 10 A is 17 W lost in pack and cabling — irrelevant to this mission,
decisive for any endurance run.

**C2 — from observation to law.** `C1 − C3 ≈ 8.05 µs per % of throttle` with a **−1.5 µs** intercept (R² 0.99996, residual 0.04 µs),
i.e. no offset. Three properties
make this a *mechanism* rather than a coincidence: it is **always positive** (right above trim, left
below) on bearings of 56°, 96°, 126° and 327° — every quadrant; it **scales with the only thing that
changes**, the throttle; and it has **no zero-throttle offset**, so there is nothing to trim at idle.
A lateral misalignment of the thrust axes, or a prop mismatch, produces exactly this. It is testable
on the bench: measure static thrust per side and confirm the predicted differential at cruise.

**E2 — the cap that is not a cap.** The manual burst reached **1100 and 1900 µs**, i.e. ±100 % of servo
travel, with `MOT_THR_MAX = 50 %` configured (1700 µs). Either the limit is not applied in `MANUAL` on
Rover V4.7.3, or it is applied to the mixer throttle term before the pilot's full-range input is
superimposed. It matters because that cap is the only thing protecting the drive train and the pack
from an accidental full stick — and because the same full stick is what closed C3, so it must be
reproduced deliberately (action 9) rather than by accident.

**The GNSS verdict still sets the tone.** Everything in §3–§6 was measured on a DGPS fix whose
horizontal error (0.5–1 m) is *larger* than the errors being discussed. Repeatability claims (0.29 m
retrace, ×1.04 length) are safe because they compare two tracks drawn by the same receiver; absolute
claims are not, and RTK remains the prerequisite before any tuning claim.
"""))

cells.append(md("## 8. The tail: manual handover, radio failsafe, no disarm (C4, C6, E3)"))

cells.append(md("""**What is studied and why.** The 100 s after SmartRTL completed contain the only full-authority data
of the campaign (§7) and the campaign's most repeated procedural finding. This section is short
because the run is over by then — but it is where **C4**, **C6** and **E3** live, and where the
vehicle is left in the state that matters for the next session.

**What this run shows.**

* At **17:23:25.3** the operator took `MANUAL` and drove for **46.0 s**, reaching both PWM endpoints
  (1100/1100 astern, then 1900/1900 ahead).
* **RC input last *changed* at 17:23:53.3** — 18 s before the failsafe — and it was already neutral
  (1500/1500) from that moment. The demand had been zero for 18 s.
* At **17:24:11.3** the autopilot logged **`Radio Failsafe`** and switched to **mode 4** (`HOLD`,
  `Rsn 25`, `FS_ACTION = 2`) — the same event already catalogued as C6. What this run adds: it
  **cleared cleanly 5.0 s later**, with no mode thrash, no re-arm, no disarm.
* The boat was **stationary** when the link failed: it covered **2.05 m in the following 42.2 s**
  (4.9 cm/s over the last 42.2 s — an **upper bound**, and by §6 not water motion at all: the
  vehicle was being handled).
* **The vehicle was never disarmed.** The log ends 49 s later with the pack collapsing
  (21.76 → 16.33 V) — the pack was switched off, not the vehicle disarmed. **E3/C4.**

**What to look for.** The failsafe was declared against a vehicle that was **already safe** — neutral
demand, 2 m of travel. That is not a criticism of the failsafe (it behaved exactly as configured); it
is an argument that the *link* nuisance is separate from the *recovery* nuisance, and that the
recovery nuisance is the one to fix: **a disarm step is missing from the checklist**, and it is the
only item on the action plan that costs nothing.
"""))

cells.append(code("""# --- the manual handover ---
rc_last = logs['MODE']            # MODE tells us the handover; RCIN is not cached, so we use RCOU
m_man = mode[(mode.t >= T_MAN2 - 1) & (mode.t <= T_MAN2 + 1)]
print(f"handover at {to_utc(T_MAN2):%H:%M:%S.%f}"[:-3] + f", Rsn = {int(m_man.Rsn.iloc[0])}"
      f" -> MANUAL for {T_HOLD-T_MAN2:.1f} s")
w = rcou[(rcou.t >= T_MAN2) & (rcou.t <= T_HOLD)]
print(f"manual burst: C1 {w.C1.min():.0f}..{w.C1.max():.0f} us, C3 {w.C3.min():.0f}..{w.C3.max():.0f} us "
      f"(both endpoints reached: {w.C1.min()<=1105 and w.C3.min()<=1105 and w.C1.max()>=1895 and w.C3.max()>=1895})")

# --- the failsafe ---
mf = mode[(mode.t >= T_HOLD - 1) & (mode.t <= T_HOLD + 8)]
display(mf[['utc','mode_name','ModeNum','Rsn']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]).reset_index(drop=True))
fs_msgs = msgs[(msgs.t >= T_HOLD - 2) & (msgs.t <= T_HOLD + 10)]
for _, r_ in fs_msgs.iterrows():
    print(f"  {r_.utc:%H:%M:%S.%f}"[:-3], r_.Message)
cleared = fs_msgs[fs_msgs.Message.str.contains('Failsafe Cleared', na=False)]
if len(cleared):
    print(f"failsafe duration: {cleared.t.iloc[0] - fs_msgs.t.iloc[0]:.1f} s")
print(f"modes between arrival and end of log: "
      f"{[mode.mode_name[i] for i in mode[(mode.t>=B1)].index]}  (no disarm anywhere)")

# --- the coast: upper bound only ---
co = pos[(pos.t >= 3475) & (pos.t <= T_END)]
dsp = float(np.hypot(co.E.iloc[-1]-co.E.iloc[0], co.N.iloc[-1]-co.N.iloc[0]))
_dt = float(co.t.iloc[-1] - co.t.iloc[0])
print(f"\\ntail window 17:24:35 -> end of log: {_dt:.1f} s, {dsp:.2f} m displacement -> "
      f"{100*dsp/_dt:.1f} cm/s  (UPPER bound - and by section 6 the hull was being handled)")
print(f"pack at end of log: {b_.Volt.iloc[-1]:.2f} V, current {b_.Curr.iloc[-1]:.2f} A, "
      f"armed = True  -> the pack was switched off, not the vehicle disarmed (E3/C4)")"""))

cells.append(md("""### Reading this output

| Event | Time | `t` | Reading |
|---|---|---|---|
| `SMART_RTL` → `MANUAL` | 17:23:25.3 | 3421.98 | handover **61.3 s** after arrival, no disarm first |
| manual burst | → 17:24:11.3 | 46.0 s | both endpoints reached: 1100/1100 and 1900/1900 µs (**E2**) |
| RC demand already neutral | 17:23:53.3 | — | 18 s of zero demand before the failsafe |
| **`Radio Failsafe`** → `HOLD` | 17:24:11.3 | 3467.96 | `ModeNum 4`, `Rsn 25`, `FS_ACTION = 2` (**C6**) |
| failsafe cleared | 17:24:16.3 | +5.0 s | clean, no mode thrash, no re-arm, no disarm |
| tail window | 42.2 s | 3475 → 3517.18 | 2.05 m ⇒ 4.9 cm/s — an **upper bound**, not a current |
| end of log | 17:25:00.2 | 3517.18 | back in `HOLD`, **armed**, pack switched off (**E3/C4**) |

**E3/C4 — the missing disarm is the cheapest fix on the list.** After SmartRTL, after the handover,
after the failsafe, the vehicle was still armed; the session ended by pulling the pack, which dropped
21.76 → 16.33 V in two samples. On a 2.6 kg hull in a reservoir this is benign. As a *procedure* it is
the same defect the campaign has recorded four times now, and it is the one item on the action plan
whose fix is a line in a checklist rather than a flight.

**C6 — and what this run adds.** The failsafe itself is a known event (`FS_ACTION = 2` → hold,
`Rsn 25`). The new information is the **recovery**: it cleared in **5.0 s** with the vehicle staying
in `HOLD` — no thrash between modes, no re-arm. That makes C6 a **link-nuisance** finding rather
than a safety one *provided* the vehicle is not holding a mission in `AUTO` when it happens, which is
exactly why action 7 (make the mission self-terminating) and action 3 (add the disarm) belong
together.

**The 4.9 cm/s is not a current measurement and must not be used as one.** §6 shows the attitude
*stepping* through plateaus whose quiet stretches hold to σ ≈ 0.02° in this window — a board being handled, not a hull drifting
— and the position wanders 3.2 m × 2.7 m while the pack dies. The hull had also been under manual
power 25 s earlier, and `GPS.Spd` reads 0.13–0.15 m/s at rest while the EKF reads ≈ 0.00. Use the campaign's session value — **0.0092 m/s toward 280°**, five windows over
525 s from `USV-20261226-02` §6 — and note the *station-keeping* observation instead: with SmartRTL
complete the autopilot held position with a standing 1535/1539 µs, which is the set made visible.
"""))

cells.append(md("## 9. Summary table for the report"))

cells.append(md("""**What is studied and why.** Everything above, condensed into the rows that go into the report's
executive summary and metadata, plus the two rows no other section produces: **the retrace fidelity**
(§5) and **the status of C3** (§7).

**What to look for.** The table is designed so that a reader who trusts *only* this cell reaches the
report's verdict. If it ever stops doing that, the notebook and the report have drifted apart.

**The shape of the verdict.** Part A is competent navigation on a badly-scaled plan, but not in the
way version 1.0 of the report thought: every control channel is healthy, the ×1.14 path/plan ratio is
turning geometry (the ×1.37 was 19 % position noise), and the accept radius never fires (E1, withdrawn). Part B is the best result of the
campaign (**0.29 m** retrace). The defects are elsewhere — a heading reference worth ~17° of bias
(C8/C1), a speed command that undershoots by a fifth (E5), a plan that cannot recover the vehicle
(E4), a cap that does not cap (E2), and no disarm ever (E3/C4). **Nothing in this run is a vehicle
capability problem. Every defect is configuration or procedure.**
"""))

cells.append(code("""summary = pd.DataFrame({'Metric': [
    'Part A — AUTO block',
    'Part B — SMART_RTL',
    'Gap Mission Complete -> SMART_RTL',
    'Armed for this run?',
    'Plan: items / return item / planned path',
    'Path flown A / path/plan ratio',
    'Retrace B / ratio of outbound',
    'Retrace deviation from outbound (mean / median / max)',
    'Termination: vs home slot / vs arming point',
    'Final distance to last waypoint',
    'Cross-track error RMS / max',
    'Heading vs course A: mean / sd / beyond +-20 deg',
    'Heading vs course B: mean / sd / beyond +-20 deg',
    'Speed commanded / EKF / GPS (part A)',
    'Differential thrust C1 - C3: A / B',
    'C2 law (8 legs / sample-level)',
    'C3 current sensor',
    'Manual output vs MOT_THR_MAX = 50 %',
    'Pack voltage part A, energy',
    'GNSS sats / HDOP / fix',
    'Disarm / failsafes',
    'Attitude offset (roll / pitch, part A)'],
  'Value': [
    f'{A1-A0:.1f} s, 4 waypoints, "Mission Complete"',
    f'{B1-B0:.1f} s, {pb:.2f} m, ends in SMART_RTL',
    f'{B0-A1:.1f} s (GCS mode change, Rsn 2)',
    'yes - armed 17:14:47.0, own arming (block #3)',
    f'5 uploaded, MIS_TOTAL 4 / NONE / {sum(planned):.2f} m',
    f'{dop_a:.2f} m ({dop_a/sum(planned):.2f}x Doppler; {pa:.2f} raw)',
    f'{dop_b:.2f} m ({dop_b/dop_a:.2f}x of outbound, Doppler)',
    f'{dev.mean():.2f} / {np.median(dev):.2f} / {dev.max():.2f} m',
    f'{dist_m(PLAN[0], dest_pos):.2f} / {dist_m(arm_pos, dest_pos):.2f} m (SRTL_ACCURACY 2 m)',
    f"{ntun[(ntun.t>=A0)&(ntun.t<=A1)].WpDist.min():.3f} m (WP_RADIUS 3.0 m)",
    f'{np.sqrt((n.XTrack**2).mean()):.3f} / {n.XTrack.abs().max():.3f} m',
    'see section 6',
    'see section 6',
    f'{t_a.DesSpeed.mean():.3f} / {t_a.Speed.mean():.3f} / {g_a.Spd.mean():.3f} m/s (-19 %, E5)',
    f'{(r_a.C1-r_a.C3).mean():+.1f} / {(r_b.C1-r_b.C3).mean():+.1f} us',
    f'{slope:.2f} us/% (R2 {r2:.4f}) / {s2:.2f} us/% (R2 {r2s:.4f})',
    f'CLOSED - {peaks["1100/1100 astern"][2]:.3f}/{peaks["1900/1900 ahead"][2]:.3f} ohm, same chain',
    'reached 1100/1900 us -> cap NOT applied in MANUAL (E2)',
    f'{b_[(b_.t>=A0)&(b_.t<=A1)].Volt.iloc[0]:.2f} -> '
    f'{b_[(b_.t>=A0)&(b_.t<=A1)].Volt.iloc[-1]:.2f} V, '
    f'{b_[(b_.t>=A0)&(b_.t<=A1)].EnrgTot.iloc[-1]-b_[(b_.t>=A0)&(b_.t<=A1)].EnrgTot.iloc[0]:.3f} Wh',
    f'{g_a.NSats.mean():.1f} / {g_a.HDop.max():.2f} / status 4 (DGPS, no RTK)',
    'NEVER disarmed (E3/C4); radio failsafe 17:24:11.3 -> HOLD, cleared 5.0 s (C6)',
    f'{att[(att.t>=A0)&(att.t<=A1)].Roll.median():+.2f} / '
    f'{att[(att.t>=A0)&(att.t<=A1)].Pitch.median():+.2f} deg (C8, sd 0.09)']})
display(summary.set_index('Metric'))

print('Report mapping:  Sec 3 timeline <- this table;  Sec 4 GNC <- E1, E5, C1;')
print('                 Sec 5 SmartRTL <- section 5 (0.29 m);  Sec 6 heading <- section 6;')
print('                 Sec 7 power <- C2 law, C3 CLOSED, E2;  Sec 8 anomalies <- E1-E5, C1-C8.')
print('                 Verdict: USV-20261226-03, PASS on both parts; defects are config/procedure.')"""))

cells.append(md("""### Reading this output — hand-off to the report

| Report section | Fed by | Headline |
|---|---|---|
| §1 metadata | §0, §2 | 5 items all waypoints, 29.51 m planned, `WP_RADIUS = 3 m`, no return item |
| §3 timeline | §2 | `AUTO` 17:15:14.0 → 4 waypoints → complete 17:18:32.6 → `SMART_RTL` 17:18:42.6 → dest 17:22:23.9 |
| §4 GNC (part A) | §3, §4 | path **×1.14** Doppler (×1.37 = 19 % noise, **E1** withdrawn) · CTE RMS **0.210 m** · speed **−19 %** (**E5**) |
| §5 SmartRTL (part B) | §5 | retrace **0.29 m** mean / **1.83 m** max · ×1.02 length (Doppler) · **0.33 m** from arming point |
| §6 heading (C1) | §6 | sd **20.6°** (A) / 26.6° (B) · sign flips · C8 constant +11.65° ± 0.09° |
| §7 power | §7 | **C3 CLOSED** (0.170/0.174 Ω) · **C2 law** 8.05 µs/%, R² 0.99996 · **E2** cap not applied |
| §8 anomalies | §4–§8 | E1–E5 new; C1, C2, C4, C6, C7, C8 carried; **C3 closed** |
| §9 conclusion | all | both parts pass; every defect is configuration or procedure |

**The four sentences the report can defend from this notebook:**

1. **Part A** flew four waypoints in order on a 29.51 m plan with **0.210 m** RMS cross-track and a
   **0.133 m** final approach; the ×1.37 path ratio is `WP_RADIUS = 3 m` on 6–9 m legs (**E1**), not a
   tracking failure, and the cleanest leg ran at **0.086 m** RMS.
2. **Part B** retraced 42.10 m of its own outbound to a mean deviation of **0.29 m** (max 1.83 m at a
   130° corner) and stopped **0.33 m** from the arming point — a closed-loop test of position
   estimate, path memory, path following and termination at once.
3. **C3 is closed** — the current sensor is correct (0.170/0.174 Ω from two independent full-scale
   peaks) — and **C2 is a law**, 8.05 µs per % of throttle with **R² 0.99996** and no zero-throttle
   offset, because the asymmetry is a yaw moment proportional to thrust.
4. **The defects are all configuration or procedure:** `WP_RADIUS` sized for a longer mission (E1), a
   speed command 19 % high (E5), no recovery item in the plan (E4), `MOT_THR_MAX` not bounding manual
   output (E2), no disarm ever (E3/C4), and a heading reference biased by the tilted Pixhawk mount
   (C8 → C1).

**What would change the verdict.** Nothing in the vehicles' favour is needed — both parts passed.
What is needed is one parameter (`WP_RADIUS`), one mechanical fix (square the Pixhawk on tight straps),
one calibration (compass-mot), one bench check (`MOT_THR_MAX` in `MANUAL`), one checklist line
(disarm), and one plan edit (`MIS_DONE_BEHAVE = 2` or an RTL item) — then a **longer SmartRTL**
(≥ 100 m, ≥ 6 corners) to test the 300-point path buffer near its limit.

---
**Back to the report →** [`../reports/2026-12-26_1714_USV_smartrtl_report.md`](../reports/2026-12-26_1714_USV_smartrtl_report.md)
(`USV-20261226-03`) — every figure in this notebook is reproduced there as Figures 1–5 with the
measurements stated in engineering units and the anomalies numbered (E1–E5, C1–C8).
"""))

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata['kernelspec'] = {'display_name': 'Python 3 (argus_v1 .venv)', 'language': 'python',
                             'name': 'python3'}
nb.metadata['language_info'] = {'name': 'python', 'version': '3.12'}

out = P.NOTEBOOKS / '2026-12-26_1714.ipynb'
nbk.build_and_execute(nb, out, P.ROOT)      # ids estáveis, kernel do .venv, sem timings
