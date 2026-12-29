# Field Test Report — ARGUS USV · Four-Waypoint Autonomy in Open Water

> **Erratum (report version 1.1, 2026-12-29) — anomaly C3 is closed.** The manual segment of the
> 17:15 flight (`USV-20261226-03`, §7.2) drove both thrusters to the PWM endpoints and drew
> **10.15 A** with a **1.74 V** sag, giving the same source resistance as the 0.16 A cruise readings
> (**0.170 / 0.174 Ω**). The current sensor is therefore **correct**, and every energy figure in this
> report that is qualified as a "lower bound" should be read as a **measurement**. No other result
> changes. See `reports/2026-12-26_1714_USV_smartrtl_report.md` §7.2.
>
> **Erratum (report version 1.2, 2026-12-29) — the block now has its own analysis notebook, and one
> name was corrected.** The RC failsafes of 16:31:35.6 and 17:24:11.3 produced **`HOLD`**
> (`ModeNum = 4`), not `LOITER`: mode 4 is `HOLD` in the **Rover** enum — `LOITER` is mode 5, and it
> is the **Copter** name this report originally used. The finding itself, that the observed mode
> contradicts `FS_ACTION = 2` (RTL), is unchanged. No number in this report changes, and every figure
> is now reproduced cell by cell in `notebooks/2026-12-26_1637.ipynb`.

**Test ID:** `USV-20261226-01` · **Report version:** 1.2 · **Date of issue:** 2026-12-29

> Sources: `argus_v1/data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (ArduPilot DataFlash, 206.8 MB,
> 16:26:23 – 17:25:00 UTC) and `argus_v1/data/raw/2026-12-26/qgc_2026-12-26 17-26-02.tlog`
> (QGroundControl telemetry, 16:24:44 – 17:26:02 UTC).
> Figures: `argus_v1/figures/2026-12-26_1637/1…6.png` · Metrics: `argus_v1/metrics/2026-12-26_1637.json`
> (reproducible with `uv run python analysis/metrics.py --run 2026-12-26_1637`).
> **Analysis notebook:** [`notebooks/2026-12-26_1637.ipynb`](../notebooks/2026-12-26_1637.ipynb)
> — executes top-to-bottom, 41 cells, 6 figures, and reproduces every number in this report from the
> cached parse of the same `.BIN`.
> Design data (mass, geometry, CoM, thrust limits): `argus-usv-sim` (Onshape CAD → URDF/SDF,
> Gazebo) — Appendix C. All fluid-dynamic conclusions come from the logs, not from the simulation.

---

## 1. Test Metadata

| Field | Value |
| ----- | ----- |
| **Test ID** | `USV-20261226-01` (session block #1 of the 26 Dec log; two repeats follow in the same log, §3.2) |
| **Date** | 2026-12-26 |
| **Time (Start – End)** | **16:37:30 – 16:43:10 UTC** (armed `5 min 41 s`) · mission (`AUTO`) 16:37:31.0 – 16:43:10.8 (`5 min 40 s`) |
| **Location** | WPs `41.505134 N 8.162428 W` → `41.505145 N 8.162247 W` → `41.505208 N 8.162367 W` → `41.505133 N 8.162509 W` · home `41.505222 N 8.162539 W` · ≈ **391 m AMSL** — **Barragem da Queimadela, Portugal** (small reservoir; operator, 2026-12-29), same water body as the 23 Dec runs, tracked area **35 m × 26 m** |
| **Operator / Team** | *not disclosed by the operator (2026-12-29)* |
| **Software Version / Commit** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · GCS: QGroundControl |
| **Hardware Configuration** | Pixhawk 6C `0033002B 32335105 33353537`; 2× differential thrusters (skid-steer): `SERVO1_FUNCTION=73` (ThrottleRight), `SERVO3_FUNCTION=74` (ThrottleLeft, reversed), PWM 1100–1900 µs / trim 1500 µs, `MOT_PWM_TYPE=0`, `MOT_THR_MAX=50 %`; single u-blox GNSS, **no RTK**; 6S pack (`BATT_CAPACITY=3300 mAh`, `BATT_AMP_PERVLT=36.364`); `COMPASS_PMOT_EN=0`; **no parameter change vs the 23 Dec session** — verified by full parameter diff (940 common parameters, only calibration/boot counters differ) |
| **Mass / displacement** | **2.593 kg** (URDF inertial) / **2.600 kg** (SDF) from the Onshape CAD export, **all-up and including the 6S pack and all equipment** (operator, 2026-12-29, "≈ 2.5 kg") ⇒ **≈ 25.5 N** · CoM on the centreline, 27 mm below the float axis · CAD/SDF source: `argus-usv-sim/02-onshape_model`, `01-argus_gazebo_sim/models/argus/model.sdf` |
| **Hull geometry** | Catamaran-type raft on **4 float tubes** (3 longitudinal + 1 transverse at the bow), Ø **90 mm** × **297 mm**; **LOA 0.387 m** (bow = +Y), **beam 0.470 m**, overall height **0.218 m**; **draft ≈ 34 mm** at 2.6 kg (34 % of the float volume) · *design values from CAD, not measured on the built hull — see Appendix C* |
| **Propulsion** | 2× 3-blade propellers Ø **60 mm** on shafts at **y = −0.139 m** (stern), **x = ±0.089 m** from the centreline, **z = −0.134 m**; thrust along +Y; **3.0 N** forward / **2.0 N** reverse per thruster (model command limits) ⇒ **6.0 N installed, T/W ≈ 0.235** |
| **Mission** | **5 items uploaded** (`CMD`, 16:35:15, `Flight plan received`): home + 4 WPs → **four legs**, 13.57 / 15.10 / 12.19 / 14.52 m, **55.38 m planned**; `WP_RADIUS = 3 m`, `WP_SPEED = 0.18 m/s`, `LOIT_RADIUS = 2 m` |
| **Log Files** | `pixhawk_6c_00000074.BIN` (206.8 MB, 16:26:23 – 17:25:00) · `qgc_2026-12-26 17-26-02.tlog` (16:24:44 – 17:26:02) |
| **Analysis notebook** | [`notebooks/2026-12-26_1637.ipynb`](../notebooks/2026-12-26_1637.ipynb) — executes top-to-bottom, 41 cells, 6 figures, reproduces every number here |
| **Video (YouTube)** | **“Autonomous USV – Four-Waypoint Mission in Open Water \| Current Conditions”** — <https://www.youtube.com/watch?v=rq8Lrq9q8xE> |
| **Photos / other media** | none found in the workspace |

### Video evidence

> 🎥 **Run filmed and published on YouTube.**
> **“Autonomous USV – Four-Waypoint Mission in Open Water | Current Conditions”** — <https://www.youtube.com/watch?v=rq8Lrq9q8xE>
>
> This is the qualitative record of the **first closed-loop four-waypoint mission** and of the
> question it was meant to answer: does the vehicle still hold the track when the water is *not*
> still? The video corroborates the log timeline in §3 — arming at 16:37:30, automatic engagement at
> 16:37:31, WP1 at 16:38:47, WP2 at 16:40:14, WP3 at 16:41:33, WP4 and `Mission Complete` at
> 16:43:10.8 — and shows what the telemetry cannot: how the hull sits and how the thrusters sound
> during the four corners.
>
> *Two claims in the title are treated as the author's description, not as measurements:* "open
> water" (the logged track stays inside 35 m × 26 m of the same water body as the 23 Dec runs) and
> **Timebase (added 2026-12-29).** Anchored on the event the author identified: **the mission start at
> `00:06`**, which the log places at **`16:37:31.0` UTC** (`MANUAL` → `AUTO`). Hence
> **`00:00` (video) = `16:37:25.0` UTC**, `UTC = video + 16 min 37.5 s` — an anchor that also puts the
> arming 0.8 s earlier at `[00:05]`, so the video opens just before the arm. Portugal is on
> **WET = UTC+0** in December, and the anchor is read by eye: the video column is good to about
> **±2 s** and exists to find the moment in the footage, not to date the log.
>
> "current conditions" (quantified independently in §6). Quantitative statements come from the
> `.BIN`/`.tlog`, never from the video.
>
> *Video description: none published — the author confirmed (2026-12-29) that the YouTube entry
> carries no description field. See Appendix B.*

### Environmental Conditions

| Item | Observation | Source |
| ---- | ----------- | ------ |
| **Water body** | Small reservoir (**Barragem da Queimadela**, PT), whole session track inside 35 m × 26 m; widest single mission 27 m east–west | `POS` |
| **Water state / Waves** | **Calm.** Roll σ 0.06°, pitch σ 0.07° — *about a constant +11.65° / −2.18° attitude offset from the tilted Pixhawk mount (C8)* | `ATT` |
| **Ambient set / current** | **≈ 0.010 m/s (1 cm/s) toward ≈ 266° (W)** — two independent estimates, §6; ≃ 6 % of the 0.18 m/s mission speed | `POS`, `THR` |
| **Wind** | Not instrumented; no wind-induced roll signature above the 0.06° noise floor | `ATT` |
| **Visibility / Lighting** | Winter afternoon, mission completed ≈ 28 min before sunset (≈ 17:11 UTC) | — |
| **Ambient temperature** | Not instrumented; IMU internal 44–45 °C | `IMU` |

---

## 2. Objective and Success Criteria

**Objective.** Extend the autonomy demonstration from three to **four** waypoints — a *closed loop*
(home → WP1 → WP2 → WP3 → WP4, with WP4 back beside WP1) — and, for the first time, do it in water
with a **non-zero ambient set**, i.e. check that the L1 outer loop still holds the track when the
water is moving and the legs point in very different directions (E, E, NW, SW).

**Acceptance criteria and verdict:**

| # | Criterion | Threshold | Result | Verdict |
|---|---|---|---|---|
| 1 | Mission uploaded and executed autonomously | 4/4 WPs | 4/4 (`Reached waypoint #1…#4`, `Mission Complete`) | ☑ |
| 2 | No operator intervention during `AUTO` | 0 | `AUTO` engaged once, never left until completion | ☑ |
| 3 | Cross-track error | < 1 m RMS (DGPS floor) | **0.174 m RMS**, 0.643 m max | ☑ |
| 4 | Speed tracking | mean within ±20 % of 0.18 m/s | 0.165 m/s mean (**−8 %**) | ☑ |
| 5 | Leg handover on all four legs | no overshoot > 20 % of the turn | all four corners flown; overshoot visible, §4.2 | ⚠️ |
| 6 | GNSS quality at mission start | DGPS (`Status = 4`) | **`Status = 3` (3D fix) for the first 116 s**, DGPS only from 16:39:26 | ⚠️ |
| 7 | Heading reference consistent with GNSS course | \|Δ\| < 10° RMS | **19.4° sd, 33 % of the time beyond ±20°, peaks ±45°** | ☐ |
| 8 | Vehicle does not stay armed in `AUTO` after completion | disarm or `HOLD` | **stayed armed in `AUTO` for 19 min** (until the next mission upload) | ☐ |

* **Final status:** ☐ Pass ☑ **Pass with caveats** ☐ Fail ☐ Aborted

---

## 3. Executive Summary and Event Timeline

### 3.1 Run A (the mission reported here)

**Summary.** The USV completed a **closed four-waypoint mission**: 55.38 m planned, **65.59 m flown**
in 339.8 s, all four waypoints reached inside `WP_RADIUS`, `Mission Complete` logged. Guidance quality
is the **best of the campaign so far** — **CTE RMS 0.174 m** (vs 0.218 m on the three-waypoint run and
0.240 m on the single-leg run), **mean −0.045 m**, max 0.643 m — while the ambient set of ≈ 0.01 m/s
(§6) shows up only as a **±1 % modulation of the throttle** between east- and west-heading legs, which
the speed loop absorbs completely. Speed tracking is excellent (EKF − commanded = **0.0002 m/s mean,
0.007 m/s sd**). Set against that, one new and serious instrumentation defect appears: the **reported
heading disagrees with the GNSS course by up to 45°** (§4.3, C1). The trajectory proves the boat did
**not** crab — each leg is a straight ground path (total-least-squares residual 0.04–0.11 m) — so the
**yaw channel**, not the boat, is the outlier;
until that is resolved, heading-error metrics (this report and the steering parts of A1/B1) are not
trustworthy. The two mechanical/telemetry defects of 23 Dec are unchanged: **+70.5 µs** thrust
asymmetry and an implausible **0.15 A** current reading.

**Event timeline** (UTC, from `MSG`, `MODE`, `CMD`):

| Time | Video | Mode | Event |
| ---- | ----- | ---- | ----- |
| 16:26:23 | `[-11:02]` | — | autopilot boot (`ArduRover V4.7.3`, `Pixhawk6C`); no reboot for the rest of the log |
| 16:26:44.6 | `[-10:40]` | `MANUAL` | armed, **`Warning: Arming Checks Disabled`** — first of **four** armings this session |
| 16:31:35.6 | `[-05:49]` | `HOLD` | `Radio Failsafe` → `HOLD` (mode 4); cleared 0.2 s later (bench/setup noise) |
| 16:32:26.8 → 16:32:54.6 | `[-04:58 → -04:30]` | `MANUAL` | disarm / re-arm (setup) |
| 16:35:15.5 | `[-02:10]` | `MANUAL` | **`Flight plan received`** — 5 items (home + 4 WPs); GCS re-sync messages |
| 16:36:15.6 | `[-01:09]` | `AUTO` | `Mission: 1 WP` engaged **while disarmed**; disarm at 16:36:36.5 |
| 16:37:30.2 | `[00:05]` | `MANUAL` | **armed** (`Arming Checks Disabled`); `GUIDED` 0.5 s earlier → `AUTO` 0.8 s later |
| **16:37:31.0** | `[00:06]` | `MANUAL` → `AUTO` | **mission start**, `Mission: 1 WP` — **video anchor** |
| 16:37:31.0 → 16:38:47.3 | `[00:06 → 01:22]` | `AUTO` | leg 1 → WP1 (76.3 s) |
| 16:38:47.3 | `[01:22]` | `AUTO` | **`Reached waypoint #1`** → `Mission: 2 WP` |
| 16:38:47.3 → 16:40:14.0 | `[01:22 → 02:49]` | `AUTO` | leg 2 → WP2 (86.7 s) |
| 16:40:14.0 | `[02:49]` | `AUTO` | **`Reached waypoint #2`** → `Mission: 3 WP` |
| 16:40:14.0 → 16:41:32.8 | `[02:49 → 04:08]` | `AUTO` | leg 3 → WP3 (78.8 s) |
| 16:41:32.8 | `[04:08]` | `AUTO` | **`Reached waypoint #3`** → `Mission: 4 WP` |
| 16:41:32.8 → 16:43:10.8 | `[04:08 → 05:46]` | `AUTO` | leg 4 → WP4 (98.0 s, longest and straightest) |
| **16:43:10.8** | `[05:46]` | `AUTO` | **`Reached waypoint #4`** / **`Mission Complete`** — vehicle **stays armed in `AUTO`** (C4) |
| 16:51:21 / 16:55:52 | `[13:56 / 18:27]` | `AUTO` | GCS re-connect re-sync (`New fence`, `GPS 1: probing`) — no mode change, no reboot |

*The **Video** column is `mm:ss` in <https://www.youtube.com/watch?v=rq8Lrq9q8xE>, from
`video = UTC − 16 min 37.5 s` (§1). Negative values precede the footage: the video opens **11 min 02 s
after the boot message** quoted in the first row, and 5 s before the arming that starts run A.*

> Note on the stated window: the operator's note gives "16:37 – 16:42"; the log places
> `Mission Complete` at **16:43:10.8**. The report uses log time throughout (time base from GPS
> `GWk/GMS`, fit residual σ = 14 ms).

### 3.2 Session context — two further four-waypoint missions in the same log

The same log contains two more autonomous missions, which turn this run from a demonstration into a
**repetition series** and are the reason the CTE conclusion below can be stated with more confidence
than in the previous reports.

| Run | Window (UTC) | Mission | Planned / flown | WPs | Termination |
|---|---|---|---|---|---|
| **A** | 16:37:31 – 16:43:11 | 5 items, home + 4 WPs (uploaded 16:35:15) | 55.38 / **65.59 m** | 4/4 | `Mission Complete`, armed, `AUTO` (no `HOLD`) |
| **B** | 17:02:35 – 17:09:18 | 9 items — `Takeoff`, 4 WPs, 2× `SetCamTrigDst`, `RTL` (uploaded 17:02:20) | 57.25 / **68.80 m** | 4/4 | `RTL` item executed, `Mission Complete` |
| **C** | 17:15:14 – 17:18:32 | 5 items, home + 4 WPs (uploaded 17:14:00) | 29.51 / **40.32 m** | 4/4 | operator `SMART_RTL` at 17:18:42 → `Reached destination` 17:22:23 (221 s) |

* The vehicle was **armed continuously from 16:37:30.2 to 17:13:53.7 (36 min 23 s)**, flying run A,
  sitting at zero commanded speed in `AUTO`, and flying run B — i.e. **three "runs" are one arming**
  with two mission uploads in between.
* Run B executed an **`RTL` mission item** and run C an operator `SMART_RTL`; both returned the
  vehicle, so the **return-to-home path is exercised** for the first time.
* At 17:24:11.3 the RC link dropped again → **`HOLD`** (mode 4), `Radio Failsafe Cleared` at 17:24:16.3
  (**C6**: `FS_ACTION = 2` should give `RTL`). The log ends at 17:25:00 with the vehicle **still
  armed**.

---

## 4. GNC Analysis

![Trajectory](../figures/2026-12-26_1637/1_trajectory.png)

*Figure 1 — the four-leg closed loop in the local ENU frame (run A in blue; runs B and C in grey/olive
as session context). Legs run E → E → NW → SW, so the vehicle flew **four markedly different
headings** in one mission — which is what makes the current estimate in §6 possible.*

![Cross-track](../figures/2026-12-26_1637/2_cte.png)

*Figure 2 — distance to the active waypoint and cross-track error. The four handovers are the green
dotted lines; `WpDist` returning to 0 at each of them is the geometric proof of arrival.*

### 4.1 Guidance (outer loop, L1)

| Metric (mission window) | Value |
|---|---|
| Path / planned | **65.59 m** (armed window 65.64 m) / 55.38 m — ratio **1.185** |
| Cross-track error | mean **−0.045 m**, \|mean\| 0.118 m, **RMS 0.174 m**, max 0.643 m |
| Leg durations | 76.3 / 86.7 / 78.8 / 98.0 s |
| Commanded / achieved speed | 0.146 m/s (mean, incl. WP slowdowns) / **0.165 m/s SOG** mean, 0.341 max |

**Per-leg detail** (cruise window = middle 40 % of each leg, i.e. clear of both corners):

| Leg | Bearing | Duration | CTE RMS (whole / cruise) | CTE max | Reported heading error (cruise) | Mean throttle |
|---|---|---|---|---|---|---|
| 1: home → WP1 | 93.8° (E) | 76.3 s | 0.144 / 0.067 m | 0.412 m | −1.6° | 10.7 % |
| 2: WP1 → WP2 | 84.8° (E) | 86.7 s | 0.098 / 0.119 m | 0.216 m | −0.2° | 10.6 % |
| 3: WP2 → WP3 | 304.8° (NW) | 78.8 s | 0.238 / 0.052 m | 0.633 m | +19.1° | 8.7 % |
| 4: WP3 → WP4 | 234.8° (SW) | 98.0 s | 0.222 / 0.115 m | 0.643 m | −19.4° | 9.5 % |

**Read.** The **mean cross-track error is −0.045 m** and the RMS 0.174 m is *below* the 0.218 m of the
three-waypoint run and the 0.240 m of the single-leg run: four legs, a closed loop and a moving water
mass produced the **least** cross-track of the campaign. The CTE is not distributed evenly — legs 3
and 4 carry almost all of it (0.238 and 0.222 m RMS, maxima 0.63/0.64 m) while legs 1 and 2 sit at
0.14/0.10 m. That split is **not** a current effect (§6) and **not** a sensor offset: it is the same
corner-transient structure already identified as **B1** — the cross-track is acquired *during* the
turn onto the new bearing and then removed along the leg (cruise CTE on legs 3 and 4 falls to 0.052
and 0.115 m).

**Turn response at each handover** (max \|yaw rate\| in the 15 s after the WP, and the residual heading
error 12–15 s after it):

| Handover | Max \|yaw rate\| | Residual heading error |
|---|---|---|
| WP1 (turn ~40°) | 4.1 °/s | −6.0° |
| WP2 (turn ~220°) | 14.4 °/s | +31.3° |
| WP3 (turn ~70°) | 14.4 °/s | +9.9° |

### 4.2 Attitude and steering rate

| Metric | Value | Reference |
|---|---|---|
| Yaw-rate RMS / max | **3.62 / 14.39 °/s** | `ATC_STR_RAT_MAX = 120 °/s` ⇒ **3 % / 12 %** |
| Thruster differential used | −114 … +158 µs (**39.5 %** peak of ±400 µs) | `MOT_THR_MAX = 50 %` |
| Roll mean / σ, pitch mean / σ | **+11.65°** / 0.06°, **−2.18°** / 0.07° | **constant attitude offset** (C8) — the tilted Pixhawk mount, not motion |
| Gains | `ATC_STR_RAT_P 0.20` / `I 0.05` / `D 0.01` / `FF 0.20`, `ATC_STR_ANG_P 2.0` — **unchanged since 23 Dec** | — |

**Read.** The vehicle again uses **a tenth of the available yaw rate** and less than **40 % of the
differential authority**, so nothing here is authority-limited; every corner is a **damping** question
(`ATC_STR_RAT_D`), exactly as concluded for B1 on 23 Dec — and *not* addressed in the three days
between the two sessions. One new observation, and it is *not* motion: the attitude solution reports a **constant +11.65° roll and
−2.18° pitch** (σ 0.06°/0.07°) for the entire mission, identical in all three missions of the session
and already present with the thrusters at rest. Three days earlier the same airframe sat at **+4.0°**
roll. The offset is *immovable*: median roll is **11.66 / 11.65 / 11.63 / 11.66 / 11.62°** in the
pre-arm, mission-A, unpowered-drift, mission-B and mission-C windows respectively (inter-quartile
σ **0.04–0.11°**), 96.5 % of all 171 370 samples fall in **11.0–12.3°**, and the only deviations in the
whole log are the 40 s of instrument start (hull in hand, pitch −14.4°) and the 60 s of recovery at the
end. It is therefore a **static attitude offset**, not heeling, not waves and not thrust. With the CAD
waterplane now available the list can be made quantitative: the hull floats on four
Ø90 mm tubes (34 % immersed at 2.6 kg, draft ≈ 34 mm), which gives `BM = I/∇ ≈ 0.072 m` and — taking
the buoyancy to be carried by the tubes alone, as the model does — a metacentric height of only
**GM ≈ 0.11 m**. *If* the offset were a real list, 11.65° of heel would need
`M = W·GM·tan θ = 25.5 · 0.106 · 0.206 ≈ **0.56 N·m**`, i.e. a **lateral CoG offset of ~22 mm** — and
in that attitude one float row would sit **≈ 48 mm** deeper than the other, which would be *plainly
visible* on a 0.47 m beam. (It is not: the cause is the mount — see below.) Two consequences follow:

* A **22 mm** CoG offset is plausible for a battery or a camera, but the CAD assembly puts the CoM on
  the centreline **by construction** (x = 0), so a real list means the built boat differs from the
  model — not a hull defect, an assembly datum. (Moot for this session: see the mounting cause below.)
* Countering a real 0.56 N·m list from the thrusters would need **≈ 3.1 N per side**, i.e. *more than
  one thruster's entire 3.0 N capability* (and even with `GM` wrong by a factor of two, 1.5–3 N —
  half to all of it). The controller is applying 70 µs of differential
  (≈ 8 % of authority), so **C2 is not the boat fighting C8** — the two anomalies are independent.

The **parameter route is closed**, and this is new: `AHRS_TRIM_X = AHRS_TRIM_Y = 0.000` on *both*
days, so no level trim was ever applied; the accelerometer calibration (`INS_ACCOFFS_*`,
`INS_ACCSCAL_*`, `INS_ACC2*`, `INS_ACC3*`) is **bit-identical** between 23 and 26 Dec, so no accel
calibration was run in between; `AHRS_ORIENTATION = 20` and `INS_TRIM_OPTION = 1` are unchanged. A
940-parameter diff over the two sessions differs in only 16 entries, and all of them are boot-time
values (gyro offsets and calibration temperatures — which have no effect on a static tilt —, baro
ground pressure, `COMPASS_DEC` from autodec, and the mission/statistics counters). **The 7.64° step
therefore happened in the hardware, not in the configuration.**

**Cause identified (operator, 2026-12-29).** The Pixhawk is **mounted off-centre on the port side**
and held down with **straps that are not tight**, so the board does not sit square to the deck. That
is exactly the signature the logs show: a **static tilt of the accelerometer frame** — which is what
the reported attitude is derived from — moving between sessions by however much the board was
re-strapped, with no parameter touched and with pitch almost unaffected (the straps tilt it mostly in
roll). **C8 is therefore a mounting error of the flight controller, not a list of the hull.** Two
consequences:

* The hull is (to the accuracy of this statement) **level in the water**, so the **0.56 N·m / 22 mm
  lateral CoG offset / 48 mm float-row difference** computed above is a **sensitivity**, not a
  finding: it says how *little* off-centre mass it would take to produce a real list, and it is the
  number to compare against once the board sits square and the true attitude is known. Equally, it
  removes water-in-a-float-tube from the (small) list of suspects for this session.
* The magnitude is consistent with hardware handling rather than anything aerodynamic or
  hydrodynamic: +4.00° on 23 Dec and +11.64° on 26 Dec, both constant to σ ≤ 0.11° within their own
  session, i.e. the board simply sat differently after the boat was re-rigged between the two days.
  Nothing about the hull changed and the vehicle's behaviour did not change with it.

**What it does to the rest of this report.** Nothing quantitative: L1 works in the horizontal plane
from GNSS position and course, so cross-track, speed, thruster PWM and energy are untouched, and C2
(the +70.5 µs differential) is unrelated — a wrong attitude reference does not command differential
thrust on a skid-steer hull. It does, however, **contaminate C1** (§4.3): a roll reference that is
wrong by φ rotates the magnetometer into a wrongly-tilted horizontal plane, injecting a heading error
of order `atan(tan I · sin φ)` — ≈ **17°** at φ = 11.65° and ≈ **6°** at the 4° of 23 Dec, over a
magnetic inclination I ≈ 57° for northern Portugal. That is the right order and the right *ratio*
(the predicted growth is `tan 11.65 / tan 4.0 = 2.95×`, the observed growth of the heading-vs-course
sd is **2.2×**), so part of C1 is probably the same mounting error seen on a second channel. Fixing
the mount and re-flying one mission is the cheapest test of that hypothesis.

### 4.3 Attitude reference vs GNSS course — anomaly C1

| Metric (run A, cruise samples, speed > 0.13 m/s) | Value |
|---|---|
| Δ = reported heading (`ATT.Yaw`) − GNSS course (`GPS.GCrs`) | mean **+3.2°**, sd **19.4°**, p5/p95 **−34.1° / +37.1°** |
| Time with \|Δ\| > 20° | **33.5 %** |
| Same metric on the 23 Dec log (both runs) | mean −0.9°, sd **9.0°**, \|Δ\| > 20° only **1 %** |

![Heading](../figures/2026-12-26_1637/3_heading_speed.png)

*Figure 3 — reported heading, GNSS course and LOS bearing (top), speeds (middle), and their difference
(bottom). The reported heading **ramps away from the course within each leg** and snaps back at the
next handover.*

**Why this is an instrument fault and not a real crab.** Three independent facts rule out a physical
explanation:

1. The **path** along each leg is a straight line: total-least-squares residual **0.110 m sd /
   0.287 m max** on leg 3, **0.042 / 0.093 m** on a 40 s section of a run-B leg. A hull crabbing 45°
   would show a lateral excursion of metres.
2. The **course over ground agrees with the geometry**: the position-derived course (≈ 302° on leg 3)
   and `GPS.GCrs` (297–309°) agree with the leg bearing; only `ATT.Yaw` (314 → 348°) departs from them.
3. A 45° crab needs a cross-flow of ≈ 0.17 m/s, and therefore ≈ 2× the thrust (water speed
   0.24 m/s instead of 0.17). The observed throttle on that leg is the **lowest** of the twelve legs
   (8.7 %) — the opposite of what a crab would demand.

**Consequence for the report (and for the previous two).** The reported heading error cannot be read
as a steering error. Cross-track, speed and all power results are GNSS- or actuator-derived and are
**unaffected**. The steering conclusions of run 01/02 (`A1`, `B1`) rest on the same channel and must be
**re-qualified** once C1 is closed — the qualitative conclusion ("gain-limited, not authority-limited")
is supported by the yaw-rate and PWM evidence independently, but the *magnitude* of the heading error
quoted there is not.

**Candidate causes** (not separable with this log — see §8):

0. **A tilted attitude reference (now the leading candidate).** The Pixhawk sits off-centre on the port
   side on loose straps (§4.2) and reports a constant **+11.65°** roll that the hull does not have. A
   wrong roll reference rotates the measured magnetic vector into a wrongly-tilted horizontal plane and
   therefore biases the *yaw* by up to `atan(tan I · sin φ) ≈ 17°` at this tilt (≈ 6° at the 4° of
   23 Dec), varying sinusoidally with heading. It is the only candidate that predicts both the
   **magnitude** and the **2.2× growth** of the scatter between the two sessions (predicted
   `tan 11.65/tan 4.0 = 2.95×`). It is also the only one that can be tested for free: square the board,
   fly one 3-WP mission, re-run this metric.
1. **Magnetic interference from thruster currents.** `COMPASS_PMOT_EN = 0`, i.e. no motor compensation;
   the yaw ramps monotonically *within* a leg while the throttle is held constant — the signature of a
   slowly saturating magnetometer offset rather than a constant bias. (Note that a tilt error does
   *not* ramp within a leg, so this mechanism is still needed to explain the ramp; the two may both be
   present.)
2. **Compass / EKF yaw fusion fault.** No compass recalibration was done between sessions
   (`COMPASS_OFS*` identical), so a new magnetic environment (hull fitted, battery moved, a metal
   object near the puck) is plausible.
3. **`GPS.GCrs` degradation at 0.17 m/s.** Rejected: the position-derived course is independent of the
   Doppler solution and agrees with it.

---

## 5. Propulsion, Power and Energy

![PWM](../figures/2026-12-26_1637/4_pwm.png)

*Figure 4 — thruster PWM and the differential `C1 − C3`.*

| Metric (mission window) | Value | Reading |
|---|---|---|
| Throttle out | −14.0 … +19.8 % | far from `MOT_THR_MAX = 50 %` |
| PWM C1 (right, `SERVO1_FUNCTION=73`) | 1454 … 1604 µs, mean **1552.3** | centre **+52 µs** above trim, even at zero demand |
| PWM C3 (left, `SERVO3_FUNCTION=74`, reversed) | 1445 … 1568 µs, mean **1481.7** | left thruster consistently slower |
| Differential | −114 … +158 µs, mean **+70.5 µs** | **39.5 %** of ±400 µs authority |
| Commanded / EKF / GPS speed | 0.146 / 0.155 (0.292 max) / **0.165 m/s** (0.341 max) | EKF tracks the command to 0.0002 m/s mean |

**Read.** The **+70.5 µs** mean differential is the third consecutive measurement of the same
asymmetry (**+67 µs** on 23 Dec 16:50, **+71.7 µs** on 23 Dec 16:54, **+70.5 µs** here) and its spread
across twelve legs of three different missions is only ±7 µs (1 sd). That is now a **calibrated constant of
the vehicle**, not a finding: it is the mechanical signature (**C2**) that must be trimmed out before
any further steering tuning, because a steady yaw bias and an under-damped rate loop are
indistinguishable in the heading channel — the very channel C1 has just invalidated.

![Power and GNSS](../figures/2026-12-26_1637/5_power_gnss.png)

*Figure 5 — pack voltage, current and GNSS quality over the mission.*

| Metric | Value | Verdict |
|---|---|---|
| Pack voltage | 24.44 → 24.34 V, min 24.29 V | ✅ 4.05 V/cell min (6S) — pack **fully charged**, unlike 23 Dec (23.41 V) |
| Current | mean **0.15 A**, max 0.39 A | ❌ still implausible (**C3**) |
| Energy | **0.355 Wh** (≈ 15 mAh) over 339.8 s | ⚠️ lower bound only |
| Efficiency | 0.355 Wh / 65.59 m ⇒ **5.4 mWh/m** (vs 7.1 and 15.5 on 23 Dec) | ⚠️ indicative — trend is "longer mission, lower cost per metre", as start/stop dominates |
| Specific energy | **5.4 mWh/m ÷ 2.6 kg ⇒ 2.1 mWh/(kg·m)** | ⚠️ the only mass-normalised figure in the campaign; usable for comparison once C3 is closed |
| GNSS | sats 17 / **18.8** / 20, HDOP 0.67–0.75 | ✅ receiver healthy |
| Fix type | **`Status = 3` (3D) for the first 116 s**, `Status = 4` (DGPS/SBAS) from 16:39:26 | ⚠️ **C5** — the first leg was flown without DGPS |
| Vibration | max **0.706**, zero clipping | ✅ no accelerometer saturation (0.442 on 23 Dec) |

**What the design data changes.** With mass and geometry now on record — the CAD export gives **2.59 kg**
all-up, corroborating the operator's figure — three things that were only qualitative become
checkable:

* **The thrusters are barely loaded.** Installed thrust is **6.0 N** (2 × 3.0 N) against a weight of
  **25.5 N**, so **T/W = 0.235**: this hull cannot climb a beach, and full throttle is only a quarter
  of its own weight. At cruise the throttle sits at ~10 % of full, which by `thrust ∝ throttle²`
  is of order **0.06 N total** — against a frictional resistance of the same order
  (`Rf ≈ ½ρv²SCf` with S ≈ 0.3 m² wet, λ-laminar to turbulent → **0.02–0.06 N**). The two agree,
  which is the strongest available evidence that the boat is running *as designed* at cruise and that
  the 0.15 A current reading (C3), not the drag, is what is wrong.
* **The hull is deeply sub-critical.** With the real LOA of 0.387 m the Froude number at cruise is
  `0.165/√(9.81·0.387) = 0.085`, i.e. **23 % of the hull speed** (Fr ≈ 0.4 ⇒ 0.78 m/s). Nothing is
  near a regime boundary, which is why the speed loop looks so well-behaved (§4.2) and why the turns,
  not the straights, dominate the cross-track error.
* **Inertia is negligible against the loop bandwidths.** At 2.6 kg the momentum at cruise is
  0.43 kg·m/s and the kinetic energy 0.035 J. The corner overshoot in §4.1 is therefore *not*
  a momentum problem — a 0.9 m radius turn at 0.165 m/s demands only 0.03 m/s² of lateral
  acceleration — it is loop tuning plus the C1 reference error, exactly as §9.4 orders the fixes.
* **The energy figure is now normalisable.** 2.1 mWh/(kg·m) is a figure of merit that survives a hull
  or ballast change; the raw mWh/m does not. It remains a **lower bound** while C3 stands, and it
  should not be quoted outside this report until the current sensor is calibrated.

---

## 6. Current Conditions — quantifying the ambient set

The test was announced as a check of behaviour "in current conditions". The water is not instrumented,
so the set has to be inferred from the vehicle itself, by two methods that share no data.

**Method A — free drift.** With the thrusters at neutral (both PWM means within 2 µs of 1500) the hull
is a drifter: its displacement over the window is the water displacement. Four quiet windows totalling
**441 s**:

| Window | Duration | Drift vector | Magnitude | Direction |
|---|---|---|---|---|
| 16:31:33 – 16:32:23 | 50 s | −6.0, +0.2 mm/s | 6.0 mm/s | 272° |
| 16:33:24 – 16:36:15 | 171 s | −14.6, −2.9 mm/s | **14.9 mm/s** | 259° |
| 16:58:23 – 17:01:23 | 180 s | −7.3, +0.1 mm/s | 7.3 mm/s | 270° |
| 17:22:43 – 17:23:23 | 40 s | −9.6, +3.1 mm/s | 10.1 mm/s | 288° |
| **weighted mean** | **441 s** | **−10.2, −0.8 mm/s** | **10.2 mm/s** | **266°** |

**Method B — thrust required as a function of heading.** Twelve legs across three missions, averaged
over the middle 40 % of each leg (clear of corners), at equal *commanded* speed:

```
throttle_out[%] = 9.89 + 1.04·sin(bearing) − 0.00·cos(bearing)      R² = 0.86,  residual sd = 0.31 %
```

i.e. heading **east** costs **+1.04 %** of throttle and heading **west** the same amount less, at the
same commanded speed. That is a boat pushing against a set that runs **westward**. Interpreting it
through the steady-state relation thrust ∝ (water speed)² gives an equivalent set of
**≈ 0.008 m/s** (1.04/10.04 × 0.166 / 2).

![Current](../figures/2026-12-26_1637/6_current.png)

*Figure 6 — left: mean throttle vs leg bearing over the 12 legs (colour = achieved speed) with the
first-harmonic fit; right: free-drift vectors of the four quiet windows.*

**Conclusion.** Two independent methods agree, in **magnitude to within 25 %** (0.010 vs 0.008 m/s)
and in **direction** (both ≈ W): the ambient set on 26 Dec was **≈ 1 cm/s (0.01 m/s) toward ≈ 266°**,
i.e. **about 6 % of the 0.18 m/s mission speed**. Three consequences follow, and they matter more than
the number itself:

1. **The speed loop absorbs it completely.** The achieved-minus-commanded speed has no significant
   bearing dependence (+0.005 sin, R² 0.34, residual sd 0.005 m/s), so the vehicle did not drift
   sideways: the CTE of §4.1 is a *controller* result, not a current artefact.
2. **It cannot explain anything large.** A set of 1 cm/s can produce at most a 3–4° crab at mission
   speed — it is an order of magnitude too small to explain the 20–45° heading discrepancy of C1
   (which would need ≈ 0.17 m/s), and far too small to explain the corner overshoot.
3. **It is still below the resolution of a single measurement.** One 40 s window has a GNSS noise
   floor of the same order as the signal; only the *aggregation* of four windows (441 s) plus the
   independent thrust method produces a defensible number.

---

## 7. Anomalies, Root Cause and Next Actions

| ID | Finding | Evidence | Root cause / hypothesis | Severity |
|---|---|---|---|---|
| **C1** | **Reported heading departs from the GNSS course by up to 45°**, ramping within each leg and resetting at each handover | §4.3 (sd 19.4°, 33 % of time beyond ±20°; path straight to 0.11 m RMS; throttle argues against a crab) | compass / EKF yaw estimate, not the boat. **Two contributors:** (i) the **tilted FC mounting** (C8) biases yaw by up to `atan(tan I·sin φ) ≈ 17°`, sinusoidal in heading — it explains the 2.2× growth of the scatter since 23 Dec (6° at 4° of tilt, predicted ratio 2.95×); (ii) motor-induced magnetic interference (`COMPASS_PMOT_EN=0`) explains the *ramp within a leg* | **High** (invalidates the heading channel) |
| **C2** | Thruster asymmetry **+70.5 µs** mean, left thruster slower | §5 (third consecutive measurement: +67, +71.7, +70.5 µs) | mechanical (thrust/drag mismatch) or steering trim; unchanged since 23 Dec | **Medium** |
| **C3** | Current telemetry implausible: **0.15 A** mean at 24.4 V while cruising | §5 | `BATT_AMP_PERVLT`/`BATT_AMP_OFFSET` wrong, or the sensor is not in the power path | **Medium** (blocks energy budgeting) |
| **C4** | Vehicle **stayed armed in `AUTO` after `Mission Complete`** for 19 min, then flew two more missions on the same arming (**36 min 23 s armed**); log ends **armed** in `HOLD` | §3.1, §3.2 | `MIS_DONE_BEHAVE = 1` not reflected in the mode; no automatic disarm; operator discipline | **Medium** (safety) |
| **C5** | Mission started on a **3D fix** (`Status = 3`) and upgraded to DGPS at 16:39:26, i.e. 116 s after `AUTO` | §5 | GPS still converging at launch; the first leg was flown on the coarser solution | **Low/Medium** |
| **C6** | RC failsafe produced **`HOLD`** — `ModeNum = 4` (16:31:35, 17:24:11) — although `FS_ACTION = 2` (RTL) | §3.2 | same discrepancy as A-series/B-series — observed behaviour overrides the parameter. *Nomenclature:* earlier versions of this report called the mode `LOITER`, which is the **Copter** name for mode 5; in the **Rover** enum mode 4 is `HOLD`. The finding is unchanged | **Medium** |
| **C7** | **`Arming Checks Disabled`** on all four armings of the session | §3.1 | procedure | **Low/Medium** (procedure) |
| **C8** | Constant **+11.65° roll / −2.18° pitch** attitude offset for the whole session (thrusters at rest and at cruise) vs **+4.0°** roll on 23 Dec | §4.2, §5 | **Solved — mounting error, not the boat.** The Pixhawk is mounted off-centre to port on **loose straps** and does not sit square to the deck (operator, 2026-12-29); the reported attitude inherits that tilt. Configuration was already ruled out (`AHRS_TRIM = 0`, accel cal bit-identical, 940-param diff clean). The hull is level in the water; the 0.56 N·m / 22 mm CoG / 48 mm float-row figures are a **sensitivity**, not a finding. Also feeds C1 | **Low** (attitude reference only; fix the mount) |

**What did *not* happen:** no mission abort, no mode change during the four `AUTO` legs, no GNSS
degradation in flight (17–20 sats, HDOP ≤ 0.75), no vibration clipping, no loss of position estimate,
and **no cross-track divergence across four handovers** — including WP4, which sits 7 m from WP1 and therefore
forced the tightest corner of the series.

---

## 8. Next Actions

| # | Action | Owner | Priority | Acceptance |
|---|---|---|---|---|
| 1 | **Re-seat the Pixhawk** on a flat, rigid pad with tight straps, square to the deck (C8), and verify on a bench that `ATT.Roll`/`ATT.Pitch` read < 0.5°; then **re-fly one mission and re-measure C1** before any further steering work. If the within-leg ramp survives, also log `MAG`/`MAG2`/`XKF3` yaw innovations and redo the compass calibration on the water at cruise throttle | Mechanical → Sensors | **P1** | attitude level on the bench; Δ(heading − GNSS course) < 10° sd, no ramp within a leg |
| 2 | Re-derive the heading metrics of runs 01 and 02 once C1 is closed; publish a one-page correction if the steering conclusions change | Analysis | **P1** | A1/B1 magnitudes re-stated |
| 3 | **C2 only, now that C8 is closed:** measure the static thrust asymmetry on the rig (and confirm `SERVO1_TRIM`/`SERVO3_TRIM` at 1500), since the +70.5 µs bias is no longer attributable to the attitude reference | Mechanical | **P1** | \|differential mean\| < 20 µs at cruise |
| 4 | Configure a post-mission behaviour so the vehicle does not sit armed in `AUTO` (C4): `MIS_DONE_BEHAVE` verified in SITL, plus auto-disarm | Autopilot config | **P1** | mission end ⇒ `HOLD`/disarm within 5 s |
| 5 | Calibrate the current sensor against a known load (C3) | Power | P2 | ±5 % vs bench ⇒ Wh figures usable |
| 6 | Reconcile `FS_ACTION = 2` with the observed `HOLD` (C6) | Autopilot config | P2 | documented behaviour = parameter |
| 7 | Only launch `AUTO` after `GPS.Status = 4` (C5); add it to the pre-flight checklist | Procedure | P2 | no mission started on a 3D fix |
| 8 | Add damping to the steering-rate loop (`ATC_STR_RAT_D`, then `ATC_STR_RAT_P`) — **after** 1 and 3 | GNC | P2 | corner CTE < 0.15 m RMS, no overshoot > 20 % |
| 9 | Install a **water-speed sensor** (paddlewheel) — without it the current of §6 can only be inferred indirectly | Sensors | P3 | direct SOW measurement, current separated from thrust response |
| 10 | Acquire an RTK base/rover pair before any further accuracy claim | Test | P3 | `GPS.Status = 6` during `AUTO` |
| 11 | **Finish the vehicle data sheet** — the CAD now supplies mass, geometry, CoM and thrust limits (Appendix C); what is still missing is the *as-built* confirmation and the hardware that neither CAD nor log contains: pack chemistry/capacity/C-rate and measured mass, motor/ESC/propeller model, **measured static thrust per thruster**, compass model and its distance from the power cabling | Mechanical | P2 | §1 of the next report filled with no *not recorded* entries |
| 12 | ~~Settle C8~~ **Done: C8 is the loose-strap mounting of the Pixhawk** (operator, 2026-12-29). Remaining work: re-seat the board on a **flat, rigid pad with tight straps**, square to the deck, and verify on a level bench that `ATT.Roll`/`ATT.Pitch` read **< 0.5°** before the next arming — `AHRS_TRIM` is 0 on both days, so no trim or level calibration is needed once the board is physically square | Mechanical | **P1** | attitude reads level; then re-run audit 15 |
| 13 | **Calibrate the simulator against this log before using it to design v2**: fit `xU` to the measured 0.165 m/s at ~10 % throttle (the current `−5 N/(m/s)` predicts ~14× the plausible resistance) and fit the thrust coefficient to a bench static-thrust measurement; then re-run the throttle curve and check it reproduces §5 | Sim / GNC | P2 | sim throttle curve within 20 % of the water data at cruise |
| 14 | Log **`SERVOx_MIN/MAX/TRIM` and the thruster alignment** at the next session — the +70.5 µs bias is now the only vehicle constant known to ±7 µs, and it must be separable from `SERVO1_TRIM` before any damping is tuned | Config | P2 | bias attributed to trim or to hardware |
| 15 | **Re-fly one 3-WP mission after the mount fix and re-compute C1** (heading vs course sd, and the within-leg ramp) — this is the free test of whether the tilt was a real contributor to the heading error, and it re-qualifies the heading figures of the two 23 Dec reports | GNC | **P1** | sd of `ATT.Yaw − GPS.GCrs` back to ≤ 9° with no ramp |

---

## 9. Critical Review and Conclusion

### 9.1 What the run establishes

| Claim | Evidence | Strength |
|---|---|---|
| A closed **four-waypoint** mission executes autonomously, end to end | 4/4 `Reached waypoint`, `Mission Complete`, no mode change | **Strong** — binary log evidence |
| Guidance quality **improves** with more legs | CTE RMS **0.174 m** over 4 legs vs 0.218 m (3 legs) and 0.240 m (1 leg); mean −0.045 m | Moderate — same vehicle, same gains, three missions |
| The CTE is **not** a current artefact | set = 0.010 m/s (§6); achieved-minus-commanded speed has no bearing dependence (R² 0.34) | **Strong** |
| Speed control is not the weak link | EKF − commanded = **0.0002 m/s mean**, 0.007 sd, across 12 legs | **Strong** |
| The ambient set is **≈ 1 cm/s toward ≈ 266°** | two independent methods agree to 25 % in magnitude and in direction | Moderate — indirect, but cross-validated |
| The remaining CTE is a **corner** effect | legs 3/4 whole-leg 0.238/0.222 m vs cruise 0.052/0.115 m | **Strong** |
| The thrust asymmetry is a **fixed property** of the vehicle | +67 / +71.7 / +70.5 µs, ±7 µs (1 sd) across 12 legs | **Strong** |

### 9.2 What the run does not establish

* **Anything about heading.** C1 invalidates the heading channel for this run; the true steering
  quality is *unknown* until it is closed. This also weakens the A1/B1 conclusions of the previous
  reports.
* **Absolute accuracy.** Still `DGPS` (and for the first 116 s only 3D): a 0.174 m CTE is inside the
  receiver noise of the day; only relative comparisons are valid.
* **Energy and endurance.** 0.355 Wh from a 0.15 A reading is a lower bound and nothing more; the
  5.4 mWh/m figure must not be quoted as an efficiency.
* **"Open water".** The site is the **Barragem da Queimadela** reservoir, and the logged track is
  35 m × 26 m in it — the same water body as the 23 Dec runs. The mission is a *closed loop in a small
  basin*, not an open-water transit; nothing here tests the outer loop at range, with wind, or with a
  current comparable to boat speed.
* **Safe termination.** All the mission-termination items failed again: armed idle after completion
  (C4), `HOLD` instead of the configured `RTL` (C6), arming checks off (C7), and a log that ends with
  the vehicle armed.
* **The +11.65° is not a hull measurement.** It is the **loose-strap mounting of the Pixhawk**
  (operator, 2026-12-29), so nothing in this report says the hull floats level *or* listed — the
  waterline, draft per float row and CoG remain unmeasured, and the GM ≈ 0.11 m chain is a design
  calculation (Appendix C) that has never been compared with a measured attitude.
* **Repeatability of the *whole* mission.** Runs A/B/C are three *different* mission files (5, 9 and 5
  items, different geometry), flown with two uploads in between; they are useful repeats of *legs*,
  not of *a mission*.
* **The hull's hydrodynamics.** Mass and geometry now come from the CAD export (2.593 kg, LOA
  0.387 m, beam 0.470 m — Appendix C), which settles the *design* values but not the *as-built* ones:
  whether the finished boat matches the model's 34 mm draft, wetted surface and CoM is unverified.
  This matters because the resistance figures in §5 are an estimate from flat-plate friction, and
  because the simulator that would otherwise fill the gap carries a **guessed** drag coefficient
  (`xU = −5 N/(m/s)`) which predicts ≈ **0.83 N** at cruise — roughly **14×** the friction estimate,
  and consistent with the fact that the model needs RC3 ≈ 1630 µs to make 0.165 m/s where the boat
  needs ≈ 1520 µs. Neither the boat's drag nor the model's thrust coefficient has been measured.

### 9.3 Critique of the test design and conduct

1. **The most important defect of the campaign was found by accident.** The C1 check (heading vs GNSS
   course) exists in no acceptance criterion; it emerged from plotting the data. Had the run been
   reported from the standard metrics alone, a 45° heading discrepancy would have been published as
   "steering error" — and tuning would have been applied to the wrong subsystem. That test is now a
   criterion (§2, #7) and should be automated in the metrics script.
2. **Three days passed between runs without closing B1/B3** (§7 of the previous report): the steering
   damping is unchanged, the current sensor is unchanged, `MIS_DONE_BEHAVE` is unchanged, and the
   arming-check bypass was repeated on all four armings. The autonomy stack is being exercised faster
   than its defects are being closed — this run adds a fourth mission type to a list of unresolved
   items rather than retiring one.
3. **The "current conditions" hypothesis was tested but not instrumented.** The §6 result is a good
   piece of inference from two weak channels; with a paddlewheel it would have been a measurement. The
   inference is also structurally limited: both methods assume a steady, uniform field, and neither can
   separate a real set from a heading-dependent thrust nonlinearity.
4. **Mission design is still corner-dominated.** Legs of 12–15 m at 0.17 m/s are shorter than the
   distance an under-damped loop needs to settle, so most of the CTE is acquired in the four corners.
   The mission is an excellent *test rig* for the turn behaviour and a poor qualification of cruise
   guidance.
5. **The session was one arming of 36 minutes with three missions.** That is efficient for data and
   poor for safety hygiene: a fault at minute 30 has no clean state to fall back to, and the log ends
   with the vehicle armed in `HOLD` after an RC failsafe.
6. **The title over-claims.** "Open water" is not supported by the track extent; "current conditions"
   is supported, but at 1 cm/s — 6 % of boat speed — which is a mild test of the outer loop. Reporting
   the number rather than the phrase is the right correction, and it is what §6 does.
7. **Provenance is excellent.** Zero parameter change vs 23 Dec (verified over 940 parameters), three
   missions in one log, all metrics reproducible from one script (`analysis/metrics.py --run 2026-12-26_1637`) with
   the UTC fit stored in the report. This is the part of the process that is working and should not be
   traded away.

### 9.4 Order in which the defects must be closed

§8 ranks by risk; the sequence below ranks by **dependency** — what must be true before the next
measurement means anything.

| Order | Item | Why here |
|---|---|---|
| 1 | **C8 → C1** (one job) | They are now known to be the same job: square the Pixhawk on tight straps, verify level on the bench, re-fly one mission and re-measure the heading channel. That single session both clears the attitude reference and tests the tilt explanation of C1 — the cheapest fix on the list and the one that unblocks every heading-derived number in all three reports. |
| 2 | **C2** thrust asymmetry | Unrelated to the mount (a wrong attitude reference does not command differential thrust on a skid-steer hull), and it must be bounded before a `D` term is tuned: a `D` term cannot remove a bias, and a bias and a damping deficit look identical in a channel that is currently biased. |
| 3 | **C3** current sensor | Needed to validate the C2 mechanical fix and to make §6 method B (thrust-based) quantitative. |
| 4 | **C4 / C6 / C7** termination, failsafe, arming checks | Independent of the above; must be closed and verified in SITL *now*, because the next water session should not repeat them. |
| 5 | **C5** DGPS gate | A checklist item, closes in a minute. |
| 6 | **RTK + paddlewheel** | Prerequisites for any accuracy or current claim, not nice-to-haves. |

### 9.5 Conclusion

This is the **best-performing run of the campaign and the least trustworthy to interpret**. Guidance
and speed control are demonstrably sound — four legs, a closed loop, CTE RMS 0.174 m and a 1 cm/s set
absorbed without measurable penalty — and every corner still shows the same gain-limited structure as
before. But the run also reveals that the **yaw channel, on which all steering reasoning has been
built, is off by up to 45°**, and that the single most important number in a navigation test is
therefore not available. The correct reading of `USV-20261226-01` is:

> **Navigation: qualified for mission execution in this basin. Steering: unqualified (C1). Safety
> behaviour: unqualified (C4, C6, C7). Energy: unmeasured (C3).**

**Recommended sequence for the next campaign.** (0) Mechanical, ten minutes: **re-seat the Pixhawk**
square on a flat, rigid pad with tight straps and confirm `ATT.Roll`/`ATT.Pitch` < 0.5° on a level
bench — C8 turned out to be exactly that, and with it a plausible slice of C1, so a single mounting
fix may recover most of the heading channel before a single sensor calibration is attempted.
(1) Bench: compass calibration with the thrusters energised, static thrust measurement, current-sensor
calibration. (2) SITL: `MIS_DONE_BEHAVE` and
failsafe action verified on the replay of this log. (3) Water, *same* mission file flown twice, on a
DGPS fix, arming checks enabled, with `MAG`/`XKF` logging on. (4) Water, the same mission in **reverse
order** — the decisive test that the residual CTE is turn-direction dependent. (5) Only then: longer
legs in genuinely open water, with RTK and a water-speed sensor.

**Verdict.** Run `USV-20261226-01`: **pass with caveats — mission achieved, instrument confidence
regressed.** The vehicle is ready for more missions; the *instrumentation* is not yet ready to judge
them.

---

## Appendix A — Reproducibility

```bash
cd argus_v1
uv run python analysis/metrics.py --run 2026-12-26_1637      # metrics/2026-12-26_1637.json + figures/2026-12-26_1637/1..6.png
```

Phase constants (boot-relative seconds, read from `MSG`/`MODE`):

| Event | `t` [s] | UTC |
|---|---|---|
| arm | 667.0 | 16:37:30.2 |
| `AUTO` | 667.8 | 16:37:31.0 |
| WP1 | 744.1 | 16:38:47.3 |
| WP2 | 830.8 | 16:40:14.0 |
| WP3 | 909.6 | 16:41:32.8 |
| WP4 / complete | 1007.6 | 16:43:10.8 |

Repeats (used in §6 only): run B `2172.0 / 2318.2 / 2384.7 / 2430.1 / 2490.6`,
run C `2930.7 / 2988.4 / 3031.8 / 3082.7 / 3129.3`.

UTC conversion: `UTC = 2026-12-26 00:00 + (1.0000211·t + 59183.221) s`
(least-squares fit of GPS `GWk/GMS` against boot-relative `TimeUS`, residual σ = 14 ms, n = 17 136).

## Appendix B — Video description

> **No description was published with the video.** The author confirmed (2026-12-29) that the YouTube
> entry carries no description text, so nothing is quoted in this report and no claim rests on the
> publication. Everything quantitative comes from the `.BIN`/`.tlog` (Appendix A).
>
> The two claims carried by the **title** — "open water" and "current conditions" — are assessed in
> §1 (*Video evidence*) and §6 as the author's description, not as measurements: the logged track
> stays inside 35 m × 26 m of the same water body as the 23 Dec runs, and the current is 1 cm/s, not
> a condition a boat can feel.

## Appendix C — Design Data (Onshape CAD / Gazebo model)

The vehicle's mass, geometry and propulsion limits are taken from the CAD export and the Gazebo model
(`argus-usv-sim/02-onshape_model/onshape_model/robot.urdf`, `…/01-argus_gazebo_sim/models/argus/model.sdf`,
`…/config/physics_config.xml`). **These are design values, not measurements of the built hull.**
The CAD is a **representation of the flying USV** — the operator confirmed (2026-12-29) that the Onshape
assembly is the model of this vehicle, not a generic hull — so the geometry and mass below are the
*as-designed* configuration. What they are still not is a *measurement of the as-built article*: a
re-mounted battery, an added camera or water in a float tube would all move the real CoM without
touching this file. (Conversely the 11.65° of C8 is *not* evidence of any of that: it is the Pixhawk
mount, so the CAD CoM is untested either way.)

| Quantity | Value | Source |
|---|---|---|
| Mass, all-up (incl. pack) | **2.593 kg** URDF inertial · **2.600 kg** SDF · operator "≈ 2.5 kg" | URDF `<inertial>` / SDF |
| CoM (vehicle frame, +Y = bow) | `x = 0` (on centreline), `y = −0.084 m`, `z = −0.120 m` — 27 mm below the float axis | SDF `<inertial><pose>` |
| Inertia | `Ixx 0.257`, `Iyy 0.381`, `Izz 0.504 kg·m²`, `Ixy 0.0018`, `Ixz 0.0032`, `Iyz −0.0032` | SDF |
| LOA / beam / height | **0.387 m** / **0.470 m** / **0.218 m** (assembled mesh envelope) | STL + visual poses |
| Floats | 4 tubes Ø **90 mm** × **297 mm** (3 longitudinal + 1 transverse at the bow) | mesh + collision boxes |
| Draft / immersed fraction | **≈ 34 mm**, 34 % of the float volume (2.6 L of 7.56 L) | computed, circular-segment buoyancy |
| Metacentric height | **GM ≈ 0.11 m** (`BM = I/∇ ≈ 0.072 m`) | computed from the CAD waterplane |
| Thruster positions | `y = −0.139 m` (stern), `x = ±0.089 m`, `z = −0.134 m`; thrust along **+Y** | SDF |
| Propellers | 2× 3-blade, Ø **60 mm**, counter-rotating, housing Ø 25 mm | `model.sdf` |
| Thrust command limits | **3.0 N** forward / **2.0 N** reverse per thruster ⇒ **6.0 N** installed; **T/W = 0.235** | `max_thrust_cmd` / `min_thrust_cmd` |
| Froude number at cruise | **0.085** (`Fr = 0.165/√(9.81·0.387)`); hull speed ≈ 0.78 m/s at Fr 0.4 | computed |

**Three cautions on using these numbers against the logs.**

1. **The mass is the design mass.** It corroborates the operator's 2.5 kg, but the as-built CoM, draft
   and wetted surface are unverified. Note that the constant roll offset of §4.2 does **not** qualify as
   evidence about the real CoM: it is the loose-strap mounting of the Pixhawk, so the hull's actual trim
   in the water is still unknown — the 22 mm lateral CoG offset that would produce an 11.65° list is a
   sensitivity, not a measurement.
2. **The simulated plant is not calibrated.** The hydrodynamic coefficients (`xU = yV = −5`,
   `zW = −10 N/(m/s)`, `kP = mQ = nR = −0.5 N·m·s`) and the thrust coefficient (`0.004`) are, in the
   simulation's own words, "guessed" and "invented". At cruise they give ≈ 0.83 N of drag versus an
   estimated 0.02–0.06 N of real friction (§5). The model's measured throttle curve
   (RC3 1550 → 0.032, 1650 → 0.199, 1750 → 0.366, 1850 → 0.540, 1900 → 0.619 m/s) is therefore a
   property of the model, not of the boat — it is not evidence for any gain or speed in this report.
3. **The simulation cannot reproduce C2.** Both simulated thrusters are identical and
   counter-rotating with no drag or alignment asymmetry, so trim is untestable there by construction.
   The +70.5 µs asymmetry is a water-only phenomenon and must be measured on the boat.

## Appendix D — Limitations

* **Heading reference unreliable (C1)** — the single largest limitation of this report; all
  heading-error figures are reported as measured but flagged.
* **No RTK, and a 3D fix for the first 116 s** — absolute cross-track accuracy is not demonstrable;
  0.174 m RMS is at the sensor floor and only relative comparisons are valid.
* **Current sensor uncalibrated (C3)** — energy and efficiency figures are lower bounds.
* **Current estimated indirectly** — two methods, one indirect (thrust vs heading with a steady,
  uniform-field assumption), one direct but noise-limited (free drift, 441 s of windows).
* **Session-level repetition only** — three different mission files, two uploads during one 36 min
  arming; no mission was flown twice identically.
* Stated operator window (16:37–16:42) differs from log completion (16:43:10.8); the log governs.
