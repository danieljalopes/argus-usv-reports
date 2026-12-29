"""Metrics + figures for the 26 Dec 2026 17:02 run (session block #2 of that log) — the 'survey' mission.

Timeline read from MSG / MODE / CMD (boot-relative seconds):
  AUTO engaged 2172.0 (17:02:35.2)   vehicle already armed since 16:37:30
  mission item 1  NAV_WAYPOINT at home (frame 0, logged as 'Takeoff')  2172.0
  item 2  WP  41.505322 -8.162313            2318.2 (17:05:01.5)  Reached waypoint #2
  item 3  WP  41.505242 -8.162369            2384.7 (17:06:08.0)  Reached waypoint #3
  item 4  DO_SET_CAM_TRIGG_DIST 10 m
  item 5  WP  41.505180 -8.162412            2430.1 (17:06:53.4)  Reached waypoint #5
  item 6  DO_SET_CAM_TRIGG_DIST  0 m
  item 7  WP  41.505100 -8.162468            2490.6 (17:07:53.9)  Reached waypoint #7
  item 8  NAV_RETURN_TO_LAUNCH
  Mission Complete                           2575.2 (17:09:18.5)
Writes analysis/metrics_17h02.json and figures/17h02_*.png
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = 'cache_26dec/'
F = '../figures/'

T_AUTO = 2172.0                 # AUTO engage 17:02:35.2
T_WP2, T_WP3, T_WP5, T_WP7 = 2318.2, 2384.7, 2430.1, 2490.6
T_DONE = 2575.2                 # Mission Complete 17:09:18.5
MOT0, MOT1 = T_AUTO, T_WP7      # the four flown legs
RUN0, RUN1 = T_AUTO, T_DONE     # whole AUTO block incl. the RTL item

UTC_SLOPE, UTC_OFF = 1.0000211, 59183.221


def utc(t):
    return pd.Timestamp('2026-12-26') + pd.to_timedelta(UTC_SLOPE * t + UTC_OFF, unit='s')


def load(n):
    return pd.read_csv(D + n + '.csv')


pos, gps, att = load('POS'), load('GPS'), load('ATT')
ntun, bat, rcou = load('NTUN'), load('BAT'), load('RCOU')
thr, vibe = load('THR'), load('VIBE')

ENU_LAT, ENU_LON = 41.5052, 8.1625


def path_len(df):
    s = np.hypot(np.diff(df.Lat.values) * 111320,
                 np.diff(df.Lng.values) * 111320 * np.cos(np.radians(ENU_LAT)))
    return float(s.sum())


run = pos[(pos.t >= RUN0) & (pos.t <= RUN1)]
mis = pos[(pos.t >= MOT0) & (pos.t <= MOT1)]
g = gps[(gps.t >= MOT0) & (gps.t <= MOT1)]
a = att[(att.t >= MOT0) & (att.t <= MOT1)].copy()
th = thr[(thr.t >= MOT0) & (thr.t <= MOT1)]
r = rcou[(rcou.t >= MOT0) & (rcou.t <= MOT1)]
b = bat[(bat.t >= MOT0) & (bat.t <= MOT1)]
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()

ntun['yaw_deg'] = ntun.Yaw / 100.0
ntun['brg_deg'] = ntun.WpBrg
ntun['h_err'] = ((ntun.yaw_deg - ntun.brg_deg + 180) % 360) - 180
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()

yaw = np.unwrap(np.radians(a.Yaw.to_numpy()))
yaw_rate = np.degrees(np.gradient(yaw, a.t.to_numpy()))

mc_all = pd.merge_asof(gps[['t', 'GCrs', 'Spd']].sort_values('t'),
                       att[['t', 'Yaw']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.3)
mc_all['err'] = ((mc_all.Yaw - mc_all.GCrs + 180) % 360) - 180
mc_all = mc_all[mc_all.Spd > 0.13].copy()
mc = mc_all[(mc_all.t >= MOT0) & (mc_all.t <= MOT1)]

# planned legs from the uploaded mission (CMD rows of the 9-item plan)
PLAN = {1: (41.505140, -8.162568), 2: (41.505322, -8.162313), 3: (41.505242, -8.162369),
        5: (41.505180, -8.162412), 7: (41.505100, -8.162468)}


def dist_m(p, q):
    return float(np.hypot((q[0] - p[0]) * 111320,
                          (q[1] - p[1]) * 111320 * np.cos(np.radians(ENU_LAT))))


planned = [dist_m(PLAN[1], PLAN[2]), dist_m(PLAN[2], PLAN[3]),
           dist_m(PLAN[3], PLAN[5]), dist_m(PLAN[5], PLAN[7])]

M = {'run': {
    'start': str(utc(RUN0)), 'end': str(utc(RUN1)),
    'armed_s': round(RUN1 - RUN0, 1), 'mission_s': round(MOT1 - MOT0, 1),
    'rtl_s': round(T_DONE - T_WP7, 1),
    'wp2': str(utc(T_WP2)), 'wp3': str(utc(T_WP3)), 'wp5': str(utc(T_WP5)), 'wp7': str(utc(T_WP7)),
    'leg_s': [round(T_WP2 - MOT0, 1), round(T_WP3 - T_WP2, 1),
              round(T_WP5 - T_WP3, 1), round(T_WP7 - T_WP5, 1)],
    'path_m': round(path_len(run), 2), 'mission_path_m': round(path_len(mis), 2),
    'planned_legs_m': [round(x, 2) for x in planned], 'planned_total_m': round(sum(planned), 2),
    'spd_mean': round(float(g.Spd.mean()), 3), 'spd_max': round(float(g.Spd.max()), 3),
    'spd_p95': round(float(g.Spd.quantile(.95)), 3),
    'cmd_spd_mean': round(float(th.DesSpeed.mean()), 3),
    'ekf_spd_mean': round(float(th.Speed.mean()), 3), 'ekf_spd_max': round(float(th.Speed.max()), 3),
    'cte_mean': round(float(n.XTrack.mean()), 3),
    'cte_absmean': round(float(n.XTrack.abs().mean()), 3),
    'cte_rms': round(float(np.sqrt((n.XTrack ** 2).mean())), 3),
    'cte_max': round(float(n.XTrack.abs().max()), 3),
    'yawrate_rms': round(float(np.sqrt((yaw_rate ** 2).mean())), 2),
    'yawrate_max': round(float(np.abs(yaw_rate).max()), 2),
    'yaw_course_err_mean': round(float(mc.err.mean()), 1),
    'yaw_course_err_sd': round(float(mc.err.std()), 1),
    'yaw_course_err_p5': round(float(np.percentile(mc.err, 5)), 1),
    'yaw_course_err_p95': round(float(np.percentile(mc.err, 95)), 1),
    'yaw_course_err_gt20_pct': round(float((mc.err.abs() > 20).mean() * 100), 1),
    'thr_out_min': round(float(th.ThrOut.min()), 1), 'thr_out_max': round(float(th.ThrOut.max()), 1),
    'c1_min': int(r.C1.min()), 'c1_max': int(r.C1.max()), 'c1_mean': round(float(r.C1.mean()), 1),
    'c3_min': int(r.C3.min()), 'c3_max': int(r.C3.max()), 'c3_mean': round(float(r.C3.mean()), 1),
    'diff_min': int((r.C1 - r.C3).min()), 'diff_max': int((r.C1 - r.C3).max()),
    'diff_mean': round(float((r.C1 - r.C3).mean()), 1),
    'diff_sd': round(float((r.C1 - r.C3).std()), 1),
    'authority_pct': round(float(np.abs(r.C1 - r.C3).max() / 400 * 100), 1),
    'volt_start': round(float(b.Volt.iloc[0]), 2), 'volt_end': round(float(b.Volt.iloc[-1]), 2),
    'volt_min': round(float(b.Volt.min()), 2),
    'curr_mean': round(float(b.Curr.mean()), 2), 'curr_max': round(float(b.Curr.max()), 2),
    'energy_wh': round(float(b.EnrgTot.iloc[-1] - b.EnrgTot.iloc[0]), 3),
    'sats_min': int(g.NSats.min()), 'sats_mean': round(float(g.NSats.mean()), 1),
    'sats_max': int(g.NSats.max()),
    'hdop_min': round(float(g.HDop.min()), 2), 'hdop_max': round(float(g.HDop.max()), 2),
    'fix_status': sorted(int(x) for x in g.Status.unique()),
    'vibe_max': round(float(vibe[(vibe.t >= MOT0) & (vibe.t <= MOT1)][['VibeX', 'VibeY', 'VibeZ']].max().max()), 3),
    'vibe_clip': int(vibe[(vibe.t >= MOT0) & (vibe.t <= MOT1)].Clip.sum()),
    'roll_med': round(float(a.Roll.median()), 2), 'roll_sd': round(float(a.Roll.std()), 2),
    'pitch_med': round(float(a.Pitch.median()), 2), 'pitch_sd': round(float(a.Pitch.std()), 2),
}}

# ---- per leg ----
T = (MOT0, T_WP2, T_WP3, T_WP5, T_WP7)
legs = []
for i in range(4):
    t0, t1 = T[i], T[i + 1]
    d = t1 - t0
    w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]
    w = w[w.WpDist > 2.0]
    c = ntun[(ntun.t >= t0 + 0.35 * d) & (ntun.t <= t0 + 0.75 * d)]
    cc = mc_all[(mc_all.t >= t0 + 0.35 * d) & (mc_all.t <= t0 + 0.75 * d)]
    tt = thr[(thr.t >= t0 + 0.35 * d) & (thr.t <= t0 + 0.75 * d)]
    rr = rcou[(rcou.t >= t0 + 0.35 * d) & (rcou.t <= t0 + 0.75 * d)]
    legs.append(dict(leg=i + 1, dur=round(d, 1), n=int(len(w)),
                     plan_m=round(planned[i], 2),
                     brg=round(float(w.brg_deg.median()), 1),
                     h_mean_w=round(float(w.h_err.mean()), 1),
                     h_rms_w=round(float(np.sqrt((w.h_err ** 2).mean())), 1),
                     h_max_w=round(float(w.h_err.abs().max()), 1),
                     cte_rms_w=round(float(np.sqrt((w.XTrack ** 2).mean())), 3),
                     cte_max_w=round(float(w.XTrack.abs().max()), 3),
                     cte_mean_c=round(float(c.XTrack.mean()), 3),
                     cte_rms_c=round(float(np.sqrt((c.XTrack ** 2).mean())), 3),
                     cog_c=round(float(cc.GCrs.mean()), 1) if len(cc) else None,
                     yaw_c=round(float(cc.Yaw.mean()), 1) if len(cc) else None,
                     err_c=round(float(cc.err.mean()), 1) if len(cc) else None,
                     tar_c=round(float(tt.DesSpeed.mean()), 3),
                     act_c=round(float(tt.Speed.mean()), 3),
                     gps_c=round(float(gps[(gps.t >= t0 + 0.35 * d) & (gps.t <= t0 + 0.75 * d)].Spd.mean()), 3),
                     thr_c=round(float(tt.ThrOut.mean()), 2),
                     diff_c=round(float((rr.C1 - rr.C3).mean()), 1)))
M['legs'] = legs
dl = pd.DataFrame(legs)

# ---- ambient current: free drift outside the powered windows ----
DRIFT = [(310, 360, 'pre-session'), (421, 592, 'pre-session'), (1920, 2100, 'before this run'),
         (2596, 2680, 'after RTL'), (3380, 3420, 'post-session')]
drift = []
for t0, t1, lab in DRIFT:
    s = pos[(pos.t >= t0) & (pos.t <= t1)]
    if len(s) < 50 or (s.t.iloc[-1] - s.t.iloc[0]) < 30:
        continue
    e = (s.Lng - s.Lng.iloc[0]) * 111320 * np.cos(np.radians(ENU_LAT))
    nn = (s.Lat - s.Lat.iloc[0]) * 111320
    dt = s.t.iloc[-1] - s.t.iloc[0]
    ve, vn = float(e.iloc[-1] / dt), float(nn.iloc[-1] / dt)
    rr = rcou[(rcou.t >= t0) & (rcou.t <= t1)]
    drift.append(dict(window=lab, t0=str(utc(t0)), dur_s=round(dt, 1),
                      ve=round(ve, 4), vn=round(vn, 4), mag=round(float(np.hypot(ve, vn)), 4),
                      dir_deg=round(float((np.degrees(np.arctan2(ve, vn)) + 360) % 360), 0),
                      pwm_c1=round(float(rr.C1.mean()), 0), pwm_c3=round(float(rr.C3.mean()), 0)))
M['drift'] = drift
_w = np.array([d['dur_s'] for d in drift])
M['drift_mean'] = {'ve': round(float(np.sum([d['ve'] * d['dur_s'] for d in drift]) / _w.sum()), 4),
                   'vn': round(float(np.sum([d['vn'] * d['dur_s'] for d in drift]) / _w.sum()), 4),
                   'n_windows': len(drift), 'total_s': round(float(_w.sum()), 0)}
M['drift_mean']['mag'] = round(float(np.hypot(M['drift_mean']['ve'], M['drift_mean']['vn'])), 4)
M['drift_mean']['dir_deg'] = round(float((np.degrees(np.arctan2(M['drift_mean']['ve'],
                                                               M['drift_mean']['vn'])) + 360) % 360), 0)

# ---- speed error and thruster effort vs bearing (this run's 4 legs only) ----
th_r = np.radians(dl.brg.values)
X = np.column_stack([np.ones(len(dl)), np.sin(th_r), np.cos(th_r)])
c, *_ = np.linalg.lstsq(X, dl.thr_c.values, rcond=None)
M['current_fit_this_run'] = {
    'c0': round(float(c[0]), 3), 'c_sin': round(float(c[1]), 3), 'c_cos': round(float(c[2]), 3),
    'res_sd': round(float((dl.thr_c.values - X @ c).std()), 3),
    'note': '4 legs only — not a current estimate; the session value (12 legs) is 0.0081 m/s @ 266 deg'}

with open('metrics_17h02.json', 'w') as f:
    json.dump(M, f, indent=2)
print(json.dumps(M['run'], indent=1))
print(dl[['leg', 'dur', 'plan_m', 'brg', 'cte_rms_w', 'cte_max_w', 'h_mean_w', 'err_c', 'tar_c', 'act_c', 'gps_c', 'thr_c', 'diff_c']].to_string(index=False))
print(pd.DataFrame(drift).to_string(index=False)); print(M['drift_mean'])
print(M['current_fit_this_run'])

# =================== figures ===================
lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()


def enu(df):
    return ((df.Lng - lon0) * 111320 * np.cos(np.radians(lat0)), (df.Lat - lat0) * 111320)


fig, ax = plt.subplots(figsize=(7.8, 5.6))
A = pos[(pos.t >= 667.0) & (pos.t <= 1007.6)]
C = pos[(pos.t >= 2930.7) & (pos.t <= 3129.3)]
ax.plot(*enu(A), lw=1.0, color='tab:gray', alpha=.6, label='run A 16:37 (context)')
ax.plot(*enu(C), lw=1.0, color='tab:olive', alpha=.6, label='run C 17:15 (context)')
ax.plot(*enu(mis), lw=2.4, color='tab:blue', label='this run — 17:02 AUTO legs')
ax.plot(*enu(run), lw=1.2, color='tab:red', ls='--', label='RTL return (item 8)')
for tt, lab in ((T_AUTO, 'AUTO'), (T_WP2, 'item 2'), (T_WP3, 'item 3'), (T_WP5, 'item 5'), (T_WP7, 'item 7')):
    row = pos.iloc[[(pos.t - tt).abs().argmin()]]
    ex, ny = enu(row)
    ax.plot(ex.iloc[0], ny.iloc[0], 'o', ms=7, color='tab:blue')
    ax.annotate(lab, (ex.iloc[0], ny.iloc[0]), textcoords='offset points', xytext=(6, 6), fontsize=8)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_title('26 Dec 2026 17:02 — survey mission (ENU)'); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(F + '17h02_1_trajectory.png', dpi=140); plt.close()

# survey geometry: mission items + the camera-trigger window
fig, ax = plt.subplots(figsize=(7.8, 5.4))
items = [(1, 'TAKEOFF (home)', PLAN[1], 'ks'), (2, 'item 2', PLAN[2], 'o'), (3, 'item 3', PLAN[3], 'o'),
         (5, 'item 5', PLAN[5], 'o'), (7, 'item 7', PLAN[7], 'o')]
xs = [(p[1] - lon0) * 111320 * np.cos(np.radians(lat0)) for _, _, p, _ in items]
ys = [(p[0] - lat0) * 111320 for _, _, p, _ in items]
ax.plot(xs, ys, '-', color='tab:blue', lw=1.6)
seg = pos[(pos.t >= T_WP3) & (pos.t <= T_WP5)]
ax.plot(*enu(seg), lw=3.5, color='tab:green', alpha=.8,
        label='camera-trigger window (items 4–6, 10 m spacing)')
for (i, lab, p, mk), x, y in zip(items, xs, ys):
    ax.plot(x, y, mk, ms=8, color='tab:blue')
    ax.annotate(f'#{i} {lab}', (x, y), textcoords='offset points', xytext=(7, 6), fontsize=8)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_title('Planned items vs the only leg with camera triggering'); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(F + '17h02_2_survey_geometry.png', dpi=140); plt.close()

fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.4), sharex=True)
axs[0].plot(ntun.t, ntun.XTrack, lw=.9); axs[0].axhline(0, color='k', lw=.5)
for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
    axs[0].axvline(tt, color='gray', ls=':', lw=.8)
axs[0].set_ylabel('CTE [m]'); axs[0].grid(alpha=.3)
axs[1].plot(att.t, att.Yaw, lw=.8, label='reported heading')
mcg = gps[gps.Spd > 0.13]
axs[1].plot(mcg.t, mcg.GCrs, lw=.8, alpha=.7, label='GNSS course')
axs[1].set_ylabel('deg'); axs[1].legend(fontsize=8); axs[1].grid(alpha=.3)
axs[2].plot(gps.t, gps.Spd, lw=.8, color='tab:green', label='GPS speed')
axs[2].plot(thr.t, thr.Speed, lw=.8, color='tab:orange', label='EKF speed')
axs[2].plot(thr.t, thr.DesSpeed, lw=.8, color='k', ls='--', label='commanded')
axs[2].set_ylabel('m/s'); axs[2].set_xlabel('boot time [s]'); axs[2].legend(fontsize=8); axs[2].grid(alpha=.3)
for ax in axs:
    for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
axs[0].set_title('Cross-track, heading vs course, speed — 17:02 run')
plt.tight_layout(); plt.savefig(F + '17h02_3_guidance.png', dpi=140); plt.close()

fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.0), sharex=True)
axs[0].plot(rcou.t, rcou.C1, lw=.7, label='C1 (right, 73)')
axs[0].plot(rcou.t, rcou.C3, lw=.7, label='C3 (left, 74 rev)')
axs[0].axhline(1500, color='k', lw=.5); axs[0].set_ylabel('PWM [µs]'); axs[0].legend(fontsize=8)
axs[1].plot(rcou.t, rcou.C1 - rcou.C3, lw=.7, color='tab:red'); axs[1].axhline(0, color='k', lw=.5)
axs[1].axhline((rcou.C1 - rcou.C3).mean(), color='tab:red', ls='--', lw=.8,
               label=f'mean {(rcou.C1 - rcou.C3).mean():+.1f} µs')
axs[1].set_ylabel('C1−C3 [µs]'); axs[1].legend(fontsize=8)
axs[2].plot(bat.t, bat.Volt, lw=.9, color='tab:purple', label='voltage')
ax2 = axs[2].twinx(); ax2.plot(bat.t, bat.Curr, lw=.7, color='tab:brown', label='current')
axs[2].set_ylabel('V'); ax2.set_ylabel('A'); axs[2].set_xlabel('boot time [s]')
axs[2].legend(fontsize=8, loc='lower left'); ax2.legend(fontsize=8, loc='lower right')
for ax in axs:
    for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
        ax.axvline(tt, color='gray', ls=':', lw=.8)
axs[0].set_title('Thrusters and power — 17:02 run')
for ax in axs: ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(F + '17h02_4_power.pg.png'.replace('.pg', ''), dpi=140); plt.close()

fig, axs = plt.subplots(3, 1, figsize=(8.6, 6.4), sharex=True)
axs[0].plot(gps.t, gps.NSats, lw=.8, label='sats'); axs[0].set_ylabel('n')
ax0 = axs[0].twinx(); ax0.plot(gps.t, gps.HDop, lw=.8, color='tab:red', label='HDOP'); ax0.set_ylabel('HDOP')
axs[0].legend(fontsize=8, loc='lower left'); ax0.legend(fontsize=8, loc='lower right')
axs[1].plot(vibe.t, vibe.VibeX, lw=.7, label='VibeX'); axs[1].plot(vibe.t, vibe.VibeY, lw=.7, label='VibeY')
axs[1].plot(vibe.t, vibe.VibeZ, lw=.7, label='VibeZ'); axs[1].set_ylabel('vibration')
axs[1].legend(fontsize=8); axs[1].set_ylim(0, max(1.0, vibe.VibeX.max() * 1.1))
axs[2].plot(att.t, att.Roll, lw=.7, label='roll'); axs[2].plot(att.t, att.Pitch, lw=.7, label='pitch')
axs[2].set_ylabel('deg'); axs[2].legend(fontsize=8); axs[2].set_xlabel('boot time [s]')
axs[0].set_title('GNSS quality, vibration, attitude — 17:02 run')
for ax in axs: ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(F + '17h02_5_health.png', dpi=140); plt.close()
print('figures written')
