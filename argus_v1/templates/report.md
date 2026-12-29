# Field Test Report — USV \[Prototype Name/ID\]

## 1. Test Metadata

| Field | Value | 
| ----- | ----- | 
| **Test ID** | `USV-YYYYMMDD-01` | 
| **Date** | YYYY-MM-DD | 
| **Time (Start – End)** | HH:MM – HH:MM (Duration: `XX min`) | 
| **Location** | \[Site name / GPS coordinates\] | 
| **Operator / Team** | \[Names\] | 
| **Software Version / Commit** | `vX.Y.Z` / `[git-hash]` | 
| **Hardware Configuration** | \[Changes since last test, payloads, battery packs\] | 
| **Mass / displacement** | \[Total mass in kg and how measured/inferred — incl. battery; LOA × beam × draft if known\] | 
| **Log Files** | `[path/to/log.ulg]` / `[path/to/bag]` | 
| **Analysis notebook** | [`[run-notebook].ipynb`]([../run-notebook].ipynb) — executed, reproduces every number in this report | 
| **Video (YouTube)** | **`[exact title as published on YouTube]`** — `https://youtu.be/XXXXXXXXXXX` |
| **Photos / other media** | `[link or path]` | 

### Video evidence

> 🎥 **The filmed run is available on YouTube.**
> Title: **`[exact title as published on YouTube]`** · Link: `https://youtu.be/XXXXXXXXXXX`
>
> The video is the primary **qualitative** record of the test. Use it to (a) confirm what the
> figures only suggest (turn shape, spray, hull attitude, list/trim), (b) timestamp events the log
> cannot explain (a manual intervention, debris on a prop, a wave), and (c) keep the reviewer's
> attention on the two or three moments that matter — quote timestamps `[mm:ss]` in §3.
> It does **not** replace the log: anything quantitative must come from the `.BIN`/`.tlog`.

### Environmental Conditions

* **Water body:** \[Lake / Reservoir / River / Coastal\]

* **Water state / Waves:** \[e.g., calm, light chop \~0.2 m\]

* **Wind:** \[Speed in m/s or knots + direction\]

* **Current:** \[None / Weak / Moderate + estimated direction\]

* **Visibility / Lighting:** \[e.g., clear sky, low sun, overcast\]

* **Ambient temperature:** \[°C\]

## 2. Objective and Success Criteria

**Primary objective:**

\[Briefly describe what this test aims to validate. E.g.: *Validate autonomous 4-waypoint tracking under moderate crosswind.*\]

**Success criteria:**

* \[ \] Criterion 1 (e.g., Cross-Track Error / CTE RMS $< 1.5\text{ m}$)

* \[ \] Criterion 2 (e.g., Zero manual interventions during the mission)

* \[ \] Criterion 3 (e.g., No prolonged thruster saturation)

## 3. Executive Summary and Outcome

* **Final status:** `[ ] Pass` | `[ ] Pass with caveats` | `[ ] Fail` | `[ ] Aborted`

* **Summary (2–3 sentences):**

  \[Summarize overall performance, whether objectives were met, and the main issue or key takeaway.\]

### Event Timeline

| Timestamp (`log` / time) | Event / Mode Transition | Notes | 
| ----- | ----- | ----- | 
| `00:00` | System armed / logging started | Stable GNSS *fix* | 
| `00:XX` | Transition `MANUAL` $\rightarrow$ `AUTO` | Mission start | 
| `0X:XX` | \[Key event / anomaly / intervention\] | \[e.g., strong gust / temporary RTK loss\] | 
| `XX:XX` | Mission complete / `HOLD` or `RTL` | Safe recovery | 

## 4. Guidance, Navigation, and Control (GNC) Analysis

### 4.1 Trajectory and Tracking

* *Insert plot: Planned vs. executed trajectory (local* $X, Y$ *coordinates or Lat/Lon)*

* **Total distance traveled:** `XX m`

* **Cross-Track Error (CTE):**

  * Mean: `X.XX m` | RMS: `X.XX m` | Max: `X.XX m`

* **Heading error:** Mean `X.X°` | Max `X.X°`

* **Speed (SOG):** Target `X.X m/s` | Actual mean `X.X m/s`

### 4.2 Controller and Actuator Performance

* *Insert plot: Control commands (PWM / RPM / rudder) and tracking error over time*

* **Observed behavior:** \[Stable / Oscillation (*hunting*) / Sluggish response / Saturation\]

* **Relevant parameters (e.g., PID gains):** `Kp = ..., Ki = ..., Kd = ...`

### 4.3 Sensors and State Estimation

* **GNSS:** Satellites (min/avg): `XX / XX` | Avg HDOP: `X.XX` | Mode: `[RTK Fixed / Float / 3D Fix]`

* **IMU / Compass:** \[Any drift noticed? Magnetic interference from motors/power cables?\]

* **Sensor fusion (EKF):** \[Convergence, position jumps, innovation warnings\]

## 5. Perception and Planning *(remove if not applicable)*

* **Sensors used:** \[LiDAR / Camera / Radar / Sonar / Ultrasonic\]

* **Obstacle detection:** \[True positives, false positives/negatives\]

* **Replanning:** \[Minimum safety distance maintained, path smoothness, latency\]

## 6. Power, Propulsion, and Reliability

| Metric | Value | Notes | 
| ----- | ----- | ----- | 
| **Initial / Final voltage** | `XX.X V` / `XX.X V` | Min voltage under load: `XX.X V` | 
| **Average / Peak current** | `XX.X A` / `XX.X A` |  | 
| **Energy / Charge consumed** | `XX.X Wh` / `XX.X Ah` |  | 
| **Estimated endurance** | `XX min` | At average test speed | 
| **Max temperature (ESC / Motors / OBC)** | `XX °C` / `XX °C` / `XX °C` |  | 
| **Hull integrity / waterproofing** | `[OK / Moisture / Water ingress]` |  | 
| **Communications / Telemetry** | `[Stable / Dropouts]` | Packet loss rate, if measured | 

## 7. Anomalies, Root Cause, and Next Actions

### Observed Anomalies

1. **\[Short anomaly description\]**

   * *Log timestamp:* `XX:XX`

   * *Observed symptom:* \[Facts\]

   * *Probable cause / hypothesis:* \[Technical analysis\]

### Action Plan Before Next Test

* \[ \] **\[High Priority\]** \[e.g., Tune $K_d$ gain in heading controller to reduce oscillation\]

* \[ \] **\[Medium Priority\]** \[e.g., Recalibrate compass away from power cables\]

* \[ \] **\[Low Priority\]** \[e.g., Automate CTE plot generation in Python script\]