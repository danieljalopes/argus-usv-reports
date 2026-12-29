"""Insert a 'reading the results' markdown block AFTER the code cell of every section
in usv_log_analysis_template.ipynb: how to interpret the numbers, what is healthy vs
suspect, and what to carry into the report.  Idempotent (marker-based)."""
import sys
import nbformat as nbf

NB = 'usv_log_analysis_template.ipynb'
MARK = '<!-- section-interpretation -->'

md = nbf.v4.new_markdown_cell

# key = first line of the code cell that closes the section
BLOCKS = {}

BLOCKS["import os"] = md(f"""{MARK}
### Reading this output

**What a healthy run prints.** `pymavlink not installed` → everything downstream is synthetic;
stop here. Otherwise `Loaded ArduPilot .bin messages: {{...}}` with a **non-zero count for every
type you intend to use** — if `POS`, `GPS` or `RCOU` is absent from that dictionary, the analysis
cannot proceed (no position, no thrusters).

**Counts are a rate check.** Divide each count by the log duration: a healthy rover boat logs
`ATT`/`POS` at 5–50 Hz, `BAT` at 1–2 Hz, `MODE` a handful of times. A count far below the expected
rate means a truncated log or a different `LOG_BITMASK`; hundreds of thousands of `MSG` lines mean
you forgot to filter something.

**Time is boot-relative.** `time_s` starts at 0 *by construction*, so it says nothing about the
hour of the test. Anything you quote as wall-clock in the report must come from the UTC anchor
(see §7 of `README.md`) or from the `MSG`/`.tlog` timestamps.
""")

BLOCKS["BIN_PATH = "] = md(f"""{MARK}
### Reading this output

**Confirm the source before reading any metric.** The first line tells you whether the session is
real (`.bin` found) or synthetic; a single figure produced from synthetic data must never end up in
a field-test report.

**Sanity checks on the parse.**

| Check | Healthy | If it fails |
|---|---|---|
| `POS` count ≈ duration × 5–10 Hz | yes | truncated log, or `POS` not logged in this build |
| `GPS` present and ≥ `POS` count | yes | using `POS` for position will hide GNSS gaps |
| `ATT` count ≫ `POS` count | yes | attitude not logged at full rate → heading analysis is coarse |
| `BAT.Curr` varying, not constant | yes | sensor not wired / `BATT_AMP_PERVLT` = 0 |
| `RCOU` channels > 1500 ± 50 µs at some point | yes | vehicle never thrusted → nothing to analyse |

**Sub-second alignment matters.** `time_s` is computed per message *after* its own first sample —
if you ever merge two frames, do it on `time_s` (or `TimeUS`), never on row order; as-of joins on
a boot-relative clock are the only safe way to correlate `ATT` with `NTUN`.
""")

BLOCKS["if 'MODE' in logs"] = md(f"""{MARK}
### Reading this output

**Read the mode list as a story, not a dump.** For a waypoint try-out the expected skeleton is:
`MANUAL` (launch/recovery) → `AUTO` (mission) → *failsafe mode if the link drops* → `MANUAL`/`HOLD`
(recovery). Any other entry needs an explanation.

**What each anomaly looks like in this table.**

* **A mode the operator did not select** → a failsafe fired; cross-check the `MSG` line one row
  later (`RC failsafe`, `EKF variance`, `Battery failsafe`).
* **`HOLD`/`RTL` inside `AUTO`** → the run window must be split; metrics computed across that
  boundary mix two controllers.
* **Repeated `INITIALISING`/reboot** → the log may contain several sessions; `time_s` restarts.
* **`Armed` without `Arming checks` passing** → the safety chain was bypassed; worth a finding even
  if the mission succeeded.

**Then the `MSG` strings.** They give you the report's *event timeline* (§3) and the sub-second
boundaries (`Throttle armed`, `Mission: N WP`, `Reached waypoint #N`, `Mission Complete`,
`Throttle disarmed`). Count `Mission: N WP` lines against the number of waypoints actually
uploaded: a mismatch means the mission on the vehicle is not the one you planned to test.
""")

BLOCKS["def latlon_to_enu"] = md(f"""{MARK}
### Reading this plot

**The single most informative derived number is the path / displacement ratio.** Compute
`length(path) / |end − start|`:

| Ratio | Reading |
|---|---|
| 1.00–1.10 | efficient: the extra length is the turns |
| 1.10–1.30 | weaving, or a long approach overshoot |
| > 1.30 | circling, fighting a cross-track bias, or a mission with tight multi-waypoint legs |

**Visual checks in order.**

1. **Start/end markers** — do they sit where the boat was launched and recovered? If not, the ENU
   origin or the log window is wrong.
2. **The turn** — is it a smooth arc of roughly `TURN_RADIUS`, or does it overshoot the line and
   come back? Skid-steer hulls cannot pivot; a "pointy" corner in the plot is a plotting artefact.
3. **Side bias** — is the track consistently on one side of the intended line? A repeatable bias is
   trim/thruster asymmetry, not random error.
4. **Unpowered segments** — the direction of drift while the thrusters are neutral is the water's
   signature; a coherent direction across several windows is a current, incoherent ones are noise.

**Never conclude "the boat is inaccurate" from this plot alone** — with a DGPS fix the drawing
itself carries ~1 m of error. Compare runs against each other, not against the ideal line.
""")

BLOCKS["att = logs['ATT']"] = md(f"""{MARK}
### Reading these numbers

**Heading loop (§ inner loop).** `Yaw RMS error` is the headline:

| Yaw RMS | Verdict | Action |
|---|---|---|
| < 5° | good tracking | nothing |
| 5–15° | marginal | check trim, thruster asymmetry, `ATC_STR_RAT_P/D` |
| > 15° | investigate | look for oscillation on the plot before blaming gains |

**Look at the shape, not only the RMS.** On the upper panel ask: does the actual yaw **overshoot**
the reference on the first turn and come back (under-damped → `ATC_STR_RAT_D`/`P`), or does it lag
smoothly (under-powered steering)? A steady offset with no oscillation is a **bias** (crab, trim,
compass offset), not a gain problem.

**Cross-track (§ outer loop).**

* `CTE RMS` must be judged **against GNSS accuracy**: ~0.2–0.5 m RMS is excellent for DGPS/SBAS,
  and anything under ~1 m with a plain 3D fix is inside the noise.
* A **mean** clearly displaced from zero (repeatable sign across runs) is a lateral bias — current,
  thruster mismatch or a yaw offset — and it is the one thing worth fixing mechanically.
* CTE and yaw error **oscillating with the same period** → outer loop chasing the inner one; fix
  the inner loop first.

**Baseline of the synthetic fallback:** yaw RMS ≈ 4.2° and CTE RMS ≈ 0.4 m / max ≈ 0.9 m. If you
see very different values with synthetic data, the pipeline is broken, not the boat.
""")

BLOCKS["bat = logs['BAT']"] = md(f"""{MARK}
### Reading these numbers

**Energy side (upper panel).**

* **Voltage** — read the *trend and the minimum*, not the last sample. A drop of a few hundred mV
  over a couple of minutes is normal sag; a steep knee with current still rising means the pack is
  at its limit. Convert to per-cell (÷ series count) before judging: 3.5 V/cell under load is the
  practical floor.
* **Current** — must be **plausible**: a hull making way draws amps, not tenths of an amp. A
  suspiciously low mean with occasional huge peaks is a scaling problem (`BATT_AMP_PERVLT`), and it
  invalidates every Wh/mAh number below it.
* **Energy** — compare `Estimated Energy Used` with `BATT_CAPACITY × nominal voltage`: if the run
  consumed more than ~60 % of the pack, endurance is now the binding constraint, not control.

**Actuator side (lower panel).** Only channels that actually move are drawn (std > 1 µs).

| Pattern | Reading |
|---|---|
| both channels ≈ 1500 µs | no thrust command — you are plotting an unarmed window |
| steady offset, both channels > 1500 | cruise throttle for that speed |
| **difference** between channels | the steering command of a differential hull |
| one channel pinned at its limit | authority saturated: turn too tight, trim too wrong |
| persistent asymmetry | prop fouling, thrust mismatch, drag asymmetry or yaw bias |

**Baseline of the synthetic fallback:** both thrusters around 1500 + 240 µs (≈60 % of ±400 µs used),
16.52 → 15.40 V, ≈5.5 Wh over 2 min — a deliberately "loaded" example so you can practise reading
a near-saturated differential.
""")

BLOCKS["gps = logs['GPS']"] = md(f"""{MARK}
### Reading these numbers

**This section decides how strong every other sentence in the report can be.**

| Indicator | Good | Acceptable | Do not trust the run |
|---|---|---|---|
| `NSats` mean / min | > 15 / > 12 | 10–15 | < 10 |
| `HDop` max | < 1.0 | 1.0–2.0 | > 2.0 |
| Fix `Status` | 6 (RTK fixed) / 5 (float) | 4 (DGPS/SBAS) | 3 (3D only) |

**Translate the fix type into an accuracy floor** and state it in the report: RTK fixed ≈ 2 cm,
RTK float ≈ 0.1–0.5 m, DGPS/SBAS ≈ 0.5–1 m, plain 3D ≈ 1–3 m. Any control metric below that floor
(e.g. a 0.3 m cross-track RMS with DGPS) is **not measurable** — report it as "at the sensor noise
level" and use run-to-run comparison only.

**Finish the summary table by hand.** The generated block is a draft for the report's metadata and
executive summary: add the pass/fail verdict against the acceptance criteria, the operator and the
test ID, and keep the *same* thresholds for every run so rows stay comparable. Also flag any
mid-run change of fix type — it creates a position step that reads exactly like a control error.

**Baseline of the synthetic fallback:** 17 sats, `HDop` max ≈ 0.9, 248.6 m in 119.8 s.
""")


def main():
    nb = nbf.read(NB, as_version=4)
    if any(MARK in ''.join(c['source']) for c in nb.cells if c['cell_type'] == 'markdown'):
        print('interpretation blocks already present — nothing to do')
        return 1

    new_cells, inserted, pending = [], 0, set(BLOCKS)
    for cell in nb.cells:
        new_cells.append(cell)
        if cell['cell_type'] != 'code':
            continue
        first = ''.join(cell['source']).splitlines()[0].strip()
        for key in list(pending):
            if first.startswith(key):
                new_cells.append(BLOCKS[key])
                pending.discard(key)
                inserted += 1
                break

    missing = pending
    nb.cells = new_cells
    nbf.validate(nb)
    nbf.write(nb, NB)
    print(f'inserted {inserted} interpretation cells -> {len(nb.cells)} total; validated OK')
    if missing:
        print('WARNING: no code cell matched:', sorted(missing))
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
