"""Metrics + figures for the 26 Dec 2026 four-waypoint run (session block #1 of that log).

Run window read from MSG:
  arm 16:37:30.2 (t=667.0) -> AUTO 16:37:31.0 (667.8)
  WP1 16:38:47.3 (744.1) -> WP2 16:40:14.0 (830.8) -> WP3 16:41:32.8 (909.6)
  WP4 / Mission Complete 16:43:10.8 (1007.6)
The same log holds two further 4-WP missions (17:02:35 and 17:15:14), used here only as
repeatability evidence (12 legs pooled).

Writes analysis/metrics_4wp.json and figures/4wp_*.png
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = 'cache_26dec/'
F = '../figures/'

# boot-relative seconds
T_ARM, T_AUTO = 667.0, 667.8
T_WP1, T_WP2, T_WP3, T_WP4 = 744.1, 830.8, 909.6, 1007.6
RUN0, RUN1 = T_ARM, T_WP4
MOT0, MOT1 = T_AUTO, T_WP4

# the two repeats (AUTO engage .. last WP)
REP = {'B': (2172.0, 2318.2, 2384.7, 2430.1, 2490.6),
       'C': (2930.7, 2988.4, 3031.8, 3082.7, 3129.3)}

# UTC(t) = 2026-12-26 00:00:00 + (1.0000211*t + 58023.221) s   [fit on GPS GWk/GMS, sigma = 14 ms]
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
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()
a = att[(att.t >= MOT0) & (att.t <= MOT1)].copy()
th = thr[(thr.t >= MOT0) & (thr.t <= MOT1)]
r = rcou[(rcou.t >= MOT0) & (rcou.t <= MOT1)]
b = bat[(bat.t >= MOT0) & (bat.t <= MOT1)]

ntun['yaw_deg'] = ntun.Yaw / 100.0
ntun['brg_deg'] = ntun.WpBrg                 # degrees in this build; NTUN.Yaw is centi-deg
ntun['h_err'] = ((ntun.yaw_deg - ntun.brg_deg + 180) % 360) - 180
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()

yaw = np.unwrap(np.radians(a.Yaw.to_numpy()))
yaw_rate = np.degrees(np.gradient(yaw, a.t.to_numpy()))

# ---- reported heading vs GNSS course (anomaly C1) ----
mc_all = pd.merge_asof(gps[['t', 'GCrs', 'Spd']].sort_values('t'),
                       att[['t', 'Yaw']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.3)
mc_all['err'] = ((mc_all.Yaw - mc_all.GCrs + 180) % 360) - 180
mc_all = mc_all[mc_all.Spd > 0.13].copy()
mc = mc_all[(mc_all.t >= MOT0) & (mc_all.t <= MOT1)]

M = {
    'run': {
        'start': str(utc(RUN0)), 'end': str(utc(RUN1)),
        'armed_s': round(RUN1 - RUN0, 1), 'mission_s': round(MOT1 - MOT0, 1),
        'arm_to_auto_s': round(MOT0 - RUN0, 1),
        'wp1': str(utc(T_WP1)), 'wp2': str(utc(T_WP2)),
        'wp3': str(utc(T_WP3)), 'wp4': str(utc(T_WP4)),
        'leg_s': [round(T_WP1 - MOT0, 1), round(T_WP2 - T_WP1, 1),
                  round(T_WP3 - T_WP2, 1), round(T_WP4 - T_WP3, 1)],
        'path_m': round(path_len(run), 2),
        'mission_path_m': round(path_len(mis), 2),
        'planned_legs_m': [13.57, 15.10, 12.19, 14.52], 'planned_total_m': 55.38,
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
        'yaw_course_err_p95': round(float(np.percentile(mc.err, 95)), 1),
        'yaw_course_err_p5': round(float(np.percentile(mc.err, 5)), 1),
        'yaw_course_err_gt20_pct': round(float((mc.err.abs() > 20).mean() * 100), 1),
        'thr_out_min': round(float(th.ThrOut.min()), 1), 'thr_out_max': round(float(th.ThrOut.max()), 1),
        'c1_min': int(r.C1.min()), 'c1_max': int(r.C1.max()), 'c1_mean': round(float(r.C1.mean()), 1),
        'c3_min': int(r.C3.min()), 'c3_max': int(r.C3.max()), 'c3_mean': round(float(r.C3.mean()), 1),
        'diff_min': int((r.C1 - r.C3).min()), 'diff_max': int((r.C1 - r.C3).max()),
        'diff_mean': round(float((r.C1 - r.C3).mean()), 1),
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
        'roll_sd': round(float(a.Roll.std()), 2), 'roll_max': round(float(a.Roll.abs().max()), 2),
        'pitch_sd': round(float(a.Pitch.std()), 2), 'pitch_max': round(float(a.Pitch.abs().max()), 2),
    }
}

# ---- per leg: whole leg (corner to corner) and cruise (mid 40 %) ----
WINDOWS = {'A': (MOT0, T_WP1, T_WP2, T_WP3, T_WP4)}
WINDOWS.update(REP)
legs = []
for rn, T in WINDOWS.items():
    for i in range(4):
        t0, t1 = T[i], T[i + 1]
        d = t1 - t0
        w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]
        w = w[w.WpDist > 2.0]
        c = ntun[(ntun.t >= t0 + 0.35 * d) & (ntun.t <= t0 + 0.75 * d)]
        cc = mc_all[(mc_all.t >= t0 + 0.35 * d) & (mc_all.t <= t0 + 0.75 * d)]
        tt = thr[(thr.t >= t0 + 0.35 * d) & (thr.t <= t0 + 0.75 * d)]
        rr = rcou[(rcou.t >= t0 + 0.35 * d) & (rcou.t <= t0 + 0.75 * d)]
        legs.append(dict(run=rn, leg=i + 1, dur=round(d, 1), n=int(len(w)),
                         brg=round(float(w.brg_deg.median()), 1),
                         h_mean_w=round(float(w.h_err.mean()), 1),
                         h_rms_w=round(float(np.sqrt((w.h_err ** 2).mean())), 1),
                         h_max_w=round(float(w.h_err.abs().max()), 1),
                         cte_rms_w=round(float(np.sqrt((w.XTrack ** 2).mean())), 3),
                         cte_max_w=round(float(w.XTrack.abs().max()), 3),
                         h_mean_c=round(float(c.h_err.mean()), 1),
                         h_rms_c=round(float(np.sqrt((c.h_err ** 2).mean())), 1),
                         cte_rms_c=round(float(np.sqrt((c.XTrack ** 2).mean())), 3),
                         cog_c=round(float(cc.GCrs.mean()), 1),
                         yaw_c=round(float(cc.Yaw.mean()), 1),
                         err_c=round(float(cc.err.mean()), 1),
                         tar_c=round(float(tt.DesSpeed.mean()), 3),
                         act_c=round(float(tt.Speed.mean()), 3),
                         thr_c=round(float(tt.ThrOut.mean()), 2),
                         diff_c=round(float((rr.C1 - rr.C3).mean()), 1)))
M['legs'] = legs

# ---- ambient current: (a) free drift, (b) thrust vs bearing ----
DRIFT = [(310, 360, 'pre-session'), (421, 592, 'pre-session'), (1920, 2100, 'inter-mission'),
         (2862, 2900, 'pre-run C'), (3380, 3420, 'post-run C')]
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
                      ve=round(ve, 4), vn=round(vn, 4),
                      mag=round(np.hypot(ve, vn), 4),
                      dir_deg=round((np.degrees(np.arctan2(ve, vn)) + 360) % 360, 0),
                      pwm_c1=round(float(rr.C1.mean()), 0), pwm_c3=round(float(rr.C3.mean()), 0)))
M['drift'] = drift
_w = np.array([d['dur_s'] for d in drift])
_ve = float(np.sum([d['ve'] * d['dur_s'] for d in drift]) / _w.sum())
_vn = float(np.sum([d['vn'] * d['dur_s'] for d in drift]) / _w.sum())
M['drift_mean'] = {'ve': round(_ve, 4), 'vn': round(_vn, 4),
                   'mag': round(float(np.hypot(_ve, _vn)), 4),
                   'dir_deg': round(float((np.degrees(np.arctan2(_ve, _vn)) + 360) % 360), 0),
                   'n_windows': len(drift), 'total_s': round(float(_w.sum()), 0)}

# thrust vs bearing over the 12 legs (mid-leg averages)
dl = pd.DataFrame([l for l in legs])
th_r = np.radians(dl.brg.values)
X = np.column_stack([np.ones(len(dl)), np.sin(th_r), np.cos(th_r)])


def fit(y):
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ c
    return dict(c0=round(float(c[0]), 3), c_sin=round(float(c[1]), 3), c_cos=round(float(c[2]), 3),
                mag=round(float(np.hypot(c[1], c[2])), 3),
                dir_deg=round(float((np.degrees(np.arctan2(c[1], c[2])) + 360) % 360), 0),
                r2=round(float(1 - res.var() / y.var()), 2), res_sd=round(float(res.std()), 4))


M['current'] = {
    'thrust_vs_bearing': fit(dl.thr_c.values),
    'speederr_vs_bearing': fit((dl.act_c - dl.tar_c).values),
    'cog_deadband_note': 'thrust: +1 % heading east, -1 % heading west at equal commanded speed',
    'thr_mean_pct': round(float(dl.thr_c.mean()), 2),
    'implied_current_ms': round(float(0.5 * abs(fit(dl.thr_c.values)['c_sin']) / dl.thr_c.mean() * dl.act_c.mean()), 4),
}

with open('metrics_4wp.json', 'w') as f:
    json.dump(M, f, indent=2)
print(json.dumps({k: v for k, v in M['run'].items()}, indent=1))
print('\nlegs:'); print(dl[['run', 'leg', 'dur', 'brg', 'cte_rms_w', 'cte_max_w', 'h_mean_c', 'err_c', 'tar_c', 'act_c', 'thr_c']].to_string(index=False))
print('\ndrift:'); print(pd.DataFrame(drift).to_string(index=False)); print('mean:', M['drift_mean'])
print('\ncurrent fit:', json.dumps(M['current'], indent=1))

# =================== figures ===================
lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()


def enu(df):
    return ((df.Lng - lon0) * 111320 * np.cos(np.radians(lat0)), (df.Lat - lat0) * 111320)


fig, ax = plt.subplots(figsize=(7.8, 5.6))
for rn, T, col, lw in (('B', REP['B'], 'tab:gray', 1.0), ('C', REP['C'], 'tab:olive', 1.0)):
    s = pos[(pos.t >= T[0]) & (pos.t <= T[-1])]
    ax.plot(*enu(s), lw=lw, alpha=.7, color=col, label=f'repeat {rn} (session context)')
ax.plot(*enu(mis), lw=2.2, color='tab:blue', label='run A — 4-WP AUTO')
for tt, lab in ((T_AUTO, 'AUTO'), (T_WP1, 'WP1'), (T_WP2, 'WP2'), (T_WP3, 'WP3'), (T_WP4, 'WP4')):
    row = pos.iloc[[(pos.t - tt).abs().argmin()]]
    ex, ny = enu(row)
    ax.plot(ex.iloc[0], ny.iloc[0], 'o', ms=7, color='tab:blue')
    ax.annotate(lab, (ex.iloc[0], ny.iloc[0]), textcoords='offset points', xytext=(6, 6), fontsize=8)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_title('26 Dec 2026 16:37 — four-waypoint mission (ENU)'); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(F + '4wp_1_trajectory.png', dpi=140); plt.close()

fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
axes[0].plot(n.t, n.WpDist, color='tab:blue'); axes[0].set_ylabel('WpDist [m]')
axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS 3 m'); axes[0].legend(fontsize=8)
axes[0].set_title('Distance to the active waypoint')
axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
axes[1].set_ylabel('Cross-track [m]'); axes[1].set_xlabel('t [s]  (boot-relative)')
for tt in (T_WP1, T_WP2, T_WP3):
    axes[0].axvline(tt, c='tab:green', ls=':', lw=1)
    axes[1].axvline(tt, c='tab:green', ls=':', lw=1)
plt.tight_layout(); plt.savefig(F + '4wp_2_cte.png', dpi=140); plt.close()

fig, axes = plt.subplots(3, 1, figsize=(11, 8.2), sharex=True)
axes[0].plot(n.t, n.brg_deg, color='tab:orange', lw=1.2, label='LOS bearing to WP (NTUN.WpBrg)')
axes[0].plot(a.t, a.Yaw, color='tab:blue', lw=.9, label='reported heading (ATT.Yaw)')
axes[0].plot(mc.t, mc.GCrs, color='tab:green', lw=1.0, alpha=.8, label='GNSS course (GPS.GCrs)')
axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8); axes[0].set_title('Heading: reported vs GNSS course (anomaly C1)')
axes[1].plot(g.t, g.Spd, color='tab:green', lw=.9, label='GPS speed (Doppler)')
axes[1].plot(th.t, th.DesSpeed, color='tab:red', lw=1.0, ls='--', label='commanded')
axes[1].plot(th.t, th.Speed, color='tab:blue', lw=.8, alpha=.7, label='EKF speed')
axes[1].set_ylabel('m/s'); axes[1].legend(fontsize=8)
axes[2].plot(mc.t, mc.err, color='tab:red', lw=.8)
axes[2].axhline(0, c='k', lw=.7, ls=':')
axes[2].axhline(20, c='gray', lw=.7, ls='--'); axes[2].axhline(-20, c='gray', lw=.7, ls='--')
axes[2].set_ylabel('Yaw - course [deg]'); axes[2].set_xlabel('t [s]')
plt.tight_layout(); plt.savefig(F + '4wp_3_heading_speed.png', dpi=140); plt.close()

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
axes[0].plot(r.t, r.C1, lw=.9, label='C1 ThrottleRight (73)')
axes[0].plot(r.t, r.C3, lw=.9, label='C3 ThrottleLeft (74, reversed)')
axes[0].axhline(1500, c='k', lw=.7, ls=':'); axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8)
axes[0].set_title('Thruster PWM and differential')
axes[1].plot(r.t, r.C1 - r.C3, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.7, ls=':')
axes[1].set_ylabel('C1 - C3 [us]'); axes[1].set_xlabel('t [s]')
plt.tight_layout(); plt.savefig(F + '4wp_4_pwm.png', dpi=140); plt.close()

fig, axes = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True)
axes[0].plot(b.t, b.Volt, color='tab:red'); axes[0].set_ylabel('Pack [V]')
axes[0].set_title(f'Power and GNSS — {M["run"]["energy_wh"]} Wh (lower bound), {M["run"]["sats_mean"]} sats avg')
axes[1].plot(b.t, b.Curr, color='tab:orange'); axes[1].set_ylabel('Current [A]')
axes[2].plot(g.t, g.NSats, color='tab:blue'); axes[2].set_ylabel('Sats')
ax2 = axes[2].twinx(); ax2.plot(g.t, g.HDop, color='tab:gray', lw=.8); ax2.set_ylabel('HDOP')
axes[2].set_xlabel('t [s]')
plt.tight_layout(); plt.savefig(F + '4wp_5_power_gnss.png', dpi=140); plt.close()

# current: thrust vs bearing + drift vectors
fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8))
ax = axes[0]
sc = ax.scatter(dl.brg, dl.thr_c, c=dl.act_c, cmap='viridis', s=70, edgecolor='k', lw=.4)
for _, l in dl.iterrows():
    ax.annotate(f'{l.run}{l.leg}', (l.brg, l.thr_c), textcoords='offset points', xytext=(5, 4), fontsize=7)
bb = np.linspace(0, 360, 181)
cf = M['current']['thrust_vs_bearing']
ax.plot(bb, cf['c0'] + cf['c_sin'] * np.sin(np.radians(bb)) + cf['c_cos'] * np.cos(np.radians(bb)),
        color='tab:red', lw=1.4, label=f"fit: {cf['c_sin']:+.2f} sin, R²={cf['r2']}")
ax.set_xlabel('leg bearing [deg]'); ax.set_ylabel('mean throttle out [%]')
ax.set_title('Thrust required vs heading (mid-leg, 12 legs)'); ax.legend(fontsize=8); ax.grid(alpha=.3)
plt.colorbar(sc, ax=ax, label='achieved speed [m/s]')

ax = axes[1]
for d in drift:
    ax.annotate('', xy=(d['ve'] * 1000, d['vn'] * 1000), xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color='tab:blue', lw=1.2, alpha=.8))
    ax.annotate(f"{d['window']}\n{d['mag']:.3f} m/s", (d['ve'] * 1000, d['vn'] * 1000),
                textcoords='offset points', xytext=(6, 4), fontsize=7)
ax.axhline(0, c='k', lw=.7); ax.axvline(0, c='k', lw=.7)
ax.set_xlabel('drift east [mm/s]'); ax.set_ylabel('drift north [mm/s]')
ax.set_title('Free-drift displacement per quiet window'); ax.grid(alpha=.3); ax.set_aspect('equal')
plt.tight_layout(); plt.savefig(F + '4wp_6_current.png', dpi=140); plt.close()

print('figures written: 4wp_1..4wp_6')
