# Field Test Report — ARGUS USV · Three-Waypoint Autonomy

**Test ID:** `USV-20261223-02` · **Report version:** 1.1 · **Date of issue:** 2026-12-29

> **Erratum (report version 1.1, 2026-12-29) — the block now has its own analysis notebook, and three
> statements were corrected against the log.** (1) The plan was **announced at 16:52:52.0** and its
> `CMD` rows written at 16:53:44.3; **16:54:24.5 is the second of two armings**, and the mode at that
> instant was `AUTO`, not `MANUAL`. (2) The **45.33 m** of path belongs to the 230.4 s *armed* window;
> the 210.4 s *mission* window flew **43.92 m** (legs 13.53 / 11.34 / 19.05 m), so path/plan is
> **1.28×**, not 1.32×. (3) **B7 is withdrawn and replaced**: every leg ends **0.02–0.17 m** from its
> waypoint, so `WP_RADIUS` is not the acceptance criterion. No other result changes; all three
> corrections are reproduced cell by cell in `notebooks/2026-12-23_1654.ipynb`.

> Sources: `argus_v1/data/raw/2026-12-23/pixhawk_6c_00000073.BIN` (ArduPilot DataFlash) and
> `argus_v1/data/raw/2026-12-23/qgc_2026-12-23 16-59-55.tlog` (QGroundControl telemetry).
> Figures: `argus_v1/figures/2026-12-23_1654/1…5.png` · Metrics: `argus_v1/metrics/2026-12-23_1654.json`
> (reproducible with `uv run python analysis/metrics.py --run 2026-12-23_1654`).
> **Analysis notebook:** [`notebooks/2026-12-23_1654.ipynb`](../notebooks/2026-12-23_1654.ipynb)
> — executes top-to-bottom, 37 cells, 5 figures, and reproduces every number in this report from the
> cached parse of the same `.BIN`.

---

## 1. Test Metadata

| Field | Value |
| ----- | ----- |
| **Test ID** | `USV-20261223-02` (session block #5 of the 23 Dec log) |
| **Date** | 2026-12-23 |
| **Time (Start – End)** | **16:54:24 – 16:58:15 UTC** (armed time `3 min 50 s`) · mission (`AUTO`) 16:54:44.5 – 16:58:14.9 (`3 min 30 s`) |
| **Location** | WPs `41.504780 N 8.161913 W` → `41.504705 N 8.162003 W` → `41.504649 N 8.161934 W` → `41.504752 N 8.161827 W` · home `41.504822 N 8.161980 W` · ≈ **391 m AMSL** — **Barragem da Queimadela, Portugal** (small reservoir; operator, 2026-12-29) |
| **Operator / Team** | *not disclosed by the operator (2026-12-29)* |
| **Software Version / Commit** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · GCS: QGroundControl |
| **Hardware Configuration** | Pixhawk 6C `0033002B 32335105 33353537`; **2× differential thrusters (skid-steer)**: `SERVO1_FUNCTION=73` (ThrottleRight), `SERVO3_FUNCTION=74` (ThrottleLeft, **reversed**), PWM 1100–1900 µs / trim 1500 µs, `MOT_PWM_TYPE=0`, `MOT_THR_MAX=50 %`; single u-blox GNSS, **no RTK**; 6S pack, `BATT_CAPACITY=3300 mAh`; `COMPASS_PMOT_EN=0` — *identical airframe/parameters to run `USV-20261223-01`, no configuration change between the two runs* |
| **Mass / displacement** | **2.593 kg** all-up incl. pack (CAD inertial; operator "≈ 2.5 kg", 2026-12-29) ⇒ **25.5 N** · **LOA 0.387 m × beam 0.470 m**, draft ≈ 34 mm, 4 float tubes Ø90×297 mm (design values — Appendix C of the 26 Dec report) |
| **Mission** | **4 items announced at 16:52:52** (`MSG` `Flight plan received`; the `CMD` rows that carry the coordinates are written at 16:53:44.3): home + WP1, WP2, WP3. Three legs, **34.19 m** of planned path, `WP_RADIUS = 3 m`, `WP_SPEED = 0.18 m/s`, `LOIT_RADIUS = 2 m` |
| **Log Files** | `pixhawk_6c_00000073.BIN` (139.7 MB, 16:09:19 – 17:03:14) · `qgc_2026-12-23 16-59-55.tlog` (16:42:39 – 16:59:55) |
| **Analysis notebook** | [`notebooks/2026-12-23_1654.ipynb`](../notebooks/2026-12-23_1654.ipynb) — executes top-to-bottom, 37 cells, 5 figures, reproduces every number here |
| **Video (YouTube)** | **“Autonomous USV – Successful Three-Waypoint Mission”** — <https://www.youtube.com/watch?v=6yVbjQYW9pE> |
| **Photos / other media** | none found in the workspace |

### Video evidence

> 🎥 **Run filmed and published on YouTube.**
> **“Autonomous USV – Successful Three-Waypoint Mission”** — <https://www.youtube.com/watch?v=6yVbjQYW9pE>
>
> This is the qualitative record of the first **multi-leg** autonomy attempt: three consecutive
> waypoints, two of them requiring a turn onto a new bearing while still making way. The video
> corroborates the log timeline in §3 — automatic engagement at 16:54:44, arrival at WP1 at 16:55:53,
> WP2 at 16:56:46, WP3 and `Mission Complete` at 16:58:14.9 — and shows the hull behaviour the
> figures cannot: turn shape under differential thrust, the speed carried into each corner, and the
> list/trim asymmetry quantified in §4. Quantitative statements in this report come from the
> `.BIN`/`.tlog`, never from the video.
>
> *Video description: none published — the author confirmed (2026-12-29) that the YouTube entry
> carries no description text. See Appendix B.*
>
> **Timebase (added 2026-12-29).** Anchored on one unambiguous event: **the arming at `00:07`**, which
> the log places at **`16:54:24.5` UTC** — the second of the two armings, the one this report measures
> from. Hence **`00:00` (video) = `16:54:17.5` UTC**, `UTC = video + 16 min 54.5 s`, which also puts the
> end of the setup arming (`16:54:18.9`) at `[00:01]`, i.e. the video starts while the first arming is
> still live. Portugal is on **WET = UTC+0** in December, and the anchor is read by eye: the video
> column is good to about **±2 s** and exists to find the moment in the footage, not to date the log.

### Environmental Conditions

| Item | Observation | Source |
| ---- | ----------- | ------ |
| **Water body** | Same small enclosed water body as run 01; whole session track inside ~17 m × 22 m | `POS` |
| **Water state / Waves** | **Calm.** Roll σ 0.05°, max 4.12°; pitch σ 0.08°, max 2.11° | `ATT` |
| **Current / wind** | **≲ 0.04 m/s** — bounded from five unpowered drift windows (incoherent headings, Appendix C of run 01) | `POS` |
| **Visibility / Lighting** | Afternoon low winter sun; mission completed ≈ 12 min before sunset (17:10 UTC) | — |
| **Ambient temperature** | Not instrumented; IMU internal 44–45 °C | `IMU` |

---

## 2. Objective and Success Criteria

**Objective.** Verify that the skid-steer USV completes a **three-leg** `AUTO` mission — i.e. that the
guidance (L1) can hand over from one leg to the next, including the turn at WP1 and WP2 while making
way — without operator intervention, and that it does so with the same cross-track quality measured
on the single-leg run `USV-20261223-01`.

**Acceptance criteria and verdict:**

| # | Criterion | Threshold | Result | Verdict |
|---|---|---|---|---|
| 1 | Mission uploaded and executed autonomously | 3/3 WPs | 3/3 (`Reached waypoint #1/#2/#3`, `Mission Complete`) | ☑ |
| 2 | No operator intervention during `AUTO` | 0 interventions | `AUTO` engaged once, never left until completion | ☑ |
| 3 | Cross-track error | < 1 m RMS (DGPS floor) | **0.218 m RMS**, 0.602 m max | ☑ |
| 4 | Speed tracking | mean within ±20 % of 0.18 m/s | 0.162 m/s mean (**−10 %**) | ☑ |
| 5 | Leg-to-leg handover | turn at each WP without overshoot > 20 % | overshoot at leg 1 and leg 2 (see §4) | ⚠️ |
| 6 | Ending state | disarmed by operator, no failsafe during `AUTO` | **armed through `Mission Complete`**, RC failsafe 26 s after | ☐ |

* **Final status:** ☐ Pass ☑ **Pass with caveats** ☐ Fail ☐ Aborted

---

## 3. Executive Summary and Event Timeline

**Summary.** The USV flew a **three-waypoint mission of 43.92 m of path in 210.4 s** (45.33 m over
the full 230.4 s armed window; planned 34.2 m of straight legs), reaching **all three waypoints** and
finishing with `Mission Complete`. Guidance quality improved relative to the single-leg run: **cross-track RMS
0.218 m vs 0.240 m**, and the heading error became *smaller and better centred* on every leg
(−19.1° / −4.5° / +8.7° mean). The same two systematic defects of run 01 remain, now quantified on
three legs instead of one: an **under-damped steering-rate loop** (corner overshoot, visible as the
21–29° RMS heading error during the turns) and a **persistent +71.7 µs differential / ~+47 µs mean
asymmetry** between thrusters. No new failure mode appeared; the run is the first evidence that the
GNC stack is *repeatable across legs*, which is the prerequisite for tuning it.

**Event timeline** (UTC, from `MSG`, `MODE`, `CMD`):

| Time | Video | Mode | Event |
| ---- | ----- | ---- | ----- |
| 16:52:52.0 | — | `AUTO` | **`Flight plan received`** — 4 items (home + 3 WPs); the `CMD` rows are written at 16:53:44.3 |
| 16:53:44.3 → 16:54:18.9 | `[— → 00:01]` | `AUTO` | `Throttle armed` #1 (`Arming Checks Disabled`), disarmed again 34.6 s later (setup) |
| 16:54:24.5 | **`[00:07]`** | `AUTO` | **`Throttle armed` #2 + `Arming Checks Disabled`** — the arming this report measures from. **Video anchor** |
| 16:54:40.6 | `[00:23]` | `AUTO` → `MANUAL` | operator re-sets the mode while armed; no controller engaged |
| 16:54:44.5 | `[00:27]` | `MANUAL` → `AUTO` | **`Mission: 1 WP`** — leg 1, 10.1 m from WP1 |
| 16:54:44.5 → 16:55:53.4 | `[00:27–01:36]` | `AUTO` | leg 1: home → WP1 (68.8 s) |
| 16:55:53.4 | `[01:36]` | `AUTO` | **`Reached waypoint #1`** → **`Mission: 2 WP`** — turn onto leg 2 |
| 16:55:53.4 → 16:56:46.0 | `[01:36–02:29]` | `AUTO` | leg 2: WP1 → WP2 (52.6 s) |
| 16:56:46.0 | `[02:29]` | `AUTO` | **`Reached waypoint #2`** → **`Mission: 3 WP`** — turn onto leg 3 |
| 16:56:46.0 → 16:58:14.9 | `[02:29–03:57]` | `AUTO` | leg 3: WP2 → WP3 (88.9 s) |
| 16:58:14.9 | `[03:57]` | `AUTO` | **`Reached waypoint #3`** / **`Mission Complete`** — vehicle **stays armed**, no `AUTO` exit |
| 16:58:40.2 | `[04:23]` | `AUTO` → **`HOLD`** | **`Radio Failsafe`** — RC link lost 26 s after completion; `HOLD` instead of the configured `RTL` (B5); held 95 s |
| 17:00:15.1 | `[05:58]` | `HOLD` | `Radio Failsafe Cleared` |
| 17:00:21.8 | `[06:04]` | — | **Firmware re-initialisation** (banner `ArduRover V4.7.3`; log continues) |
| 17:01:05 | `[06:48]` | `HOLD` → `MANUAL` | operator retakes control |

*The **Video** column is `mm:ss` in <https://www.youtube.com/watch?v=6yVbjQYW9pE>, from
`video = UTC − 16 min 54.5 s` (§1). A dash means the moment precedes the footage.*

> Note on the stated window: the operator's note gives "16:54 – 16:57"; the log places disarm-free
> completion at **16:58:14.9**. The report uses log time throughout (time base from GPS `GWk/GMS`,
> fit residual σ = 13 ms).

---

## 4. GNC Analysis

![Trajectory](../figures/2026-12-23_1654/1_trajectory.png)

*Figure 1 — the three-leg mission in the local ENU frame. Legs 1→2→3 form a shallow triangle:
11.2 m, 8.4 m and 14.5 m of planned straight line, flown as **43.92 m of actual path** inside the
210.4 s mission window (**45.33 m** over the full 230.4 s armed window) — the excess is the two
corners plus the approach curve, not wandering.*

![Cross-track](../figures/2026-12-23_1654/2_cte.png)

*Figure 2 — distance to the active waypoint and cross-track error. The vertical dotted lines mark
the WP handovers; `WpDist` reaching 0 at each of them is the geometric proof of arrival.*

![Heading and speed](../figures/2026-12-23_1654/3_heading_speed.png)

*Figure 3 — heading against the line-of-sight bearing to the **active** waypoint, and speed.*

### 4.1 Guidance (outer loop, L1)

| Metric (mission window) | Value |
|---|---|
| Path / planned straight legs | **43.92 m** (mission window; 45.33 m over the 230.4 s armed window) / 34.19 m |
| Cross-track error | mean **−0.003 m**, \|mean\| 0.149 m, **RMS 0.218 m**, max 0.602 m |
| Leg durations | 68.8 s / 52.6 s / 88.9 s (leg 3 is the longest and the straightest) |

**Read:** the CTE **mean is essentially zero (−3 mm)** — a real improvement over run 01, where it was
−0.09 m — which means the crab bias did not accumulate across legs and the L1 controller corrected
it between waypoints. The RMS is *at* the DGPS noise floor (≈0.5–1 m), so absolute accuracy is not
demonstrable without RTK; the **relative** result is what matters: 0.218 m over three legs is better
than 0.240 m over one, i.e. no degradation from chaining legs.

**Per-leg detail:**

| Leg | Bearing (median) | Heading (median) | Heading error mean / RMS / max | CTE RMS / max |
|---|---|---|---|---|
| 1: home → WP1 | 215.5° | 205.2° | **−19.1°** / 29.5° / 69.1° | 0.244 / 0.557 m |
| 2: WP1 → WP2 | 137.4° | 133.0° | **−4.5°** / 27.7° / 73.3° | 0.314 / 0.602 m |
| 3: WP2 → WP3 | 37.9° | 46.9° | **+8.7°** / 21.3° / 88.4° | 0.173 / 0.547 m |

**Three observations that only a multi-leg mission can produce.** (i) The *sign* of the mean heading
error flips across legs (−19°, −4.5°, +8.7°): the residual is **not** a fixed compass or trim offset,
it is a lag/overshoot whose sign depends on turn direction — consistent with an under-damped rate
loop, not with a misaligned sensor. (ii) The heading RMS is dominated by the **turns** (max 69–88°),
while the steady portions are within a few degrees. (iii) Legs 2 and 3 have *different* CTE
asymmetry (0.314 m vs 0.173 m RMS), the shorter, tighter leg being worse — again steering dynamics,
not guidance geometry.

### 4.2 Attitude and steering rate

| Metric | Value | Reference |
|---|---|---|
| Yaw-rate RMS / max | **4.25 / 13.02 °/s** | `ATC_STR_RAT_MAX = 120 °/s` ⇒ 11 % |
| Turn overshoot at leg handover | +21…29° RMS during turns | > 20 % of step ⇒ under-damped |
| Roll σ / max, pitch σ / max | 0.05° / 4.12°, 0.08° / 2.11° | calm water, no pitch-poling |

**Diagnosis (B1, inherited from A1).** Using **only 11 % of the available yaw rate** while
overshooting the reference at every corner means the loop is **gain/damping limited, not
authority limited**. The correct next step is `ATC_STR_RAT_D` (and a careful `ATC_STR_ANG_P` review),
not a mechanical change.

---

## 5. Propulsion, Power and Energy

![PWM](../figures/2026-12-23_1654/4_pwm.png)

*Figure 4 — thruster PWM and the differential `C1 − C3`.*

| Metric (mission window) | Value | Reading |
|---|---|---|
| Throttle out | −12.3 … +13.0 % (thr deflections small) | far from `MOT_THR_MAX = 50 %` |
| PWM C1 (right, `SERVO1_FUNCTION=73`) | 1476 … 1574 µs, mean **1552.3** | centre diff mean **+71.7 µs** |
| PWM C3 (left, `SERVO3_FUNCTION=74`, reversed) | 1464 … 1573 µs, mean **1480.6** | left thruster slower ⇒ right-biased |
| Differential | −97 … +103 µs, mean **+71.7 µs** | **25.8 %** of ±400 µs authority |
| Commanded / EKF / GPS speed | 0.153 / 0.157 (max 0.216) / **0.162 m/s** (max 0.312) | mean −10 % vs 0.18 m/s |

**Read:** the +71.7 µs differential of run 01 (+67 µs) has become a **stable, repeatable signature**
across two runs and three legs: it is a thrust/drag asymmetry (or a yaw bias), not noise, and it is
the mechanical counterpart of the heading bias (B2). Authority used is still only ~26 %, so the
vehicle is nowhere near saturation: every observed defect is tunable in software.

![Power and GNSS](../figures/2026-12-23_1654/5_power_gnss.png)

*Figure 5 — pack voltage, current and GNSS quality over the mission.*

| Metric | Value | Verdict |
|---|---|---|
| Pack voltage | 23.41 → 23.38 V, min 23.30 V | ✅ 3.88 V/cell minimum (6S) |
| Current | mean **0.24 A**, max 0.32 A | ❌ same implausible value as run 01 (B3) |
| Energy | **0.323 Wh** (≈ 13.8 mAh) | ⚠️ lower bound only (depends on B3) |
| GNSS | sats 17 / **20.4** / 22, HDOP ≤ 0.90, `Status = 4` | ✅ receiver healthy, **no RTK** |
| Vibration | max **0.442**, zero clipping | ✅ no accelerometer saturation |

**Efficiency comparison:** 0.323 Wh over 45.33 m of armed-window path ⇒ ≈ **7.1 mWh/m** (7.4 if
normalised by the 43.92 m of the mission window), versus ≈ 15.5 mWh/m on the
single-leg run — the three-leg mission is roughly **twice as efficient per metre**, as expected from
the longer continuous running time per start/stop (the dominant cost is accelerating the hull).
Normalised by the **2.593 kg** all-up mass (CAD, 2026-12-29) these become **2.7** and
**6.0 mWh/(kg·m)** respectively — the comparison that survives a hull or ballast change.
Figures are indicative only while the current sensor remains uncalibrated.

---

## 6. Anomalies and Root Cause

| ID | Finding | Evidence | Root cause / hypothesis | Severity |
|---|---|---|---|---|
| **B1** | Steering-rate loop under-damped: 21–29° heading RMS at each corner, overshoot 69–88° peak, sign of bias flipping with turn direction | §4.1, §4.2 | `ATC_STR_RAT_P/D` damping too low for a 0.9 m turn radius hull; uses only 11 % of allowed yaw rate | **High** (affects every mission) |
| **B2** | Persistent thruster asymmetry: differential mean **+71.7 µs** (run 01: +67 µs), left thruster slower in both runs | §5 | thrust/drag mismatch, `COMPASS_PMOT_EN=0` (no motor compensation), or yaw bias in the steering trim | **Medium** |
| **B3** | Current telemetry implausible: 0.24 A mean in `AUTO` vs 14.7 A peak in manual throttle (same session) | §5 | `BATT_AMP_PERVLT`/`BATT_AMP_OFFSET` wrong, or sensor not in the power path | **Medium** (blocks energy budgeting) |
| **B4** | Vehicle **stayed armed in `AUTO` after `Mission Complete`** and was still armed when the RC failsafe fired 25 s later | §3 | no `MIS_DONE_BEHAVE` hold/disarm configured; operator recovered only after failsafe | **Medium** (safety) |
| **B5** | `HOLD` entered on the RC failsafe although `FS_ACTION = 2` (RTL) | §3 | same discrepancy as run 01 (8 occurrences) — observed behaviour overrides the parameter | **Medium** |
| **B6** | Arming with `Arming Checks Disabled`, in `MANUAL` and 20 s before engaging `AUTO` | §3 | procedure: checks bypassed on every run of this session | **Low/Medium** (procedure) |
| **B7** | **`WP_RADIUS = 3 m` is not the acceptance criterion.** A leg ends when `WpDist` reaches **0.02–0.17 m**, i.e. the hull is driven onto the point — measured at all three handovers here and at all four of the 26 Dec runs | §4 Fig. 2; notebook §4 | observed behaviour overrides the parameter (same class as B5). Consequences: the 1.28× path ratio is **overshoot-and-return**, *not* a cut corner; shrinking `WP_RADIUS` would change nothing. The earlier reading — *reached while `WpDist` was still ≈ 3 m* — is **withdrawn** | Info (corrected v1.1) |

**What did *not* happen** (and is worth recording): no mission abort, no mode change during `AUTO`,
no GNSS degradation (20.4 sats average, HDOP ≤ 0.9), no vibration clipping, no loss of heading
reference, and **no cross-track divergence across leg handovers** — the property that makes
multi-waypoint missions useful.

---

## 7. Next Actions

| # | Action | Owner | Priority | Acceptance |
|---|---|---|---|---|
| 1 | Add damping to the steering-rate loop (`ATC_STR_RAT_D`, then re-check `ATC_STR_RAT_P`) using the run-01/run-02 baselines | GNC | **P1** | corner heading RMS < 15°, no overshoot > 20 % of step, same CTE RMS |
| 2 | Configure a post-mission behaviour (`MIS_DONE_BEHAVE`) so the vehicle does not sit armed in `AUTO` after completion (B4) | Autopilot config | **P1** | mission end ⇒ `HOLD` (or disarm), no armed idle |
| 3 | Reconcile `FS_ACTION = 2` with the observed `HOLD` on failsafe (B5) | Autopilot config | P2 | documented behaviour matches the parameter |
| 4 | Calibrate the current sensor against a known load (B3) | Power | P2 | ±5 % vs bench measurement ⇒ Wh figures usable |
| 5 | Measure the static thrust asymmetry and correct it mechanically (B2), then repeat the 3-leg mission | Mechanical | P2 | \|differential mean\| < 20 µs at cruise |
| 6 | Repeat run 02 **in reverse order** (WP3→WP2→WP1) to separate turn-direction effects from bias | Test | P2 | sign of mean heading error flips with the mission order |
| 7 | Acquire an RTK base/rover pair before any further accuracy claim | Test | P3 | `GPS.Status = 6` during `AUTO` |
| 8 | Enable arming checks (B6) and arm only from a defined mode | Procedure | P3 | `Arming Checks` pass, no bypass in the log |

---

## 8. Critical Review and Conclusion

This section steps back from the measurements and asks three questions: what the run *establishes*,
what it *does not*, and how the test itself should have been designed. It closes with the order in
which the defects must be fixed and a readiness statement for the next campaign.

### 8.1 What the run establishes

| Claim | Evidence | Strength |
|---|---|---|
| Multi-leg `AUTO` executes end to end | 3/3 `Reached waypoint`, `Mission Complete`, no mode change during `AUTO` | **Strong** — binary log evidence |
| Leg handover does not degrade guidance | CTE RMS **0.218 m** over 3 legs vs **0.240 m** over 1 leg; mean **−0.003 m**, \|mean\| 0.149 m | Moderate — relative to run 01 only (see 8.2) |
| The crab bias does not accumulate across legs | CTE mean −0.003 m and \|mean\| 0.149 m < RMS 0.218 m ⇒ unbiased scatter, not a drift | Moderate |
| The residual heading error is **dynamic, not a trim/sensor offset** | mean error flips sign with turn direction: **−19.1° / −4.5° / +8.7°** on three independent legs | **Strong** — the cleanest result of the run |
| Steering is **gain-limited, not authority-limited** | yaw rate 4.25 °/s RMS = **11 %** of `ATC_STR_RAT_MAX` (120 °/s); differential 71.7 µs = **25.8 %** of ±400 µs | **Strong** |
| Thruster asymmetry is structural, not noise | differential mean **+71.7 µs** (run 01: **+67 µs**), left thruster slower in both runs and all three legs | Moderate–strong — two runs, consistent sign |
| Electrical endurance is **not** measurable with the present instrumentation | 0.323 Wh at 0.24 A mean (B3) | **Blocked** |
| Ambient current is negligible for the purposes of this test | ≲ 0.04 m/s from five unpowered drift windows | Moderate — bounded below GNSS noise |

### 8.2 What the run does **not** establish

* **Absolute accuracy.** `GPS.Status = 4` (DGPS/SBAS, no RTK). The 0.218 m CTE RMS sits *inside* the
  0.5–1 m noise floor of the receiver: the number is consistent with a perfect controller and with a
  mediocre one. Only the *relative* comparisons (leg vs leg, run 02 vs run 01) carry information.
* **Energy and efficiency.** 0.323 Wh and 7.1 mWh/m rest on a current channel that reads 0.24 A in
  `AUTO` and 14.7 A on manual throttle in the same session (B3). They are lower bounds, and the
  "twice as efficient per metre" statement in §5 is an *hypothesis* supported by two data points,
  not a measurement.
* **Repeatability.** One mission, one repetition per leg. Nothing here bounds the spread of the
  corner overshoot; the 21–29° heading RMS may vary by a large factor mission to mission.
* **Generalisation beyond a millpond.** The whole track fits in ≈ 17 m × 22 m: legs of 11.2 / 8.5 /
  14.5 m at 0.162 m/s, calm water (roll σ 0.05° about a constant +4.0° attitude offset from the tilted Pixhawk
  mount — see C8 of the 26 Dec report), ≲ 0.04 m/s current. This is the easiest regime the
  outer loop will ever see. A 45 m mission in still water says nothing about L1 behaviour with
  current gradients, wind, or legs of 100 m+ where the integrator has time to wind up.
* **Safe autonomous termination.** The *only* failsafe event of the run exposed two gaps at once:
  the vehicle **stayed armed in `AUTO`** after `Mission Complete` (B4) and then, on RC loss, entered
  `HOLD` although `FS_ACTION = 2` (RTL) (B5). The run therefore demonstrates mission *execution*, but
  it also demonstrates that the *recovery* path is not configured as documented. Criterion 6 of §2
  is the criterion with the highest safety content, and it failed.
* **The stated test window.** The operator's note ("16:54 – 16:57") is contradicted by the log
  (`Mission Complete` at 16:58:14.9). Small in itself, but it is the kind of discrepancy that
  invalidates a post-hoc video-to-log cross-reference if left unresolved.

### 8.3 Critique of the test design and conduct

1. **Criterion 3 could not fail.** "CTE < 1 m RMS (DGPS floor)" is a threshold above the measurement
   noise, so it is a *procedural* pass, not a metrological one. Either acquire RTK, or restate it as
   a relative bound (e.g. "CTE RMS ≤ 1.5 × run-01 value").
2. **Criterion 5 has no numeric baseline.** "Overshoot > 20 %" is recorded as ⚠️ without stating
   what the step reference is or where the 20 % comes from. Both criteria should be frozen *before*
   the run, with the analysis method named.
3. **The most valuable result was not an acceptance criterion.** The sign flip of the mean heading
   error with turn direction is what discriminates a dynamics problem from a sensor/trim problem,
   and it only exists because the mission happened to contain turns in both directions. That should
   become a deliberate design feature of the test matrix (see action 6 in §7), not an accident.
4. **The geometry is corner-dominated by construction.** Leg 2 is 8.5 m long, shorter than the
   distance an under-damped rate loop needs to settle after a 100°+ turn. The reported heading RMS
   is therefore mostly a *corner* metric, and the "steady portions within a few degrees" statement
   has no leg long enough to confirm it. The mission is excellent for diagnosing B1 and poor for
   qualifying cruise guidance.
5. **Arming checks were disabled (B6).** This removes the software's own ability to catch exactly
   the class of defect the run is investigating (asymmetric thrust, compass/trim inconsistency)
   *before* launch. It also makes every "no new failure mode" statement weaker: the safety net that
   would have flagged a latent fault was off.
6. **Pass-with-caveats is generously worded.** Stripped of adjectives: mission objective met
   (criteria 1–4), one manoeuvre objective not met (5), safety objective not met (6). A stricter
   and equally defensible label is *"objective achieved, qualification deferred"*.
7. **Instrumentation is the limiting factor, not the controller.** Two of the three headline
   metrics (absolute accuracy, energy) are limited by the sensors. Continuing to tune on this setup
   risks optimising against the noise floor.
8. **Provenance is good.** Parameters are identical to run 01 with no configuration change between
   runs, so run-to-run differences are procedural/environmental — and the analysis chain is
   reproducible from `analysis/metrics.py --run 2026-12-23_1654` (Appendix A). That discipline should be kept.

### 8.4 Order in which the defects must be closed

§7 ranks actions by *risk*. The order below ranks them by *dependency* — what has to be true before
the next measurement means anything.

| Order | Item | Why it must come at this point |
|---|---|---|
| 1 | **B3** current sensor calibration | Blocks every energy claim, and blocks the electrical half of the B2 diagnosis (a dragging thruster shows up as an asymmetric current draw). |
| 2 | **B2** thruster asymmetry (static thrust + swap test) | Must be bounded before B1 is tuned: a steady yaw bias and an under-damped rate loop produce the same symptom in the heading trace, and a `D` term cannot remove a bias — it can only be masked by an integrator wind-up. |
| 3 | **B1** steering-rate damping (`ATC_STR_RAT_D`, then `ATC_STR_RAT_P`) | Tuned *after* 2, against the run-01/run-02 baselines; verified in SITL on the replay of this log before touching water. |
| 4 | **B4 / B5** mission-end and failsafe behaviour | Independent of the above and must be closed *now*: verify in SITL that `Mission Complete` ⇒ `HOLD`/disarm and that RC loss really produces `FS_ACTION = 2`. |
| 5 | **B6** arming checks | Restore before the next water session; without it the next latent fault gets through as silently as this one did. |
| 6 | **RTK** | Prerequisite for any accuracy number, not a nice-to-have. Until it exists, criterion 3 cannot be assessed. |

### 8.5 Conclusion

The GNC stack is **functionally complete for multi-leg mission execution and not yet qualified**. It
reaches consecutive waypoints without divergence, hands over between legs without losing the track
(CTE mean −0.003 m, RMS 0.218 m, max 0.602 m), and does so using a quarter of the available
differential authority and roughly a tenth of the available yaw rate. That second point is the
important one: **no observed defect is architectural or actuator-limited** — each is a tuning
parameter, a configuration parameter, or a telemetry calibration. They are all closable in software
and on the bench, without redesigning the vehicle.

What limits this report is not the controller but the **test**: one calm-water mission of 45 m inside
a 17 m × 22 m pond, no RTK, an uncalibrated current sensor, and one repetition per leg. The results
are trustworthy as a *relative* comparison and as a *diagnostic*, and should not be quoted as an
accuracy or endurance figure.

**Recommended sequence for the next campaign.** (1) Bench: calibrate the current sensor and measure
the static thrust asymmetry. (2) SITL: retune `ATC_STR_RAT_D/P` and the yaw trim against the replay
of this log, with `MIS_DONE_BEHAVE` and the failsafe action fixed and verified. (3) Water, same
3-leg mission, arming checks enabled, RTK if available. (4) Water, the **same mission flown in
reverse order** (WP3→WP2→WP1) — the decisive test that B1 is dynamics and not bias. (5) Only then a
long straight-leg mission (≳ 100 m) in open water, which is the regime the outer loop actually has
to work in.

**Verdict.** Run `USV-20261223-02`: **objective achieved, qualification deferred.** Pass with
caveats, with the caveats concentrated in instrumentation and in mission-termination behaviour
rather than in guidance performance.

---

## Appendix A — Reproducibility

```bash
cd argus_v1
uv run python analysis/metrics.py --run 2026-12-23_1654      # metrics/2026-12-23_1654.json + figures/2026-12-23_1654/1..5.png
```

Phase constants are read from `MSG` (`T_ARM = 2704.780`, `T_AUTO = 2724.820`, `T_WP1 = 2793.660`,
`T_WP2 = 2846.260`, `T_WP3 = 2935.200`, boot-relative seconds). UTC conversion:
`UTC = 2026-12-23 00:00 + (1.000023·t + 58159.627) s`.

## Appendix B — Video description

> **No description was published with the video.** The author confirmed (2026-12-29) that the YouTube
> entry carries no description text, so nothing is quoted in this report and no claim rests on the
> publication. Everything quantitative comes from the `.BIN`/`.tlog` (Appendix C, Reproducibility in
> the project README).

## Appendix C — Limitations

* **No RTK** (`GPS.Status = 4`, DGPS/SBAS): absolute cross-track accuracy is not demonstrable;
  0.218 m RMS is at the sensor floor and only **relative** comparisons (leg-to-leg, run-to-run) are
  valid.
* **Current sensor uncalibrated** (B3): energy and efficiency figures are lower bounds.
* **Single repetition per leg**: no statistical claim on repeatability of the turn overshoot.
* Stated operator window (16:54–16:57) differs from log completion (16:58:14.9); the log governs.
