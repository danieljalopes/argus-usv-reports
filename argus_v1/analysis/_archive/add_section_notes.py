"""Insert a 'what is studied / why it matters' markdown block into every section
of usv_log_analysis_template.ipynb (idempotent: skips if already inserted)."""
import sys
import nbformat as nbf

NB = 'usv_log_analysis_template.ipynb'
MARK = '<!-- section-rationale -->'

md = nbf.v4.new_markdown_cell

SETUP_HDR = md("""## 0. Environment and plotting defaults""")

SETUP_TXT = md(f"""{MARK}
### What is set up and why

**What it does.** Imports `numpy` / `pandas` / `matplotlib` / `pymavlink`, checks that
`pymavlink` is importable (`HAS_PYMAVLINK`) and fixes the figure geometry and style used by
every cell below.

**Why it matters.** Two practical reasons:

* **Graceful degradation.** If `pymavlink` is missing the notebook still runs, falling back to
  synthetic data (section 1), so you can validate the plotting/metric logic without a log file.
* **Comparable figures.** Same `figsize`, font sizes and colour cycle for every run means plots
  from different days can be dropped side by side into a report and read at a glance. If you
  change the style, change it here only — never per-section.

**What to look for.** A printed `pymavlink not installed` warning means every result downstream
will be synthetic, not real flight data. Check this before trusting any number.
""")

SEC = {}

SEC['## 1. Load ArduPilot `.bin` Log'] = md(f"""{MARK}
### What is studied and why

**What it does.** Opens the DataFlash log with `pymavlink.mavutil.mavlink_connection` and keeps
only the message types needed for the analysis (`POS`, `GPS`, `ATT`, `BAT`, `RCOU`, `MODE`,
`XTRK`, plus navigation messages if the build emits them). Each message keeps its own
`TimeUS`, and a boot-relative `time_s = (TimeUS − TimeUS[0])·1e-6` is added.

**Why it matters.** The `.bin` DataFlash log is the **on-board ground truth**: it records at
full loop rate (typically 10–50 Hz per message, plus every EKF/controller update) without the
packet loss, latency and range limits of the telemetry link. The `.tlog` from QGroundControl is
only useful as a cross-check. Down-selecting message types is also what makes a 50-minute,
3-million-message session tractable in memory.

**What to look for / caveats.**

* `TimeUS` is **relative to boot**, not wall-clock. Two logs from the same day will both start
  near zero, and `time_s` alone cannot be converted to UTC. To get absolute time you must either
  anchor on the GPS `GWk`/`GMS` fields in the `GPS` messages (best: least-squares fit of
  `UTC = WEEK_START + (GMS/1000 − 1e9)` against `time_s`) or match against a `.tlog`.
* Remember that `.tlog` **filenames are the session END time**, not the start — pick the file
  whose start is before your run.
* Message availability varies with firmware build. Recent ArduRover releases have **no `XTRK`
  message** (cross-track lives in `NTUN.XTrack`), and some builds do not log `POS` at all
  (then `GPS` is the only position source).
""")

SEC['## 2. Mode Transitions & Autopilot Messages'] = md(f"""{MARK}
### What is studied and why

**What it does.** Dumps the `MODE` changes (timestamp + mode number) and the human-readable
`MSG` strings emitted by the autopilot.

**Why it matters.** These two messages are the **audit trail of the test**: they define the
phases you are about to analyse and they record what the autopilot itself decided.

* `MODE` gives you the run boundaries — `AUTO` engaged, `RTL`/`HOLD` entered, failsafe
  switching, `MANUAL` takeover. Every window you compute metrics over should be justified
  from this list, not guessed from the plots.
* `MSG` gives the events with sub-second resolution: `Throttle armed` / `disarmed`,
  `Mission: N WP`, `Reached waypoint #N`, `Mission Complete`, `Arming checks disabled`,
  `EKF variance`, `RC failsafe`, `Battery failsafe`. These are exactly the lines that become
  the *event timeline* of the field-test report, and the ones that explain an anomaly
  (e.g. a heading overshoot that starts at an `EKF` reset, not in the controller).

**What to look for / caveats.**

* Cross-check that the mode transitions match the intended test card. An unexpected `HOLD` or
  `RTL` in the middle of `AUTO` invalidates any metric computed across that boundary.
* Ground-station heartbeats can inject spurious `MODE` lines (alternating `MANUAL` and a raw
  `Mode(0x…)`). Filter out the GCS component before you believe the list.
* `MSG` severity matters: an `ERROR`/`CRITICAL` line is a finding for the report, a plain
  `INFO` line is context.
""")

SEC['## 3. Trajectory Plot (Local ENU Meters)'] = md(f"""{MARK}
### What is studied and why

**What it does.** Projects `Lat`/`Lng` from `POS` (or `GPS`) onto a local **East/North** plane in
metres, relative to the first valid fix, and colours the track by elapsed time.

**Why it matters.** It is the cheapest, most honest check of guidance performance: you *see* the
line the boat actually sailed. From one picture you can read:

* **tracking quality** — distance from the intended straight line, and whether the error grows
  (bad integrator/trim) or is bounded (normal);
* **turn behaviour** — is the turn a smooth arc of roughly the vehicle's turn radius, or does it
  overshoot and come back (under-damped steering-rate loop)?
* **path length vs. straight-line displacement** — a ratio near 1.0 means efficient tracking;
  large ratio with small displacement means the boat was circling or fighting something;
* **environment** — an unpowered segment drifting in *one consistent direction* is current/wind;
  incoherent drift directions mean the motion is below the GNSS noise floor.

**What to look for / caveats.**

* The conversion is a flat-earth approximation (≈111 320 m/deg, cosine-scaled longitude). It is
  excellent for a few hundred metres and progressively wrong beyond a few kilometres.
* Use the same source consistently: `POS` (EKF output, origin `ORGN`) and `GPS` (raw receiver)
  differ by the EKF's correction, so mixing them creates fake offsets.
* The plot has **no scale-independent truth**: always overlay or compare against the EKF/GPS
  accuracy before calling a 20 cm deviation a control error.
""")

SEC['## 4. Attitude & Heading Tracking (`ATT`) + Cross-Track Error (`XTRK`)'] = md(f"""{MARK}
### What is studied and why

**What it does.** Two different control loops, side by side:

1. **Heading loop** — `ATT.Yaw` (measured) vs. its reference, plus the RMS of the difference.
2. **Path loop** — cross-track error (`XTRK.XErr`, or `NTUN.XTrack` when that message exists).

**Why it matters.** Separate the loops or you cannot tell which one to tune.

* **Heading error** tells you about the *inner* loop (`ATC_STR_RAT_*`, `ATC_STR_ANG_P`) and about
  the sensors feeding it. Quantify **overshoot on the first turn**, **settling time** and the
  amplitude of any **limit cycle** — those three numbers decide whether steering is over- or
  under-damped.
* **Cross-track error** tells you about the *outer* loop (`L1`/`PSC`/`WP_RADIUS`, `CRUISE_SPEED`):
  how far the boat drifts from the line between waypoints, its RMS, worst case, and whether the
  mean is biased to one side.

**What to look for / caveats.** For a **skid-steer USV heading ≠ course**, because lateral
forces (current, wind, thruster mismatch) make the hull crab. The diagnostic pattern is:

* **yaw error ≈ 0 with CTE growing** → outer loop / lateral disturbance, not steering;
* **CTE ≈ 0 with a constant yaw error** → deliberate crab: the controller is holding the line by
  pointing off-axis, which is healthy but costs thrust;
* **yaw oscillation + CTE oscillation** → steering-rate loop too aggressive: fix this first.

Practical traps in ArduRover:

* `ATT.DesYaw` is **frequently not populated in `AUTO`** — use `NTUN.WpBrg` (bearing to the next
  waypoint) as the heading reference instead.
* `NTUN.Yaw` and `NTUN.WpBrg` are in **centi-degrees**; `NTUN.XTrack` and `NTUN.WpDist` in metres.
* **Unwrap yaw** before differentiating, otherwise every 359→0 crossing produces a fake 360°/s
  rate spike.
* Absolute CTE is only meaningful **relative to GNSS accuracy**: with DGPS/SBAS (~0.5–1 m) a
  0.3 m RMS is at the noise floor, so compare runs against each other rather than against zero.
""")

SEC['## 5. Battery (`BAT`) & Thruster PWM Outputs'] = md(f"""{MARK}
### What is studied and why

**What it does.** Plots pack voltage and current draw over time (`BAT`) together with the raw
servo/thruster outputs (`RCOU.C1…C4`), with 1500 µs marked as neutral.

**Why it matters.** Two independent questions, one figure:

* **Energy / endurance** — volt sag under load, mean and peak current, integrated energy (Wh)
  and charge (mAh), and the remaining capacity estimate. This sets the mission duration budget
  and flags a tired or mismatched pack (sag on load, low `BATT_CAPACITY` margin).
* **Actuator effort and authority** — for a differential-thrust hull, the *difference* between
  the two thruster PWMs is the steering command, and its magnitude relative to the usable range
  (±400 µs around 1500) is the **authority used**. Near-saturation means the boat is at the edge
  of controllability (current, wind, or a badly sized turn); a persistent asymmetry means one
  thruster is doing more work — prop fouling, thrust mismatch, drag asymmetry, or a yaw bias in
  the controller.

**What to look for / caveats.**

* **Map channels to functions, don't guess.** `RCOU.Cn` is the servo *output* number; what it
  drives comes from `SERVOn_FUNCTION` (e.g. `73` = ThrottleRight, `74` = ThrottleLeft). A
  reversed channel (`SERVOn_REVERSED`) flips the sign of the differential.
* **Sanity-check the current sensor.** A hull under thrust that reports 0.2 A is not measuring
  current — check `BATT_AMP_PERVLT` / `BATT_AMP_OFFSET`. A wrong scale silently invalidates the
  whole energy analysis.
* **`RCOU` is the commanded output**, not the achieved thrust: a fouled prop shows normal PWM and
  poor speed. Cross-check with `GPS.Spd` / `NTUN.DSpd`.
* Voltage should be read as a **load-dependent** quantity; use the trend and the minimum, not a
  single sample.
""")

SEC['## 6. GNSS Quality (`GPS`) & Summary Table'] = md(f"""{MARK}
### What is studied and why

**What it does.** Reads satellite count and `HDop` from `GPS`, then prints a summary table
(duration, distance, yaw RMS error, voltage start→end, energy, satellites/HDOP) meant to be
pasted into the report.

**Why it matters.** **Every metric in this notebook is only as good as the position solution.**
The GNSS quality numbers define the accuracy floor of the whole analysis:

* fix type (`GPS.Status`: `3` = 3D, `4` = DGPS/SBAS, `5` = RTK float, `6` = RTK fixed) sets the
  horizontal accuracy — roughly 1–3 m for a plain 3D fix, ~0.5–1 m for DGPS/SBAS, centimetres
  for RTK fixed;
* `NSats` / `HDop` drop-outs reveal multipath, canopy, low elevation mask or antenna placement
  problems — and a **mid-run change of fix type creates a position step that looks exactly like
  a control error**;
* `GPS.Spd` is Doppler-derived and is significantly more accurate than differentiating position,
  so use it (not `Δposition/Δt`) when you quote speed.

**What to look for / caveats.**

* Report satellite **min / mean / max** and **max HDOP**, not just averages — the worst moment is
  what invalidates a waypoint arrival.
* If the run has no RTK, state it explicitly in the report and qualify all absolute accuracy
  claims (e.g. "CTE 0.24 m RMS, i.e. at the DGPS noise floor — relative comparison only").
* The summary table is a *draft* for the report: add pass/fail against the acceptance criteria,
  and keep the same thresholds across runs so rows stay comparable.
""")

TITLE_EXTRA = (
    "\n\n**How to read this notebook.** Each section starts with a short *what is studied and "
    "why* note — the quantity being measured, the failure mode it exposes, and the pitfalls "
    "specific to ArduPilot Rover/boat logs. Read it before the cells: it tells you which numbers "
    "to quote in the report and which ones are noise.\n"
)


def main():
    nb = nbf.read(NB, as_version=4)
    if any(MARK in ''.join(c['source']) for c in nb.cells if c['cell_type'] == 'markdown'):
        print('rationale blocks already present — nothing to do')
        return 1

    new_cells = []
    inserted = 0
    for i, cell in enumerate(nb.cells):
        # section 0 header + rationale go in front of the first code cell (imports)
        if i == 1 and cell['cell_type'] == 'code':
            new_cells += [SETUP_HDR, SETUP_TXT]
            inserted += 2
        new_cells.append(cell)
        if cell['cell_type'] == 'markdown':
            src = ''.join(cell['source'])
            for key, block in SEC.items():
                if src.startswith(key):
                    new_cells.append(block)
                    inserted += 1
                    break

    # reading guide in the title cell
    for cell in new_cells:
        if cell['cell_type'] == 'markdown' and ''.join(cell['source']).startswith('# ArduPilot USV'):
            cell['source'] = ''.join(cell['source']).rstrip() + TITLE_EXTRA
            break

    nb.cells = new_cells
    nbf.validate(nb)
    nbf.write(nb, NB)
    print(f'inserted {inserted} cells -> {len(nb.cells)} total; validated OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
