# Field Test Report — ARGUS USV · Four-Waypoint Mission followed by SmartRTL

**Test ID:** `USV-20261226-03` · **Report version:** 1.2 · **Date of issue:** 2026-12-29

> **Erratum (versions 1.1 and 1.2, 2026-12-29) — corrections, not one result reversed.**
>
> **(a) The ×1.37 was withdrawn; the honest ratio is ×1.14.** `path_len` sums |Δposition| at 50 Hz and
> therefore also sums the position noise: on this slow track (0.17 m/s, 3 mm steps between samples)
> that is worth **+6.57 m, 19 %**. The integral of the GNSS (Doppler) speed, which has no such bias,
> gives **33.75 m against 29.51 m planned ⇒ ×1.14**. What remains is the entry arc through the
> corners, not tracking error — leg 2, the only one without a reversal of heading, gives **×0.99**.
>
> **(b) `WP_RADIUS = 3 m` is not the operative criterion (E1 withdrawn).** In all seven missions of
> the campaign the firmware declares arrival at **0.03–0.21 m** from the point, and the maximum
> overshoot past the waypoint here is **0.09 m**: the 3 m radius is never used, and the action
> "tighten `WP_RADIUS`" has been withdrawn. A configuration inconsistency with no observed effect
> remains.
>
> **(c) Nomenclature.** The radio failsafes produced **`HOLD`** (`ModeNum = 4`), not `LOITER`:
> in the **Rover** enum mode 4 is `HOLD` — `LOITER` is the **Copter** name for mode 5. The conclusion
> (the observed behaviour contradicts `FS_ACTION = 2`) is unchanged.
>
> **(d) Version 1.2 — video column.** The §3 timeline gains a `[mm:ss]` column, anchored on the
> mission start (`00:43` = 17:15:14.0 UTC). No number is recalculated; the column exists to find the
> moment in the footage and is verifiable by anyone watching the video (§1, timebase note).

> Sources: `argus_v1/data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (ArduPilot DataFlash, 206.8 MB,
> 16:26:23 – 17:25:00 UTC) and `argus_v1/data/raw/2026-12-26/qgc_2026-12-26 17-26-02.tlog`
> (QGroundControl telemetry, 16:24:44 – 17:26:02 UTC). This report covers **session block #3** of that
> log — the last flight of the day. Block #1 (16:37, four-waypoint) is `USV-20261226-01` and block #2
> (17:02, survey) is `USV-20261226-02`.
> Figures: `argus_v1/figures/2026-12-26_1714/1…5.png` · Metrics: `argus_v1/metrics/2026-12-26_1714.json`
> (reproducible with `uv run python analysis/metrics.py --run 2026-12-26_1714`).
> Design data (mass, geometry, CoM, thrust limits): `argus-usv-sim` (Onshape CAD → URDF/SDF, Gazebo).
> **Analysis notebook:** [`notebooks/2026-12-26_1714.ipynb`](../notebooks/2026-12-26_1714.ipynb)
> — the executed notebook for this run (41 cells, 5 figures inline, **both parts A and B**): it
> reproduces every number below, from the ten phase constants to the C2 differential law.

---

## 1. Test Metadata

| Field | Value |
| ----- | ----- |
| **Test ID** | `USV-20261226-03` (session block #3; **separate arming** at 17:14:47) |
| **Date** | 2026-12-26 |
| **Time (Start – End)** | **17:14:47 – 17:24:11 UTC** (armed → radio failsafe) — **part A** waypoints **17:15:14.0 – 17:18:32.6** (198.5 s), **part B** SmartRTL **17:18:42.6 – 17:22:23.9** (221.4 s), manual handover 17:23:25.3. The operator's stated windows (17:14–17:18 and 17:18–17:22) match the log to within a few seconds; **the log governs** |
| **Location** | items `41.505160 N 8.162489 W` → `41.505120 N 8.162415 W` → `41.505164 N 8.162325 W` → `41.505216 N 8.162366 W` · home `41.505161 N 8.162564 W` · ≈ **391 m AMSL** — **Barragem da Queimadela, Portugal** (small reservoir; operator, 2026-12-29) |
| **Operator / Team** | *not disclosed by the operator (2026-12-29)* |
| **Software Version / Commit** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · GCS: QGroundControl |
| **Hardware Configuration** | Pixhawk 6C `0033002B 32335105 33353537`; 2× differential thrusters (skid-steer): `SERVO1_FUNCTION=73` (ThrottleRight), `SERVO3_FUNCTION=74` (ThrottleLeft, reversed), PWM 1100–1900 µs / trim 1500 µs, `MOT_PWM_TYPE=0`, `MOT_THR_MAX=50 %`; single u-blox GNSS, **no RTK**; 6S pack (`BATT_CAPACITY=3300 mAh`, `BATT_AMP_PERVLT=36.364`); `COMPASS_PMOT_EN=0`; `SRTL_POINTS=300`, `SRTL_ACCURACY=2 m`, `FS_ACTION=2`, `FS_TIMEOUT=1.5 s`, `MIS_DONE_BEHAVE=1`; **no parameter change vs the earlier blocks** (940 parameters, only calibration/boot counters differ) |
| **Payload / mission type** | **none** — no camera items in this plan (`CAM` library still unconfigured from `USV-20261226-02`, and nothing here asks for it). This is a **navigation + recovery** test |
| **Mass / displacement** | **2.593 kg** (URDF inertial) / **2.600 kg** (SDF) from the Onshape CAD export, **all-up and including the 6S pack and all equipment** (operator, 2026-12-29, "≈ 2.5 kg") ⇒ **≈ 25.5 N** · CoM on the centreline, 27 mm below the float axis |
| **Hull geometry** | Catamaran-type raft on **4 float tubes** (3 longitudinal + 1 transverse at the bow), Ø **90 mm** × **297 mm**; **LOA 0.387 m**, **beam 0.470 m**, height **0.218 m**; **draft ≈ 34 mm** at 2.6 kg · *design values from CAD, not measured on the built hull* |
| **Propulsion** | 2× 3-blade propellers Ø **60 mm** at **x = ±0.089 m**, **y = −0.139 m**; thrust along +Y; **3.0 N** forward / **2.0 N** reverse per thruster ⇒ **6.0 N installed, T/W ≈ 0.235** |
| **Mission** | **5 items uploaded** (17:14:00.2, `Flight plan received`, `MIS_TOTAL = 4`; sequence 0 is the home slot QGroundControl always writes and is **not** a mission item): `NAV_WAYPOINT` × 4 — **all four are plain waypoints, and there is no `NAV_RETURN_TO_LAUNCH` item**. Legs **6.23 / 7.61 / 8.96 / 6.71 m = 29.51 m planned**; closed loop home → item 4 = 17.56 m. `WP_RADIUS = 3 m`, `WP_SPEED = 0.18 m/s`, `TURN_RADIUS = 0.9 m`, `LOIT_RADIUS = 2 m` |
| **Log Files** | `pixhawk_6c_00000074.BIN` (206.8 MB, 16:26:23 – 17:25:00) · `qgc_2026-12-26 17-26-02.tlog` (16:24:44 – 17:26:02) |
| **Analysis notebook** | [`notebooks/2026-12-26_1714.ipynb`](../notebooks/2026-12-26_1714.ipynb) — executes top-to-bottom, 41 cells, 5 figures, parts A + B |
| **Video (YouTube)** | **“Autonomous USV – 4-Waypoint Mission with SmartRTL \| Open Water Test”** — <https://www.youtube.com/watch?v=8AZxJsH2ujw> |
| **Photos / other media** | none found in the workspace |

### Video evidence

> 🎥 **Run filmed and published on YouTube.**
> **“Autonomous USV – 4-Waypoint Mission with SmartRTL | Open Water Test”** — <https://www.youtube.com/watch?v=8AZxJsH2ujw>
>
> The video is the qualitative record of the **first deliberate two-part flight**: a four-waypoint
> mission that the plan itself does **not** terminate, followed by an operator-initiated **SmartRTL**
> recovery. It corroborates the timeline in §3 (AUTO 17:15:14.0, waypoints 17:16:11 / 17:16:55 /
> 17:17:46 / 17:18:33, SmartRTL 17:18:42.6, arrival 17:22:23.9) and it is the only record of the one
> thing the log cannot explain: **why the operator took manual control 61 s after SmartRTL finished**
> (§5.4). Watch for the return track folding back over the outbound track — §5.2 measures that fold at
> **0.29 m**.
>
> *The claims in the title are the author's description, not measurements:* "4-waypoint" is correct
> (`MIS_TOTAL = 4`); "SmartRTL" is correct and is measured in §5; "open water" is the author's
> description of the same reservoir basin used all day (§1, `POS`). Quantitative statements come from
> the `.BIN`/`.tlog`, never from the video.
>
> **Timebase (added 2026-12-29, v1.2).** Anchored on the mission start identified by the author:
> **`00:43` = `17:15:14.0` UTC** (`AUTO` engaged). Hence **`00:00` (video) = `17:14:31.0` UTC**,
> `UTC = video + 17 min 14.5 s`, and the video column of §3 follows from it. Portugal is on
> **WET = UTC+0** in December; the anchor is read by eye, so the column is good to about **±2 s**.
> The ~37 s of footage before the anchor carry the plan upload (17:14:00), the arming that flies both
> parts (17:14:47, at `[00:16]`) and the operator's positioning in `MANUAL`.
>
> *Cross-check available to anyone watching:* the anchor predicts the SmartRTL command at
> **`[04:12]`** and the arrival at **`[07:53]`**. If those two land where the report says, the
> footage is uncut and the column is reliable over the whole 10 min; the column therefore does not
> rest on the single anchor alone.
>
> *Video description: none published (author confirmed, 2026-12-29). See Appendix B.*

### Environmental Conditions

| Item | Observation | Source |
| ---- | ----------- | ------ |
| **Water body** | Small reservoir (**Barragem da Queimadela**, PT); the two parts together stay inside **≈ 21 m × 12 m** (E-W × N-S) | `POS` |
| **Water state / Waves** | **Calm.** Roll σ **0.09°**, pitch σ **0.08°** during part A — *about a constant +11.66° / −2.16° offset from the tilted Pixhawk mount, anomaly C8 of `USV-20261226-01`* | `ATT` |
| **Ambient set / current** | **≈ 0.9 cm/s toward ≈ 280° (WNW)** — session estimate (5 unpowered windows, 525 s) from `USV-20261226-02` §6; this block adds no usable window (its only unpowered coast is 42 s and still carries residual momentum, §7.4) | `POS` |
| **Set / drift seen while station-keeping** | With SmartRTL complete, the autopilot held the boat within **1.02 m for 61 s** using 1535/1539 µs — i.e. a small standing thrust against the set | `POS`, `RCOU` |
| **Light** | **After sunset.** Sunset at the site is **17:08:35 UTC** (NOAA algorithm) and civil twilight ends ≈ **17:40**, so the entire flight (17:15–17:22) was flown in **civil twilight**. Nothing in this mission needed light; the next photographic one will | computed |
| **GNSS** | **DGPS (`Status = 4`) continuously** — 17–22 sats, HDOP **0.61–0.85**, both parts | `GPS` |

---

## 2. Objective and Success Criteria

**Objective (as flown).** Two objectives in one flight:

* **Part A — guidance.** Fly a four-waypoint mission at `WP_SPEED = 0.18 m/s` on 6–9 m legs and measure
  how accurately the vehicle tracks a short, tight, closed course.
* **Part B — recovery.** Then **recover the vehicle automatically** by an operator-initiated
  `SMART_RTL`, which must retrace the recorded track back to the arming point, without the plan
  containing any return command — and measure how faithfully it retraces.

The point of the experiment is the **pair**: an autonomous round trip in which the return leg is
generated by the vehicle from its own path memory rather than designed in advance.

*Criteria are the ones applied in the other reports of the campaign; they are the analyst's reading of
the two objectives and should be replaced by the team's contractual thresholds if they differ.*

| # | Criterion | Required | Achieved | Status |
|---|---|---|---|---|
| 1 | All 4 waypoints reached, in order | 4/4 | **4/4** (`Reached waypoint #1…#4`) | ☑ |
| 2 | No manual intervention during part A | 0 | **0** — `AUTO` 17:15:14.0 → `Mission Complete` 17:18:32.6, uninterrupted | ☑ |
| 3 | Cross-track RMS on the flown legs | ≤ 0.25 m | **0.210 m** (max 0.707 m) | ☑ |
| 4 | Speed tracking | within ±20 % of 0.18 m/s | commanded **0.145 m/s (−19 %)**, EKF 0.148, GNSS 0.170 (−6 %) | ~ (at the edge) |
| 5 | Mission ends by its own logic, not by intervention | `Mission Complete` | **`Mission Complete`** 17:18:32.6, mode stayed `AUTO` | ☑ |
| 6 | Return executed automatically, no intervention | 0 | **0** — 221.4 s of `SMART_RTL` untouched | ☑ |
| 7 | **Retrace fidelity**: return track on top of the outbound track | ≤ 2 m | **mean 0.29 m**, median 0.21 m, p90 0.66 m, max 1.83 m | ☑ |
| 8 | **Termination accuracy**: final position vs the recovery point | ≤ `SRTL_ACCURACY` = 2 m | **1.94 m** from the home slot; **0.33 m** from the position where the vehicle was armed | ☑ |
| 9 | Controlled termination of the *vehicle* | disarm | entered `HOLD` on a radio failsafe at 17:24:11.3, recovered 5.0 s later, **never disarmed; log ends with the pack disconnected** | ✗ |

**Verdict on the stated objective:** **both parts passed.** Part A: 4/4 waypoints, 198.5 s, no
intervention, CTE RMS 0.210 m on legs only 7–10 turn-radii long. Part B: SmartRTL retraced **42.10 m**
of track to within **0.29 m** of where it had been, and stopped **0.33 m** from where it was armed.
The failures in this flight are in the **procedural tail** — the vehicle was never disarmed — not in
the two things the flight set out to test.

---

## 3. Executive Summary and Event Timeline

The vehicle was armed at **17:14:47.0** and flown through a plan of **four plain waypoints with no
return item**, then recovered by an operator-commanded **SmartRTL** that had to work out the way home
for itself. It did: across **221.4 s** the boat retraced **42.10 m** — 4 % *more* track than the
40.32 m it had flown outbound — never straying more than **1.83 m** from its own outbound track
(median 0.21 m), and stopped **0.33 m** from the point at which it had been armed. The waypoint part
was equally clean: 4/4 items in 198.5 s, no intervention, CTE RMS **0.210 m**, DGPS throughout.

Three things make this flight more useful than its small size suggests:

1. **SmartRTL is validated end to end.** The path buffer was cleared at arming, so the return was
   computed from *this mission only* — a 40 m outbound became a 42 m retrace with sub-metre fidelity.
   This is the first autonomous *round trip* in the campaign.
2. **The current telemetry is exonerated.** The operator's manual segment at the end of the flight
   drove both thrusters to the PWM endpoints and drew **10.15 A** with a **1.74 V** sag — giving the
   missing reference for anomaly **C3**. The sensor is correct: the autonomous mission really does
   draw about **4 W**, and the 0.16 A readings of the earlier reports were telling the truth.
3. **The thrust asymmetry is now a law, not an observation.** Across all eight straight-ish legs of
   the 17:02 and 17:15 runs the left-right differential is proportional to throttle at
   **8.05 µs per %**, R² = 0.99996. It is a thrust-dependent yaw moment (C2), not a fixed trim offset.

What it also shows is the **tail-end discipline problem** already recorded as C4/C7: the flight ends
with the vehicle in `HOLD`, still armed, after a radio failsafe, powered down rather than disarmed.

### Event Timeline

| Time (UTC) | Video | `t` [s] | Event | Note |
|---|---|---|---|---|
| 17:13:53.7 | `[-00:37]` | 2850.4 | `Throttle disarmed` (end of block #2) | still in `AUTO` from the survey run |
| 17:14:00.2 | `[-00:31]` | 2856.9 | **`Flight plan received`** — 5 items, **all `NAV_WAYPOINT`**, no RTL | home set to `41.505161 N 8.162564 W`; `ORGN` type 1 updated |
| 17:14:47.0 | `[00:16]` | 2903.8 | **`Throttle armed`** — `Warning: Arming Checks Disabled` | `ARMING_SKIPCHK = −1` (C7): **the arm that flies both parts** |
| 17:15:05.0 | `[00:34]` | 2921.7 | mode → **`MANUAL`**(0) | 9 s of pilot positioning before handover |
| 17:15:14.0 | `[00:43]` | 2930.7 | **`AUTO`**(10) engaged — `Mission: 1 WP` | heading at handover **332°**, i.e. **123° off** the first bearing (95.5°) — **video anchor** |
| 17:16:11.7 | `[01:41]` | 2988.4 | **`Reached waypoint #1`** | leg 1: 57.7 s, 6.23 m planned, 9.85 m flown |
| 17:16:55.1 | `[02:24]` | 3031.8 | **`Reached waypoint #2`** | leg 2: 43.4 s, 7.61 m |
| 17:17:46.0 | `[03:15]` | 3082.7 | **`Reached waypoint #3`** | leg 3: 50.9 s, 8.96 m |
| 17:18:32.6 | `[04:02]` | 3129.3 | **`Reached waypoint #4` + `Mission Complete`** | leg 4: 46.6 s; mode **remains `AUTO`**, boat coasts to a stop over 0.49 m |
| 17:18:42.6 | `[04:12]` | 3139.3 | **`SMART_RTL`**(12) commanded from the GCS — **part B begins** | `Rsn = 2` (GCS); 10.0 s after completion; **no mission item asks for this** |
| 17:22:23.9 | `[07:53]` | 3360.7 | **`Reached destination`** — SmartRTL complete | 221.4 s, 42.10 m, final `WpDist` 0.06 m; `HOLD`-style station-keeping follows (1.02 m over 61 s) |
| 17:23:25.3 | `[08:54]` | 3422.0 | mode → **`MANUAL`**(0) | operator takes over 61 s after arrival; drives with full stick (§7.5) |
| 17:24:11.3 | `[09:40]` | 3468.0 | **`Radio Failsafe`** → **`HOLD`**(4), `Rsn = 25` | RC data last changed at 17:23:53; boat already stopped |
| 17:24:16.3 | `[09:45]` | 3473.0 | **`Radio Failsafe Cleared`** | link back after **5.0 s**; **still armed, still in `HOLD`** |
| 17:25:00.2 | `[10:29]` | 3517.2 | **end of log** | pack collapses **21.76 → 16.33 V** at 0.15 A over the last two samples ⇒ **powered down while armed** |

The block inherits the session's single boot: **`t = 0` at 16:26:23.2**, absolute UTC
`= 2026-12-26 00:00:00 + (1.0000211·t + 59183.221) s` (fit residual σ = 14 ms, n = 17 136).

---

## 4. Part A — Guidance on a short, tight course

### 4.1 Trajectory and tracking

![Trajectory](../figures/2026-12-26_1714/1_trajectory.png)

*Figure 1 — part A (blue, 4 legs) and part B (green, SmartRTL retrace), with the planned items
(black squares) and the 17:02 survey run for context (grey). Note that the return track folds back
onto the outbound one.*

| Metric | Value |
|---|---|
| `AUTO` duration | **198.5 s** (legs 57.7 / 43.4 / 50.9 / 46.6 s) |
| Planned course | 6.23 / 7.61 / 8.96 / 6.71 m = **29.51 m** |
| Track flown — 50 Hz `POS` (`path_len`) | 40.32 m ⇒ ×1.37 of plan — **inflated by sampling noise, withdrawn** |
| Track flown — `GPS.Spd` integral (Doppler) | **33.75 m** ⇒ **×1.14** of plan (jitter **+6.57 m, 19 %**) |
| Closed loop (home → item 4) | 17.56 m |
| CTE mean / \|mean\| / **RMS** / max | −0.020 m / 0.140 m / **0.210 m** / **0.707 m** |
| Final `WpDist` at `Mission Complete` | **0.133 m** |
| Speed: commanded / EKF / GNSS | 0.145 / 0.148 / **0.170 m/s** |
| Yaw rate RMS / max | 5.28 / 19.64 °/s |
| Thruster authority used | **44.2 %** of ±400 µs |

**Reading the numbers.** The path/plan ratio needs two estimators before it means anything, and the
difference between them is the finding. Summing |Δposition| between **50 Hz** `POS` samples counts the
position noise as distance travelled: on this trace that is **+6.57 m (+19 %)**, giving the ×1.37 that
version 1.0 of this report quoted. Integrating the **GNSS Doppler speed** over the same window is
immune to that bias and gives **33.75 m against 29.51 m planned ⇒ ×1.14**. Both numbers are real; only
the second is a distance flown.

The residual ×1.14 is **geometry, not tracking error**, and the per-leg table isolates it: **leg 2**,
the only leg that is not entered through a course reversal, gives **×0.99 — a straight line**; legs 3
and 4 give ×1.07–1.08, i.e. tens of centimetres of arc at each corner; **leg 1**, entered **123° off**
its bearing after the `AUTO`-engage turn, gives **×1.50** and carries most of the excess. With
`TURN_RADIUS = 0.9 m` on legs of 6–9 m every leg is 7–10 turn radii long, so the boat enters each leg
still turning and leaves it turning again — the behaviour catalogued in `USV-20261226-02` §4.1, where
a 7.78 m leg yielded a 1.26 ratio.

| Leg | dur [s] | plan [m] | flown 50 Hz [m] | ratio | flown Doppler [m] | **ratio Doppler** | bearing | heading err RMS | CTE RMS | CTE max | speed | throttle | `C1−C3` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 57.7 | 6.23 | 9.85 | 1.58 | 9.32 | **1.50** | 95.5° | 74.9° | 0.259 | **0.707** | 0.162 | 11.00 % | +87.2 µs |
| 2 | 43.4 | 7.61 | 9.97 | 1.31 | 7.55 | **0.99** | 126.3° | **13.3°** | **0.086** | 0.168 | 0.175 | 10.86 % | +85.9 µs |
| 3 | 50.9 | 8.96 | 11.61 | 1.30 | 9.55 | **1.07** | 56.8° | **10.9°** | 0.197 | 0.489 | 0.189 | 11.49 % | +90.9 µs |
| 4 | 46.6 | 6.71 | 8.89 | 1.33 | 7.24 | **1.08** | 326.8° | 37.3° | 0.235 | 0.466 | 0.156 | 9.47 % | +74.8 µs |

*Heading error is `ATT.Yaw − NTUN.WpBrg` over the samples with `WpDist > 2 m`. On legs this short that
is dominated by the turn-in and turn-out arcs, and it is also corrupted by C1 — see §6. CTE is the
independent measure and it is good: **0.086 m RMS** on the cleanest leg. The two flown columns are the
same window measured twice: summing 50 Hz positions (noisy) and integrating `GPS.Spd` (Doppler). The
Doppler ratio is the one to quote; the 50 Hz one is kept because it is what the other reports of the
campaign used, and §4.1 explains the difference.*

*Why `WP_RADIUS` is not in that list.* The mission was configured with `WP_RADIUS = 3 m`, which on
6.2–9.0 m legs would be a third to a half of each leg, so version 1.0 blamed the radius for the ratio
and prescribed shrinking it. The log says otherwise: `WpDist` falls straight through 3 m and the
firmware declares arrival at **0.04 / 0.05 / 0.10 / 0.03 m** on the four legs, and the maximum
distance past any waypoint is **0.09 m**. The radius was never the operative criterion here (nor in the
other six missions, which accept at 0.03–0.21 m), so it costs no distance and E1 is withdrawn.

### 4.2 Controller and actuators

![Guidance](../figures/2026-12-26_1714/3_guidance.png)

*Figure 2 — cross-track, reported heading against GNSS course, and speed for part A. The heading trace
is the noisiest signal in the plot and the CTE trace the cleanest — the visual form of C1.*

* **Observed behaviour: no oscillation, no hunting, no saturation.** Yaw rate RMS 5.28 °/s with a
  19.6 °/s peak, i.e. the rate loop stays well inside `ATC_STR_RAT_MAX = 120 °/s` and the attitude
  reference is quiet (roll σ 0.09°). This is the calmest control channel of the campaign.
* **Speed is biased low, consistently.** Commanded 0.145 m/s against `WP_SPEED = 0.18` is **−19 %**,
  and the 17:02 run was **−23 %**. `ATC_SPEED_P = 0.2`, `ATC_SPEED_I = 0.2`, `ATC_ACCEL_MAX = 0.05`,
  `ATC_DECEL_MAX = 0.05`: the integrator is far too slow to close a 20 % error inside a 45 s leg, so
  the loop runs on its feedforward (`CRUISE_THROTTLE = 29 %`) and undershoots. Because the *actual*
  speed (GNSS 0.170 m/s) tracks the *EKF* speed (0.148) rather than the command, the shortfall is a
  command-scaling problem (`CRUISE_SPEED` / the speed-to-throttle curve), not slip.
* **Authority used: 44 %** of the ±400 µs available — the same band as every other run.

### 4.3 The thrust asymmetry is proportional to thrust (C2, quantified)

`USV-20261226-01` and `-02` reported a left-right differential of **+67 / +71.7 / +70.5 / +74.9 µs**
and called it mechanical. This run provides the scaling law that explains why the number moves around:
across **all eight** straight-ish legs of the two runs,

```
C1 − C3  ≈  8.05 µs per % of throttle  −  1.5 µs        R² = 0.99996, residual sd 0.04 µs
```

and the same law holds sample-by-sample inside part A (**7.92 µs/%, R² = 0.9996, n = 1 985,
residual 0.71 µs**). Two consequences:

1. **The asymmetry is a yaw moment proportional to thrust**, not a fixed trim error and not a current
   effect. A fixed trim offset would give a constant µs differential; a current would change sign
   with heading. The differential here is always positive (right above trim, left below) on bearings
   of 56°, 96°, 126° and 327° — every quadrant — and scales with the only thing that changes, the
   throttle. A lateral misalignment of the thrust axes or a prop mismatch produces exactly this.
2. **The numbers reported in earlier reports are not inconsistent** — they are the same law sampled at
   different throttles: +70.5 µs at 9.5 % and +74.9 µs at 10.3 % in the 17:02 run, +74.8–90.9 µs at
   9.5–11.5 % in this one. The physically meaningful constant is **≈ 8 µs of differential per 1 % of
   throttle**, and the −1.5 µs intercept says there is no offset at zero thrust at all.

This makes C2 testable on the bench: with one value of µs/% you can predict the differential at any
cruise setting, and with `SERVO1_TRIM = SERVO3_TRIM = 1500` confirmed, any residual intercept
(−1.5 µs, i.e. none) is negligible.

---

## 5. Part B — SmartRTL

### 5.1 What the log says SmartRTL did

The plan contains **no return item** — all five uploaded items are `NAV_WAYPOINT` (`CMD`, `CTot = 5`,
`CId = 16`; `MIS_TOTAL = 4`). Everything about the return therefore came from the vehicle:

| Stage | Evidence |
|---|---|
| Path memory | `SRTL_POINTS = 300`. The buffer evidently held **only this mission's outbound track** (≈ 40.3 m): the retrace was 42 m, not the several hundred metres driven since 16:26, and it ended at the arming point |
| Trigger | mode change to **12 (`SMART_RTL`)** at 17:18:42.59, `Rsn = 2` (GCS command), **10.0 s** after `Mission Complete` |
| Behaviour | 221.4 s, **42.10 m** of track by 50 Hz samples (**34.39 m** by Doppler, = **×1.02** of the outbound's 33.75 m), speed **0.155 m/s** |
| Termination | `Reached destination` at 17:22:23.95 when the remaining distance fell to **0.06 m**, inside `SRTL_ACCURACY = 2 m` |
| Final position | **1.94 m** from the home slot written in the plan; **0.33 m** from the position where the vehicle was armed |
| After arrival | stayed in `SMART_RTL` for **61.3 s**, holding within **1.02 m** with 1535/1539 µs |

The 10.0 s gap between `Mission Complete` and the mode change is consistent with an operator waiting
for the boat to stop (speed decays 0.19 → 0.03 m/s over that window, 0.49 m of travel) before handing
over. The log cannot confirm intent; the video can.

### 5.2 Retrace fidelity — the measurement that matters

![Retrace](../figures/2026-12-26_1714/2_smartrtl.png)

*Figure 3 — left: the return track (colour = time) laid over the outbound track. Right: distance from
each return sample to the nearest outbound sample.*

For every tenth sample of the return track I took the distance to the **nearest point of the outbound
track** — a curve-to-curve comparison, not an endpoint comparison, so it cannot be flattered by
starting and finishing in the right place:

| Statistic | Value |
|---|---|
| Mean distance from the outbound track | **0.29 m** |
| Median | **0.21 m** |
| 90th percentile | 0.66 m |
| **Maximum** | **1.83 m** |
| Outbound length vs retrace length | **33.75 m vs 34.39 m** by Doppler (×1.02); 40.32 vs 42.10 m by 50 Hz samples (×1.04) |

A 0.29 m mean with a 1.83 m worst case, on a hull with a 0.47 m beam and a 0.9 m turn radius, means the
return track is **indistinguishable from the outbound track at the scale of the boat**. The 4 % extra
path length is the price of re-flattening each corner. The maximum deviation occurs at the tightest
turn (adjacent to item 3, where the outbound course reverses by ≈ 130°) — the one place where a
recorded path is hardest to reproduce, because the recorded points are 1 Hz and the boat's 0.9 m turn
arc is sub-sampled.

This is the strongest single result in the campaign so far, because it is a **closed-loop test of the
whole navigation stack**: position estimate, path memory, path following geometry, and termination
logic all have to be right for the number to come out at 0.29 m.

### 5.3 Termination accuracy

`Reached destination` fires inside `SRTL_ACCURACY = 2 m`, and the vehicle stopped at **1.94 m** from
the plan's home slot — but only **0.33 m** from the position at which it had actually been armed. The
difference is because the home slot in the uploaded plan (`41.505161 N 8.162564 W`) is not exactly the
arming position (`41.505148 N 8.162575 W`): they are 1.6 m apart. SmartRTL aims at the **arming
position or the recorded origin**, whichever the firmware uses, and the 0.33 m figure says it used the
one that matters. Reported against `SRTL_ACCURACY`, the result is a 6 % margin to the 2 m gate on the
home-slot measure and a 17 % margin on the arming-point measure.

### 5.4 The tail: manual handover and radio failsafe

At **17:23:25.3** the operator took `MANUAL` and drove for **46.0 s**, reaching the full stick
endpoints (1100/1100 astern, then 1900/1900 ahead — §7.5). At **17:24:11.3** the autopilot logged
**`Radio Failsafe`** and switched to **`HOLD`** (`Mode 4`, `Rsn = 25`); the link returned and the
failsafe cleared **5.0 s** later.

Three facts worth keeping:

* **The RC input is last *changed* at 17:23:53.3** — 18 s before the failsafe was declared — and the
  demand was already neutral (1500/1500) from that moment. The boat was stationary (2.05 m of travel
  in the following 42 s) when the link failed, so the failsafe was declared against a vehicle that was
  already safe.
* **`HOLD` was entered, with `FS_ACTION = 2`.** This is the **same event** already listed in anomaly
  C6 of `USV-20261226-01` (16:31:35 and 17:24:11). What this report adds is the recovery: the failsafe
  **cleared cleanly after 5.0 s** and the vehicle stayed in `HOLD` — no mode thrash, no re-arm, no
  disarm.
* **The vehicle was never disarmed.** The log ends 49 s later with the supply collapsing
  (21.76 → 16.33 V at 0.15 A over the last two samples) — the pack was switched off, not the vehicle
  disarmed. In a 2.6 kg hull on a reservoir this is benign; as a procedure it is the same defect as C4.

---

## 6. The heading channel (C1) in both parts

| Window | mean | sd | p5 / p95 | > ±20° | n |
|---|---|---|---|---|---|
| **Part A** (waypoints) | **+6.3°** | **20.6°** | −22.9 / +42.9° | **34.1 %** | 834 |
| **Part B** (SmartRTL) | **−2.3°** | **26.6°** | −42.0 / +35.0° | 62.6 % | 787 |
| *for comparison* — 17:02 survey | −9.1° | 28.0° | −45.1 / +25.7° | 55.1 % | 1 392 |
| *for comparison* — 16:37 | +3.2° | 19.4° | — | 33 % | — |
| *for comparison* — 23 Dec | — | 9.0° | — | — | — |

C1 is **present and unchanged in character**: the reported heading departs from the GNSS course with
an sd of 20–27° and **a mean whose sign changes from run to run** (+6.3° here, −2.3° in the same
flight, +3.2° at 16:37, −9.1° at 17:02). The sign instability is itself informative: a *systematic*
heading error — which is what a tilted-board compass bias would be for a given heading — cannot flip
sign between two runs on the same day with the same mount. What flips is the **magnetometer's
environment**, i.e. the motor-interference contribution (`COMPASS_PMOT_EN = 0`), superimposed on the
heading-dependent tilt bias of C8 (`atan(tan I·sin φ) ≈ 17°` at φ = 11.66°).

The **62.6 % beyond ±20° in part B is not comparable** and should not be read as a worse channel: part
B is almost entirely *turning* (it retraces four corners of a 40 m loop), and `GPS.GCrs` is a smoothed
course that lags the instantaneous velocity during a turn. Comparing a lagging course to an
instantaneous heading during a 0.9 m-radius turn produces tens of degrees of apparent error with no
instrument fault. Part A, which has straight-ish segments, is the honest figure — and even there the
legs are short enough that the turn arcs dominate.

**What can and cannot be concluded.** Cross-track error, speed, PWM, path length and energy are all
**independent of the compass** and are trustworthy. Any *heading*-derived statement — heading error to
bearing, yaw-vs-course, the turn-in quality — is instrument output until C8 is fixed. The order of
work in §9.5 follows from this.

---

## 7. Power, Propulsion and Reliability

![Power](../figures/2026-12-26_1714/4_power.png)

*Figure 4 — thrusters, differential and the pack, from arming to the radio failsafe. The AUTO window
(blue dotted), SmartRTL (green) and the manual burst (orange) are marked.*

### 7.1 Energy

| Window | duration | path | ΔV | mean / peak current | energy | energy per metre |
|---|---|---|---|---|---|---|
| **Part A** (AUTO) | 198.5 s | 40.32 m | 24.30 → 24.23 V (min 24.12) | 0.16 / 0.53 A | **0.217 Wh** | **5.38 mWh/m** |
| **Part B** (SmartRTL) | 221.4 s | 42.10 m | 24.25 → 24.17 V (min 24.08) | 0.16 / 0.58 A | **0.238 Wh** | **5.65 mWh/m** |
| **Whole block** (armed → end of log) | 613.4 s | — | 24.25 → 21.76 V | 0.20 / **10.15 A** | 0.834 Wh | — |

At 2.593 kg, part A is **2.07 mWh/(kg·m)** and part B **2.18 mWh/(kg·m)** — within 5 % of each other,
which is what one expects when the same hull does the same 40 m of work in two directions. Extrapolated
crudely from the *autonomous* draw (3.9 W), the 3 300 mAh pack would run for hours — but see §7.5: that
extrapolation only holds while the thrusters stay near 10 %.

### 7.2 Anomaly C3 is resolved: the current sensor is correct

The earlier reports recorded `C3 — current telemetry implausible: 0.15 A mean at 24.4 V while
cruising`, and every energy figure in the campaign carried the caveat "lower bound only". **This flight
refutes that caveat.** In the manual segment the operator drove both thrusters to the PWM endpoints and
the pack answered:

| Command (both channels) | current | pack voltage | sag vs 24.19 V rest | implied source resistance |
|---|---|---|---|---|
| 1100 / 1100 µs (full astern) | **10.15 A** | **22.464 V** | 1.73 V | **0.170 Ω** |
| 1900 / 1900 µs (full ahead) | **9.03 A** | **22.620 V** | 1.57 V | **0.174 Ω** |

Two independent peaks give the **same** source resistance to 2 % — the signature of a real measurement
chain (sensor + pack + cabling), not of a stuck or uncalibrated channel. And the same chain reads
**0.16 A at 24.30 V** in the autonomous parts — 0.03 V of sag at 0.17 Ω, i.e. inside the noise. That
is the *correct* number for a 0.16 m/s hull drawing ≈ 4 W: it is small because the thrusters run at
≈ 10 % of their 10 A ceiling, not because the sensor is asleep.

**Consequence for the campaign:** the energy figures of `USV-20261226-01/-02` should be **upgraded from
"lower bound" to "measurement"**, and the P2 action "calibrate the current sensor against a known
load" can be closed — a load sweep is still worth doing for the ±5 % certificate, but there is no
longer any reason to think the sensor is wrong.

**The 0.17 Ω is itself a finding.** For a 6S 3 300 mAh pack, 1.7 V of sag at 10 A means the pack plus
wiring is losing **17 W** at full stick. Either the cells are near their C-rate limit or the cabling is
thin. Nothing in the autonomous mission cares; a future endurance or heavy-payload run will.

### 7.3 Thrusters

| | C1 (right) mean [min, max] | C3 (left) mean [min, max] | `C1−C3` mean ± sd | authority |
|---|---|---|---|---|
| Part A | 1556.5 [1474, 1615] | 1481.6 [1437, 1565] | **+74.9 ± 36.3 µs** | 44.2 % |
| Part B | 1551.1 [1454, 1616] | 1487.2 [1432, 1578] | **+63.9 ± 37.4 µs** | 45.8 % |

Part B's differential is 15 % smaller than part A's because its throttle is 15 % smaller — the same
law as §4.3. The asymmetry is a property of the hull, reproduced in six independent measurements now.

### 7.4 Ambient set

This block contributes no usable drift window: its only unpowered coast (17:24:16 → 17:25:00, 42.2 s,
both thrusters at 1500 µs) covers **2.05 m**, i.e. **4.9 cm/s** — but the boat had been moving under
manual control 25 s earlier and was still relaxing, and the GNSS solution at rest is
noise-dominated (mean `GPS.Spd` 0.13–0.15 m/s while the EKF speed reads ≈ 0.00). **That 4.9 cm/s is
an upper bound, not an estimate** — and §7.6 shows the hull was being *handled* in that window, so it
is not a bound on water motion either. The campaign's best value remains **0.0092 m/s toward 280°**
(5 windows, 525 s, `USV-20261226-02` §6).

The *station-keeping* observation is more useful: with SmartRTL complete and the vehicle holding
1.02 m for 61 s, the autopilot sustained 1535/1539 µs — a small standing thrust against the set, which
is the set made visible.

### 7.5 The manual segment: full authority, and a parameter surprise

Between 17:23:25 and 17:24:11 the operator drove with the sticks. Two observations:

* **The outputs reached the PWM endpoints** — 1100/1100 and 1900/1900 µs, i.e. ±100 % of the servo
  travel. With `MOT_THR_MAX = 50 %` the cap should be 1700 µs (1500 + 400·0.5). **The configured
  throttle limit did not bound manual output.** Either `MOT_THR_MAX` is not applied in `MANUAL` on
  Rover V4.7.3, or it is applied to the mixer's throttle term before the pilot's full-range input is
  superimposed. This matters: the autonomous mission never exceeds ≈ 11 % throttle by design, and the
  cap is what protects the drive train and the pack from an accidental full-stick in manual. Worth
  confirming on the bench before something heavier than a 2.6 kg hull depends on it.
* **This is the only full-authority data in the whole campaign**, and it is what resolved C3 (§7.2).
  A deliberate 30 s "full-stick calibration" segment at the end of the next session would cost nothing
  and would keep the current/voltage reference current.

### 7.6 Health

![Health](../figures/2026-12-26_1714/5_health.png)

*Figure 5 — GNSS quality, vibration and attitude across the block. Note the roll/pitch collapse at the
right-hand edge: after the radio failsafe the attitude **steps** between plateaus — the Pixhawk was
being handled, not the hull moving in water (see the text below).*

| Metric | Part A | Part B |
|---|---|---|
| GNSS sats min / mean / max | 17 / 20.5 / 22 | 16 / 19.7 / 22 |
| HDOP min – max | 0.61 – 0.80 | 0.61 – 0.85 |
| Fix status | **4 (DGPS)** throughout | 4 throughout |
| Vibration max / clipping | **0.35** / **0** | **0.36** / **0** |
| Roll median ± sd | +11.66 ± 0.087° | +11.64 ± 0.084° |
| Pitch median ± sd | −2.16 ± 0.079° | −2.15 ± 0.092° |

Roll/pitch reproduce **C8** to a hundredth of a degree: the attitude offset is the loose-strap,
off-centre Pixhawk mount (operator, 2026-12-29), not the hull. The value is stable across every phase
of the flight — including the manual burst — which is the signature of a *geometric* mount error rather
than a load-dependent one. The exception is the window after the radio failsafe, where roll sd rises
to **5.4°** and pitch to **6.6°** — and that is **not** the hull responding to the water. The attitude
does not wander there, it **steps**: ≈ **+20.7° / +11.6°** for the 7 s around the failsafe, then a
plateau at **+5.7° / −6.5°** for ~32 s whose quiet stretches hold to **σ ≈ 0.02°** (0.8° over the whole
plateau), then back toward +10.6° in the last seconds. A floating hull cannot hold an attitude to
0.02°; a Pixhawk lying in someone's hands can. **The vehicle was recovered by hand after the
failsafe**, and the 5.4°/6.6° statistics measure that handling rather than wave motion — so the tail
of this log carries no genuine hull-attitude or ambient-set information (see also §7.4).

---

## 8. Anomalies, Root Cause and Next Actions

### New in this run (E-series)

| ID | Finding | Evidence | Root cause / hypothesis | Severity |
|---|---|---|---|---|
| ~~**E1**~~ **withdrawn** | `WP_RADIUS = 3 m` is 33–48 % of a 6.2–9.0 m leg — a real configuration smell — **but it never takes effect**: measured acceptance is **0.03–0.10 m** on the four legs, and the track never goes more than **0.09 m** past a waypoint. The excess path was 19 % sampling noise plus turn-in arcs, not a cut corner | §4.1; `WP_RADIUS`, `NTUN.WpDist` | carried over from the 29 m legs of `USV-20261226-02`, where it was 10 % of a leg; harmless at these speeds because the hull is driven onto the point | **Closed — no action** (was *Medium*) |
| **E2** | **The manual stick reaches 1100/1900 µs, beyond the `MOT_THR_MAX = 50 %` cap (1700 µs)** — the limit does not bound manual output | §7.5; `RCOU`, `MOT_THR_MAX` | limit applied to the mixer throttle term only, not to the pilot's full-range demand | **Medium** (drive-train / pack protection) |
| **E3** | **No disarm in the recovery procedure**: after SmartRTL and a 5 s radio failsafe the vehicle stayed armed in `HOLD`, and the pack was switched off instead (21.76 → 16.33 V) | §5.4, §3; `MODE`, `BAT` | procedural; the same defect as C4/C7 | **Medium** (safety) |
| **E4** | **Nothing in the plan recovers the vehicle**: all 5 items are `NAV_WAYPOINT`, there is no `NAV_RETURN_TO_LAUNCH`, and the return depended on an operator mode change 10.0 s after `Mission Complete` | §5.1; `CMD`, `MODE` | deliberate for this test (that *is* the experiment), but it means the autonomous round trip is autonomous only after a human acts | **Low** (design; resolved by adding an RTL item or `MIS_DONE_BEHAVE = 2`) |
| **E5** | **Commanded speed undershoots `WP_SPEED` by 19 %** (−23 % in the 17:02 run) — a persistent, repeatable bias | §4.2; `THR` | `ATC_SPEED_I = 0.2` too slow to integrate a 20 % error inside a 45 s leg, so the loop runs on `CRUISE_THROTTLE` feedforward | **Low** (all missions overshoot their stated speed by a fifth) |

**One resolution, recorded as such:**

> **C3 — current telemetry — is CLOSED, and the earlier finding retracted.** With the manual segment as
> a full-scale reference, the sensor reads 0.16 A and 10.15 A with the same internal resistance
> (0.170 / 0.174 Ω) — see §7.2. Energy figures in `USV-20261226-01` and `-02` become measurements
> instead of lower bounds. **`USV-20261226-02` §7/§9 and its Appendix D should be updated accordingly.**

### Carried over from the session

| ID | Status in this run |
|---|---|
| **C1** heading vs course | **present in both parts** — sd 20.6° (A) / 26.6° (B), mean sign flips again (+6.3° vs −2.3°) (§6) |
| **C2** thruster asymmetry | **+74.9 µs (A) / +63.9 µs (B)**; now shown to be **proportional to throttle at 8.05 µs/%** (§4.3) |
| **C3** current telemetry | **closed — sensor exonerated** (§7.2) |
| **C4** stays armed after the mission | **reproduced**: armed 17:14:47 → end of log 17:25:00 (10 min 13 s), never disarmed (§5.4) |
| **C6** failsafe action | **reproduced**: `HOLD`(4), `Rsn 25`, `FS_ACTION = 2`; **new**: clears cleanly in 5.0 s without mode thrash (§5.4) |
| **C7** arming checks disabled | **reproduced** — `Warning: Arming Checks Disabled` on this arming (§3) |
| **C8** attitude offset | **+11.66° / −2.16°**, sd 0.09°/0.08° — the tilted Pixhawk mount, cause known, fix pending (§7.6) |

### Action Plan Before Next Test

| # | Action | Area | Priority | Exit criterion |
|---|---|---|---|---|
| 1 | **Re-seat the Pixhawk** square on a flat, rigid pad and re-check `ATT.Roll/Pitch < 0.5°` on a level bench (C8 → C1) | Mechanical → Sensors | **P1** | sd of yaw-vs-course ≤ 10°, no within-leg ramp |
| ~~2~~ | ~~Set `WP_RADIUS` from the leg length~~ — **withdrawn**: arrival is declared at 0.03–0.10 m, the 3 m radius is never used (E1). In its place: **measure the distance flown by integrating `GPS.Spd`**, never by summing positions at 50 Hz — the raw `path_len` inflated this ratio by 19 % | Method | **P1** | no distance table quotes raw `path_len` without the Doppler column beside it |
| 3 | **Add a disarm step to the recovery checklist**: after SmartRTL completes, `MANUAL → disarm`, *then* power down (E3, C4) | Operations | **P1** | 0 log-ends-armed |
| 4 | **Verify `MOT_THR_MAX` behaviour in `MANUAL`** on the bench: full stick should not exceed 1700 µs if the cap is meant to hold (E2) | Autopilot config | **P1** | bench: full stick ⇒ ≤ `MOT_THR_MAX` |
| 5 | **Keep C2 on the bench list** — now as a slope, not an offset: measure static thrust per side and confirm the 8 µs/% law | Mechanical | P2 | predicted differential within ±10 µs at cruise |
| 6 | **Tune the speed loop** (`ATC_SPEED_I` ↑, or re-derive `CRUISE_SPEED`/`CRUISE_THROTTLE`) so commanded ≈ actual within ±10 % (E5) | Autopilot config | P2 | GNSS mean within ±10 % of `WP_SPEED` |
| 7 | **Make the round trip self-terminating**: `MIS_DONE_BEHAVE = 2` (RTL) or a `NAV_RETURN_TO_LAUNCH` item, so recovery is not a GCS click (E4) | Mission | P2 | a mission that recovers itself |
| 8 | **Re-fly SmartRTL on a longer outbound** (≥ 100 m, ≥ 6 corners) to test the path buffer near its 300-point limit | Guidance | P3 | retrace error still < 1 m |
| 9 | Keep the **30 s full-stick segment** at the end of each session as the current/voltage reference (§7.5) | Power | P3 | one reference per session |

---

## 9. Critical Review and Conclusion

### 9.1 What the run establishes

* **SmartRTL works, and the number is good.** 42.10 m of retrace within a **0.29 m** mean of the
  outbound track (worst case 1.83 m), terminating **0.33 m** from the arming point in 221.4 s. This is a
  closed-loop test of the entire stack — estimator, path memory, path following, termination — and the
  only part of the campaign where a *control* result has been validated against an independent
  reference (the outbound track itself).
* **The plan had no return item, and did not need one.** The five uploaded items are all
  `NAV_WAYPOINT`; SmartRTL generated the return from the path recorded since arming. That is the
  property being demonstrated, and it is demonstrated cleanly.
* **The current telemetry is correct** (§7.2), which closes C3 and upgrades two earlier reports.
* **The thrust asymmetry is a law**: +8.05 µs per % of throttle, R² = 0.99996 over 8 legs, residual 0.04 µs. C2 is now a
  testable, predictive statement rather than a repeated observation.
* **The guidance loop is calm**: yaw-rate RMS 5.28 °/s, 44 % authority, CTE 0.086 m on the cleanest leg,
  DGPS throughout, zero vibration clipping, no failsafe during either autonomous part.

### 9.2 What the run does not establish

* **Nothing about heading** (C1). Every yaw-derived number is instrument output until C8 is fixed.
* **Nothing about the survey payload** — no camera items, `CAM1_TYPE = 0` unchanged.
* **Nothing about endurance.** 0.217 Wh in 198 s is a curiosity at 10 % throttle, and the manual burst
  showed the full-authority draw is **~50×** that. Any endurance claim must come from a steady
  30–50 % throttle run, which has not been flown.
* **Nothing about SmartRTL at range.** 40 m and four corners is well inside `SRTL_POINTS = 300`; the
  behaviour near the buffer limit, and the behaviour when the water is not calm, are untested.
* **Nothing about robustness.** One flight of this plan, calm water, no repeat.

### 9.3 Critique of the test design and conduct

**What was done well.** The two-part structure is the right experiment: it forces the return to be
*earned* by the vehicle rather than designed on the laptop, and the operator's stated windows match the
log to within seconds, which is exactly the discipline the earlier reports lacked. The flight is also
the first in the campaign to produce a **cross-check with an independent reference**, which is how the
0.29 m figure gets its credibility.

**What limited it.** The course is too small for the question. A 29.5 m loop of 6–9 m legs with a 3 m
acceptance radius asks the vehicle to do four corners and little else: there is no steady-state segment
on which to measure tracking, which is why the ×1.37 of version 1.0 had to be split into sampling
noise and turn-in arc before it meant anything (§4.1), and why the CTE (0.210 m) is worse than the 17:02 run's (0.174 m) despite the flying being cleaner. A
single ≥ 30 m leg on each part would have made both the speed loop and the retrace measurable at
cruise. **Design the next version as a 100 m outbound with 6 corners and one long straight** — it tests
the same feature, has a steady-state segment, and exercises the path buffer.

**What went wrong at the end.** The last four minutes are the weakest part of the flight, and they are
procedural, not technical: a manual burst that exceeds the configured throttle cap (E2), a radio
failsafe that recovers cleanly but leaves the vehicle armed in `HOLD` (C6/E3), and a log that ends
with the pack being switched off rather than the vehicle disarmed. None of these touched the
autonomous result; all of them would matter on a larger hull or a busier water.

### 9.4 The one thing to fix first

**C8 → C1** — the same job, and the cheapest on the list: square the Pixhawk on tight straps, verify
level on the bench, re-fly. Until then **two of the campaign's headline numbers (heading error and
yaw-vs-course) are instrument output, in all four reports.** The second is **methodological, not mechanical**: `path_len` over 50 Hz
positions inflates every path ratio of the campaign by a fifth, so the ratios have to be recomputed
with the Doppler integral before they are compared across flights (E1, withdrawn as a parameter
issue).

### 9.5 Conclusion

> **Both parts passed.**
>
> **Part A:** 4 waypoints in 198.5 s, **CTE RMS 0.210 m** (0.086 m on the cleanest leg), 44 % thruster
> authority, DGPS from the first sample, no intervention. The ×1.14 path/plan ratio (Doppler
> integral) is the turn-in arc of 6–9 m legs, not a tracking fault; the ×1.37 quoted in version 1.0
> was 19 % position noise.
>
> **Part B:** a **40.32 m** outbound retraced in **42.10 m** of track, never further than **1.83 m** from
> the outbound line (**0.29 m** mean), stopping **0.33 m** from the arming point — with **no return item
> in the mission**. This is the first autonomous round trip of the campaign and the best-validated
> navigation result in it.
>
> The defects are in the tail: never disarmed, a manual stick beyond the configured throttle cap, and a
> 6–9 m course too short to measure the speed loop. The heading channel (C1/C8) remains the one
> unresolved technical problem, and the current sensor (C3) is no longer one of them.
>
> Read against the title: **"4-waypoint mission"** — supported (`MIS_TOTAL = 4`, 4/4 reached);
> **"SmartRTL"** — supported and quantified (0.29 m retrace, 1.94 m termination inside a 2 m gate);
> **"open water"** — the author's description of the same reservoir basin as every other run.

---

## Appendix A — Reproducibility

```bash
cd argus_v1
uv run python analysis/metrics.py --run 2026-12-26_1714     # writes metrics/2026-12-26_1714.json + figures/2026-12-26_1714/*.png
```

Everything in this report is derived from `pixhawk_6c_00000074.BIN` and
`qgc_2026-12-26 17-26-02.tlog`. The absolute UTC base is
`UTC = 2026-12-26 00:00:00 + (1.0000211·t + 59183.221) s` (least-squares fit of `GPS.GWk/GMS` against
boot-relative `TimeUS`, residual σ = 14 ms, n = 17 136). Message CSVs are cached in
`data/cache/2026-12-26/` (`PARM.csv`, not `PARAM.csv`, in this cache).

Phase constants used throughout: `T_AUTO = 2930.74`, `T_WP1…T_WP4 = 2988.42 / 3031.78 / 3082.68 /
3129.28`, `T_SRTL = 3139.30`, `T_DEST = 3360.66`, `T_MAN = 3421.98`, `T_HOLD = 3467.96`.

## Appendix B — Video description

> **No description was published with the video** (author, 2026-12-29). Nothing is quoted and no claim
> rests on the publication. The three claims carried by the **title** are assessed in §1 ("open water"),
> §4 ("4-waypoint") and §5 ("SmartRTL"); everything quantitative comes from the `.BIN`/`.tlog`.

## Appendix C — Design Data

Mass, geometry, CoM and thrust limits are taken from the Onshape CAD export and the Gazebo model of
the same vehicle (`argus-usv-sim/02-onshape_model`,
`01-argus_gazebo_sim/models/argus/model.sdf`) and are listed in **Appendix C of `USV-20261226-01`**,
which also carries the three cautions on their use (design mass, uncalibrated simulated plant, guessed
hydrodynamic coefficients). They are **as-designed** values: the built hull's mass distribution, draft
and wetted surface remain unmeasured.

## Appendix D — Limitations

* **The heading channel is unusable** (C1, sd 20–27°) — every yaw-derived number in §4 and §6 is
  instrument output. Cross-track, speed, PWM, path length and energy are independent of it.
* **Part B's heading statistics are not comparable to part A's**: part B is dominated by turns, and
  `GPS.GCrs` lags badly during a 0.9 m-radius corner. The 62.6 % beyond ±20° in §6 is an artefact, not
  a degradation.
* **The retrace metric is curve-to-curve but not direction-aware**: it measures how close the return
  came to the outbound line, not whether it followed the points in reverse order. The 0.33 m
  termination and the 1.04 path ratio corroborate the ordering, but the metric itself does not.
* **One flight of this plan.** No repeat, no counter-run, calm water. The 0.29 m retrace is one sample.
* **The ambient set is not re-measured here** (§7.4, §7.6): the block's only unpowered window is 42 s
  long, its 4.9 cm/s is an upper bound, and the attitude record shows the hull was being handled
  during it. The campaign value (0.9 cm/s toward 280°) is carried over.
* **The current/voltage reference comes from a 46 s manual burst** at undefined stick timing, so the
  0.170/0.174 Ω figures are two-point estimates, not a sweep.
* **Energy at low throttle is measured but not extrapolable**: the 0.16 A autonomous regime and the
  10.15 A full-authority regime differ by ~50× in power, and nothing between them was flown.
* **Sunset and twilight** are computed from the date and the site position, not observed.
* *Stated operator windows (17:14–17:18, 17:18–17:22) match the log: `AUTO` 17:15:14.0 → `Mission
  Complete` 17:18:32.6, `SMART_RTL` 17:18:42.6 → `Reached destination` 17:22:23.9; the log governs.*
