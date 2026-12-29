# Field Test Report — USV "ARGUS v1" (Pixhawk 6C)

> **Run covered:** 23 December 2026, **armed 16:50:01 → disarmed 16:51:51 UTC** — the "16h50"
> try-out (single-waypoint `AUTO` approach; mission uploaded 16:49:07, `AUTO` engaged 16:50:14).
>
> Sources: `argus_v1/data/raw/2026-12-23/pixhawk_6c_00000073.BIN` (ArduPilot DataFlash) and
> `argus_v1/data/raw/2026-12-23/qgc_2026-12-23 16-59-55.tlog` (QGroundControl telemetry).
> **Analysis notebook:** [`notebooks/2026-12-23_1650.ipynb`](../notebooks/2026-12-23_1650.ipynb)
> — the executed notebook for this run (34 cells, 5 figures inline): it reproduces every number
> below, from the GPS time anchor to the energy integrals.

---

## 1. Test Metadata

| Field | Value |
| ----- | ----- |
| **Test ID** | `USV-20261223-1650` |
| **Date** | 2026-12-23 |
| **Time (Start – End)** | **16:50:01 – 16:51:52 UTC** (Duration: `1 min 51 s`)<br>sub-phases: armed 16:50:01.2 · `AUTO`/mission start 16:50:14.7 · WP declared reached 16:51:31.9 · disarmed 16:51:51.9 |
| **Location** | WP1 `41.504767 N, 8.161871 W` · home `41.504822 N, 8.161980 W` · ground altitude ≈ **391 m AMSL** — **Barragem da Queimadela, Portugal** (small reservoir; operator, 2026-12-29) |
| **Operator / Team** | *not disclosed by the operator (2026-12-29)* |
| **Software Version / Commit** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · GCS: QGroundControl |
| **Hardware Configuration** | Pixhawk 6C `0033002B 32335105 33353537`; **2× differential thrusters (skid-steer)**: `SERVO1_FUNCTION=73` (ThrottleRight), `SERVO3_FUNCTION=74` (ThrottleLeft, **reversed**), PWM 1100–1900 µs / trim 1500 µs, `MOT_PWM_TYPE=0`, `MOT_THR_MAX=50 %`; single u-blox GNSS (ROM SPG 5.10 @ 230400 baud), **no RTK** (`GPS1_MB_TYPE=0`); 6S pack, `BATT_CAPACITY=3300 mAh`; compass motor compensation **disabled** (`COMPASS_PMOT_EN=0`) |
| **Mass / displacement** | **2.593 kg** all-up incl. pack (CAD inertial; operator "≈ 2.5 kg", 2026-12-29) ⇒ **25.5 N** · **LOA 0.387 m × beam 0.470 m**, draft ≈ 34 mm (design values — Appendix C of the 26 Dec report) |
| **Log Files** | `pixhawk_6c_00000073.BIN` (139.7 MB, session 16:09:19 – 17:03:14)<br>`qgc_2026-12-23 16-59-55.tlog` (16:42:39 – 16:59:55) |
| **Analysis notebook** | [`notebooks/2026-12-23_1650.ipynb`](../notebooks/2026-12-23_1650.ipynb) — executes top-to-bottom, 34 cells, 5 figures |
| **Video (YouTube)** | **“Autonomous USV – First Successful Waypoint Navigation Test”** — <https://youtu.be/m2_xMYtwEAM> |
| **Photos / other media** | none found in the workspace |

### Video evidence

> 🎥 **Run filmed and published on YouTube.**
> **“Autonomous USV – First Successful Waypoint Navigation Test”** — <https://youtu.be/m2_xMYtwEAM>
>
> The video is the **qualitative** record of this try-out and corroborates the log timeline below:
> arming, the mission start at 16:50:14.7, the 111° turn onto the WP1 bearing, and the recovery
> after disarm at 16:51:51.9. It is used to confirm what the figures only suggest — turn shape,
> spray, hull attitude and list/trim under differential thrust (relevant to the A1/A2 findings) —
> and to date any event the log cannot explain. Quantitative statements in this report come from
> the `.BIN`/`.tlog`, never from the video.
>
> **Timebase (added 2026-12-29).** The video was aligned to the log on one unambiguous event:
> **the arming at `00:08`**, which the log places at **`16:50:01.2` UTC**. That gives
> **`00:00` (video) = `16:49:53.2` UTC**, i.e. `UTC = video + 16 min 49.53 s`, and the third column of
> the event timeline below is derived from it. Two caveats: the on-screen clock in the frame reads
> **16:49** at the start of the video, which is consistent with this anchor only because it displays
> **hours and minutes** (16:49:53 shows as "16:49") — it is **not** a UTC+1 clock, Portugal being on
> **WET = UTC+0** in December; and the anchor is read by eye, so the video column is good to about
> **±2 s**. It is there to find the moment in the footage, not to date the log.

### Environmental Conditions

| Item | Observation | Source |
| ---- | ----------- | ------ |
| **Water body** | Reservoir (**Barragem da Queimadela**, PT) — the entire 54-min session track fits inside a ~17 m × 22 m box | `POS` |
| **Water state / Waves** | **Calm.** Roll σ = 0.05°, max 4.12°; pitch σ = 0.08°, max 2.11° | `ATT` |
| **Current / wind set** | **Below the GNSS noise floor — cannot be quantified.** Five unpowered (disarmed) drift windows give 0.010 – 0.039 m/s with *incoherent* headings (262°, 270°, 289°, 33°, 300°), i.e. the residual motion is dominated by position noise rather than a coherent current. Bounded at **≲ 0.04 m/s** (≤ 22 % of the 0.18 m/s command). | `POS`, Appendix C |
| **Visibility / Lighting** | Afternoon, low winter sun; sunset ≈ 17:10 UTC (the run ended 18 min before sunset) | — |
| **Ambient temperature** | Not instrumented (`BAT.Temp = 0`); IMU internal 44–45 °C | `BAT`, `IMU` |

---

## 2. Objective and Success Criteria

**Primary objective**

> First end-to-end validation of an autonomous single-waypoint approach in `AUTO` at the
> configured survey speed (`WP_SPEED = CRUISE_SPEED = 0.18 m/s`) with the differential-thrust
> (skid-steer) drivetrain and GNSS-only (DGPS, no RTK) navigation — the first attempt of the day
> in which a mission was actually executed from start to completion.

**Success criteria** — *applied for this assessment; please confirm/adjust against the team's
official acceptance thresholds.*

* [x] Mission executed in `AUTO` **with zero manual intervention** — RC channels were fixed at
      1500 µs for the entire run (`RCIN.C1 = RCIN.C3 = {1500}`); the only operator action was
      selecting `AUTO` at 16:50:14.
* [x] **Final distance to WP1 ≤ 1.0 m** → **0.00 m** minimum (0.25 m at disarm).
* [x] **Cross-track error RMS ≤ 0.5 m** → **0.240 m** (0.248 m over the approach).
* [x] **No thruster saturation** → peak excursion 23 % of the available ±400 µs stroke.
* [x] **No failsafe / no autopilot re-initialisation during the run** → none.
* [ ] **Clean speed tracking at 0.18 m/s** → mean 0.136 m/s vs. 0.127 m/s commanded (good), but
      **+71 % transient overshoot** (0.304 m/s peak) during the initial turn. *Partial.*
* [ ] **Clean heading tracking** → **not met**: +32° overshoot on the initial turn and a
      sustained −11.6° mean / 24.5° peak oscillation afterwards (see §4.1, anomaly A1).

---

## 3. Executive Summary and Outcome

* **Final status:** ☐ Pass  ☑ **Pass with caveats**  ☐ Fail  ☐ Aborted

**Summary (2–3 sentences)**

> The 16:50 try-out completed the first full single-waypoint `AUTO` mission of the campaign:
> the USV closed **10.45 m** to WP1 in 77 s, reached the waypoint with **0.00 m** residual and a
> **0.240 m cross-track RMS**, with zero manual intervention and no failsafe — the basic guidance
> chain (mission → L1 → differential thrust → DGPS position) works end-to-end.
> The weak link is the **heading loop**: the initial 108° turn overshot the bearing by **32°** and
> then settled into a **sustained ±12° oscillation** (mean crab angle −11.6°) that carried the
> cross-track error with it; this is under-damped steering-rate control, not a navigation fault.
> The **speed loop** tracks the 0.18 m/s cruise well in steady state but overshoots by **71 %**
> during transients, and the whole run exercises only **23 % of the thruster authority**, so
> nothing about high-speed or high-rate behaviour is validated.

### Event Timeline

| Timestamp (UTC) | Video | Event / mode transition | Notes |
| --------------- | ----- | ----------------------- | ----- |
| `16:49:07.1` | — | "Flight plan received" → New mission (1 WP), New fence, New rally | WP1 = `41.504767 N, 8.161871 W` |
| `16:49:15.5` | — | Disarmed | boat free-floating in `RTL` |
| **`16:50:01.2`** | **`[00:08]`** | **Armed** — "Warning: Arming Checks Disabled" | **Run start.** Still in `RTL`, 2.0 m from home → no RTL motion. **Video anchor** |
| **`16:50:14.7`** | `[00:22]` | `RTL` → **`AUTO`** · "Mission: 1 WP" | **Mission start.** WpDist = **10.45 m**, bearing **131.9°**, heading 23.9° |
| `16:50:26.8` | `[00:34]` | Throttle ramp-up begins | ThrOut 8.3 %, differential +55 µs |
| `16:50:32–35` | `[00:39–00:42]` | **Heading overshoot**: 129.5° → 157.2° → **164.0°** peak | **+32° past the bearing**; speed peak **0.304 m/s** (+71 %) |
| `16:50:39 – 16:51:27` | `[00:46–01:34]` | Steady cruise: 0.16 m/s, heading oscillating 107–130° | CTE oscillates −0.26 … +0.08 m |
| `16:51:12.3` | `[01:19]` | WpDist < `WP_RADIUS` (3.0 m) | 57.7 s after `AUTO` |
| `16:51:23.7` | `[01:31]` | WpDist < 1.0 m | speed decaying 0.18 → 0.02 m/s |
| **`16:51:31.9`** | `[01:39]` | "Reached waypoint #1" · **"Mission Complete"** | WpDist ≈ 0.2 m; min **0.00 m** at 16:51:33 |
| `16:51:51.9` | `[01:59]` | **Disarmed** | **Run end.** WpDist 0.25 m (boat drifting in `AUTO`) |

*The **Video** column is `mm:ss` in <https://youtu.be/m2_xMYtwEAM>, converted from UTC with
`video = UTC − 16 min 49.5 s` — see the timebase note in §1. Dashes mean the moment precedes the
video, which starts after the plan upload and the previous disarm. Good to ±2 s.*

---

## 4. Guidance, Navigation, and Control (GNC) Analysis

### 4.1 Trajectory and Tracking

![Trajectory](../figures/2026-12-23_1650/1_trajectory.png)

*Figure 1 — (A) all five manoeuvre blocks of the 16:09–17:03 session, for scale; (B) the 16:50 try-out.*

| Metric | Value |
| ------ | ----- |
| **Distance travelled (mission start → arrival)** | **11.27 m** (integrated GNSS ground speed) |
| **Straight-line displacement** | 10.47 m |
| **Mission duration** | 77.2 s (`AUTO` engaged → WP declared reached) |
| **Mean / max SOG** | 0.146 m/s / 0.349 m/s (p95 = 0.246 m/s) |
| **Speed commanded** | 0.127 m/s mean, 0.178 m/s max (`WP_SPEED = 0.18`) |
| **Speed achieved (EKF)** | 0.136 m/s mean, **0.304 m/s peak (+71 % overshoot)** |
| **Final distance to WP1** | **0.00 m** (min) · 0.25 m at disarm |

**Cross-Track Error (`NTUN.XTrack`)**

| Phase | Mean (signed) | Mean \|CTE\| | RMS | Max \|CTE\| |
| ----- | ------------- | ----------- | --- | ---------- |
| Whole mission (AUTO → arrival) | **−0.021 m** | 0.190 m | **0.240 m** | 0.676 m |
| Approach (WpDist > 2 m) | — | 0.189 m | 0.248 m | 0.676 m |
| Steady cruise (16:50:55 – 16:51:26) | **−0.092 m** | — | — | −0.257 … +0.075 m |

**Heading**

| Metric | Value |
| ------ | ----- |
| Initial turn | 23.9° → **164.0° peak** (bearing 131.9°) = **+32° overshoot**, in 21 s |
| Steady cruise heading error (vs. bearing) | mean **−11.6°** (−24.5 … −0.4°), i.e. a persistent **crab to the left of the bearing** |
| Approach (WpDist > 2 m) heading error | mean \|err\| **31.2°** \| RMS 46.8° \| max 108.6° *(dominated by the initial 108° turn)* |
| Yaw rate | RMS **5.71 °/s** \| max **22.2 °/s** |
| Note | `ATT.DesYaw` is **not populated** in Rover `AUTO` (L1 outputs lateral acceleration, not a desired heading), so heading error is referenced to `NTUN.WpBrg`. `NTUN.Yaw` is in centi-degrees. |

![Waypoint range and cross-track error](../figures/2026-12-23_1650/2_xtrack.png)

*Figure 2 — waypoint range and cross-track error. Green band = mission phase.*

![Heading and speed](../figures/2026-12-23_1650/3_heading_speed.png)

*Figure 3 — heading vs. bearing, heading error, commanded vs. estimated speed.*

**Observations**

* **The CTE oscillates in phase with the heading oscillation** (period ≈ 12 s): the navigation
  *law* is fine, the *steering* loop is under-damped. Peak CTE (0.68 m) occurs right after the
  initial overshoot, then decays to a −0.09 m mean bias.
* The steady crab angle of −11.6° with a persistently **negative** CTE is the signature of a
  steady lateral disturbance being countered by pointing up-track. The ambient current is too weak
  to explain it (< 0.04 m/s), so **a systematic source should be looked for** — e.g. left/right
  thruster asymmetry or compass/heading bias (see A2).
* Once at the waypoint, there is **no station-keeping**: the boat drifted from 0.00 m to 0.97 m
  and back while held in `AUTO` WP-hold for the last 20 s before disarm.
* **Accuracy floor:** with DGPS and HDOP 0.68 the absolute horizontal accuracy is ≈ 1 m. The
  measured 0.24 m CTE is therefore *at* the measurement floor — relative comparisons between runs
  are meaningful, absolute values are not. RTK is needed before tuning claims.

### 4.2 Controller and Actuator Performance

![Actuator commands](../figures/2026-12-23_1650/4_actuators.png)

*Figure 4 — thruster PWM (C1 = right, C3 = left) and the differential command C1 − C3.*

| Metric | Value |
| ------ | ----- |
| **Observed behaviour** | **Overshoot + sustained oscillation (*hunting*)** on heading; **overshoot** on speed; no saturation at any point |
| Throttle output `THR.ThrOut` | −11.4 … **+17.8 %** (mean \|·\| = **9.0 %**) |
| Right thruster `RCOU.C1` | 1469 … **1593 µs** (mean 1554.7) |
| Left thruster `RCOU.C3` | **1449** … 1561 µs (mean 1487.3) |
| Differential `C1 − C3` | −91 … **+142 µs** (mean **+67 µs**) — permanent steering demand |
| **Authority used** | **23 %** of the ±400 µs stroke → **no saturation**, no thermal/current limit reached |
| Speed controller `PIDS` | error RMS **0.0486 m/s**, max 0.163 m/s, integral term mean 0.046 |
| Speed tracking | mean 0.136 vs. 0.127 m/s commanded, but **0.304 m/s peak (+71 %)** during the turn |

**Relevant parameters (read from `PARM` in the log)**

| Group | Values |
| ----- | ------ |
| Speed | `CRUISE_SPEED = 0.18`, `CRUISE_THROTTLE = 29 %`, `WP_SPEED = 0.18`, `ATC_SPEED_P = 0.20`, `ATC_SPEED_I = 0.20`, `ATC_SPEED_D = 0`, `ATC_ACCEL_MAX = 0.05 m/s²`, `ATC_DECEL_MAX = 0.05 m/s²`, `ATC_STOP_SPEED = 0.10` |
| Steering rate | `ATC_STR_RAT_P = 0.20`, `I = 0.05`, `D = 0.01`, `FF = 0.20`, `MAX = 120 °/s` |
| Steering angle | `ATC_STR_ANG_P = 2.0`, `ATC_STR_ACC_MAX = 120`, `TURN_RADIUS = 0.9 m` |
| Balance / skid | `ATC_BAL_P = 1.8`, `I = 1.5`, `D = 0.03`, `ATC_TURN_MAX_G = 0.6` |
| Thrusters | `MOT_THR_MIN = 0`, `MOT_THR_MAX = 50 %`, `MOT_SLEWRATE = 100`, `MOT_STR_THR_MIX = 0.5`, `MOT_PWM_FREQ = 16` |
| Navigation | `WP_RADIUS = 3.0 m`, `LOIT_RADIUS = 2.0 m`, `RTL_SPEED = 0` (→ cruise) |

> 🔎 **Authority context.** The run used 9.0 % mean throttle to hold 0.16 m/s, while during the
> manual block of the same session the hull reached **1.14 m/s at `MOT_THR_MAX` = 50 %**. The
> configured cruise point is therefore ~3× below what the boat actually does at
> `CRUISE_THROTTLE` (see A6) — this run says almost nothing about the controller above 0.3 m/s.

### 4.3 Sensors and State Estimation

| Sub-system | Result |
| ---------- | ------ |
| **GNSS** | Satellites min/avg/max = **17 / 19.6 / 21** · HDOP **0.64 / 0.68 / 0.92** · `GPS.Status = 4` (**DGPS/SBAS**, `GPS_SBAS_MODE = 2`) — **no RTK**, no moving baseline (`GPS.Yaw = 0`) · hAcc ≈ 1.0 m |
| **IMU / vibration** | Vibration max **0.35 m/s²**, **zero clipping** — clean. Both IMUs in the EKF (`EK3_IMU_MASK = 3`); internal temp 44–45 °C |
| **Compass** | Healthy; `COMPASS_OFS = (33.9, 34.2, −6.5)`; **`COMPASS_PMOT_EN = 0`** → no motor compensation (A2) |
| **EKF3** | No errors, no innovation warnings, no position jumps during the run. `EK3_SRC1_POSXY/VELXY = 3` (GPS), `EK3_SRC1_YAW = 1` (compass) |
| **Failsafes** | None active during the run. `FS_THR_ENABLE = 1`, `FS_ACTION = 2 (RTL)`, `FENCE_ENABLE = 1`, `FENCE_RADIUS = 100 m`, `FENCE_ACTION = 1` |
| **RC input** | `RCIN.C1 = RCIN.C3 = 1500 µs` constant for the whole run → **no pilot input, fully autonomous** |

---

## 5. Perception and Planning

*Not applicable — no perception payload was configured or logged in this run. Section removed.*

---

## 6. Power, Propulsion, and Reliability

### This run (16:50:01 – 16:51:52)

| Metric | Value | Notes |
| ------ | ----- | ----- |
| **Initial / Final voltage** | `23.44 V` / `23.38 V` | Min under load `23.22 V`; 6S pack, negligible sag |
| **Average / Peak current** | `0.24 A` / `0.84 A` | ⚠️ implausibly low — see anomaly **A3** |
| **Energy / Charge consumed** | `0.175 Wh` / `7.5 mAh` | `RemPct = 91 %` at start |
| **Estimated endurance** | *not derivable from this run* | Energy measurement invalid (A3) |
| **Efficiency (mass-normalised)** | `15.5 mWh/m` ⇒ **6.0 mWh/(kg·m)** at the 2.593 kg all-up mass | indicative only (A3); comparable with 2.7 mWh/(kg·m) on the three-leg run |
| **Max temperature** | not instrumented (ESC / motors / OBC) | IMU 44–45 °C only |
| **Hull integrity / waterproofing** | *not recorded — to be filled in by the operator* | — |
| **Attitude reference** | Constant **+4.00° roll / −1.77° pitch** offset for the whole session (σ 0.06°) — **the Pixhawk mount**, not a hull list: the board is strapped off-centre and not square to the deck (operator, 2026-12-29). On 26 Dec the same boat read **+11.65°** with the board re-strapped. See anomaly C8 of the 26 Dec report | `ATT` |
| **Communications / Telemetry** | **Stable** — 203 msg/s from the GCS, max inter-message gap **0.10 s**, zero dropouts > 1 s during the run | `qgc_2026-12-23 16-59-55.tlog` |

### Whole session (16:09:19 – 17:03:14, 53.9 min) — for context

| Metric | Value |
| ------ | ----- |
| Total path length | 222.5 m |
| Energy consumed | 8.49 Wh |
| Pack voltage | 23.92 V → 21.46 V (min 21.21 V) |
| Current | mean 0.47 A, **peak 14.7 A at 16:40:26** (full-throttle manual driving) |
| Max SOG | **1.20 m/s at 17:02:04** (`MANUAL`); 1.14 m/s at 16:17:52 under 50 % throttle |
| GNSS | sats min/avg 15 / 20.4, HDOP max 0.94 |
| RC-link failsafes | 6 events: 16:19:52, 16:29:11, 16:30:20, **16:41:57 (60 s)**, 16:47:20, **16:58:40 (95 s)** |

---

## 7. Anomalies, Root Cause, and Next Actions

### Observed Anomalies

**A1 — Heading loop: 32° overshoot then sustained ±12° oscillation (*hunting*)**
* *Log timestamps:* 16:50:27 – 16:51:30 — in the video, `[00:34 – 01:37]`.
* *Observed symptom:* after `AUTO` engaged the boat turned from 23.9° to a **164.0° peak** at
  16:50:35 (bearing 131.9° → **+32° overshoot**), then settled into a **limit cycle between 107°
  and 130°** (mean error **−11.6°**, amplitude ±12°, period ≈ 12 s) with yaw rate RMS 5.7 °/s and
  peaks of 22.2 °/s. The cross-track error oscillated in phase (−0.26 … +0.08 m).
* *Probable cause / hypothesis:* under-damped steering-rate loop. `ATC_STR_RAT_P = 0.20` and
  `FF = 0.20` with `I = 0.05` are the ArduRover *defaults*, never tuned for this hull; the
  angle-to-rate conversion `ATC_STR_ANG_P = 2.0` is also default. `ATC_STR_RAT_MAX = 120 °/s` is
  5.4× the highest rate ever demanded, so the rate limiter is not involved.
  → *Highest-priority tuning item.*

**A2 — Persistent −11.6° crab angle with a one-sided (−0.09 m) cross-track bias**
* *Log timestamps:* 16:50:55 – 16:51:26 (steady cruise).
* *Observed symptom:* the boat holds a heading consistently left of the line-of-sight bearing and
  rides to one side of the leg; the differential command has a permanent **+67 µs mean** offset
  and the left thruster is the lower of the two throughout.
* *Probable cause / hypothesis:* either (a) a genuine steady lateral disturbance, or (b) a
  systematic thrust/heading asymmetry between the two thrusters — `COMPASS_PMOT_EN = 0`, so
  motor-current magnetic interference is *not* being compensated, and the thrusters are close to
  the compass on a hull of this size. The measured ambient current (≲ 0.04 m/s, see Appendix C)
  is too small to produce a −11.6° crab at 0.16 m/s (that would need ≈ 0.03 m/s of beam
  component — borderline, so (a) cannot be fully excluded either).
  → *Run a both-thruster step test in still water and enable `COMPASS_PMOT_EN` + `COMPASS_MOT`
  calibration to separate the two.*

**A3 — Current / power telemetry inconsistent with the drivetrain**
* *Log timestamps:* whole run; e.g. 14.7 A reported at 16:40:26 under full manual throttle.
* *Observed symptom:* the boat thrusted continuously for 77 s and reported **0.24 A mean /
  0.84 A peak** at 23.4 V (≈ 5.7 W). Two thrusters cannot move the hull at 0.16 m/s on 5.7 W.
* *Probable cause / hypothesis:* the sensor *works* at full throttle (14.7 A), so this is not a
  dead channel — it points to a scaling/wiring problem, or to the AUTO-mode thrust current
  bypassing the sensed rail. `BATT_AMP_PERVLT = 36.36`, `BATT_VOLT_MULT = 18.18` — verify against
  the actual power module. **All energy/endurance figures in §6 are therefore not trustworthy.**
  → *High priority: calibrate against a known load.*

**A4 — Three mid-session firmware re-initialisations (none during this run)**
* *Log timestamps:* **16:29:21, 16:43:04, 17:03:0x** — full ArduRover/ChibiOS/IOMCU banner
  sequences re-appear inside a DataFlash log whose time base stays perfectly continuous
  (no `TimeUS` reset, single file `00000073`).
* *Observed symptom / hypothesis:* the first is immediately preceded in the tlog by GCS command
  traffic (`COMMAND_LONG 397` and `395`, both `ACK 4 = FAILED` at 16:29:03), i.e. an
  **operator/GCS-initiated re-initialisation rather than a spontaneous watchdog reset**.
  → *Confirm with the operator. If unintentional, treat as high priority (brown-out / watchdog).*

**A5 — Repeated RC-link failsafes, including one of 95 s**
* *Log timestamps:* 16:19:52, 16:29:11, 16:30:20, **16:41:57 (60 s)**, 16:47:20, **16:58:40 (95 s)**.
* *Observed symptom:* `Radio Failsafe` → `RTL` / `HOLD`. The closest events are 2 min 14 s before
  the run start and 6 min 49 s after the run end — **none during this run**.
* *Probable cause / hypothesis:* RC link (transmitter/receiver), because the *telemetry* link
  stayed up (203 msg/s, max gap 0.18 s) while the RC failsafe was asserted.
  → *Medium priority: log RC link quality; consider `FS_THR_ENABLE = 0` when commanding through
  the GCS joystick, or harden the RC link.*

**A6 — `CRUISE_SPEED` / `CRUISE_THROTTLE` are inconsistent with the actual hull**
* *Log timestamps:* 16:17:52 (manual, 50 % throttle, 1.14 m/s) vs. 16:50:14–16:51:32 (AUTO, 9.0 %
  mean throttle, 0.136 m/s).
* *Observed symptom:* ≈ 0.015–0.023 m/s per % throttle, so `CRUISE_THROTTLE = 29 %` corresponds
  to ≈ **0.45–0.66 m/s — roughly 3× the configured `CRUISE_SPEED = 0.18 m/s`**.
* *Probable cause / hypothesis:* both parameters carried over from a template and never calibrated
  for this hull. Today's impact is limited (the speed loop uses `ATC_SPEED_P/I`, not
  `CRUISE_THROTTLE`), but the feed-forward is wrong and the boat is being run ~6× below its
  demonstrated capability.
  → *Recalibrate and raise the survey speed.*

**A7 — Arming with checks disabled, and arming while in `RTL`**
* Every arming of the session printed "Warning: Arming Checks Disabled"; this run was also armed
  **13.5 s before `AUTO` was selected, while still in `RTL`** (16:50:01 vs 16:50:14). Because the
  boat was already inside the RTL acceptance radius ("Reached destination" at 16:48:16) no motion
  resulted, but the procedure is unsafe for a boat further from home.
  → *Arm in `MANUAL`/`HOLD`, and re-enable arming checks before any test used for tuning.*

**A8 — Waypoint completion declared 19.6 s after entering `WP_RADIUS` (minor)**
* *Log timestamps:* WpDist < 3.0 m at **16:51:12.3**; "Reached waypoint #1" at **16:51:31.9**,
  when WpDist was ≈ 0.2 m (min 0.00 m at 16:51:33).
* *Probable cause / hypothesis:* final-waypoint completion evidently does not use the full
  `WP_RADIUS = 3 m` — the vehicle is driven essentially onto the point. Low severity, but it makes
  `WP_RADIUS` misleading when planning short legs (this leg was only 10.5 m).
  → *Confirm ArduRover's final-WP logic and consider a longer leg for the next test.*

### Action Plan Before Next Test

* [ ] **\[High Priority\]** Tune the **steering-rate loop** (A1): start from `ATC_STR_RAT_P = 0.2
      → 0.4–0.6`, keep `FF`, and add `D`; validate with a 90° step-response test at 0.18 and
      0.5 m/s. Target: < 10 % overshoot, no sustained oscillation.
* [ ] **\[High Priority\]** Calibrate / re-route the battery current sensor so thruster power is
      actually measured (A3) — no endurance or efficiency claim is valid until then.
* [ ] **\[High Priority\]** Repeat this exact 1-WP approach **in both directions** of the water
      body (A2) — if the crab angle flips sign the cause is environmental; if it does not, it is a
      thruster/compass asymmetry.
* [ ] **\[Medium Priority\]** Enable `COMPASS_PMOT_EN` and run `COMPASS_MOT` calibration, then a
      compass-vs-GPS-course check (A2).
* [ ] **\[Medium Priority\]** Recalibrate `CRUISE_SPEED` / `CRUISE_THROTTLE` (A6) and raise the
      survey speed — 0.18 m/s is 6× below what the hull demonstrably does and only exercises 23 %
      of the thruster authority. Sweep 0.3 → 0.8 m/s.
* [ ] **\[Medium Priority\]** Investigate the three firmware re-initialisations (A4) and the RC
      failsafes (A5) with the operator.
* [ ] **\[Medium Priority\]** Change the pre-run procedure: arm in `MANUAL`/`HOLD`, and re-enable
      `ARMING_SKIPCHK` off (A7).
* [ ] **\[Low Priority\]** Instrument the environment: the current could only be bounded here
      precisely because there is no wind/current sensor — add a shore anemometer or log a
      wind estimate.
* [ ] **\[Low Priority\]** Automate the report: `analysis/metrics.py --run 2026-12-23_1650` regenerates every
      number (`metrics/2026-12-23_1650.json`) and figure from the cached extraction.

---

## Appendix A — Session context (23 Dec 2026)

One continuous DataFlash log (16:09:19 – 17:03:14, 53.9 min, 3.26 M messages) containing **five
manoeuvre blocks**. The 16:50 try-out is block #4 and is the **first block that completed a
mission**.

| # | Window (UTC) | Mode | Content | Peak SOG (GNSS) |
| - | ------------ | ---- | ------- | --------------- |
| 1 | 16:11:13 – 16:25:15 | `MANUAL` | Manual RC driving (RCIN 1100–1900, `ThrOut` to 50 %). 1 RC failsafe at 16:19:52 | **1.14 m/s** |
| 2 | 16:25:18 – 16:28:33 | `MANUAL` / `HOLD` | Manual driving; `AUTO` refused ("No Mission") | **1.13 m/s** |
| 3 | 16:33:02 – 16:39:38 | `AUTO` | First mission uploaded (1 WP) — never completed | 0.33 m/s |
| **4** | **16:50:01 – 16:51:52** | **`AUTO`** | **This report — 1 WP, completed** | **0.35 m/s** |
| 5 | 16:53:44 – 16:58:14 | `AUTO` | 3-WP mission (Appendix B) | 0.31 m/s |

Mode/message highlights: `AUTO` was refused at 16:10 and again at 16:28–16:29 with
"No Mission. Can't set AUTO." — the mission had not been uploaded yet. `HOLD` was entered at the onset of
every RC failsafe (8 distinct events: 16:19:52, 16:29:11, 16:30:20, 16:33:22, 16:41:57, 16:47:20,
16:58:40, 17:02:42), i.e. it is the failsafe response despite `FS_ACTION = 2 (RTL)` being set.

## Appendix B — Follow-on run: 3-waypoint mission (16:54:44 – 16:58:14)

Same session, 3 minutes after the try-out. Included for completeness — *not* part of the 16:50
assessment.

| Leg | From → To | Length | Arrival |
| --- | --------- | ------ | ------- |
| — | home `41.504780, −8.161913` → WP1 `41.504705, −8.162003` | 11.2 m | 16:55:53.3 |
| 1 | WP1 → WP2 `41.504649, −8.161934` | 8.5 m | 16:56:45.9 |
| 2 | WP2 → WP3 `41.504752, −8.161827` | 14.5 m | 16:58:14.8 |
| **Total** | | **≈ 34.2 m** (measured path 34.15 m) | 210 s |

| Metric | Value |
| ------ | ----- |
| CTE RMS / max | **0.218 m** / 0.602 m |
| Speed commanded / achieved | 0.153 / 0.157 m/s (max 0.216) |
| PWM range | 1464 … 1574 µs (no saturation) |
| Pack voltage / energy | 23.41 → 23.38 V · 0.323 Wh |
| GNSS | 20.4 sats avg, HDOP max 0.90 |
| Outcome | **3/3 waypoints reached, mission complete**; RC failsafe at 16:58:40 → `HOLD` (after completion) |

## Appendix C — Method notes and data caveats

* **Absolute time base.** `TimeUS` in the DataFlash log is boot-relative. Absolute UTC was
  recovered from the `GPS` messages' own week/millisecond fields (`GWk`/`GMS`) by least squares
  against `t` (fit residual σ = **13 ms**):

  ```
  UTC(t) = 2026-12-23 00:00:00 + (1.000023 · t + 58159.627) s
  t      = seconds since the first TimeUS of pixhawk_6c_00000073.BIN (TimeUS = 40 047 366 µs)
  ```
* **`tlog` filenames are the *end* time, not the start.** `qgc_2026-12-23 16-59-55.tlog` covers
  **16:42:39 – 16:59:55**, which is why the 16:50 run lives in that file and not in
  `qgc_2026-12-23 16-41-37.tlog` (which covers 16:28:58 – 16:41:36).
* **Message availability.** This build logs `POS, GPS, ATT, THR, NTUN, PIDS, RCOU, RCIN, BAT,
  MODE, MSG, EV, VIBE, XKF*`. There is **no `XTRK` message** — cross-track error comes from
  `NTUN.XTrack`. `ATT.DesYaw` is not populated in Rover `AUTO`. In `NTUN`, `Yaw` is in
  **centi-degrees** (`NTUN.Yaw/100` matches `ATT.Yaw` exactly) while `DesYaw`/`WpBrg` are degrees.
* **Current bound from free drift (5 unpowered windows).** 16:13:32–16:14:29 → 0.93 m @ 270°;
  16:28:18–16:29:38 → 1.09 m @ 289°; 16:49:15–16:50:01 → 0.77 m @ 262°; 16:51:51–16:53:44 →
  1.11 m @ 33°; 16:54:18–16:54:44 → 1.00 m @ 300°. Speeds 0.010–0.039 m/s with **incoherent
  headings** → the motion is GNSS position noise, not a coherent current. The current is bounded
  at **≲ 0.04 m/s**, direction undetermined. (An earlier draft of this analysis mistakenly
  attributed the 111° yaw swing at 16:50:15–16:50:41 to a current; in the corrected time base
  that swing happens *after* `AUTO` engaged and is a **commanded** turn — 23.9° → 135° under
  thrust.)
* **Clean run.** The 111 s run window contains no failsafe, no `ERR` subsystem event, no mode
  change other than the operator's `AUTO` selection, and RC inputs fixed at 1500 µs → a clean
  autonomous dataset.
* **Reproduction.** `analysis/metrics.py --run 2026-12-23_1650` → `metrics/2026-12-23_1650.json` + `figures/2026-12-23_1650/*.png`;
  input cache built by `analysis/_archive/03_extract_sess.py` → `data/cache/2026-12-23/`; notebook
  [`notebooks/2026-12-23_1650.ipynb`](../notebooks/2026-12-23_1650.ipynb) reproduces the analysis interactively.
