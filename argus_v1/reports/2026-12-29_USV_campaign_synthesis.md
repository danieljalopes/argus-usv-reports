# Campaign Synthesis — ARGUS USV, 23 & 26 December 2026

**Document:** `USV-20261229-SYN` · **Version:** 1.0 · **Date of issue:** 2026-12-29
**Scope:** the five field-test reports of the first campaign, read together.

> **What this document is.** A cross-report analysis of the five run reports listed below. It does
> not re-parse the logs: every number here is either taken from a report, or computed from that
> report's `metrics/<run_id>.json` (− arithmetic noted in §2 and §3). Its purpose is to state
> what the campaign as a *whole* establishes, which is different from the sum of five verdicts,
> because the same defects and the same strong results recur in all five.
>
> **What it is not.** Not a replacement for any run report, and not a certification. The sample is
> 5 flights, 287 m of ground track and 1.6 Wh — a qualification campaign for a 2.6 kg hull, not an
> endurance or accuracy demonstration (§9).

---

## 1. The five reports

| # | Report | Test ID | Flight | Notebook |
|---|---|---|---|---|
| 1 | [`2026-12-23_1650_USV_tryout_report.md`](2026-12-23_1650_USV_tryout_report.md) | `USV-20261223-01` | 1 WP `AUTO` | [`notebooks/2026-12-23_1650.ipynb`](../notebooks/2026-12-23_1650.ipynb) |
| 2 | [`2026-12-23_1654_USV_3waypoint_report.md`](2026-12-23_1654_USV_3waypoint_report.md) | `USV-20261223-02` | 3 WP `AUTO` | [`notebooks/2026-12-23_1654.ipynb`](../notebooks/2026-12-23_1654.ipynb) |
| 3 | [`2026-12-26_1637_USV_4waypoint_report.md`](2026-12-26_1637_USV_4waypoint_report.md) | `USV-20261226-01` | 4 WP closed loop | [`notebooks/2026-12-26_1637.ipynb`](../notebooks/2026-12-26_1637.ipynb) |
| 4 | [`2026-12-26_1702_USV_survey_report.md`](2026-12-26_1702_USV_survey_report.md) | `USV-20261226-02` | 9-item survey + RTL | [`notebooks/2026-12-26_1702.ipynb`](../notebooks/2026-12-26_1702.ipynb) |
| 5 | [`2026-12-26_1714_USV_smartrtl_report.md`](2026-12-26_1714_USV_smartrtl_report.md) | `USV-20261226-03` | 4 WP + `SMART_RTL` | [`notebooks/2026-12-26_1714.ipynb`](../notebooks/2026-12-26_1714.ipynb) |

One site (Barragem da Queimadela, 391 m AMSL), one hull, one firmware (`ArduRover V4.7.3
d9c5097c`), and — verified by a 940-parameter diff — **one parameter set for both days**.

---

## 2. The campaign on one table

| Metric | 23 Dec 16:50 | 23 Dec 16:54 | 26 Dec 16:37 | 26 Dec 17:02 | 26 Dec 17:15 |
|---|---|---|---|---|---|
| Mission | 1 WP | 3 WP | 4 WP closed | 9 items + RTL | 4 WP + SmartRTL |
| Armed time [s] | 110.8 | 230.4 | 340.6 | 403.2 | 564.2 |
| Planned [m] | 10.45 | 34.2 | 55.38 | 57.25 | 29.51 |
| Flown [m] | 11.27 | 45.33 | 65.59 | 82.28 | 40.32 + 42.10 |
| **CTE RMS [m]** | **0.240** | **0.218** | **0.174** | **0.174** | **0.210** (A) |
| CTE max [m] | 0.676 | 0.602 | 0.643 | 0.987 | 0.707 |
| Mean speed (GNSS) [m/s] | 0.146 | 0.162 | 0.165 | 0.169 | 0.170 / 0.155 |
| Commanded [m/s] | 0.127 | 0.153 | 0.146 | 0.138 | 0.145 / 0.131 |
| Authority used [%] | 23.3 | 25.8 | 39.5 | 40.2 | 44.2 / 45.8 |
| Differential mean [µs] | +67.4 | +71.7 | +70.5 | +74.9 | +74.9 / +63.9 |
| Roll offset [°] | +4.0 | +4.0 | +11.65 | +11.63 | +11.66 / +11.64 |
| Heading vs course sd [°] | 9.0* | 9.0* | 19.4 | 28.0 | 20.6 / 26.6 |
| Energy [Wh] | 0.175 | 0.323 | 0.355 | 0.341 | 0.217 + 0.238 |
| **Energy per metre [Wh/km]** | **15.5** | **7.1** | **5.4** | **4.1** | **5.4 / 5.7** |
| Disarmed at end | ✅ | ❌ | ❌ | ❌ | ❌ |
| Verdict of the report | pass w/ caveats | pass w/ caveats | pass w/ caveats | vehicle passed, survey did not | both parts passed |

\* the 23 Dec figures are the low-tilt reference: sd 9.0° measured across both runs (§4.3 of report 3).
Wh/km computed here as report energy ÷ flown distance: 0.175/11.27, 0.323/45.33, 0.355/65.59,
0.341/82.28, 0.217/40.32, 0.238/42.10.

**Campaign totals:** 5 flights, ≥ 6 arming events (2 on 23 Dec, 4 on 26 Dec per C7), **1649 s
(27.5 min) armed**, **287 m of ground track**, **1.65 Wh consumed** — less than 2 % of one 6S pack (73 Wh nominal).

---

## 3. Six findings that only appear when the reports are read together

### F1 — Navigation quality is a *reproducible constant*, not a per-run result

CTE RMS across five flights, four mission shapes, two days and three armings: **0.240, 0.218,
0.174, 0.174, 0.210 m**. Mean **0.203 m**, spread **±0.03 m**. The two runs with identical plans
(17:02 and the 16:37 at the same leg geometry family) returned the *same* number to 3 decimals, and
the 16:37 and 17:02 flights returned the same value across different leg lengths (13–15 m vs 7–29 m).

This is the campaign's most solid positive result and it is under-stated in every individual report,
each of which compares itself against its predecessor. Read as a series, the conclusion is stronger:
**the guidance → L1 → differential-thrust → DGPS chain delivers 0.2 m RMS on any plan flown so far,
and it does so without tuning between runs.** The conservative engineering statement is
**CTE RMS ≈ 0.20 m ± 0.03 m, DGPS, no RTK, 0.15–0.19 m/s**, and that number can be quoted in a
proposal today.

### F2 — Mission-level CTE is a *corner* metric; the straight-line capability is 3–5× better

Splitting every leg into "whole leg" and "cruise-only (WpDist > 2 m / speed > 0.13 m/s)" — already
computed per leg in the metrics files — separates two very different numbers:

| Flight | Whole-leg CTE RMS [m] | Cruise-only CTE RMS [m] |
|---|---|---|
| 17:02 survey (legs 1–4) | 0.222 / 0.204 / 0.070 / 0.078 | **0.052 / 0.124 / 0.063 / 0.050** |
| 16:37 4 WP (legs 1–4) | 0.144 / 0.098 / 0.238 / 0.222 | **0.067 / 0.119 / 0.052 / 0.115** |
| 17:15 4 WP (legs 1–4) | 0.259 / 0.086 / 0.197 / 0.235 | *not stored* — mid-leg \|CTE\| 0.35 / 0.09 / 0.03 / 0.21 m |

On straight track the vehicle holds **0.05–0.12 m RMS** (16:37 and 17:02 cruise samples, n = 3289);
the mission-level 0.2 m is the average of straight segments and the 100–130° transfers that join them,
where the steering loop is still settling. Consequence for planning and for judging: **a run's CTE
RMS is not comparable across missions of different corner density**, which is why this document does
not rank the five runs on CTE. Any future comparison must normalise by corners per metre, or report
cruise CTE alongside mission CTE — the 17:15 plan is the extreme case, four corners on legs of 6–9 m,
and its 0.210 m should be read as a corner-dominated number, not as a degradation of guidance.

### F3 — The thruster asymmetry is a *law*, so it is one mechanical fix, not a tuning problem

The differential appears in all five reports as a "persistent offset": **+67.4, +71.7, +70.5, +74.9,
+74.9, +63.9 µs**. Report 5 turned this into a measurement over 8 legs from two independent runs:

> left − right PWM ≈ **8.05 µs per % of throttle − 1.5 µs**, R² = **0.99996**, residual sd 0.04 µs
> (sample level: 7.92 µs/%, R² 0.9996, n = 1985)

A *constant* trim offset would be flat in throttle; this is proportional to it. That reclassifies the
defect: it is a **thrust-vector asymmetry that produces a yaw moment proportional to thrust**, not a
mis-trimmed servo and not a current. Three consequences the individual reports do not draw:

* it will **grow** with any attempt to raise the survey speed (A6 shows the hull is run at ~1/3 of its
  demonstrated capability) — the campaign's own roadmap would worsen it;
* it also explains part of the heading scatter, because the controller must hold a differential to go
  straight, and any yaw moment not seen by the estimator appears as heading error;
* fixing it mechanically (square the two thrusters, confirm `SERVO1_TRIM = SERVO3_TRIM = 1500`,
  measure static thrust per side) removes a term that has been contaminating steering metrics for
  three sessions — it should be done **before** `ATC_STR_RAT_*` is tuned, otherwise the damping is
  fitted to a bad thruster alignment.

### F4 — Energy is now measured, and it changes the vehicle's story

C3 closed in report 5 with the manual full-stick reference (10.15 A, 1.74 V sag, 0.170/0.174 Ω from
two independent peaks). So the cruise current of **0.16 A at 24.2 V ≈ 3.9 W** is real. That makes
energy per metre computable for the whole campaign, and it falls monotonically with distance:

> **15.5 → 7.1 → 5.4 → 4.1 Wh/km** (11 m → 82 m of track), asymptote ≈ **4–5 Wh/km** ≈ 0.005 Wh/m.

The trend is the signature of a **fixed overhead**: a short run pays the boot/idle/avionics cost on
top of the same per-metre cost. Crude separation from the two extreme points gives a per-metre term
of ≈ 3.5 Wh/km and a fixed term ≈ 0.14 Wh per flight; the avionics baseline is ≈ 3 W, i.e. **≈ 75 %
of cruise power is not propulsion**. Therefore:

* **endurance is avionics-limited, not thrust-limited.** On the nominal 73 Wh pack: ≈ 19 h at 3.9 W,
  or ≈ 14–18 km at 4–5 Wh/km. This is *extrapolated from a 1 % discharge*, not demonstrated (§9);
* the two thrusters, at the authority actually used (23–46 % of a 50 % cap), need about **4 W** — which
  is why the "current sensor must be broken" hypothesis (A3/B3, carried in three reports) was wrong
  in an instructive way: the boat is simply extremely cheap to move at 0.17 m/s;
* any future endurance or range claim must specify **payload power**, since the payload would be the
  largest term on the budget.

### F5 — Safety behaviour is the one area with *zero* improvement across the campaign

Every arming of both sessions — four on 26 Dec alone (C7) — over two days and five flights, and not
one of the following changed:

| Item | Occurrences | Reports |
|---|---|---|
| Vehicle never disarmed by procedure; log ends armed | 4/5 flights (16:50 disarmed by the operator after 20 s) | A7, B4, C4, E3 |
| `FS_ACTION = 2` (RTL) but observed behaviour is `HOLD`/`LOITER` | 8× in session 1, 2× on 26 Dec | B5, C6 |
| `Arming Checks Disabled` on every arming | all armings, both sessions | A7, B6, C7 |
| Mission launched on a 3D fix (not DGPS) | 1 (16:37), 116 s to upgrade | C5 |
| Manual stick exceeds `MOT_THR_MAX` | 1 (17:15), 1900 µs vs a 1700 µs cap | E2 |

The pattern is not "the autopilot misbehaves"; it is that **the campaign has no recovery-and-shutdown
procedure and no configuration-closure step**. Two of these (armed-after-mission, failsafe action)
are cheap to fix in SITL and were never fixed between 23 and 26 Dec despite being P1 in reports 1–3.
A campaign that flies five successful missions and finishes every one of them armed is accumulating
risk that its own reports have already priced.

### F6 — Three of the five flights executed the *wrong experiment*, and that is a mission-design defect

* **16:50**: one leg of 10.45 m behind a 108° initial turn, so most of the leg is the transient; its
  CTE (0.240 m, the campaign's worst) is a corner-dominated number (§3, F2), not evidence that this
  flight guided worse than the later ones.
* **17:02 "survey"**: `CAM1_TYPE = 0`, so no camera backend existed; `DO_SET_CAM_TRIGG_DIST` was
  written to nothing, the trigger window covered a single 7.78 m leg, and no `CAM` message was ever
  emitted (D1–D3). A correct flight of an impossible mission.
* **17:15**: `WP_RADIUS = 3 m` on 6–9 m legs — 33–48 % of the leg — was reported as the cause of a
  ×1.37 path/plan ratio (E1). **Both halves of that claim are now withdrawn** (measured 2026-12-29):
  * the legs do **not** end at the 3 m radius. In every mission of the campaign `WpDist` falls
    through 3 m and the firmware declares arrival at **0.03–0.21 m**, and the furthest the hull ever
    goes past a waypoint is **0.09 m** — not corner cutting, not overshoot-and-return either. The
    radius is never used, so rescaling it changes nothing;
  * the ×1.37 itself was **measurement, not motion**: `path_len` sums |Δposition| between 50 Hz `POS`
    samples and this 0.17 m/s trace adds **6.57 m (19 %)** of position noise. The Doppler integral
    gives **33.75 m against 29.51 m planned ⇒ ×1.14**, of which what remains is the turn-in arc on
    6–9 m legs (leg 2, the only one not entered through a course reversal, is **×0.99**).
  The caveat is general: **every path/plan ratio in this campaign was computed with the same 50 Hz
  estimator** and is inflated by a comparable amount; they must be recomputed from `GPS.Spd` before
  being compared across flights. What remains true of the plan, and remains a defect, is the second
  half of the item: there is no `NAV_RETURN_TO_LAUNCH`, so the round trip existed only because an
  operator clicked `SMART_RTL` 10 s after `Mission Complete` (E4).

The common root: **mission plans were re-used across geometries without re-deriving their geometry**
(trigger distance, leg length, whether a return was included), and payload configuration was assumed
rather than verified. Acceptance radius is *not* part of it (see §8 of the 3-WP notebook). This costs
no vehicle work at all and is the highest return-per-hour item in the campaign.

---

## 4. What actually changed between 23 and 26 December

Exactly one thing changed on the vehicle by itself, and it changed for the worse:

| | 23 Dec | 26 Dec | Source |
|---|---|---|---|
| Roll/pitch attitude offset | +4.0° roll | **+11.65° / −2.18°** | C8 |
| Pixhawk mounting | acceptable | **off-centre to port, loose straps, not square to deck** | operator, 2026-12-29 |
| Heading-vs-course sd | 9.0° | 19.4° → 28.0° | C1/D4 |
| Predicted yaw bias `atan(tan I·sin φ)` | 6.1° | **17.3°** | C1 |

The board was re-mounted between sessions and the heading channel regressed with it. Everything else
was a *test-design* change (tighter course, survey payload, SmartRTL added) or no change at all
(940-parameter diff clean). **The campaign's single blocking instrumentation defect has a known,
purely mechanical cause and a ten-minute fix** — which is the most important sentence in this
document, because three reports' worth of steering analysis rests on a channel that was measurably
worse on the second day for a reason nobody had to investigate the logs to find.

---

## 5. Consolidated defect register

32 numbered findings (A1–A8, B1–B7, C1–C8, D1–D4, E1–E5) collapse to **18 distinct issues**; 3 are
closed or explained, leaving **15 open**.

| # | Issue | IDs merged | Status | Severity |
|---|---|---|---|---|
| 1 | Heading channel vs GNSS course (tilted mount + uncompensated motor mag) | C1 ≡ D4 (cause C8) | **OPEN — blocking** | High |
| 2 | Pixhawk mounted off-square on loose straps | C8 | cause known, fix pending | High (as the cause of 1) |
| 3 | Never disarmed; no post-mission behaviour | B4 ≡ C4 ≡ E3 | **OPEN**, 4/5 flights | High (safety) |
| 4 | `FS_ACTION = 2` but failsafes go to HOLD | B5 ≡ C6 | **OPEN**, every occurrence | High (safety) |
| 5 | Arming checks disabled on every arming | A7 ≡ B6 ≡ C7 | **OPEN** | High (procedure) |
| 6 | Thrust asymmetry ∝ throttle, 8.05 µs/% | A2 ≡ B2 ≡ C2 | quantified, unfixed | High (as a confounder) |
| 7 | Survey payload not configured (`CAM1_TYPE = 0`) | D1 | **OPEN** | High (objective) |
| 8 | Survey geometry / trigger distance | D2 ≡ D3 | **OPEN** | Medium |
| 9 | Waypoint acceptance is **not** the parametrised `WP_RADIUS` (legs end at 0.03–0.21 m) | A8 ≡ B7 ≡ E1 | **measured, mechanism withdrawn** | Low (documentation) |
| 10 | Manual stick exceeds `MOT_THR_MAX` | E2 | **OPEN** (new) | Medium |
| 11 | Speed command undershoots by 19–23 %; `CRUISE_*` inconsistent | A6 ≡ E5 | **OPEN** | Medium |
| 12 | Plan does not recover the vehicle itself | E4 | OPEN (deliberate) | Low |
| 13 | Steering-rate loop under-damped | A1 ≡ B1 | **blocked by 1** | High (deferred) |
| 14 | Launch on a 3D fix | C5 | OPEN | Medium |
| 15 | RC link failsafes, up to 95 s | A5 | OPEN | Medium |
| 16 | Three mid-session firmware re-initialisations | A4 | OPEN, unexplained | Medium |
| 17 | Current telemetry implausible | A3 ≡ B3 ≡ C3 | **CLOSED** — sensor correct | — |
| 18 | Waypoint "reached" semantics / completion logic | A8 | **not a defect** — documented behaviour | Info |

Items 1 and 13 are linked in a way that matters: **the steering loop cannot be tuned until the heading
channel is trustworthy**, and the heading channel is fixed by re-seating a board. Every report after
the first put tuning last for the same reason; the sequence is right and has simply never been
executed.

---

## 6. One closure plan (the five action lists, deduplicated)

**P0 — no flight, no new hardware, ~1 hour of work.** This is the entire campaign's critical path.

1. **Re-seat the Pixhawk** square on a flat rigid pad, tight straps; verify `ATT.Roll/Pitch < 0.5°`
   on a level bench. *(C8 → C1; P1 in reports 3, 4, 5)*
2. **Recovery procedure + post-mission behaviour**: `MIS_DONE_BEHAVE = 2` (or an RTL item),
   auto-disarm verified in SITL, `MANUAL → disarm → power down` on the checklist. *(C4/E3/E4)*
3. **Re-enable arming checks**; arm in `MANUAL`; no `AUTO` until `GPS.Status = 4`. *(C7/C5)*
4. **Fix the path-length estimator before any further tracking claim**: rewrite `usvlib.path_len` (or
   the tables that use it) to report the **`GPS.Spd` integral** alongside the 50 Hz sum. Measured on
   the 17:15 run, the 50 Hz sum inflates a slow trace by **19 %** (40.32 vs 33.75 m), and every
   path/plan ratio of the campaign came from it. *(E1, revised; cheaper than any flight)*
5. **Determine which parameter actually ends a leg** — `WP_RADIUS = 3 m` is demonstrably not it
   (arrival at 0.03–0.21 m), so the “rescale `WP_RADIUS`” action is withdrawn until the governing
   parameter is identified on a bench with `MIS_*` logging. *(E1, revised)*
6. **Bench `MOT_THR_MAX` in `MANUAL`**; either make the cap bound the stick or document that it does
   not. *(E2)*
7. **Reconcile `FS_ACTION` with observed behaviour** — fix or document. *(C6/B5)*

**P1 — one bench session.**

8. Static thrust per side + `SERVOx_TRIM` audit + thruster squaring → attribute the 8.05 µs/% law. *(C2)*
9. Compass-mot calibration with thrusters energised; log `MAG`/`MAG2`/`XKF3` on the next flight. *(C1)*
10. Speed loop: `ATC_SPEED_I` up and/or recalibrate `CRUISE_THROTTLE`/`CRUISE_SPEED`, so commanded ≈
   actual within ±10 %. *(A6/E5)*
11. Camera backend + a survey geometry with computable coverage — only if payload work continues. *(D1–D3)*

**P2 — the next flight campaign, in this order.**

12. Same mission flown twice, then **in reverse order** — the decisive test that the residual CTE is
    turn-direction dependent. *(report 3, step 4)*
13. `SMART_RTL` on an outbound ≥ 100 m with ≥ 6 corners — the 300-point buffer test. *(E4 follow-on)*
14. RTK and a water-speed sensor **before** any accuracy or current claim. *(reports 3, 4, 5)*
15. Keep the **30 s full-stick segment** at the end of every session as the current/voltage reference.
    *(report 5 §7.5 — the single most informative addition of the campaign)*

---

## 7. Verdict by capability

| Capability | Status | Basis |
|---|---|---|
| Mission execution (upload → run → complete) | **QUALIFIED** | 5/5 flights completed their plans; 0 aborts, 0 mode thrash inside a mission |
| Straight-line tracking | **QUALIFIED** | 0.05–0.12 m RMS on cruise samples |
| Mission-level path accuracy | **QUANTIFIED** | CTE RMS 0.20 ± 0.03 m on DGPS, 0.15–0.19 m/s |
| Cornering / steering quality | **UNQUALIFIED** | heading channel broken (C1); steering loop untuneable until fixed |
| SmartRTL / autonomous recovery | **QUALIFIED once triggered** | 0.29 m mean / 1.83 m max retrace, 0.33 m termination; not self-triggered (E4) |
| Survey / payload | **NOT DEMONSTRATED** | no camera backend, no image, no designed coverage |
| Energy at cruise | **MEASURED** | 3.9 W, 4–5 Wh/km asymptote (C3 closed) |
| Endurance / range | **NOT TESTED** | extrapolated from a 1 % pack discharge |
| Safety behaviour | **UNQUALIFIED** | never disarmed, failsafe ≠ parameter, arming checks disabled |
| Absolute accuracy | **NOT CERTIFIABLE** | DGPS floor; no RTK; the 0.33 m termination is inside what the fix cannot certify |
| Envelope (speed, rate, sea state) | **NOT EXPLORED** | ≤ 46 % authority, ≤ 0.44 m/s peak, one basin, calm water |

**One-paragraph verdict.** The vehicle works. Across five flights, four mission geometries and two
days it executed every plan it was given, on time and in order, with a cross-track error that
reproduced to ±0.03 m and a new capability (SmartRTL round trip) validated on first attempt to
sub-metre fidelity. What the campaign has *not* done is qualify the vehicle, and the reasons are
almost entirely not the vehicle: one board that was re-mounted crooked between sessions and now
biases the yaw channel by up to 17°, three mission plans whose acceptance radii and payload settings
were never scaled to what they were flying, and a recovery procedure that ends every flight armed.
The engineering unknown that remains is small and mechanical; the execution gap — five action lists,
one closure — is the actual blocker.

---

## 8. The three experiments that would settle the open questions

2. **The mount fix, re-flown.** Re-seat the Pixhawk, fly one 3-WP mission, re-measure
   `sd(ATT.Yaw − GPS.GCrs)` and the within-leg ramp. Success: **sd ≤ 9°** (the 23 Dec value) with no
   ramp. This single flight re-qualifies or re-writes the heading conclusions of three reports and
   unlocks item 13 of §5.
3. **The reverse-order mission.** Same plan, same water, legs traversed in the opposite direction.
   If residual CTE is turn-direction dependent — which the asymmetry law predicts it is — the corner
   error moves to the other side and the *cause* is separated from the geometry. Cheapest decisive
   test in the campaign, and it needs no hardware.
4. **SmartRTL at range.** Outbound ≥ 100 m with ≥ 6 corners, so the 300-point path buffer is exercised
   near its limit and the retrace law is tested outside the 40 m regime where it was measured.

Everything else — RTK, water-speed sensor, endurance, envelope — is a *capability acquisition*, not a
question about what happened.

---

## 9. Limitations of this synthesis

* **Small sample, tiny distances.** 5 flights, 287 m, 1.6 Wh, one basin, one hull, one water state.
  The 0.203 ± 0.03 m CTE figure is reproducible but is **not** an accuracy specification: five runs in
  the same 35 m × 26 m area share their multipath, their satellite geometry and their calibration.
* **Per-run CTE is not directly comparable** (§3, F2): geometry and corner density differ. The
  comparisons drawn here are of *capability*, not of mission quality.
* **The heading numbers of reports 1–4 are provisional** until C1 is closed; steering-related
  statements (A1, B1, the heading-error tables, the "crab" reading of A2/B2) inherit that uncertainty.
  What survives regardless is the *ground track*: total-least-squares residuals of 0.04–0.11 m prove
  the boat went straight, whatever the yaw channel said.
* **Endurance is extrapolated**, from 1 % of pack discharge and a nominal 73 Wh that was never
  capacity-tested; the 15.5 Wh/km of the first flight is overhead-dominated and says more about flight
  duration than about the hull.
* **The post-failsafe tails are manual handling, not vehicle behaviour** (report 5 §7.4): the attitude
  plateaus with σ ≈ 0.02° cannot be a hull in water, so no drift or damping conclusion may be taken
  from those windows.
* **Energy and current** rest on a single full-scale reference (one 30 s manual burst, two peaks,
  same implied resistance to 2.2 %). It is convincing but it is *n = 1 session*; the 0.15 vs 0.24 A
  baseline difference between the two days at similar voltage is not explained by C3 and is worth a
  look at `BATT_AMP_OFFSET` before the next endurance claim.

---

## Appendix — Numbers used, and where they come from

| Quantity | Value | Source |
|---|---|---|
| Armed durations | 110.8 / 230.4 / 340.6 / 403.2 / 564.2 s | each report §1; `metrics_*.json` `run.*` |
| CTE RMS (mission) | 0.240 / 0.218 / 0.174 / 0.174 / 0.210 m | `metrics_*.json` `run.cte_rms*` |
| CTE cruise-only, per leg | 0.050–0.124 m RMS (`cte_rms_c`); 0.03–0.35 m mid-leg (`cte_mid`, 17:15) | `metrics/2026-12-26_1637.json`, `metrics/2026-12-26_1702.json`, `metrics/2026-12-26_1714.json` |
| Differential mean | +67.4 / +71.7 / +70.5 / +74.9 / +74.9 / +63.9 µs | `metrics_*.json` `run.diff_mean*` |
| Differential law | 8.05 µs/% , R² 0.99996, 8 legs | `metrics/2026-12-26_1714.json` `thruster_fit` |
| Energy | 0.175 / 0.323 / 0.355 / 0.341 / 0.217 + 0.238 Wh | `metrics_*.json` `run.energy_wh`, `power.a/b.wh` |
| Wh/km | 15.5 / 7.1 / 5.4 / 4.1 / 5.4 / 5.7 | energy ÷ flown distance (computed here) |
| Source resistance (C3) | 0.170 / 0.174 Ω | report 5 §7.2 |
| Attitude offset | +4.0° → +11.65° roll | reports 3 §4.2, 5 §7.6 |
| SmartRTL retrace | 0.29 m mean, 1.83 m max, 1.94 m / 0.33 m termination | `metrics/2026-12-26_1714.json` `srtl` |
| Anomaly IDs | 32 numbered → 18 distinct | §7 of each report |
