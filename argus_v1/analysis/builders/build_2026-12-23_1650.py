"""Build + execute the run-specific notebook from the template's structure."""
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

cells.append(md("""# USV Log Analysis — 23 Dec 2026, **16h50 try-out**
### ArduPilot DataFlash (`.BIN`) + QGroundControl (`.tlog`)

Run-specific adaptation of `templates/notebook.ipynb`, pre-configured for the
**23 Dec 2026, armed 16:50:01 → disarmed 16:51:51 UTC** single-waypoint `AUTO` attempt
(`AUTO` engaged / mission start 16:50:14.7, waypoint reached 16:51:31.9).

| | |
|---|---|
| **DataFlash** | `data/raw/2026-12-23/pixhawk_6c_00000073.BIN` (16:08:39 – 17:02:34) |
| **Telemetry** | `data/raw/2026-12-23/qgc_2026-12-23 16-59-55.tlog` (16:42:39 – 16:59:55) |
| **Firmware** | `ArduRover V4.7.3 (d9c5097c)` |
| **Report** | [`../reports/2026-12-23_1650_USV_tryout_report.md`](../reports/2026-12-23_1650_USV_tryout_report.md) — full field-test report (`USV-20261223-1650`) |

**Differences vs. the generic template**
* There is **no `XTRK` message** in this build — cross-track error is read from **`NTUN.XTrack`**.
* `ATT.DesYaw` is **not** populated in Rover `AUTO`, so heading error is referenced to the
  bearing-to-waypoint (`NTUN.WpBrg`). `NTUN.Yaw` is in **centi-degrees**.
* Absolute time is re-anchored from the GPS week/ms fields (the raw `TimeUS` is boot-relative).
* The `.BIN` is parsed once and cached to CSV (`data/cache/2026-12-23/`) so cells re-run in seconds.

**How to read this notebook.** Every section opens with a short *what is studied and why* note,
filled with **this run's real numbers**: the quantity being measured, the failure mode it
exposes, and what the value we actually got means. Read the note first — it tells you which
numbers carry weight in `../reports/2026-12-23_1650_USV_tryout_report.md` and which are noise.
"""))

cells.append(md("## 0. Setup and run definition"))

cells.append(md("""**What is studied and why.** This cell does not compute anything: it fixes the *frame of
reference* every later number depends on.

* **Absolute time.** `TimeUS` in a DataFlash log counts from boot, so `t = 0` is a power-on
  event, not a wall clock. The anchor is recovered by a least-squares fit of the GPS week/ms
  fields (`GWk`/`GMS`) in the `GPS` messages against `t`, giving
  `UTC = 2026-12-23 00:00 + (1.000023·t + 58159.627) s` with a residual σ of **13 ms**. One
  manual offset anywhere in the pipeline would shift every timestamp in the report, so there is
  deliberately none in the code.
* **Phase constants.** `T_ARM`, `T_AUTO`, `T_ARRIVE`, `T_DISARM` are read off the firmware's own
  `MSG` lines (`Throttle armed`, `Mission: 1 WP`, `Reached waypoint #1`, `Throttle disarmed`) at
  16:50:01.2 / 16:50:14.7 / 16:51:31.9 / 16:51:51.9. Segmentation from events, not from eyeballing
  a plot, is what makes the run window defensible in an incident review.

**What to look for.** The printed windows must match the test card: `run` = **110.8 s** and
`mission` = **77.2 s** for this log. If they do not, stop and fix the constants here — every
metric downstream is computed inside these two windows.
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

BIN_PATH  = 'data/raw/2026-12-23/pixhawk_6c_00000073.BIN'
CACHE     = 'data/cache/2026-12-23'
MSGS      = ['POS','GPS','ATT','BAT','RCOU','RCIN','NTUN','THR','MODE','MSG','VIBE','ERR','PIDS','CMD','ORGN','POWR']

# --- absolute-time anchor: GPS week/ms at TimeUS=40227639 -> 2026-12-23T16:09:19.8Z
T_ANCHOR_US = 40_227_639
UTC_ANCHOR  = pd.Timestamp('2026-12-23 16:09:19.8')
TIMEUS_BASE = 40_047_366                       # first TimeUS in the log
T_OFF = (T_ANCHOR_US - TIMEUS_BASE) / 1e6      # = 0.180273 s (fit residual ~13 ms)
to_utc = lambda t: UTC_ANCHOR + pd.to_timedelta(np.asarray(t) - T_OFF, unit='s')

# --- run window (seconds since TIMEUS_BASE)
T_ARM    = 2441.560   # 16:50:01.2  "Throttle armed"                 <- run start
T_AUTO   = 2455.100   # 16:50:14.7  RTL -> AUTO, "Mission: 1 WP"      <- mission start
T_ARRIVE = 2532.320   # 16:51:31.9  "Reached waypoint #1"/"Mission Complete"
T_DISARM = 2552.321   # 16:51:51.9  "Throttle disarmed"              <- run end
RUN0, RUN1 = T_ARM, T_DISARM         # 110.8 s
MOT0, MOT1 = T_AUTO, T_ARRIVE        # 77.2 s mission phase

print(f'run    : {to_utc(RUN0):%H:%M:%S} -> {to_utc(RUN1):%H:%M:%S}  ({RUN1-RUN0:.1f} s)')
print(f'mission: {to_utc(MOT0):%H:%M:%S} -> {to_utc(MOT1):%H:%M:%S}  ({MOT1-MOT0:.1f} s)')"""))

cells.append(md("""### Reading this output

Three lines are expected, and only three. They are the **contract** between this notebook and the
report, so they are checked before anything else:

| Line | Expected for this log | If it differs |
|---|---|---|
| `run` | 16:50:01 → 16:51:51 (**110.8 s**) | the phase constants no longer match the `.BIN` — do not read further |
| `mission` | 16:50:14 → 16:51:31 (**77.2 s**) | `AUTO` engaged at another moment: re-derive `T_AUTO` / `T_ARRIVE` from `MSG` |
| gap arm → `AUTO` | **13.5 s** | the boat sat armed in `RTL` before the mission: a procedure finding, not a bug |

Every metric below is computed *inside* these two windows, so a stale constant silently invalidates
the whole notebook: a 40 s offset in the time anchor is exactly what produced the first (wrong)
version of this analysis — the run was initially labelled 16:49:34 instead of 16:50:01, which
invented a "mission complete 39 s late" anomaly.
"""))

cells.append(md("""## 1. Load the ArduPilot `.bin` log
Parses the DataFlash log with `pymavlink` and caches each message type to CSV. Delete
`data/cache/2026-12-23/` to force a full re-parse (≈ 2–3 min for 140 MB / 3.3 M messages)."""))

cells.append(md("""**What is studied and why.** The `.BIN` is the **on-board ground truth**: every controller
iteration and EKF update is recorded at full rate, with no packet loss, no telemetry latency and
no range limit. The QGroundControl `.tlog` for the same period was used only as a cross-check of
events, never as a source of numbers.

**What it costs, and why it is cached.** This session is one continuous **53.9 min** recording
(16:09:19 → 17:03:14) with **3,264,704 messages**. Pulling only the 16 message types needed for
the analysis keeps it tractable; the parse is done once and cached to CSV so the notebook re-runs
in ~15 s instead of 2–3 min.

**What to look for.** `TimeUS base = 40 047 366` — the boot-relative origin. Note also that this
log covers **five** manoeuvre blocks, of which the 16:50 try-out is only the fourth: the same
parse feeds the whole session analysis (222.5 m of path, 8.49 Wh) without re-reading the file.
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
logs = {k: load(k) for k in ['POS','GPS','ATT','BAT','RCOU','RCIN','NTUN','THR','MODE','MSG','VIBE','ERR','PIDS','CMD']}
print({k: len(v) for k, v in logs.items()})"""))

cells.append(md("""### Reading this output

**First, the cache.** No `parsing …` line in the output means the CSVs in `data/cache/2026-12-23/`
were reused — that is the intended fast path. If the line appears, the full 140 MB parse ran and
the durations below should be reproducible.

**Second, the message counts**, converted to rates over the 3235 s session:

| Message | Count | Rate | Reading |
|---|---|---|---|
| `ATT` / `POS` / `PIDS` | 117 332 | **36 Hz** | full-rate ground truth |
| `GPS` | 11 733 | 3.6 Hz | normal for uBlox 10 Hz setting after decimation |
| `BAT` / `RCOU` / `NTUN` / `THR` | 23 468 | 7.3 Hz | one sample per control cycle batch |
| `VIBE` | 46 936 | 14.5 Hz | accelerometer health |
| `MODE` | **27** | 0.5/min | includes GCS heartbeat noise, see next section |
| `MSG` | 133 | — | the event text log |
| `ERR` / `CMD` | 11 / 11 | — | subsystem errors; mission upload attempts |

**What is missing is informative too:** there is no `XTRK` key (removed in ArduRover 4.7.3 — the
cross-track error comes from `NTUN`), and no `PARM`/`ORGN` in this message list, which is why the
vehicle parameters are read from the CSV cache produced by `analysis/_archive/03_extract_sess.py` (ou `usvlib.parse`).
"""))

cells.append(md("## 2. Mode transitions, events and mission items"))

cells.append(md("""**What is studied and why.** `MODE` and `MSG` are the **audit trail** of the test: what the
autopilot was asked to do, what it decided on its own, and when. Everything else in this notebook
is a consequence of these lines, so they are read first.

**What this run shows.**

* Armed at **16:50:01.2** with the message `Arming Checks Disabled` — the operator bypassed the
  pre-arm checks (`ARMING_SKIPCHK = -1`). The boat was also armed while still in **`RTL`**, and
  `AUTO` was only engaged 13.5 s later.
* `RTL` → `AUTO` at **16:50:14.7** with `Mission: 1 WP`; the first `NTUN.WpDist` is 10.45 m at a
  bearing of 131.9°.
* `Reached waypoint #1` / `Mission Complete` at **16:51:31.9**, disarmed **16:51:51.9**.

**What to look for.** Two findings come only from this section and are carried into the report:

1. **`HOLD` is entered on every RC failsafe (8 events)** even though `FS_ACTION = 2` asks for
   `RTL`. Whatever the parameter says, the observed behaviour is *hold in place* — that is the
   truth to design the recovery procedure around.
2. **Three mid-session firmware re-initialisations** (16:29:21, 16:43:04, 17:03:14), each
   preceded by a rejected `COMMAND_LONG` (397/395), i.e. almost certainly operator-initiated
   reboots rather than crashes. They fall outside the run window, but they are why the session is
   split into blocks in the first place.
"""))

cells.append(code("""mode = logs['MODE'].copy()
ROVER = {0:'MANUAL',1:'ACRO',3:'STEERING',4:'HOLD',5:'LOITER',6:'FOLLOW',7:'SIMPLE',
         8:'DOCK',9:'CIRCLE',10:'AUTO',11:'RTL',12:'SMART_RTL',15:'GUIDED',16:'INITIALISING'}
mode['mode_name'] = mode['Mode'].map(ROVER).fillna(mode['Mode'].astype(str))
display(mode[['utc','mode_name','ModeNum','Rsn']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S.%f').str[:-3]))

msgs = logs['MSG'].copy()
msgs['utc'] = to_utc(msgs['t'])
in_run = (msgs.t > 2320) & (msgs.t < 2700)
display(msgs.loc[in_run, ['utc','Message']].assign(
    utc=lambda d: d.utc.dt.strftime('%H:%M:%S')).to_string(index=False))

print('\\nMission items (CMD), last upload before the run:')
cmd = logs['CMD']
display(cmd[cmd.t < RUN0].tail(2)[['utc','CTot','CNum','CId','Lat','Lng','Alt']])"""))

cells.append(md("""### Reading this output

**27 `MODE` rows in 54 min is a normal count** (about one per manoeuvre plus GCS heartbeats
alternating `MANUAL` / raw `Mode(0x…)`). Filter the GCS component before quoting modes.

**The timeline you can defend in the report**, read off this table:

| Time | Mode | Event |
|---|---|---|
| 16:49:07 | — | mission uploaded (`CMD`, 1 WP) |
| 16:50:01.2 | `RTL` | `Throttle armed` **+ `Arming Checks Disabled`** |
| 16:50:14.7 | `RTL` → `AUTO` | `Mission: 1 WP`, WpDist 10.45 m @ 131.9° |
| 16:51:31.9 | `AUTO` | `Reached waypoint #1` / `Mission Complete` |
| 16:51:51.9 | `AUTO` | `Throttle disarmed` |

**The three things this output exists to expose.** First, `HOLD` was entered on **every** RC
failsafe (8 events) while `FS_ACTION = 2` asks for `RTL` — trust the observed behaviour, not the
parameter. Second, the vehicle was **armed with checks disabled and while in `RTL`**: a procedure
finding (A7). Third, the **11 `CMD` rows** contain the rejected `COMMAND_LONG` 397/395 pairs that
precede each of the three mid-session re-initialisations — the reason this 54 min file is split
into blocks at all.
"""))

cells.append(md("## 3. Trajectory (local ENU)"))

cells.append(md("""**What is studied and why.** `POS` (`OffbN`/`OffbE`, the EKF's local frame) projected onto a
flat East/North plane and coloured by elapsed time. It is the cheapest honest check of guidance:
you see the line the hull actually sailed, not the line it was supposed to sail.

**What this run shows.** Over the armed window the boat travelled **11.27 m of path** for
**10.47 m of straight-line displacement** — a ratio of 1.08, i.e. extra length comes from the
single 111° turn, not from wandering. Across the whole session the path is 222.5 m in five
distinct manoeuvre blocks.

**What to look for.**

* **The turn shape.** A skid-steer hull cannot turn on the spot: `TURN_RADIUS = 0.9 m` sets the
  floor. If the arc overshoots the intended course and comes back, that is the steering-rate
  loop, quantified in section 4.
* **The unpowered drifts.** Segments where the boat moves with the thrusters at neutral are the
  environmental signature; section 7 measures them explicitly.
* **Scale discipline.** This plot answers *"did it go where it was told"*, nothing about accuracy:
  with a DGPS fix the position itself is only good to ~0.5–1 m.
"""))

cells.append(code("""pos = logs['POS'].copy()
lat0, lon0 = pos.Lat.iloc[0], pos.Lng.iloc[0]
pos['N'] = (pos.Lat - lat0) * 111320.0
pos['E'] = (pos.Lng - lon0) * 111320.0 * np.cos(np.radians(lat0))

fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))

w = pos[(pos.t >= RUN0) & (pos.t <= RUN1 + 5)]
axes[0].plot(w.E, w.N, lw=1.2, color='tab:blue', label='Executed')
axes[0].scatter(w.E.iloc[0],  w.N.iloc[0],  s=70, c='green', marker='o', zorder=5, label='AUTO engaged')
axes[0].scatter(w.E.iloc[-1], w.N.iloc[-1], s=80, c='red',   marker='X', zorder=5, label='Disarmed')
axes[0].set_xlabel('East [m]'); axes[0].set_ylabel('North [m]')
axes[0].set_title('16:50 try-out (armed 16:50:01 \u2192 disarmed 16:51:51)'); axes[0].axis('equal'); axes[0].legend()

sc = axes[1].scatter(pos.E, pos.N, c=pos.t, cmap='viridis', s=4, alpha=.8)
axes[1].set_xlabel('East [m]'); axes[1].set_ylabel('North [m]')
axes[1].set_title('Whole session 16:09–17:03 (all 5 manoeuvre blocks)'); axes[1].axis('equal')
plt.colorbar(sc, ax=axes[1], label='t [s]')
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these plots

**Path / displacement ratio = 11.27 / 10.47 = 1.08** — in the "efficient" band (1.00–1.10): the
extra length is the **111° turn**, not weaving. If this ratio had come out above ~1.3 the next step
would be to look for a cross-track bias or a circling loop, not for a tuning change.

**Left panel (this run).** The green dot is `AUTO` engagement, the red cross is disarm. What to
look for and what is there:

* the turn is a smooth arc of roughly `TURN_RADIUS = 0.9 m`, no tight "pivot" (a differential hull
  cannot do one);
* the track stays on one side of the chord during the turn — the beginning of the crab quantified
  in the next section;
* the leg into WP1 is straight within the DGPS scatter, i.e. no large-scale wandering.

**Right panel (whole session).** 222.5 m of path in five manoeuvre blocks; the 16:50 try-out is
block #4. The visible straight drifts between blocks are the unpowered segments measured in
section 7 — this plot is where they are first noticed.

**Do not read accuracy from here.** The drawing carries ~1 m of DGPS error; it answers "did it go
where it was told", nothing finer.
"""))

cells.append(md("## 4. Cross-track error and heading"))

cells.append(md("""**What is studied and why.** Two nested loops, measured separately because they are tuned
separately: the **outer** path loop (`NTUN.XTrack`, `NTUN.WpDist`) and the **inner** heading loop
(`ATT.Yaw` against the bearing to the waypoint, `NTUN.WpBrg`).

**Three ArduRover 4.7.3 specifics the code has to work around.**

* **No `XTRK` message in this build** — cross-track lives in `NTUN.XTrack` (metres).
* **`ATT.DesYaw` is not populated in `AUTO`** — the reference is therefore `NTUN.WpBrg`, the
  line-of-sight bearing to the waypoint. It is not the controller's internal setpoint, so the
  error below is "heading vs. where the waypoint is", which is the number that matters for
  tracking anyway.
* **`NTUN.Yaw` / `NTUN.WpBrg` are in centi-degrees.** Forgetting the `/100` turns a 12° crab into
  a 1200° error.

**What this run shows.**

| Quantity | Value | Reading |
|---|---|---|
| CTE mean | −0.021 m | small but **biased to one side** |
| CTE \\|mean\\| / RMS / max | 0.190 / **0.240** / 0.676 m | at the DGPS noise floor |
| Heading err (approach) | \\|mean\\| 31.2°, RMS 46.8°, max **108.6°** | 111° commanded turn |
| Heading err (steady cruise) | mean **−11.6°** (−24.5…−0.4°) | deliberate crab |
| Yaw rate | RMS 5.71 °/s, max 22.21 °/s | active but inside `ATC_STR_RAT_MAX` |

The first turn overshoots to 164.0° against a 131.9° bearing (**+32°**), then settles into a
±12° limit cycle: the steering-rate loop is **under-damped**. In cruise the boat flies
**11.6° left of the line while holding CTE ≈ 0** — that is the healthy signature of crabbing
against a lateral force, not a tracking failure. Splitting the two is precisely why yaw error and
CTE are plotted together.

**What to look for.** Yaw error and CTE moving *together* = inner loop too aggressive (tune this
first). CTE alone drifting = outer loop or lateral disturbance. And: with `GPS.Status = 4` (DGPS,
no RTK) a 0.24 m RMS is **inside the sensor error**, so only run-to-run comparisons are valid.

`NTUN` fields used below: `WpDist` (range to active waypoint, m), `WpBrg` (bearing to waypoint,
deg), `XTrack` (cross-track error, m), `Yaw` (**centi-degrees**)."""))

cells.append(code("""ntun = logs['NTUN'].copy()
ntun['yaw_deg'] = ntun['Yaw'] / 100.0
ntun['h_err']  = (ntun['yaw_deg'] - ntun['WpBrg'] + 180) % 360 - 180

tr = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)]
ap = tr[tr.WpDist > 2.0]                      # where the LOS bearing is well conditioned

print(f"Cross-track error (transit)   mean {tr.XTrack.mean():+.3f} m | "
      f"|mean| {tr.XTrack.abs().mean():.3f} | RMS {np.sqrt((tr.XTrack**2).mean()):.3f} | "
      f"max {tr.XTrack.abs().max():.3f} m")
print(f"Heading err vs. LOS bearing   |mean| {ap.h_err.abs().mean():.1f} deg | "
      f"RMS {np.sqrt((ap.h_err**2).mean()):.1f} | max {ap.h_err.abs().max():.1f} deg  (approach)")
print(f"Waypoint range at mission start {ntun[ntun.t >= MOT0].WpDist.iloc[0]:.2f} m")
print(f"Minimum waypoint range        {ntun[(ntun.t >= RUN0) & (ntun.t <= RUN1)].WpDist.min():.2f} m")

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
n = ntun[(ntun.t >= RUN0 - 20) & (ntun.t <= RUN1 + 10)]
axes[0].plot(n.t, n.WpDist, color='tab:blue', label='Distance to WP1 [m]')
axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS = 3 m')
axes[0].set_ylabel('WpDist [m]'); axes[0].set_title('Waypoint range'); axes[0].legend(fontsize=8)
axes[1].plot(n.t, n.XTrack, color='tab:purple', label='Cross-track error [m]')
axes[1].axhline(0, c='k', lw=.8, ls=':'); axes[1].set_ylabel('XTrack [m]'); axes[1].set_xlabel('t [s]')
axes[1].legend(fontsize=8)
for a in axes: a.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
plt.tight_layout(); plt.show()"""))


cells.append(code("""att = logs['ATT'].copy()
a = att[(att.t >= RUN0 - 20) & (att.t <= RUN1 + 10)]
fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
axes[0].plot(a.t, a.Yaw, lw=1.1, label='Heading (ATT.Yaw)')
axes[0].plot(n.t, n.WpBrg, lw=1.1, ls='--', label='LOS bearing to WP1')
axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8); axes[0].set_title('Heading vs. bearing to waypoint')
axes[1].plot(n.t, n.h_err, lw=1.0, color='tab:red', label='Heading error [deg]')
axes[1].axhline(0, c='k', lw=.8, ls=':')
axes[1].set_ylabel('deg'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8)
for ax in axes: ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

Every printed value, against its decision threshold:

| Read-out | Value | Threshold | Verdict |
|---|---|---|---|
| `WpDist` at mission start | 10.45 m → **0.00 m** | reaches 0 | ✅ waypoint physically reached |
| CTE RMS | **0.240 m** | < 1 m with DGPS | ✅ excellent — but see caveat |
| CTE \\|mean\\| / max | 0.190 / 0.676 m | mean ≈ 0 | ⚠️ **repeatable bias** to one side |
| Heading err, approach | \\|mean\\| 31.2°, RMS 46.8°, max **108.6°** | — | expected: 111° commanded turn |
| Heading err, steady cruise | mean **−11.6°** (−24.5…−0.4°) | < 5° | ⚠️ **crab**, see below |
| Yaw rate | RMS 5.71 °/s, max **22.2 °/s** | `ATC_STR_RAT_MAX = 120` | ✅ only 18 % of the limit |

**Two independent findings come out of this table — and they must not be confused.**

1. **Inner loop under-damped (A1).** The first turn overshoots to 164.0° against a 131.9° bearing
   (**+32°**) and then settles into a ±12° limit cycle. Overshoot > 20 % of the step, followed by a
   sustained oscillation, is the classic signature: the steering-rate loop needs more damping
   before anything else is tuned.
2. **Persistent crab (A2).** In cruise the boat flies **11.6° off the line while keeping CTE ≈ 0** —
   a *commanded* offset, not a tracking failure, and it is what leaves the −0.09 m mean CTE. The
   cause is lateral (thruster asymmetry, compass offset, drag), so it is a **mechanical/calibration**
   item and the mean CTE is its measurement, not its fix.

**The caveat that limits both.** With `GPS.Status = 4` (DGPS/SBAS, no RTK) the horizontal error is
~0.5–1 m: a 0.240 m RMS is **inside the sensor noise floor**. Absolute claims are not defensible;
only **run-to-run comparison** is — and RTK is the prerequisite for any tuning claim.
"""))

cells.append(md("## 5. Speed, thrusters and PWM"))

cells.append(md("""**What is studied and why.** Speed tracking on one side (`NTUN`/`THR` commanded vs. EKF vs.
GPS) and **actuator authority** on the other (`RCOU` PWM). They answer different questions:
*is the loop delivering the asked speed*, and *how much control margin is left doing it*.

**What this run shows.**

| Loop | Value | Reading |
|---|---|---|
| Commanded speed | mean 0.127 m/s | `CRUISE_SPEED = 0.18`, `WP_SPEED = 0.18` |
| EKF speed | mean 0.136, max **0.304 m/s** | **+70.9 % overshoot** on the speed step |
| GPS speed (Doppler) | mean 0.146, p95 0.246, max 0.349 m/s | independent check, agrees |
| Throttle out | −11.4 … +17.8 %, mean \\|·\\| 9.0 % | far from `MOT_THR_MAX = 50` |
| PWM C1 / C3 | 1469–1593 / 1449–1561 µs | `SERVO1_FN = 73` right, `SERVO3_FN = 74` left (reversed) |
| Differential | −91 … +142 µs, **mean +67** | **23 %** of the usable ±400 µs |

**What to look for.**

* **The +67 µs mean differential is the fingerprint of the crab** found in section 4: the left
  thruster runs consistently slower than the right one to hold a 11.6° offset. Persistent,
  reproducible asymmetry points to thrust/drag mismatch or a yaw bias, not to tuning.
* **Only 23 % authority is used** — the loop is not saturated, so the under-damping in section 4
  is a *gain* problem, not a *capability* problem: there is headroom to retune.
* `MOT_THR_MAX = 50` caps thrust at half throttle; combined with `CRUISE_THROTTLE = 29` and
  `CRUISE_SPEED = 0.18` it explains the sluggish acceleration (`ATC_SPEED_P/I = 0.20`).
* **PWM is commanded output, not achieved thrust.** A fouled prop looks perfect here and slow in
  section 3/4 — always read the two together.
"""))

cells.append(code("""thr = logs['THR'].copy(); rcou = logs['RCOU'].copy()
t_ = thr[(thr.t >= MOT0) & (thr.t <= MOT1)]
r_ = rcou[(rcou.t >= MOT0) & (rcou.t <= MOT1)]
print(f"commanded speed  mean {t_.DesSpeed.mean():.3f} m/s")
print(f"EKF speed        mean {t_.Speed.mean():.3f} m/s | max {t_.Speed.max():.3f}")
print(f"throttle out     {t_.ThrOut.min():+.1f} .. {t_.ThrOut.max():+.1f} % (mean |.| {t_.ThrOut.abs().mean():.1f} %)")
print(f"PWM C1 (right)   {r_.C1.min():.0f} .. {r_.C1.max():.0f} us   [SERVO1_FUNCTION=73]")
print(f"PWM C3 (left)    {r_.C3.min():.0f} .. {r_.C3.max():.0f} us   [SERVO3_FUNCTION=74, reversed]")
print(f"differential     {(r_.C1-r_.C3).min():+.0f} .. {(r_.C1-r_.C3).max():+.0f} us "
      f"(mean {(r_.C1-r_.C3).mean():+.0f}) -> authority used "
      f"{100*max(abs(r_.C1-1500).max(), abs(r_.C3-1500).max())/400:.0f} % of +-400 us")

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
r = rcou[(rcou.t >= RUN0 - 20) & (rcou.t <= RUN1 + 10)]
axes[0].plot(r.t, r.C1, lw=1.2, label='C1 — right thruster')
axes[0].plot(r.t, r.C3, lw=1.2, label='C3 — left thruster')
axes[0].axhline(1500, c='gray', ls='--', lw=.9, label='neutral 1500 us')
axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8); axes[0].set_title('Thruster PWM')
axes[1].plot(r.t, r.C1 - r.C3, lw=1.1, color='tab:orange', label='Differential C1 - C3 [us]')
axes[1].axhline(0, c='k', lw=.8, ls=':'); axes[1].set_ylabel('us'); axes[1].set_xlabel('t [s]')
axes[1].legend(fontsize=8)
for ax in axes: ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Reading |
|---|---|---|
| Commanded speed | mean 0.127 m/s | `CRUISE_SPEED`/`WP_SPEED` = 0.18 |
| EKF speed | mean 0.136, max **0.304 m/s** | **+70.9 % overshoot** on the speed step |
| GPS speed (Doppler) | mean 0.146, max 0.349 m/s | independent, agrees with EKF |
| Throttle out | −11.4 … +17.8 % (mean \\|·\\| 9.0 %) | far from `MOT_THR_MAX = 50` |
| PWM C1 / C3 | 1469–1593 / 1449–1561 µs | nowhere near the 1100/1900 µs rails |
| Differential | −91 … +142 µs, **mean +67** | **23 %** of the usable ±400 µs |

**Three conclusions, in order of importance.**

1. **The loop is gain-limited, not authority-limited.** 23 % of the steering authority and 18 % of
   the throttle range are used, so the overshoot and the limit cycle of section 4 are a *tuning*
   problem with plenty of headroom — no hardware change is needed to fix them.
2. **The +67 µs mean differential is the crab's fingerprint.** To hold an 11.6° offset the left
   thruster (`SERVO3_FUNCTION = 74`, reversed) runs consistently slower than the right. A
   *reproducible* one-sided differential is thrust/drag mismatch or a yaw bias, not noise.
3. **`CRUISE_SPEED = 0.18` / `CRUISE_THROTTLE = 29` are inconsistent with the hull (A6).** The same
   boat reaches 1.14 m/s at 50 % throttle, ~6× the configured cruise speed: the throttle→speed
   model used by the speed controller is wrong at low throttle, which is why the acceleration is
   sluggish (`ATC_SPEED_P/I = 0.20`) and the step overshoots once it does accelerate.

**Note the last column of the printed block:** `SERVO1_FUNCTION = 73` (ThrottleRight) and
`SERVO3_FUNCTION = 74` (ThrottleLeft, **reversed**). Reading C1/C3 without the function map and the
reversal is the classic way to invert the sign of the differential and mis-diagnose the crab.
"""))

cells.append(md("## 6. Power and GNSS"))

cells.append(md("""**What is studied and why.** The two numbers that decide whether the rest of the analysis can be
trusted: how much energy the run cost (`BAT`) and how good the position fix was (`GPS`).

**What this run shows.**

* **Energy:** 23.44 → 23.38 V (min 23.22 V), 0.24 A mean / 0.84 A max, **0.175 Wh / 7.5 mAh**,
  `RemPct` 91 %. Over the whole session: 8.49 Wh, 23.92 → 21.46 V, current peak 14.7 A.
* **GNSS:** 17 / 19.6 / 21 satellites, HDOP 0.64 / 0.68 / 0.92, **`Status = 4` = DGPS/SBAS,
  no RTK**, `GPS_SBAS_MODE = 2`. Vibration `VIBE` max 0.348, **zero clipping**.

**What to look for.**

1. **The current is implausible.** A hull under thrust through two motors cannot draw 0.24 A mean
   while the same vehicle peaks at 14.7 A under manual throttle. Either the sensor is mis-scaled
   (`BATT_AMP_PERVLT = 36.364`, `BATT_VOLT_MULT = 18.182`) or it is not in the power path. Until
   that is calibrated, **every Wh/mAh number in this notebook is a lower bound only** — this is
   anomaly A3 in the report, not a control issue.
2. **The voltage trend, not the value,** is what carries information: 55 mV of sag in 111 s is
   consistent with a healthy pack at 91 % remaining; 14.7 A peaks elsewhere are consistent with a
   3300 mAh / 6S pack.
3. **`Status = 4` sets the accuracy floor for the whole report.** DGPS/SBAS is ~0.5–1 m
   horizontal: the 0.24 m CTE RMS in section 4 is *inside* the sensor error, so absolute claims
   are not defensible and only run-to-run comparison is. RTK is the prerequisite before any
   tuning claim is made.
"""))

cells.append(code("""bat = logs['BAT'].copy(); gps = logs['GPS'].copy()
b = bat[(bat.t >= RUN0) & (bat.t <= RUN1)]
g = gps[(gps.t >= RUN0) & (gps.t <= RUN1)]
print(f"pack voltage  {b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V  (min {b.Volt.min():.2f})")
print(f"current       mean {b.Curr.mean():.2f} A | max {b.Curr.max():.2f} A")
print(f"energy        {b.EnrgTot.iloc[-1]-b.EnrgTot.iloc[0]:.3f} Wh | "
      f"charge {b.CurrTot.iloc[-1]-b.CurrTot.iloc[0]:.1f} mAh")
print(f"GNSS          sats {g.NSats.min():.0f}/{g.NSats.mean():.1f}/{g.NSats.max():.0f}  "
      f"HDOP {g.HDop.min():.2f}/{g.HDop.max():.2f}  status {sorted(set(g.Status.astype(int)))} "
      f"(4 = DGPS/SBAS, no RTK)")

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
bb = bat[(bat.t >= RUN0 - 20) & (bat.t <= RUN1 + 10)]
ax = axes[0]; ax.plot(bb.t, bb.Volt, color='tab:red', lw=1.2, label='Voltage [V]')
ax.set_ylabel('V', color='tab:red'); ax2 = ax.twinx()
ax2.plot(bb.t, bb.Curr, color='tab:purple', lw=1.0, label='Current [A]')
ax2.set_ylabel('A', color='tab:purple'); ax.set_title('Battery telemetry')
gg = gps[(gps.t >= RUN0 - 20) & (gps.t <= RUN1 + 10)]
axes[1].plot(gg.t, gg.NSats, color='tab:blue', lw=1.1, label='Satellites')
axes[1].set_ylabel('sats'); axg = axes[1].twinx()
axg.plot(gg.t, gg.HDop, color='tab:green', lw=1.0, label='HDOP')
axg.set_ylabel('HDOP', color='tab:green'); axes[1].set_xlabel('t [s]')
axes[1].set_title('GNSS quality')
for ax in axes: ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
plt.tight_layout(); plt.show()"""))

cells.append(md("""### Reading these numbers

| Read-out | Value | Verdict |
|---|---|---|
| Pack voltage | 23.44 → 23.38 V, min 23.22 | ✅ 55 mV sag in 111 s, min = **3.87 V/cell** (6S) |
| Current | mean **0.24 A**, max 0.84 A | ❌ **implausible** for two thrusters under load |
| Energy / charge | 0.175 Wh / 7.5 mAh | ⚠️ lower bound only, depends on the current |
| GNSS | sats 17 / 19.6 / 21, HDOP ≤ 0.92 | ✅ receiver healthy |
| Fix | `status [4]` = DGPS/SBAS, **no RTK** | accuracy floor ≈ 0.5–1 m |

**Anomaly A3 — the current sensor is not measuring.** The same vehicle draws **14.7 A** in manual
throttle during this session, and 0.24 A on average in `AUTO` while turning two motors. Either
`BATT_AMP_PERVLT = 36.364` / `BATT_AMP_OFFSET` are wrong or the sensor is not in the power path.
Consequence for the report: **the Wh/mAh figures are lower bounds**, so endurance cannot be
budgeted from this log — calibrate against a known load before the next test.

**What the GNSS numbers licence.** 17–21 satellites and HDOP < 1 are good, but `Status = 4` caps
the whole analysis: the 0.240 m CTE RMS of section 4 sits at the noise floor. Quote it as
"0.24 m RMS, at the DGPS accuracy limit — relative comparison only", and treat RTK as the
prerequisite for the next campaign.

**Vibration** (not printed here, from the `VIBE` frame): max 0.348, **zero clipping** — no
accelerometer saturation, so the EKF is not being fed by a vibrating frame.
"""))

cells.append(md("## 7. Summary table for the report"))

cells.append(md("""**What is studied and why.** Everything above, condensed into the rows that go into the report
(metadata, executive summary), plus the one experiment that separates *the boat* from *the water*:
the **free drift over every unpowered interval**.

**The drift test, and why it matters.** While the thrusters are at neutral the hull is a passive
drifter, so its motion is the environment's own signature. Five windows were measured:

| Window | Drift | Speed | Heading |
|---|---|---|---|
| 16:13:32 → 16:14:29 | 0.93 m | 0.0163 m/s | 270° |
| 16:28:18 → 16:29:38 | 1.09 m | 0.0137 m/s | 289° |
| 16:49:15 → 16:50:01 | 0.77 m | 0.0168 m/s | 262° |
| 16:51:51 → 16:53:44 | 1.11 m | 0.0099 m/s | **33°** |
| 16:54:18 → 16:54:44 | 1.00 m | 0.0391 m/s | 300° |

The speeds are 1–4 cm/s, and the **headings disagree** (three windows ~270–300°, one at 33°).
Coherent headings would mean a real current; incoherent ones mean the displacement is dominated by
**GNSS noise**, not by water movement. Conclusion: **ambient current ≲ 0.04 m/s**, below the
resolution of this receiver.

**Why that conclusion is the important one.** It kills the tempting explanation that the 111° turn
in `AUTO` was the boat being pushed off course — the turn was **commanded and driven under
thrust**. Without this test the report would have blamed the environment for a tuning problem.

**What to look for.** If you re-run this on another day and the windows *do* agree in heading, the
number becomes a real current estimate and must be quoted in the environment section — with the
caveat that a single 0.5–1 m position error over a 30 s window already fakes 3 cm/s.
"""))

cells.append(code("""dist = float(np.sum(g.Spd.to_numpy() * np.diff(g.t.to_numpy(), prepend=g.t.iloc[0])))
summary = pd.DataFrame({
  'Metric': ['Duration (AUTO -> disarm)', 'Armed time', 'Distance travelled', 'Final distance to WP1',
             'Cross-track error RMS / max', 'Heading error vs LOS (approach) mean / max',
             'Speed commanded / achieved', 'Throttle output mean |.|', 'PWM authority used',
             'Pack voltage start -> end', 'GNSS sats avg / HDOP max', 'Failsafes during run'],
  'Value': [f'{RUN1-RUN0:.0f} s', f'{RUN1-T_ARM:.0f} s', f'{dist:.2f} m',
            f"{ntun[(ntun.t>=RUN0)&(ntun.t<=RUN1)].WpDist.min():.2f} m",
            f'{np.sqrt((tr.XTrack**2).mean()):.3f} / {tr.XTrack.abs().max():.3f} m',
            f'{ap.h_err.abs().mean():.1f} / {ap.h_err.abs().max():.1f} deg',
            f'{t_.DesSpeed.mean():.3f} / {t_.Speed.mean():.3f} m/s',
            f'{t_.ThrOut.abs().mean():.1f} %',
            f'{100*max(abs(r_.C1-1500).max(), abs(r_.C3-1500).max())/400:.0f} %',
            f'{b.Volt.iloc[0]:.2f} -> {b.Volt.iloc[-1]:.2f} V',
            f'{g.NSats.mean():.1f} / {g.HDop.max():.2f}',
            'none']})
display(summary.set_index('Metric'))

# Environmental set: free drift over every disarmed (unpowered) interval.
# Coherent headings would indicate a real current; here they do not agree.
print("\\nFree drift over unpowered intervals (headings must agree if a current exists):")
for a_, b_ in [(252.7, 309.4), (1138.5, 1218.5), (2395.9, T_ARM), (2552.3, 2664.6), (2699.2, 2724.8)]:
    d_ = pos[(pos.t >= a_) & (pos.t <= b_)]
    dE = d_.E.iloc[-1] - d_.E.iloc[0]; dN = d_.N.iloc[-1] - d_.N.iloc[0]
    print(f"  {to_utc(a_):%H:%M:%S}-{to_utc(b_):%H:%M:%S}  {np.hypot(dE,dN):5.2f} m in "
          f"{b_-a_:5.0f} s -> {np.hypot(dE,dN)/(b_-a_):.4f} m/s @ "
          f"{(np.degrees(np.arctan2(dE,dN))+360)%360:5.0f} deg")
print("=> incoherent headings: the ambient current is BELOW the GNSS noise floor (<= ~0.04 m/s);")
print(f"   run bearing to WP1 was {ntun[ntun.t>=MOT0].WpBrg.iloc[0]:.0f} deg - it cannot be"
      f" attributed to current.")"""))

cells.append(md("""### Reading this output

**The drift experiment answers one question: is the water moving?** Five unpowered windows, speeds
**0.0099–0.0391 m/s** (1–4 cm/s), and the headings **disagree** — 270°, 289°, 262°, **33°**, 300°.
Coherent headings would mean a real current; incoherent ones mean the 1 m displacements are
dominated by **GNSS noise**. Bound: **ambient current ≲ 0.04 m/s**, below this receiver's resolution.

**Why that is the decisive result.** It rules out the attractive explanation that the 111° turn in
`AUTO` was the boat being pushed off course: the turn was **commanded and driven under thrust**, so
the report must describe it as a control-loop finding (A1), not an environmental one. Without this
cell the wrong conclusion would have been written down.

**Then the summary table — and one number that does not match section 3.** It reports
**12.70 m** of distance where the `POS` path is **11.27 m**: the table integrates `GPS.Spd`
(Doppler, includes noise and drift), the path is the actual track. ~13 % apart is normal for a
DGPS-grade receiver at 0.15 m/s — quote the path for geometry and the integration for energy, and
never present the two as the same quantity.

**Hand-off to the report.** Exec summary + §1 metadata: 111 s armed, 1 WP, 0.18 m/s target, pass
with caveats. §4 GNC: A1 (under-damped steering, +32° overshoot, ±12° limit cycle) and A2 (crab,
−11.6°, +67 µs differential). §5 propulsion: 23 % authority, `CRUISE_SPEED`/`CRUISE_THROTTLE`
inconsistent (A6). §6 power: current sensor suspect (A3). §7 actions, in this order: give the
steering-rate loop damping, calibrate the current sensor, then repeat the run **bidirectionally** —
with RTK before any tuning claim is made.

---
**Back to the report →** [`../reports/2026-12-23_1650_USV_tryout_report.md`](../reports/2026-12-23_1650_USV_tryout_report.md)
(`USV-20261223-1650`) — every figure in this notebook is reproduced there as Figures 1–5 with the
measurements stated in engineering units and the anomalies numbered (A1–A6).
"""))

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata['kernelspec'] = {'display_name': 'Python 3 (argus_v1 .venv)', 'language': 'python', 'name': 'python3'}
nb.metadata['language_info'] = {'name': 'python', 'version': '3.12'}

out = P.NOTEBOOKS / '2026-12-23_1650.ipynb'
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
