"""Metrics + figures for the 23 Dec 2026 16:54 three-waypoint run (session block #5).

Run window read from MSG: arm 16:54:24.5 -> Mission Complete 16:58:14.9
AUTO 16:54:44.5 -> WP1 16:55:53.4 -> WP2 16:56:45.9 -> WP3/Mission Complete 16:58:14.9
Writes analysis/metrics_3wp.json and figures/3wp_*.png
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

D = 'cache_23dec/'
F = '../figures/'

T_ARM, T_AUTO = 2704.780, 2724.820
T_WP1, T_WP2, T_WP3 = 2793.660, 2846.260, 2935.200
RUN0, RUN1 = T_ARM, T_WP3
MOT0, MOT1 = T_AUTO, T_WP3


def utc(t):
    return (pd.Timestamp('2026-12-23') + pd.to_timedelta(1.000023 * t + 58159.627, unit='s'))


def load(n):
    return pd.read_csv(D + n + '.csv')


pos, gps, att = load('POS'), load('GPS'), load('ATT')
ntun, bat, rcou = load('NTUN'), load('BAT'), load('RCOU')
thr, vibe = load('THR'), load('VIBE')

run = pos[(pos.t >= RUN0) & (pos.t <= RUN1)]
mis = pos[(pos.t >= MOT0) & (pos.t <= MOT1)]
path = float(np.sum(np.hypot(np.diff(run.Lat * 111320), np.diff(run.Lng * 111320 * np.cos(np.radians(41.5047))))))
disp = float(np.hypot(mis.Lat.iloc[-1] - mis.Lat.iloc[0],
                      (mis.Lng.iloc[-1] - mis.Lng.iloc[0]) * np.cos(np.radians(41.5047))) * 111320)
g = gps[(gps.t >= MOT0) & (gps.t <= MOT1)]
n = ntun[(ntun.t >= MOT0) & (ntun.t <= MOT1)].copy()
a = att[(att.t >= MOT0) & (att.t <= MOT1)].copy()
th = thr[(thr.t >= MOT0) & (thr.t <= MOT1)]
r = rcou[(rcou.t >= MOT0) & (rcou.t <= MOT1)]
b = bat[(bat.t >= MOT0) & (bat.t <= MOT1)]

# heading error: LOS bearing - actual heading, wrapped to +-180
n['yaw_deg'] = n.Yaw / 100.0
n['brg_deg'] = n.WpBrg          # NTUN.WpBrg is in DEGREES in this build; NTUN.Yaw is centi-deg
n['h_err'] = ((n.yaw_deg - n.brg_deg + 180) % 360) - 180

yaw = np.unwrap(np.radians(a.Yaw.to_numpy()))
yaw_rate = np.degrees(np.gradient(yaw, a.t.to_numpy()))

M = {
    'run': {
        'start': str(utc(RUN0)), 'end': str(utc(RUN1)),
        'armed_s': round(RUN1 - RUN0, 1), 'mission_s': round(MOT1 - MOT0, 1),
        'arm_to_auto_s': round(MOT0 - RUN0, 1),
        'wp1': str(utc(T_WP1)), 'wp2': str(utc(T_WP2)), 'wp3': str(utc(T_WP3)),
        'leg12_s': round(T_WP2 - T_WP1, 1), 'leg23_s': round(T_WP3 - T_WP2, 1),
        'leg01_s': round(T_WP1 - MOT0, 1),
        'path_m': round(path, 2), 'displacement_m': round(disp, 2),
        'path_disp_ratio': round(path / disp, 3),
        'spd_mean': round(float(g.Spd.mean()), 3), 'spd_max': round(float(g.Spd.max()), 3),
        'spd_p95': round(float(g.Spd.quantile(.95)), 3),
        'cmd_spd_mean': round(float(th.DesSpeed.mean()), 3),
        'ekf_spd_mean': round(float(th.Speed.mean()), 3), 'ekf_spd_max': round(float(th.Speed.max()), 3),
        'cte_mean': round(float(n.XTrack.mean()), 3),
        'cte_absmean': round(float(n.XTrack.abs().mean()), 3),
        'cte_rms': round(float(np.sqrt((n.XTrack ** 2).mean())), 3),
        'cte_max': round(float(n.XTrack.abs().max()), 3),
        'herr_absmean': None, 'herr_rms': None, 'herr_max': None, 'herr_cruise_mean': None,
        'yawrate_rms': round(float(np.sqrt((yaw_rate ** 2).mean())), 2),
        'yawrate_max': round(float(np.abs(yaw_rate).max()), 2),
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
    }
}
LEGS = {'leg0 AUTO->WP1': (MOT0, T_WP1), 'leg1 WP1->WP2': (T_WP1, T_WP2),
        'leg2 WP2->WP3': (T_WP2, T_WP3)}
legs = {}
for k, (t0, t1) in LEGS.items():
    s_ = n[(n.t >= t0) & (n.t <= t1) & (n.WpDist > 2.0)]
    e_ = s_.h_err
    legs[k] = {'n': int(len(s_)),
               'h_err_mean': round(float(e_.mean()), 1), 'h_err_rms': round(float(np.sqrt((e_ ** 2).mean())), 1),
               'h_err_max': round(float(e_.abs().max()), 1),
               'cte_rms': round(float(np.sqrt((s_.XTrack ** 2).mean())), 3),
               'cte_max': round(float(s_.XTrack.abs().max()), 3),
               'brg_med': round(float(s_.brg_deg.median()), 1),
               'yaw_med': round(float(s_.yaw_deg.median()), 1)}
M['legs'] = legs

with open('metrics_3wp.json', 'w') as f:
    json.dump(M, f, indent=2)
print(json.dumps(M['run'], indent=1))

# ---------------- figures ----------------
lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()
def enu(df):
    return ((df.Lng - lon0) * 111320 * np.cos(np.radians(lat0)), (df.Lat - lat0) * 111320)

fig, ax = plt.subplots(figsize=(7.5, 5.2))
s = pos[(pos.t >= MOT0 - 60) & (pos.t <= MOT1 + 30)]
ax.plot(*enu(s), lw=1.0, color='tab:gray', alpha=.6, label='session context')
ax.plot(*enu(mis), lw=2.2, color='tab:blue', label='AUTO 3-WP run')
for tt, lab in ((T_AUTO, 'AUTO'), (T_WP1, 'WP1'), (T_WP2, 'WP2'), (T_WP3, 'WP3')):
    row = pos.iloc[[(pos.t - tt).abs().argmin()]]
    ex, ny = enu(row)
    ax.plot(ex.iloc[0], ny.iloc[0], 'o', ms=7)
    ax.annotate(lab, (ex.iloc[0], ny.iloc[0]), textcoords='offset points', xytext=(6, 6), fontsize=8)
ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_title('23 Dec 2026 16:54 — three-waypoint mission (ENU)'); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(F + '3wp_1_trajectory.png', dpi=140); plt.close()

fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
axes[0].plot(n.t, n.WpDist, color='tab:blue'); axes[0].set_ylabel('WpDist [m]')
axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS 3 m'); axes[0].legend(fontsize=8)
axes[0].set_title('Distance to the active waypoint')
axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
axes[1].set_ylabel('Cross-track [m]'); axes[1].set_xlabel('t [s]  (boot-relative)')
for tt in (T_WP1, T_WP2): axes[0].axvline(tt, c='tab:green', ls=':', lw=1)
for tt in (T_WP1, T_WP2): axes[1].axvline(tt, c='tab:green', ls=':', lw=1)
plt.tight_layout(); plt.savefig(F + '3wp_2_cte.png', dpi=140); plt.close()

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
axes[0].plot(n.t, n.brg_deg, color='tab:orange', lw=1.2, label='LOS bearing (WpBrg)')
axes[0].plot(a.t, a.Yaw, color='tab:blue', lw=.9, label='heading (ATT.Yaw)')
axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8); axes[0].set_title('Heading vs line-of-sight bearing')
axes[1].plot(g.t, g.Spd, color='tab:green', lw=.9, label='GPS speed (Doppler)')
axes[1].plot(th.t, th.DesSpeed, color='tab:red', lw=1.0, ls='--', label='commanded')
axes[1].set_ylabel('m/s'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8)
plt.tight_layout(); plt.savefig(F + '3wp_3_heading_speed.png', dpi=140); plt.close()

fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
axes[0].plot(r.t, r.C1, lw=.9, label='C1 ThrottleRight (73)')
axes[0].plot(r.t, r.C3, lw=.9, label='C3 ThrottleLeft (74, reversed)')
axes[0].axhline(1500, c='k', lw=.7, ls=':'); axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8)
axes[0].set_title('Thruster PWM and differential')
axes[1].plot(r.t, r.C1 - r.C3, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.7, ls=':')
axes[1].set_ylabel('C1 - C3 [us]'); axes[1].set_xlabel('t [s]')
plt.tight_layout(); plt.savefig(F + '3wp_4_pwm.png', dpi=140); plt.close()

fig, axes = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True)
axes[0].plot(b.t, b.Volt, color='tab:red'); axes[0].set_ylabel('Pack [V]')
axes[0].set_title(f'Power and GNSS — {M["run"]["energy_wh"]} Wh, {M["run"]["sats_mean"]} sats avg')
axes[1].plot(b.t, b.Curr, color='tab:orange'); axes[1].set_ylabel('Current [A]')
axes[2].plot(g.t, g.NSats, color='tab:blue'); axes[2].set_ylabel('Sats')
ax2 = axes[2].twinx(); ax2.plot(g.t, g.HDop, color='tab:gray', lw=.8); ax2.set_ylabel('HDOP')
axes[2].set_xlabel('t [s]')
plt.tight_layout(); plt.savefig(F + '3wp_5_power_gnss.png', dpi=140); plt.close()

print('figures written: 3wp_1..3wp_5')
