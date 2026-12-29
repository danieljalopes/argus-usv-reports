"""Metrics + figures for the 26 Dec 2026 17:14 run (session block #3) — the two-part
waypoint + SmartRTL mission.

Timeline read from MSG / MODE / CMD (boot-relative seconds):
  17:14:00.2  2856.88  Flight plan received — 5 items, ALL NAV_WAYPOINT (CId 16), no RTL item
  17:14:47.0  2903.76  Throttle armed ('Warning: Arming Checks Disabled')
  17:15:05.0  2921.72  MANUAL (mode 0, Rsn 2 = GCS)
  17:15:14.0  2930.74  AUTO (mode 10) — 'Mission: 1 WP'
  17:16:11.7  2988.42  Reached waypoint #1
  17:16:55.1  3031.78  Reached waypoint #2
  17:17:46.0  3082.68  Reached waypoint #3
  17:18:32.6  3129.28  Reached waypoint #4 + 'Mission Complete'
  17:18:42.6  3139.30  SMART_RTL (mode 12, Rsn 2 = GCS)   <-- PART B begins
  17:22:23.9  3360.66  'Reached destination'  (SmartRTL complete, SRTL_ACCURACY = 2 m)
  17:23:25.3  3421.98  MANUAL (mode 0, Rsn 2) — operator takes over
  17:24:11.3  3467.96  HOLD (mode 4, Rsn 25) + 'Radio Failsafe'
  17:24:16.3  3472.96  'Radio Failsafe Cleared'
  17:25:00.2  3517.18  end of log (pack disconnected at 16.33 V, still armed)
Writes analysis/metrics_smartrtl.json and figures/17h14_*.png
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = 'cache_26dec/'
F = '../figures/'

T_UPLOAD = 2856.88
T_ARM = 2903.76
T_MANUAL = 2921.72
T_AUTO = 2930.74
T_WP1, T_WP2, T_WP3, T_WP4 = 2988.42, 3031.78, 3082.68, 3129.28
T_SRTL = 3139.30
T_DEST = 3360.66
T_MAN2 = 3421.98
T_HOLD = 3467.96
T_END = 3517.18

A0, A1 = T_AUTO, T_WP4          # part A: the four waypoint legs
B0, B1 = T_SRTL, T_DEST         # part B: the SmartRTL retrace
RUN0, RUN1 = T_ARM, T_HOLD      # the powered block (arming -> radio failsafe)

UTC_SLOPE, UTC_OFF = 1.0000211, 59183.221
LAT0 = 41.5052


def utc(t):
    return pd.Timestamp('2026-12-26') + pd.to_timedelta(UTC_SLOPE * t + UTC_OFF, unit='s')


def load(n):
    return pd.read_csv(D + n + '.csv')


def dist_m(p, q):
    return float(np.hypot((q[0] - p[0]) * 111320,
                          (q[1] - p[1]) * 111320 * np.cos(np.radians(LAT0))))


def path_len(df):
    s = np.hypot(np.diff(df.Lat.values) * 111320,
                 np.diff(df.Lng.values) * 111320 * np.cos(np.radians(LAT0)))
    return float(s.sum())


pos, gps, att = load('POS'), load('GPS'), load('ATT')
ntun, bat, rcou = load('NTUN'), load('BAT'), load('RCOU')
thr, vibe = load('THR'), load('VIBE')

ntun['yaw_deg'] = ntun.Yaw / 100.0
ntun['brg_deg'] = ntun.WpBrg
ntun['h_err'] = ((ntun.yaw_deg - ntun.brg_deg + 180) % 360) - 180

# yaw-vs-course, GPS speed > 0.13 m/s to keep GCrs meaningful
mc_all = pd.merge_asof(gps[['t', 'GCrs', 'Spd']].sort_values('t'),
                       att[['t', 'Yaw']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.3)
mc_all['err'] = ((mc_all.Yaw - mc_all.GCrs + 180) % 360) - 180
mc_all = mc_all[mc_all.Spd > 0.13].copy()

# ---- the uploaded plan: 5 items, ALL NAV_WAYPOINT, sequence 0 = QGC home slot ----
PLAN = {1: (41.5051610, -8.1625641),   # sequence 0, frame 0 — home slot, not a mission item
        2: (41.5051604, -8.1624894),   # item 1
        3: (41.5051202, -8.1624155),   # item 2
        4: (41.5051638, -8.1623251),   # item 3
        5: (41.5052155, -8.1623664)}   # item 4
planned = [dist_m(PLAN[i], PLAN[i + 1]) for i in range(1, 5)]

run = pos[(pos.t >= RUN0) & (pos.t <= RUN1)]
a = pos[(pos.t >= A0) & (pos.t <= A1)]
b = pos[(pos.t >= B0) & (pos.t <= B1)]
ga = gps[(gps.t >= A0) & (gps.t <= A1)]
gb = gps[(gps.t >= B0) & (gps.t <= B1)]
ta = thr[(thr.t >= A0) & (thr.t <= A1)]
tb = thr[(thr.t >= B0) & (thr.t <= B1)]
na = ntun[(ntun.t >= A0) & (ntun.t <= A1)]
nb = ntun[(ntun.t >= B0) & (ntun.t <= B1)]

arm_pos = (float(pos.iloc[[(pos.t - T_ARM).abs().argmin()]].Lat.iloc[0]),
           float(pos.iloc[[(pos.t - T_ARM).abs().argmin()]].Lng.iloc[0]))
dest_pos = (float(b.Lat.iloc[-1]), float(b.Lng.iloc[-1]))


def phase(t0, t1, df, col):
    s = df[(df.t >= t0) & (df.t <= t1)]
    return s[col].values


M = {'run': {
    'part_a_start': str(utc(A0)), 'part_a_end': str(utc(A1)),
    'part_a_s': round(A1 - A0, 1),
    'part_b_start': str(utc(B0)), 'part_b_end': str(utc(B1)),
    'part_b_s': round(B1 - B0, 1),
    'armed_s': round(T_HOLD - T_ARM, 1),
    'wp1': str(utc(T_WP1)), 'wp2': str(utc(T_WP2)),
    'wp3': str(utc(T_WP3)), 'wp4': str(utc(T_WP4)),
    'leg_s': [round(T_WP1 - A0, 1), round(T_WP2 - T_WP1, 1),
              round(T_WP3 - T_WP2, 1), round(T_WP4 - T_WP3, 1)],
    'planned_legs_m': [round(x, 2) for x in planned], 'planned_total_m': round(sum(planned), 2),
    'path_a_m': round(path_len(a), 2), 'path_b_m': round(path_len(b), 2),
    'ratio_a': round(path_len(a) / sum(planned), 2),
    'closed_loop_m': round(dist_m(PLAN[1], PLAN[5]), 2),
    'spd_a_mean': round(float(ga.Spd.mean()), 3), 'spd_a_max': round(float(ga.Spd.max()), 3),
    'spd_b_mean': round(float(gb.Spd.mean()), 3), 'spd_b_max': round(float(gb.Spd.max()), 3),
    'cmd_a_mean': round(float(ta.DesSpeed.mean()), 3), 'ekf_a_mean': round(float(ta.Speed.mean()), 3),
    'cmd_b_mean': round(float(tb.DesSpeed.mean()), 3), 'ekf_b_mean': round(float(tb.Speed.mean()), 3),
    'cte_mean_a': round(float(na.XTrack.mean()), 3),
    'cte_absmean_a': round(float(na.XTrack.abs().mean()), 3),
    'cte_rms_a': round(float(np.sqrt((na.XTrack ** 2).mean())), 3),
    'cte_max_a': round(float(na.XTrack.abs().max()), 3),
    'wpd_final_a': round(float(na.WpDist.iloc[-1]), 3),
    'wpd_b_min': round(float(nb.WpDist.min()), 3),
    'wpd_b_mean': round(float(nb.WpDist.mean()), 3),
    'home_to_dest_m': round(dist_m(PLAN[1], dest_pos), 2),
    'arm_to_dest_m': round(dist_m(arm_pos, dest_pos), 2),
    'roll_med_a': round(float(att[(att.t >= A0) & (att.t <= A1)].Roll.median()), 2),
    'roll_sd_a': round(float(att[(att.t >= A0) & (att.t <= A1)].Roll.std()), 3),
    'pitch_med_a': round(float(att[(att.t >= A0) & (att.t <= A1)].Pitch.median()), 2),
    'pitch_sd_a': round(float(att[(att.t >= A0) & (att.t <= A1)].Pitch.std()), 3),
    'roll_med_b': round(float(att[(att.t >= B0) & (att.t <= B1)].Roll.median()), 2),
    'roll_sd_b': round(float(att[(att.t >= B0) & (att.t <= B1)].Roll.std()), 3),
    'pitch_med_b': round(float(att[(att.t >= B0) & (att.t <= B1)].Pitch.median()), 2),
    'pitch_sd_b': round(float(att[(att.t >= B0) & (att.t <= B1)].Pitch.std()), 3),
    'hold_roll_sd': round(float(att[(att.t >= T_HOLD)].Roll.std()), 2),
    'hold_pitch_sd': round(float(att[(att.t >= T_HOLD)].Pitch.std()), 2),
}}

# ---- part A per leg ----
T = (A0, T_WP1, T_WP2, T_WP3, T_WP4)
legs = []
for i in range(4):
    t0, t1 = T[i], T[i + 1]
    d = t1 - t0
    w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]
    wc = w[w.WpDist > 2.0]                      # drop the approach/arrival points
    c = ntun[(ntun.t >= t0 + 0.35 * d) & (ntun.t <= t0 + 0.75 * d)]
    cc = mc_all[(mc_all.t >= t0 + 0.35 * d) & (mc_all.t <= t0 + 0.75 * d)]
    tt = thr[(thr.t >= t0 + 0.35 * d) & (thr.t <= t0 + 0.75 * d)]
    rr = rcou[(rcou.t >= t0 + 0.35 * d) & (rcou.t <= t0 + 0.75 * d)]
    s = pos[(pos.t >= t0) & (pos.t <= t1)]
    g = gps[(gps.t >= t0) & (gps.t <= t1)]
    legs.append(dict(leg=i + 1, dur=round(d, 1), n=int(len(wc)),
                     plan_m=round(planned[i], 2), path_m=round(path_len(s), 2),
                     ratio=round(path_len(s) / planned[i], 2),
                     brg=round(float(w.brg_deg.median()), 1),
                     h_mean=round(float(wc.h_err.mean()), 1) if len(wc) else None,
                     h_rms=round(float(np.sqrt((wc.h_err ** 2).mean())), 1) if len(wc) else None,
                     h_max=round(float(wc.h_err.abs().max()), 1) if len(wc) else None,
                     cte_rms=round(float(np.sqrt((w.XTrack ** 2).mean())), 3),
                     cte_max=round(float(w.XTrack.abs().max()), 3),
                     cte_mid=round(float(np.sqrt((c.XTrack ** 2).mean())), 3),
                     cog=round(float(cc.GCrs.mean()), 1) if len(cc) else None,
                     yaw=round(float(cc.Yaw.mean()), 1) if len(cc) else None,
                     err=round(float(cc.err.mean()), 1) if len(cc) else None,
                     spd=round(float(g.Spd.mean()), 3),
                     cmd=round(float(tt.DesSpeed.mean()), 3),
                     thr=round(float(tt.ThrOut.mean()), 2),
                     diff=round(float((rr.C1 - rr.C3).mean()), 1)))
M['legs'] = legs
dl = pd.DataFrame(legs)

# ---- part B: SmartRTL ----
rb = rcou[(rcou.t >= B0) & (rcou.t <= B1)]


def yaw_rate(df):
    if len(df) < 10:
        return (None, None)
    y = np.unwrap(np.radians(df.Yaw.to_numpy()))
    r = np.degrees(np.gradient(y, df.t.to_numpy()))
    return round(float(np.sqrt((r ** 2).mean())), 2), round(float(np.abs(r).max()), 2)


ra = rcou[(rcou.t >= A0) & (rcou.t <= A1)]
yr_rms, yr_max = yaw_rate(att[(att.t >= A0) & (att.t <= A1)])
M['run'].update({
    'yawrate_rms_a': yr_rms, 'yawrate_max_a': yr_max,
    'c1_mean_a': round(float(ra.C1.mean()), 1), 'c3_mean_a': round(float(ra.C3.mean()), 1),
    'diff_mean_a': round(float((ra.C1 - ra.C3).mean()), 1),
    'diff_sd_a': round(float((ra.C1 - ra.C3).std()), 1),
    'diff_mean_b': round(float((rb.C1 - rb.C3).mean()), 1),
    'diff_sd_b': round(float((rb.C1 - rb.C3).std()), 1),
    'auth_a': round(float(np.abs(ra.C1 - ra.C3).max() / 400 * 100), 1),
    'auth_b': round(float(np.abs(rb.C1 - rb.C3).max() / 400 * 100), 1),
})
for lab, (t0, t1) in (('a', (A0, A1)), ('b', (B0, B1))):
    s = mc_all[(mc_all.t >= t0) & (mc_all.t <= t1)]
    M['run'].update({f'yaw_course_{lab}_mean': round(float(s.err.mean()), 1),
                     f'yaw_course_{lab}_sd': round(float(s.err.std()), 1),
                     f'yaw_course_{lab}_p5': round(float(np.percentile(s.err, 5)), 1),
                     f'yaw_course_{lab}_p95': round(float(np.percentile(s.err, 95)), 1),
                     f'yaw_course_{lab}_gt20': round(float((s.err.abs() > 20).mean() * 100), 1),
                     f'yaw_course_{lab}_n': int(len(s))})
    g = gps[(gps.t >= t0) & (gps.t <= t1)]
    v = vibe[(vibe.t >= t0) & (vibe.t <= t1)]
    M['run'].update({f'sats_{lab}': [int(g.NSats.min()), round(float(g.NSats.mean()), 1), int(g.NSats.max())],
                     f'hdop_{lab}': [round(float(g.HDop.min()), 2), round(float(g.HDop.max()), 2)],
                     f'vibe_{lab}': round(float(v[['VibeX', 'VibeY', 'VibeZ']].max().max()), 2),
                     f'clip_{lab}': int(v.Clip.sum())})

# retrace fidelity: distance from each return sample to the nearest outbound sample
def enu(df):
    la, lo = pos.Lat.mean(), pos.Lng.mean()
    return np.column_stack([(df.Lng - lo) * 111320 * np.cos(np.radians(la)),
                            (df.Lat - la) * 111320])


OA = enu(a)
RB = enu(b)[::10]
dev = np.array([np.min(np.hypot(OA[:, 0] - p[0], OA[:, 1] - p[1])) for p in RB])
M['srtl'] = {'retrace_dev_mean': round(float(dev.mean()), 2),
             'retrace_dev_median': round(float(np.median(dev)), 2),
             'retrace_dev_p90': round(float(np.percentile(dev, 90)), 2),
             'retrace_dev_max': round(float(dev.max()), 2),
             'path_b_m': round(path_len(b), 2), 'path_a_m': round(path_len(a), 2),
             'dur_s': round(B1 - B0, 1),
             'spd_mean': round(float(gb.Spd.mean()), 3),
             'final_to_home_m': round(dist_m(PLAN[1], dest_pos), 2),
             'final_to_arm_m': round(dist_m(arm_pos, dest_pos), 2),
             'accuracy_param': 2.0, 'points_param': 300}

# ---- energy / power ----
for lab, (t0, t1) in (('a', (A0, A1)), ('b', (B0, B1)), ('block', (T_ARM, T_END))):
    bb = bat[(bat.t >= t0) & (bat.t <= t1)]
    M.setdefault('power', {})[lab] = {
        'volt_start': round(float(bb.Volt.iloc[0]), 2), 'volt_end': round(float(bb.Volt.iloc[-1]), 2),
        'volt_min': round(float(bb.Volt.min()), 2),
        'curr_mean': round(float(bb.Curr.mean()), 2), 'curr_max': round(float(bb.Curr.max()), 2),
        'wh': round(float(bb.EnrgTot.iloc[-1] - bb.EnrgTot.iloc[0]), 3)}
M['power']['a']['wh_per_m'] = round(1000 * M['power']['a']['wh'] / M['run']['path_a_m'], 2)
M['power']['b']['wh_per_m'] = round(1000 * M['power']['b']['wh'] / M['run']['path_b_m'], 2)

# ---- thruster differential vs throttle (8 legs of two independent runs) ----
# The 17:02 legs are MEASURED here, not hardcoded: same mid-window rule as this run's legs,
# so the 8-point law is computed on unrounded data from a single code path.
T1702 = (2172.0, 2318.2, 2384.7, 2430.1, 2490.6)          # 17:02 survey run, four legs
X, Y = [], []
for TT in (T1702, T):                                     # both runs, one code path, unrounded
    for i in range(4):
        t0, t1 = TT[i], TT[i + 1]
        d = t1 - t0
        tt = thr[(thr.t >= t0 + 0.35 * d) & (thr.t <= t0 + 0.75 * d)]
        rr = rcou[(rcou.t >= t0 + 0.35 * d) & (rcou.t <= t0 + 0.75 * d)]
        X.append(float(tt.ThrOut.mean())); Y.append(float((rr.C1 - rr.C3).mean()))
X, Y = np.array(X), np.array(Y)
Aa = np.column_stack([X, np.ones(len(X))])
cf, *_ = np.linalg.lstsq(Aa, Y, rcond=None)
res = Y - Aa @ cf
M['thruster_fit'] = {'slope_us_per_pct': round(float(cf[0]), 2), 'intercept': round(float(cf[1]), 1),
                     'r2': round(float(1 - res.var() / Y.var()), 5), 'resid_sd': round(float(res.std()), 2),
                     'n_legs': len(X),
                     'note': '4 legs of the 17:02 run + 4 legs of this run; the differential is '
                             'proportional to throttle, i.e. the asymmetry is thrust-dependent'}

# sample-level check of the same law on part A
mm = pd.merge_asof(rcou[['t', 'C1', 'C3']].sort_values('t'),
                   thr[['t', 'ThrOut']].sort_values('t'), on='t',
                   direction='nearest', tolerance=0.05)
mm = mm[(mm.t >= A0) & (mm.t <= A1)]
mm['d'] = mm.C1 - mm.C3
X2 = np.column_stack([mm.ThrOut.values, np.ones(len(mm))])
c2, *_ = np.linalg.lstsq(X2, mm.d.values, rcond=None)
r2 = mm.d.values - X2 @ c2
M['thruster_fit']['sample_slope'] = round(float(c2[0]), 2)
M['thruster_fit']['sample_r2'] = round(float(1 - r2.var() / mm.d.values.var()), 4)
M['thruster_fit']['sample_resid_sd'] = round(float(r2.std()), 2)
M['thruster_fit']['sample_n'] = int(len(mm))

# ---- unpowered tail: drift upper bound (not a current estimate) ----
s = pos[(pos.t >= 3475) & (pos.t <= T_END)]
e = (s.Lng - s.Lng.iloc[0]) * 111320 * np.cos(np.radians(LAT0))
n = (s.Lat - s.Lat.iloc[0]) * 111320
dt = s.t.iloc[-1] - s.t.iloc[0]
M['coast'] = {'dur_s': round(dt, 1), 'disp_m': round(float(np.hypot(e.iloc[-1], n.iloc[-1])), 2),
              'mean_mag': round(float(np.hypot(e.iloc[-1], n.iloc[-1]) / dt), 4),
              'dir_deg': round(float((np.degrees(np.arctan2(e.iloc[-1], n.iloc[-1])) + 360) % 360), 0),
              'note': 'upper bound including residual momentum; not a current estimate. '
                      'Session value from USV-20261226-02 is 0.0092 m/s toward 280 deg'}

with open('metrics_smartrtl.json', 'w') as f:
    json.dump(M, f, indent=2)
print(json.dumps(M['run'], indent=1))
print(dl[['leg', 'dur', 'plan_m', 'path_m', 'ratio', 'brg', 'h_mean', 'h_rms', 'cte_rms', 'cte_max',
          'err', 'spd', 'cmd', 'thr', 'diff']].to_string(index=False))
print(json.dumps({k: M[k] for k in ('srtl', 'power', 'thruster_fit', 'coast')}, indent=1))

# =================== figures ===================
la, lo = pos.Lat.mean(), pos.Lng.mean()


def E(df):
    return ((df.Lng - lo) * 111320 * np.cos(np.radians(la)), (df.Lat - la) * 111320)


def mark(t, lab, col, dy=6, dx=6):
    row = pos.iloc[[(pos.t - t).abs().argmin()]]
    x, y = E(row)
    ax.plot(x.iloc[0], y.iloc[0], 'o', ms=7, color=col)
    ax.annotate(lab, (x.iloc[0], y.iloc[0]), textcoords='offset points',
                xytext=(dx, dy), fontsize=8)


# --- 1. both parts, in context ---
fig, ax = plt.subplots(figsize=(8.0, 5.8))
ctx = pos[(pos.t >= 2172) & (pos.t <= 2575)]
ax.plot(*E(ctx), lw=0.9, color='tab:gray', alpha=.5, label='17:02 survey run (context)')
ax.plot(*E(a), lw=2.4, color='tab:blue', label='part A — 4 waypoints (AUTO)')
ax.plot(*E(b), lw=2.2, color='tab:green', ls='-', label='part B — SmartRTL retrace')
for t, lab in ((A0, 'AUTO'), (T_WP1, '#1'), (T_WP2, '#2'), (T_WP3, '#3'), (T_WP4, '#4')):
    mark(t, lab, 'tab:blue')
mark(T_SRTL, 'SMART_RTL', 'tab:green', dy=-14)
mark(T_DEST, 'destination', 'tab:olive', dy=-14)
px, py = [(p[1] - lo) * 111320 * np.cos(np.radians(la)) for p in PLAN.values()], \
         [(p[0] - la) * 111320 for p in PLAN.values()]
ax.plot(px, py, 's--', ms=5, lw=.9, color='k', alpha=.55, label='planned items 1–4 (home → 4)')
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_title('26 Dec 2026 17:15 — 4-waypoint mission + SmartRTL (ENU)')
ax.legend(fontsize=8, loc='best')
plt.tight_layout(); plt.savefig(F + '17h14_1_trajectory.png', dpi=140); plt.close()

# --- 2. retrace fidelity ---
fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.8))
axs[0].plot(*E(a), lw=2.0, color='tab:blue', alpha=.85, label='outbound (part A)')
sc = axs[0].scatter(*E(b), c=b.t.values, s=4, cmap='viridis', label='return (part B)')
axs[0].set_xlabel('East [m]'); axs[0].set_ylabel('North [m]'); axs[0].set_aspect('equal')
axs[0].grid(alpha=.3); axs[0].legend(fontsize=8, loc='best')
axs[0].set_title('SmartRTL follows the outbound track')
cb = plt.colorbar(sc, ax=axs[0], shrink=.8); cb.set_label('boot time [s]', fontsize=8)
axs[1].hist(dev, bins=24, color='tab:green', alpha=.8)
axs[1].axvline(dev.mean(), color='k', ls='--', lw=1,
               label=f'mean {dev.mean():.2f} m')
axs[1].axvline(M['srtl']['accuracy_param'], color='tab:red', ls=':', lw=1,
               label='SRTL_ACCURACY = 2 m')
axs[1].set_xlabel('distance from the outbound track [m]'); axs[1].set_ylabel('samples')
axs[1].legend(fontsize=8); axs[1].grid(alpha=.3)
axs[1].set_title(f'Retrace error — median {np.median(dev):.2f} m, max {dev.max():.2f} m')
plt.tight_layout(); plt.savefig(F + '17h14_2_smartrtl.png', dpi=140); plt.close()

# --- 3. guidance, part A ---
fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.4), sharex=True)
axs[0].plot(ntun.t, ntun.XTrack, lw=.9); axs[0].axhline(0, color='k', lw=.5)
axs[0].set_ylabel('CTE [m]')
axs[1].plot(att.t, att.Yaw, lw=.8, label='reported heading')
mcg = gps[gps.Spd > 0.13]
axs[1].plot(mcg.t, mcg.GCrs, lw=.8, alpha=.7, label='GNSS course')
axs[1].set_ylabel('deg'); axs[1].legend(fontsize=8)
axs[2].plot(gps.t, gps.Spd, lw=.8, color='tab:green', label='GPS speed')
axs[2].plot(thr.t, thr.Speed, lw=.8, color='tab:orange', label='EKF speed')
axs[2].plot(thr.t, thr.DesSpeed, lw=.8, color='k', ls='--', label='commanded')
axs[2].set_ylabel('m/s'); axs[2].set_xlabel('boot time [s]'); axs[2].legend(fontsize=8)
for ax in axs:
    for tt in (T_WP1, T_WP2, T_WP3, T_WP4):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
    ax.axvline(T_SRTL, color='tab:green', ls='-', lw=1.0)
    ax.grid(alpha=.3)
axs[0].set_title('Cross-track, heading vs course, speed — 17:15 waypoint part')
plt.tight_layout(); plt.savefig(F + '17h14_3_guidance.png', dpi=140); plt.close()

# --- 4. thrusters and power, whole block ---
fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.6), sharex=True)
w = rcou[(rcou.t >= T_ARM) & (rcou.t <= T_END)]
axs[0].plot(w.t, w.C1, lw=.7, label='C1 (right, 73)')
axs[0].plot(w.t, w.C3, lw=.7, label='C3 (left, 74 rev)')
axs[0].axhline(1500, color='k', lw=.5); axs[0].set_ylabel('PWM [µs]'); axs[0].legend(fontsize=8)
axs[1].plot(w.t, w.C1 - w.C3, lw=.7, color='tab:red'); axs[1].axhline(0, color='k', lw=.5)
axs[1].set_ylabel('C1−C3 [µs]'); axs[1].grid(alpha=.3)
axs[1].annotate(f'AUTO mean {M["run"]["diff_mean_a"]:+.1f} µs',
                (A0 + 5, M['run']['diff_mean_a']), fontsize=8, color='tab:red')
bb = bat[(bat.t >= T_ARM) & (bat.t <= T_END)]
axs[2].plot(bb.t, bb.Volt, lw=.9, color='tab:purple', label='voltage')
ax2 = axs[2].twinx(); ax2.plot(bb.t, bb.Curr, lw=.7, color='tab:brown', label='current')
axs[2].set_ylabel('V'); ax2.set_ylabel('A'); axs[2].set_xlabel('boot time [s]')
axs[2].legend(fontsize=8, loc='lower left'); ax2.legend(fontsize=8, loc='lower right')
for ax in axs:
    ax.axvline(A0, color='tab:blue', ls=':', lw=.9)
    ax.axvline(T_WP4, color='tab:blue', ls=':', lw=.9)
    ax.axvline(B0, color='tab:green', ls='-', lw=1.0)
    ax.axvline(B1, color='tab:green', ls='-', lw=1.0)
    ax.axvline(T_MAN2, color='tab:orange', ls='--', lw=1.0)
    ax.axvline(T_HOLD, color='tab:red', ls='--', lw=1.0)
    ax.grid(alpha=.3)
axs[0].set_title('Thrusters and power — arming to radio failsafe')
plt.tight_layout(); plt.savefig(F + '17h14_4_power.png', dpi=140); plt.close()

# --- 5. health ---
fig, axs = plt.subplots(3, 1, figsize=(8.6, 6.6), sharex=True)
w = gps[(gps.t >= T_ARM) & (gps.t <= T_END)]
axs[0].plot(w.t, w.NSats, lw=.8, label='sats'); axs[0].set_ylabel('n')
ax0 = axs[0].twinx(); ax0.plot(w.t, w.HDop, lw=.8, color='tab:red', label='HDOP'); ax0.set_ylabel('HDOP')
axs[0].legend(fontsize=8, loc='lower left'); ax0.legend(fontsize=8, loc='lower right')
v = vibe[(vibe.t >= T_ARM) & (vibe.t <= T_END)]
axs[1].plot(v.t, v.VibeX, lw=.7, label='VibeX'); axs[1].plot(v.t, v.VibeY, lw=.7, label='VibeY')
axs[1].plot(v.t, v.VibeZ, lw=.7, label='VibeZ'); axs[1].set_ylabel('vibration')
axs[1].legend(fontsize=8); axs[1].set_ylim(0, 1.0)
at = att[(att.t >= T_ARM) & (att.t <= T_END)]
axs[2].plot(at.t, at.Roll, lw=.7, label='roll'); axs[2].plot(at.t, at.Pitch, lw=.7, label='pitch')
axs[2].axhline(11.65, color='tab:blue', ls=':', lw=.8, label='+11.65° mount offset')
axs[2].set_ylabel('deg'); axs[2].legend(fontsize=8); axs[2].set_xlabel('boot time [s]')
for ax in axs:
    ax.axvline(B0, color='tab:green', ls='-', lw=1.0)
    ax.axvline(B1, color='tab:green', ls='-', lw=1.0)
    ax.axvline(T_HOLD, color='tab:red', ls='--', lw=1.0)
    ax.grid(alpha=.3)
axs[0].set_title('GNSS quality, vibration, attitude — 17:14 block')
plt.tight_layout(); plt.savefig(F + '17h14_5_health.png', dpi=140); plt.close()
print('figures written')
