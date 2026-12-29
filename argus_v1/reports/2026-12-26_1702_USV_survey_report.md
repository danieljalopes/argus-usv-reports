# Field Test Report — ARGUS USV · Survey Mission with Camera-Trigger Items

> **Erratum (report version 1.1, 2026-12-29) — anomaly C3 is closed.** The manual segment of the
> 17:15 flight (`USV-20261226-03`, §7.2) drove both thrusters to the PWM endpoints and drew
> **10.15 A** with a **1.74 V** sag, giving the same source resistance as the 0.16 A cruise readings
> (**0.170 / 0.174 Ω**). The current sensor is therefore **correct**, and every energy figure in this
> report that is qualified as a "lower bound" should be read as a **measurement**. No other result
> changes. See `reports/2026-12-26_1714_USV_smartrtl_report.md` §7.2.

**Test ID:** `USV-20261226-02` · **Report version:** 1.1 · **Date of issue:** 2026-12-29

> Sources: `argus_v1/data/raw/2026-12-26/pixhawk_6c_00000074.BIN` (ArduPilot DataFlash, 206.8 MB,
> 16:26:23 – 17:25:00 UTC) and `argus_v1/data/raw/2026-12-26/qgc_2026-12-26 17-26-02.tlog`
> (QGroundControl telemetry, 16:24:44 – 17:26:02 UTC). This report covers **session block #2** of that
> log (AUTO engaged 17:02:35); block #1 (16:37, four-waypoint) is `USV-20261226-01` and block #3
> (17:15) is `USV-20261226-03` in the companion report.
> Figures: `argus_v1/figures/2026-12-26_1702/1…5.png` · Metrics: `argus_v1/metrics/2026-12-26_1702.json`
> (reproducible with `uv run python analysis/metrics.py --run 2026-12-26_1702`).
> Design data (mass, geometry, CoM, thrust limits): `argus-usv-sim` (Onshape CAD → URDF/SDF, Gazebo).
> **Analysis notebook:** [`notebooks/2026-12-26_1702.ipynb`](../notebooks/2026-12-26_1702.ipynb)
> — the executed notebook for this run (41 cells, 5 figures inline): it reproduces every number
> below, including the payload audit (D1–D3) and the ambient-current bound.

---

## 1. Test Metadata

| Field | Value |
| ----- | ----- |
| **Test ID** | `USV-20261226-02` (session block #2; flown on the same arming as the 16:37 run) |
| **Date** | 2026-12-26 |
| **Time (Start – End)** | **17:02:35 – 17:09:18 UTC** (`AUTO` engaged 17:02:35.2, four legs to 17:07:53.9, `RTL` item to `Mission Complete` 17:09:18.5) · vehicle **armed since 16:37:30**, i.e. no separate arming for this run |
| **Location** | items `41.505322 N 8.162313 W` → `41.505242 N 8.162369 W` → `41.505180 N 8.162412 W` → `41.505100 N 8.162468 W` · home `41.505140 N 8.162568 W` · ≈ **391 m AMSL** — **Barragem da Queimadela, Portugal** (small reservoir; operator, 2026-12-29) |
| **Operator / Team** | *not disclosed by the operator (2026-12-29)* |
| **Software Version / Commit** | `ArduRover V4.7.3 (d9c5097c)` · ChibiOS `d103983f` · GCS: QGroundControl |
| **Hardware Configuration** | Pixhawk 6C `0033002B 32335105 33353537`; 2× differential thrusters (skid-steer): `SERVO1_FUNCTION=73` (ThrottleRight), `SERVO3_FUNCTION=74` (ThrottleLeft, reversed), PWM 1100–1900 µs / trim 1500 µs, `MOT_PWM_TYPE=0`, `MOT_THR_MAX=50 %`; single u-blox GNSS, **no RTK**; 6S pack (`BATT_CAPACITY=3300 mAh`, `BATT_AMP_PERVLT=36.364`); `COMPASS_PMOT_EN=0`; **no parameter change vs the 23 Dec session** (full diff: 940 common parameters, only calibration/boot counters differ) |
| **Payload / mission type** | **Survey with distance-triggered camera items**: mission item 4 = `DO_SET_CAM_TRIGG_DIST` **10 m** (trigger immediately), item 6 = the same command with **0 m** (stop). **`CAM1_TYPE = 0`** — *no camera backend configured*. See §5 |
| **Mass / displacement** | **2.593 kg** (URDF inertial) / **2.600 kg** (SDF) from the Onshape CAD export, **all-up and including the 6S pack and all equipment** (operator, 2026-12-29, "≈ 2.5 kg") ⇒ **≈ 25.5 N** · CoM on the centreline, 27 mm below the float axis |
| **Hull geometry** | Catamaran-type raft on **4 float tubes** (3 longitudinal + 1 transverse at the bow), Ø **90 mm** × **297 mm**; **LOA 0.387 m**, **beam 0.470 m**, height **0.218 m**; **draft ≈ 34 mm** at 2.6 kg · *design values from CAD, not measured on the built hull* |
| **Propulsion** | 2× 3-blade propellers Ø **60 mm** at **x = ±0.089 m**, **y = −0.139 m**; thrust along +Y; **3.0 N** forward / **2.0 N** reverse per thruster (model command limits) ⇒ **6.0 N installed, T/W ≈ 0.235** |
| **Mission** | **9 items uploaded** (17:02:20, `Flight plan received`, `MIS_TOTAL = 9`; sequence 0 is the home slot QGroundControl always writes, sequence 1 is the first item counted below): `NAV_TAKEOFF` (at home) · WP · WP · `CAM_TRIGG_DIST 10 m` · WP · `CAM_TRIGG_DIST 0 m` · WP · `NAV_RETURN_TO_LAUNCH` ⇒ **4 legs, 29.37 / 10.06 / 7.78 / 10.06 m = 57.25 m planned**; `WP_RADIUS = 3 m`, `WP_SPEED = 0.18 m/s`, `LOIT_RADIUS = 2 m` |
| **Log Files** | `pixhawk_6c_00000074.BIN` (206.8 MB, 16:26:23 – 17:25:00) · `qgc_2026-12-26 17-26-02.tlog` (16:24:44 – 17:26:02) |
| **Analysis notebook** | [`notebooks/2026-12-26_1702.ipynb`](../notebooks/2026-12-26_1702.ipynb) — executes top-to-bottom, 41 cells, 5 figures |
| **Video (YouTube)** | **“Autonomous USV – Survey Mission in Open Water \| Current Conditions”** — <https://www.youtube.com/watch?v=5DKqNXcfxIc> |
| **Photos / other media** | none found in the workspace — **and none produced by the vehicle** (§5) |

### Video evidence

> 🎥 **Run filmed and published on YouTube.**
> **“Autonomous USV – Survey Mission in Open Water | Current Conditions”** — <https://www.youtube.com/watch?v=5DKqNXcfxIc>
>
> The video is the qualitative record of the **first mission that was planned as a survey rather than
> as a waypoint demonstration** — a longer first leg (29 m), three short legs at ≈ 207°, and two
> camera-trigger commands in the middle. It corroborates the timeline in §3 (AUTO 17:02:35.2, items
> reached 17:05:01 / 17:06:08 / 17:06:53 / 17:07:54, mission complete 17:09:18.5) and shows what the
> telemetry cannot: whether the hull tracked the strip plane and whether anything was actually
> imaged.
>
> *The two claims in the title are the author's description, not measurements:* "open water" (the
> logged track stays inside the same reservoir basin — 35 m × 26 m of it — as the earlier runs) and
> "current conditions" (quantified independently in §6 at ≈ 1 cm/s, i.e. 5 % of boat speed).
> Quantitative statements come from the `.BIN`/`.tlog`, never from the video.
>
> **Timebase (added 2026-12-29).** Anchored on the event the author identified: **the mission start at
> `00:37`**, which the log places at **`17:02:35.2` UTC** (`MANUAL` → `AUTO`). Hence
> **`00:00` (video) = `17:01:58.2` UTC**, `UTC = video + 17 min 01.98 s`. Portugal is on
> **WET = UTC+0** in December; the anchor is read by eye, so the video column is good to about
> **±2 s** and exists to find the moment in the footage, not to date the log. The 37 s of footage
> before the anchor carry the upload of the nine-item plan, with the boat still disarmed in `MANUAL`.
>
> *Video description: none published (author confirmed, 2026-12-29). See Appendix B.*

### Environmental Conditions

| Item | Observation | Source |
| ---- | ----------- | ------ |
| **Water body** | Small reservoir (**Barragem da Queimadela**, PT); this mission's track spans **≈ 21 m × 25 m** (legs only: 17 m × 25 m) | `POS` |
| **Water state / Waves** | **Calm.** Roll σ 0.07°, pitch σ 0.06° — *about a constant +11.63° / −2.19° attitude offset from the tilted Pixhawk mount, anomaly C8 of `USV-20261226-01`* | `ATT` |
| **Ambient set / current** | **≈ 0.009 m/s toward ≈ 280° (WNW)** from 5 unpowered windows (525 s); the session-wide 12-leg thrust fit gives 0.0081 m/s toward 266° (§6 of the companion report) | `POS`, `THR` |
| **Light** | **End of day** — local sunset is ≈ 17:11 UTC, so the last two legs and the return were flown in the last 4 minutes of usable light. Relevant to a *photographic* mission (§5) | computed |
| **GNSS** | **DGPS (`Status = 4`) from the first sample of the run** — 17–21 sats, HDOP 0.63–0.81. Strictly better than the 16:37 run, which started on a 3D fix | `GPS` |

---

## 2. Objective and Success Criteria

**Objective (as flown).** Execute a nine-item mission in which a *survey strip* is delimited inside
the waypoint sequence by two distance-triggered camera commands, and measure how well the vehicle
holds that strip. Unlike the 16:37 run, the first leg is long (29 m) and the three short legs run
parallel at ≈ 207°, so this is the first attempt at a **coverage** geometry rather than a loop.

*Criteria are the ones applied in the other reports of the campaign; they are the analyst's reading
of a "survey mission", and should be replaced by the team's contractual thresholds if they differ.*

| # | Criterion | Required | Achieved | Status |
|---|---|---|---|---|
| 1 | All mission items executed in order | 9/9 | 9/9 replayed in `MSG`, incl. both `CAM_TRIGG_DIST` items | ☑ |
| 2 | All 4 waypoints reached | 4/4 | **4/4** (`Reached waypoint #2/#3/#5/#7`) | ☑ |
| 3 | **Images captured at the commanded spacing** | ≥ 1 per 10 m on the trigger leg | **0 images — `CAM1_TYPE = 0`, no camera backend, no `CAM` messages in the log** | ✗ |
| 4 | **Coverage**: a genuine survey area, not a demonstration | parallel lines with designed spacing | **no:** 57 m of track, three 8–10 m legs, same heading, no line spacing or overlap design | ✗ |
| 5 | Cross-track RMS on the flown legs | ≤ 0.25 m | **0.174 m** (max 0.987 m, on the 29 m leg) | ☑ |
| 6 | Speed tracking | within ±20 % of `WP_SPEED = 0.18 m/s` | commanded 0.138 m/s (**−23 %**), EKF 0.142, GPS 0.169 | ~ |
| 7 | No failsafe during the mission | 0 | 0 | ☑ |
| 8 | Controlled termination | RTL and disarm | `NAV_RETURN_TO_LAUNCH` executed (84.6 s) → `Mission Complete`; **but stayed armed in `AUTO` for 5 min 46 s afterwards** | ~ |
| 9 | Payload geometry repeatable | a trigger window that can be re-flown | trigger window covers **one 7.8 m leg**, i.e. ≤ 1 image even with a working camera | ✗ |

**Verdict on the stated objective:** **the navigation objective was met and the survey objective was
not.** The mission file was a valid survey *structure* flown competently; the payload was never
connected to it. This is the single most important finding of the report and it is treated in §5.

---

## 3. Executive Summary and Event Timeline

The vehicle flew a nine-item mission in **5 min 18 s of `AUTO`** (four legs, 318.6 s) plus an 84.6 s
automatic return, reaching all four waypoints with **CTE RMS 0.174 m** — statistically identical to
the 16:37 run (0.174 m) and to the 23 Dec three-waypoint run. The track was flown on a **DGPS fix
from the first sample**, in calm water, with 40 % of the differential-thrust authority used and no
failsafe. The **camera commands were executed by the autopilot but could not act**: `CAM1_TYPE = 0`
means ArduPilot has no camera driver, so `DO_SET_CAM_TRIGG_DIST` wrote a trigger distance to a
non-existent backend and no `CAM` message was emitted. The vehicle therefore performed a **survey
flight with no survey data**, and the geometry would have produced at most one image anyway.

### Event Timeline

| Time (UTC) | Video | `t` [s] | Event | Note |
|---|---|---|---|---|
| 17:02:20.4 | `[00:22]` | 2157.2 | `Flight plan received` / `New mission` | 9 items, `MIS_TOTAL = 9` |
| — | — | — | *(vehicle already armed since 16:37:30)* | no separate arming for this run |
| 17:02:35.2 | `[00:37]` | 2172.0 | **`AUTO` engaged**, item 1 `NAV_TAKEOFF` (at home) | mode `MANUAL`(0) → `AUTO`(10) at `t` = 2171.96 **Video anchor** |
| 17:05:01.5 | `[03:03]` | 2318.2 | **item 2 reached** (`Reached waypoint #2`) | first leg: 146.2 s, 29.4 m planned |
| 17:06:08.0 | `[04:10]` | 2384.7 | **item 3 reached**, item 4 `CAM_TRIGG_DIST 10 m` | trigger window **opens** |
| 17:06:53.4 | `[04:55]` | 2430.1 | **item 5 reached**, item 6 `CAM_TRIGG_DIST 0 m` | trigger window **closes** (45.4 s, 7.8 m) |
| 17:07:53.9 | `[05:56]` | 2490.6 | **item 7 reached**, item 8 `NAV_RETURN_TO_LAUNCH` | all 4 waypoints done, 4 min 39 s after `AUTO` |
| 17:09:18.5 | `[07:20]` | 2575.2 | **`Mission Complete`** | 84.6 s return; mode **remains `AUTO`** |
| 17:13:53.4 | `[11:55]` | 2850.4 | `Throttle disarmed` | 4 min 35 s after mission complete, still in `AUTO` |
| 17:14:47 | `[12:49]` | 2903.8 | re-armed (`Arming Checks Disabled`) | preparation for the 17:15 run |
| 17:15:04.9 | `[13:07]` | 2921.7 | mode → `MANUAL` (operator) | handover between blocks #2 and #3 |

*The **Video** column is `mm:ss` in <https://www.youtube.com/watch?v=5DKqNXcfxIc>, from
`video = UTC − 17 min 01.98 s` (§1); the dash marks the row that is not a single event — the vehicle
was already armed from the 16:37 run.*

The run inherits the 16:37 session state: **no new arming, no reboot, no parameter write** between
the two missions (a single boot for the whole log, `t = 0` at **16:26:23.2**).

---

## 4. Guidance, Navigation and Control

### 4.1 Trajectory and tracking

![Trajectory](../figures/2026-12-26_1702/1_trajectory.png)

*Figure 1 — the survey run (blue, four `AUTO` legs) with the automatic return (red dashed) and the
neighbouring runs of the same session (grey 16:37, olive 17:15).*

| Metric | Value | Reference |
|---|---|---|
| Legs / duration | **4 legs**, 318.6 s (146.2 / 66.5 / 45.4 / 60.5 s) | — |
| Planned / flown path | **57.25 m** planned → **68.80 m** flown in `AUTO` (**1.20 ×**) | 16:37 run: 55.38 → 65.59 m (**1.18 ×**) |
| Total track incl. return | **82.28 m** | RTL adds 84.6 s and 13.5 m |
| GPS speed | mean **0.169 m/s**, p95 0.235, max 0.443 | `WP_SPEED = 0.18 m/s` |
| Commanded / EKF speed | 0.138 / 0.142 m/s | speed loop tracks its own command to 0.004 m/s |
| Cross-track (flown legs) | mean **+0.022 m** · \|mean\| 0.096 · **RMS 0.174 m** · max 0.987 m | `WP_RADIUS = 3 m` |
| Yaw rate | RMS **4.39 °/s**, max 22.09 °/s | `ATC_STR_RAT_MAX = 120 °/s` ⇒ 4 % / 18 % |

| Leg | Planned | Duration | Bearing | CTE RMS (whole leg) | CTE max | Heading err (cruise) | GPS speed (cruise) |
|---|---|---|---|---|---|---|---|
| 1 (items 1→2) | 29.37 m | 146.2 s | 041.3° | 0.222 m | **0.987 m** | +17.1° | 0.180 m/s |
| 2 (2→3) | 10.06 m | 66.5 s | 207.9° | 0.204 m | 0.446 m | −28.7° | 0.162 m/s |
| 3 (3→5) | 7.78 m | 45.4 s | 206.8° | **0.070 m** | 0.136 m | −43.4° | 0.162 m/s |
| 4 (5→7) | 10.06 m | 60.5 s | 207.4° | **0.078 m** | 0.194 m | −36.5° | 0.154 m/s |

**Read.** The pattern is the same as in every previous run of the campaign: **the straight, steady
legs are excellent (0.070 and 0.078 m RMS) and the error lives at the corners and on the long
approach**. Leg 1 carries the only 1 m excursion and it happens in the turn out of the takeoff item,
where the 29 m leg gives the controller time to settle; legs 3 and 4 are the cleanest of the session
because they are short, parallel and away from the bank.

**Where the 1.20 × planned-to-flown ratio comes from** (it is not noise, and it matches the 16:37
run's 1.18 ×). Per leg, the *net* displacement agrees with the plan closely — 9.82 vs 10.06 m,
7.90 vs 7.78 m and 9.97 vs 10.06 m on legs 2–4 — while the *flown* path is **1.26–1.34 ×** that net
displacement in every leg. So the vehicle is not missing waypoints, it is **flying each leg as an
arc**, turning onto the next heading throughout the leg rather than at its end; leg 1 additionally
started **4.5 m** short of the takeoff item. For a survey this matters in one way only: the corners,
which is where the coverage gap is. On 8 m legs a `WP_RADIUS` of 3 m means 40 % of every leg is
effectively in a turn arc.

### 4.2 Controller and actuators

| Metric | Value | Reading |
|---|---|---|
| Throttle output | −14.3 … +20.1 % | far from `MOT_THR_MAX = 50 %`; never authority-limited |
| PWM C1 (right) / C3 (left) | mean **1556.7** / **1481.9 µs** | +57 µs above trim on the right, −18 µs on the left |
| Differential `C1 − C3` | mean **+74.9 µs**, σ 27.6, range −112 … +161 | **40.2 %** of ±400 µs authority at peak |
| Yaw rate used | RMS 4.39 °/s (4 % of limit) | damping question, not an authority question |

**Read.** The **thruster asymmetry is now the most reproducible number in the campaign**: **+74.9 µs**
here against **+70.5 µs** on the 16:37 run of the same day, **+71.7 µs** on the 23 Dec three-leg run
and **+67 µs** on the 23 Dec try-out — four measurements, one boat, σ ≈ 3 µs between runs. Per-leg
means here are 81.1 / 72.9 / 74.7 / 73.1 µs, i.e. the bias does not depend on heading or on leg
length, which further weakens any current- or turning-related explanation and keeps the mechanical
one (thrust or drag mismatch between the two sides, or a `SERVO_TRIM` offset) standing. It remains
**anomaly C2**, unclosed, and it is the item that must be bounded before any `ATC_STR_RAT_D` work:
a `D` term cannot remove a bias.

The attitude reference is the **same tilted-platform offset as the earlier run** — **roll +11.63°
(σ 0.07°), pitch −2.19° (σ 0.06°)** for the whole mission, with the thrusters at rest and at cruise.
The cause is known: the Pixhawk is strapped off-centre and not square to the deck (operator,
2026-12-29), i.e. **C8 is a mounting error, not a hull list**; the fix is a flat pad and tight
straps. Nothing in this section depends on it.

### 4.3 Heading channel — anomaly C1, worse here than in the earlier run

![Guidance](../figures/2026-12-26_1702/3_guidance.png)

*Figure 3 — cross-track error (top), reported heading vs GNSS course (middle), speeds (bottom).
Waypoint handovers are the dotted vertical lines.*

| Metric (cruise samples, speed > 0.13 m/s) | This run | 16:37 run | 23 Dec runs |
|---|---|---|---|
| Δ = `ATT.Yaw` − `GPS.GCrs`, mean | **−9.1°** | +3.2° | −0.9° |
| sd | **28.0°** | 19.4° | 9.0° |
| p5 / p95 | **−45.1° / +25.7°** | −34.1 / +37.1° | — |
| Time with \|Δ\| > 20° | **55.1 %** | 33.5 % | 1 % |

**Read.** The heading channel is **more degraded in this run than in the 16:37 run**, and the sign
has flipped (the reported heading now lags the course instead of leading it). Legs 2–4 show cruise
means of −28.7°, −43.4° and −36.5° while their *courses* were all ≈ 207°, i.e. the GPS course was
consistent and only the reported heading wandered. Two consequences:

* The number is **worse on the legs flown later in the session**, which fits the picture of a
  magnetometer being dragged by thermal/current state rather than a fixed misalignment — but this is
  a single mission and cannot separate that from the roll-reference error of §4.2 (`atan(tan I·sin φ)`
  ≈ 17° at this tilt), which is now the leading candidate and is testable for free by re-flying with
  the board square.
* **All heading-error columns in §4.1 must be read as instrument output, not steering error.** The
  cross-track numbers are GNSS-derived and unaffected; the *steering* conclusions rest on yaw rate and
  PWM, which are unaffected.

---

## 5. Survey Payload and Mission Geometry

This is the section that decides whether the title of the video is earned.

![Survey geometry](../figures/2026-12-26_1702/2_survey_geometry.png)

*Figure 2 — the uploaded items and the single leg on which camera triggering was armed (green).*

| Item | Command | Meaning | Consequence in this flight |
|---|---|---|---|
| 1 | `NAV_TAKEOFF` (22) at home | starts the mission, no displacement | 0 m |
| 2 | `NAV_WAYPOINT` (16) | first waypoint | 29.37 m leg |
| 3 | `NAV_WAYPOINT` (16) | **trigger window opens after this item** | — |
| 4 | `DO_SET_CAM_TRIGG_DIST` (206), `Prm1 = 10 m`, `Prm3 = 1` | trigger every 10 m, start immediately | writes `CAM_TRIGG_DIST` to the camera library |
| 5 | `NAV_WAYPOINT` (16) | **trigger window closes after this item** | window = one **7.78 m** leg |
| 6 | `DO_SET_CAM_TRIGG_DIST` (206), `Prm1 = 0 m` | stop triggering | correct practice: the window is explicitly closed |
| 7 | `NAV_WAYPOINT` (16) | last waypoint | — |
| 8 | `NAV_RETURN_TO_LAUNCH` (20) | returns to home | 84.6 s, 13.5 m |

**Finding 1 — the payload was never connected.** `CAM1_TYPE = 0` (and `CAM2_TYPE = 0`) in the
parameter set: ArduPilot is configured with **no camera backend at all**. `DO_SET_CAM_TRIGG_DIST`
therefore set a distance on an empty camera library and no trigger output was produced. The log
confirms it by counting: the `.BIN` contains **zero `CAM` messages** in the whole 58.6-minute
session (`MSG` = 99 messages for comparison, i.e. the scan does see everything), while the firmware's
FMT table **does** declare a `CAM` structure — 172 structures, and `CAM` is one of them. The log type
exists and was simply never written, which is exactly what a camera library with no backend does.
Nothing was photographed, in this mission or in any other of the session. This is not a failure of the vehicle, the navigation or
the mission syntax — the commands are correctly formed and were correctly *executed* — it is a
**configuration omission**: `CAM1_TYPE` was never set to the servo/relay/MAVLink backend that drives
the shutter.

**Finding 2 — even with a working camera the plan would have produced at most one image.** The
trigger commands bracket items 3→5, which is a **7.78 m leg**. With a 10 m trigger distance the
vehicle would cross the whole window without reaching the first interval (and the `Prm3 = 1`
"trigger immediately" flag would have given exactly one exposure at the window opening). A survey
strip needs the trigger distance to be **a fraction of the leg length** — 2–3 m on an 8 m leg, or
legs of 50 m+.

**Finding 3 — the geometry is not a survey.** The flown items describe a **single pass**: a 29 m
approach, then three short legs at 206.8–207.9° that are effectively *one* strip (7.8–10.1 m each)
at the same heading. There is **no line spacing, no cross-track overlap and no second pass**, so the
covered area is a thin ribbon of ~57 m × the camera footprint. Calling it a survey is a statement
about intent, not about coverage: nothing in the plan would produce a map. A minimal survey mission
on this vehicle would be **N parallel legs of ≥ 30 m at a designed spacing** (the camera footprint at
whatever altitude, with 60–70 % overlap), plus a trigger window that spans *all* of them.

**Finding 4 — the light was nearly gone.** Local sunset is ≈ 17:11 UTC and the mission completed at
17:09:18. A photographic mission flown in the last four minutes of daylight produces long shadows
and, on a small sensor, motion blur at 0.17 m/s. Whatever the camera configuration, the useful
window for this payload on this date was at least an hour earlier.

**Recommendation (P1, before any further "survey" flight):** set `CAM1_TYPE` to the actual backend,
verify **one** manual trigger on the bench and **one** in a powered test on the water, log `CAM`
messages, and design the trigger window to span a multi-leg lawnmower with the trigger distance
derived from the footprint, not from 10 m by default.

---

## 6. Current Conditions

| Estimate | Method | Value |
|---|---|---|
| Free drift, 5 unpowered windows (525 s total) | displacement of `POS` with PWM at trim | **0.0092 m/s toward ≈ 280°** (WNW) |
| Thrust-vs-bearing fit, 12 legs of the session | `thr = c0 + c_sin·sin(brg) + c_cos·cos(brg)` | 0.0081 m/s toward 266° (R² 0.86) — §6 of `USV-20261226-01` |

| Window | UTC | Duration | Drift | Direction | Idle PWM C1 / C3 |
|---|---|---|---|---|---|
| pre-session | 16:31:33 | 50 s | 0.0060 m/s | 272° | 1500 / 1500 |
| pre-session | 16:33:24 | 171 s | 0.0149 m/s | 259° | 1502 / 1502 |
| before this run | 16:58:23 | 180 s | 0.0073 m/s | 270° | 1506 / 1520 |
| after the RTL | 17:09:39 | 84 s | 0.0149 m/s | 346° | 1503 / 1526 |
| post-session | 17:22:43 | 40 s | 0.0101 m/s | 288° | 1539 / 1539 |

**Read.** The current is **1 cm/s, i.e. 5 % of the 0.17–0.18 m/s boat speed** — a fifth of what the
title implies by "current conditions". Two of the five windows are *armed-idle* rather than
unpowered (C3 sitting 20–26 µs above trim, i.e. the left thruster was gently pushing), so the drift
figures, if anything, **over**-estimate the ambient set; the two genuinely unpowered pre-session
windows give 0.006 and 0.015 m/s. The four-leg fit for this run alone is not usable (only three
distinct bearings), which is why the session-wide 12-leg fit is quoted. **Practical conclusion for a
survey:** at 1 cm/s the current cannot move the strip by more than a few centimetres over a 5-minute
mission — the track error is a controller/geometry effect, not a drift effect, exactly as in the
16:37 run. A survey that needs georeferenced imagery, however, needs a **water-speed sensor and RTK**,
because 1 cm/s over 300 s is 3 m of platform displacement, which is larger than the image footprint.

---

## 7. Power, Propulsion and Reliability

![Power](../figures/2026-12-26_1702/4_power.png)

*Figure 4 — PWM, differential `C1 − C3` and the pack.*

| Metric | Value | Note |
|---|---|---|
| Initial / final voltage | **24.34 V** / **24.31 V** | min under load **24.20 V** (3.9 %, no sag event) |
| Average / peak current | 0.16 A / 0.43 A | **implausible for propulsion** — anomaly C3, unchanged |
| Energy (as telemetered) | **0.341 Wh** | a **lower bound only** (C3) |
| Efficiency | `0.341 Wh / 68.80 m =` **4.96 mWh/m** ⇒ **1.9 mWh/(kg·m)** | comparable with 5.4 mWh/m / 2.1 mWh/(kg·m) on the 16:37 run |
| Estimated endurance | > 3 h at this rate | meaningless while C3 stands |
| Max temperature | not instrumented (ESC / motors / OBC) | IMU only |
| Hull integrity / waterproofing | *not recorded — to be filled in by the operator* | — |
| Vibration | max **0.36**, **0 clips** | comfortable |
| GNSS | `Status 4` throughout, 17–21 sats, HDOP 0.63–0.81 | best of the session |
| Failsafes | **none** during the mission | RC failsafe fires later (17:15+ block) |
| Communications / telemetry | stable, no dropout > 1 s | `qgc_2026-12-26 17-26-02.tlog` |

**Read.** Power is uneventful and the per-metre energy is 8 % *lower* than the 16:37 run
(4.96 vs 5.4 mWh/m), consistent with a lower commanded speed (0.138 vs 0.146 m/s) and fewer, wider
turns. It is still not a measurement: with 0.16 A on a 6S pack driving two thrusters at 10 %
throttle, the sensor is not in the power path (C3), and any endurance figure derived from it would be
wrong by an unknown factor.

---

## 8. Anomalies, Root Cause and Next Actions

### New in this run (D-series)

| ID | Finding | Evidence | Root cause / hypothesis | Severity |
|---|---|---|---|---|
| **D1** | **The camera never operated: `CAM1_TYPE = 0`, no camera backend, zero `CAM` messages** | §5; params | configuration omission — the survey payload was never wired into ArduPilot | **High** (mission objective) |
| **D2** | **The trigger window spans a single 7.78 m leg with a 10 m trigger distance** ⇒ at most one image even with a working camera | §5, items 4–6 | trigger distance not derived from leg length or footprint | **High** (mission design) |
| **D3** | **The plan is not a survey**: 3 consecutive legs at the same heading, no line spacing, no overlap, 57 m total | §5, `CMD` | the geometry was a waypoint demo with trigger commands inserted | **Medium** (concept) |
| **D4** | **Heading channel degraded further than in the 16:37 run**: sd 28.0°, 55 % beyond ±20°, sign flipped | §4.3 | C1 — tilted attitude reference (C8) plus magnetometer interference under load; testable by re-flying with the board square | **High** (invalidates heading) |

### Carried over from the session (C-series, see `USV-20261226-01`)

| ID | Status in this run |
|---|---|
| **C1** heading vs course | **Present and worse** (§4.3) |
| **C2** thruster asymmetry | **+74.9 µs** — fourth consistent measurement |
| **C3** current telemetry | present (0.16 A mean) |
| **C4** no post-mission behaviour | present: stayed **armed in `AUTO`** for 5 min 46 s after `Mission Complete` |
| **C6** failsafe action ≠ parameter | not exercised in this mission |
| **C7** arming checks disabled | inherited (the run flew on an arming that began at 16:37:30) |
| **C8** attitude offset | **+11.63° / −2.19°** — the tilted Pixhawk mount (cause known; fix pending) |

### Action Plan Before Next Test

| # | Action | Area | Priority | Exit criterion |
|---|---|---|---|---|
| 1 | **Configure the camera backend** (`CAM1_TYPE` + its output channel), and verify a trigger on the bench *and* on the water | Payload | **P1** | ≥ 1 `CAM` message per commanded trigger |
| 2 | **Re-design the survey geometry**: ≥ 3 parallel legs of ≥ 30 m at a designed spacing with 60–70 % footprint overlap, and a trigger window spanning *all* legs, trigger distance ≤ ⅓ of the leg length | Mission | **P1** | a plan whose coverage can be computed before flight |
| 3 | **Re-seat the Pixhawk** square on a flat, rigid pad (C8), verify `ATT.Roll/Pitch < 0.5°` on a level bench, then **re-fly one mission and re-measure C1** | Mechanical → Sensors | **P1** | heading-vs-course sd back to ≤ 10°, no within-leg ramp |
| 4 | **Bound C2 on the rig**: static thrust per side, and confirm `SERVO1_TRIM = SERVO3_TRIM = 1500` | Mechanical | P1 | \|differential mean\| < 20 µs at cruise |
| 5 | **Fix C4**: post-mission `HOLD`/disarm verified in SITL, so a completed survey does not sit armed | Autopilot config | **P1** | mission end ⇒ disarm within 5 s |
| 6 | **Calibrate the current sensor** against a known load (C3) | Power | P2 | ±5 % vs bench |
| 7 | **Schedule photographic missions in daylight**, not in the last 5 minutes before sunset | Operations | P2 | checklists: mission end ≥ 1 h before sunset |
| 8 | Geotag with **RTK + water-speed sensor** if the imagery is to be measured rather than viewed | Sensors | P2 | position σ < 2 cm |

---

## 9. Critical Review and Conclusion

### 9.1 What the run establishes

* **Survey-format missions execute correctly on this autopilot.** A nine-item plan mixing navigation
  and `DO_` commands was flown end-to-end, in order, with no intervention, on a DGPS fix from the
  first sample. The `DO_SET_CAM_TRIGG_DIST` commands were accepted and executed by the mission engine
  — the plumbing that a survey depends on works.
* **Tracking quality is unchanged by mission shape.** Four legs of very different lengths (29.4 /
  10.1 / 7.8 / 10.1 m) gave CTE RMS **0.174 m**, exactly the value of the 16:37 four-waypoint run and
  of the 23 Dec three-waypoint run. Three missions of different geometry now agree to the millimetre
  on the statistic that matters.
* **Short parallel legs are the best regime measured so far** (0.070 and 0.078 m RMS) — the regime a
  survey actually flies.
* **The thruster bias is a boat constant**, not a per-mission artefact: +74.9 µs here, +70.5 µs in the
  previous run, both per-leg and heading-independent.

### 9.2 What the run does not establish

* **Nothing about the payload.** No image exists. The camera path is unexercised, so the *survey*
  chain — trigger → shutter → geotag → file — has zero evidence behind it. This is the difference
  between "the vehicle can fly a survey" and "the system can survey".
* **No coverage.** There is no area statement to make: no line spacing was designed, so nothing can
  be claimed about overlap, ground sample distance or completeness.
* **No heading accuracy.** C1 is worse here than in the earlier run, and the sign flipped, so the
  reported heading cannot be used to interpret the strip orientation.
* **No energy figure.** The 0.341 Wh / 4.96 mWh/m numbers are lower bounds from a sensor that reads
  0.16 A while two thrusters run at 10 % throttle.
* **No repeat.** This exact plan was flown once. The three runs of the session are three *different*
  plans, so the campaign's repeatability evidence is at the level of legs, not missions.

### 9.3 Critique of the test design and conduct

1. **The mission was named a survey without a survey payload.** The most consequential defect of the
   session and it is not a coding error: `CAM1_TYPE` was never set. A pre-flight check of the payload
   — "does one trigger produce one file?" — would have caught it in ten seconds on the bench.
2. **Trigger geometry was never dimensioned.** A 10 m trigger distance inside a 7.8 m window is a
   plan that could not have worked even with a camera. The distance must be derived from leg length
   and footprint height, and it must be written into the plan as a computed number, not a default.
3. **Three legs at the same heading is not a survey.** The middle three items are 7.8–10.1 m long at
   206.8–207.9°: a single strip. A lawnmower needs *parallel lines with spacing*, and this plan has
   none.
4. **The flight was late in the day.** Completing 2 minutes before sunset is a photography decision
   made at the wrong end of the day, and it left no margin: any delay would have pushed the mission
   into darkness.
5. **The vehicle stayed armed in `AUTO` after completion** for 5 min 46 s (C4) — the safety defect of
   the session, repeated here a third time.
6. **One mission, one geometry, no control.** No repeat of the same plan, so this report can say
   "the vehicle tracks well" but not "this mission is repeatable".

### 9.4 Order in which the defects must be closed

| Order | Item | Why here |
|---|---|---|
| 1 | **D1 + D2** payload and trigger geometry | They are the mission. Until a trigger produces a file at a designed spacing, every further "survey" flight is a waypoint demo with a cost. |
| 2 | **C8 → C1** attitude reference | Free: square the board, verify on the bench, re-fly. It is the only remaining non-sensor explanation for a heading error that has now doubled. |
| 3 | **D3** genuine coverage geometry | Needs a footprint number (camera FOV × altitude) before a plan can be written; can be done at the desk. |
| 4 | **C2** thrust asymmetry | Must be bounded before `ATC_STR_RAT_D` is touched. |
| 5 | **C3** current sensor | Blocks every energy and endurance statement. |
| 6 | **C4** post-mission behaviour | Independent, and should not survive another session. |

### 9.5 Conclusion

> **`USV-20261226-02`: the vehicle passed, the survey did not.**
>
> As a navigation test this is the *best* of the campaign: a nine-item mission on a DGPS fix,
> **4/4 waypoints**, **CTE RMS 0.174 m**, 0.070 m on its cleanest leg, no failsafe, best GNSS quality
> of the session, and the thruster bias reproduced to 4 µs. As a **survey** it produced **no data at
> all**: `CAM1_TYPE = 0` left the camera library empty, the trigger commands acted on nothing, and
> the trigger window covered one 7.8 m leg — one image's worth of plan even if the shutter had been
> wired. The mission structure is therefore **proven** and the payload is **unproven**, which is a
> much better position than the reverse and a much worse one than the title suggests.
>
> The correct reading of the two claims in the title is: **"current conditions"** — supported, and
> favourably so (1 cm/s, 5 % of boat speed, quantified two independent ways); **"survey mission"** —
> **not supported by this flight**, because no imagery was produced and no coverage was designed.

---

## Appendix A — Reproducibility

```bash
cd argus_v1
uv run python analysis/metrics.py --run 2026-12-26_1702     # writes metrics/2026-12-26_1702.json + figures/2026-12-26_1702/*.png
```

Everything in this report is derived from `pixhawk_6c_00000074.BIN` and
`qgc_2026-12-26 17-26-02.tlog`. The absolute UTC base is
`UTC = 2026-12-26 00:00:00 + (1.0000211·t + 59183.221) s` (least-squares fit of `GPS.GWk/GMS` against
boot-relative `TimeUS`, residual σ = 14 ms, n = 17 136). Message CSVs are cached in
`data/cache/2026-12-26/` for fast iteration.

## Appendix B — Video description

> **No description was published with the video** (author, 2026-12-29). Nothing is quoted and no claim
> rests on the publication. The two claims carried by the **title** — "open water" and "current
> conditions" — are assessed in §1 and §6; the **"survey"** in the title is assessed in §5 and §9.5.
> Everything quantitative comes from the `.BIN`/`.tlog`.

## Appendix C — Design Data

Mass, geometry, CoM and thrust limits are taken from the Onshape CAD export and the Gazebo model of
the same vehicle (`argus-usv-sim/02-onshape_model`, `01-argus_gazebo_sim/models/argus/model.sdf`) and
are listed in **Appendix C of `USV-20261226-01`**, which also carries the three cautions on their use
(design mass, uncalibrated simulated plant, guessed hydrodynamic coefficients). They are **as-designed**
values: the built hull's mass distribution, draft and wetted surface remain unmeasured.

## Appendix D — Limitations

* **No imagery and therefore no payload conclusion.** D1/D2 mean the survey chain is untested end to
  end; the report cannot say whether the camera hardware works, only that ArduPilot was not
  configured to drive it (`CAM1_TYPE = 0`; no `CAM` message and no `CAM` log structure in the
  `.BIN`).
* **One flight of this plan.** No repeat, no counter-run; the session's other two missions used
  different mission files.
* **The heading channel is unusable** (C1, sd 28.0°) — every heading-error number in §4.1 is
  instrument output. Cross-track, speed, PWM and energy are independent of it.
* **Energy figures are lower bounds** (C3).
* **The attitude offset is a mounting error** (C8), so nothing here is a statement about the hull's
  trim in the water.
* **The current estimate mixes armed-idle and unpowered windows**; it is an upper bound on the
  ambient set at ≈ 1 cm/s.
* **Sunset and daylight** are computed from the date and the site latitude/longitude, not observed.
* *Stated operator window (17:02–17:08) matches the log: `AUTO` 17:02:35.2 → last waypoint 17:07:53.9,
  `Mission Complete` 17:09:18.5; the log governs.*
