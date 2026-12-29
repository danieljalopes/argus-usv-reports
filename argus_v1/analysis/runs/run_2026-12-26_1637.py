"""2026-12-26_1637 — 26 Dec 2026, 16:37 — four-waypoint mission.

Computation lives in `usvlib.py`; this module is only what is specific to this
flight: its timeline (arm/AUTO/waypoint instants from the MSG transcript), its
plan, the keys its report quotes, and its figures. Figures go to
`figures/2026-12-26_1637/` because `_save` is bound to RUN_ID.

    uv run python analysis/metrics.py --run 2026-12-26_1637
"""
from functools import partial

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import usvlib as U
from plotutil import save_fig

RUN_ID = '2026-12-26_1637'
_save = partial(save_fig, run_id=RUN_ID)

def run():
    s = U.session('2026-12-26')
    pos, gps, att = U.load(s, 'POS'), U.load(s, 'GPS'), U.load(s, 'ATT')
    ntun, bat, rcou = U.load(s, 'NTUN'), U.load(s, 'BAT'), U.load(s, 'RCOU')
    thr, vibe = U.load(s, 'THR'), U.load(s, 'VIBE')
    ntun = U.add_nav(ntun)

    T_ARM, T_AUTO = 667.0, 667.8
    T_WP1, T_WP2, T_WP3, T_WP4 = 744.1, 830.8, 909.6, 1007.6
    RUN0, RUN1 = T_ARM, T_WP4
    MOT0, MOT1 = T_AUTO, T_WP4
    REP = {'B': (2172.0, 2318.2, 2384.7, 2430.1, 2490.6),
           'C': (2930.7, 2988.4, 3031.8, 3082.7, 3129.3)}

    run = U.win(pos, RUN0, RUN1)
    mis = U.win(pos, MOT0, MOT1)
    g = U.win(gps, MOT0, MOT1)
    n = U.win(ntun, MOT0, MOT1)
    a = U.win(att, MOT0, MOT1)
    th = U.win(thr, MOT0, MOT1)
    r = U.win(rcou, MOT0, MOT1)
    b = U.win(bat, MOT0, MOT1)

    mc_all = U.course_match(att, gps)
    mc = U.win(mc_all, MOT0, MOT1)
    yr_rms, yr_max = U.yaw_rate(a)

    M = {'run': {
        'start': str(U.utc(s, RUN0)), 'end': str(U.utc(s, RUN1)),
        'armed_s': round(RUN1 - RUN0, 1), 'mission_s': round(MOT1 - MOT0, 1),
        'arm_to_auto_s': round(MOT0 - RUN0, 1),
        'wp1': str(U.utc(s, T_WP1)), 'wp2': str(U.utc(s, T_WP2)),
        'wp3': str(U.utc(s, T_WP3)), 'wp4': str(U.utc(s, T_WP4)),
        'leg_s': [round(T_WP1 - MOT0, 1), round(T_WP2 - T_WP1, 1),
                  round(T_WP3 - T_WP2, 1), round(T_WP4 - T_WP3, 1)],
        'path_m': round(U.path_len(run, s['lat']), 2),
        'mission_path_m': round(U.path_len(mis, s['lat']), 2),
        'planned_legs_m': [13.57, 15.10, 12.19, 14.52], 'planned_total_m': 55.38,
        **U.speed_block(g, th),
        **U.cte_block(n),
        'yawrate_rms': yr_rms, 'yawrate_max': yr_max,
        **U.yaw_course_block(mc),
        'thr_out_min': round(float(th.ThrOut.min()), 1), 'thr_out_max': round(float(th.ThrOut.max()), 1),
        **U.pwm_block(r),
        'authority_pct': U.authority_pct(r),
        **U.battery_block(b),
        **U.gnss_block(g),
        **U.vibe_block(vibe, MOT0, MOT1),
        **U.attitude_block(att, MOT0, MOT1, stat='sd'),
    }}

    rows = U.legs_table(ntun, thr, rcou, mc_all, gps,
                        dict(A=(MOT0, T_WP1, T_WP2, T_WP3, T_WP4), **REP),
                        s['lat'], names=True)
    for row in rows:                       # this report never quotes the cruise mean
        row.pop('cte_mean_c', None)
    M['legs'] = rows
    dl = pd.DataFrame(rows)

    DRIFT = [(310, 360, 'pre-session'), (421, 592, 'pre-session'), (1920, 2100, 'inter-mission'),
             (2862, 2900, 'pre-run C'), (3380, 3420, 'post-run C')]
    drift, dmean = U.drift_windows(pos, rcou, DRIFT, s['lat'])
    M['drift'] = [{'window': d['window'], 't0': str(U.utc(s, w[0])),
                   **{k: v for k, v in d.items() if k != 'window'}}
                  for d, w in zip(drift, U.kept_windows(DRIFT, pos))]
    M['drift_mean'] = dmean

    cf = U.harmonic_fit(dl, dl.thr_c.values)
    se = U.harmonic_fit(dl, (dl.act_c - dl.tar_c).values)
    M['current'] = {
        'thrust_vs_bearing': cf,
        'speederr_vs_bearing': se,
        'cog_deadband_note': 'thrust: +1 % heading east, -1 % heading west at equal commanded speed',
        'thr_mean_pct': round(float(dl.thr_c.mean()), 2),
        'implied_current_ms': round(float(0.5 * abs(cf['c_sin']) / dl.thr_c.mean() * dl.act_c.mean()), 4),
    }

    # ---------------------------------------------------------------- figures
    lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()
    enu = lambda df: U.enu(df, lat0, lon0)

    fig, ax = plt.subplots(figsize=(7.8, 5.6))
    for rn, T, col in (('B', REP['B'], 'tab:gray'), ('C', REP['C'], 'tab:olive')):
        s_ = U.win(pos, T[0], T[-1])
        ax.plot(*enu(s_), lw=1.0, alpha=.7, color=col, label=f'repeat {rn} (session context)')
    ax.plot(*enu(mis), lw=2.2, color='tab:blue', label='run A — 4-WP AUTO')
    for tt, lab in ((T_AUTO, 'AUTO'), (T_WP1, 'WP1'), (T_WP2, 'WP2'), (T_WP3, 'WP3'), (T_WP4, 'WP4')):
        row = pos.iloc[[(pos.t - tt).abs().argmin()]]
        ex, ny = enu(row)
        ax.plot(ex.iloc[0], ny.iloc[0], 'o', ms=7, color='tab:blue')
        ax.annotate(lab, (ex.iloc[0], ny.iloc[0]), textcoords='offset points', xytext=(6, 6), fontsize=8)
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title('26 Dec 2026 16:37 — four-waypoint mission (ENU)'); ax.legend(fontsize=8)
    _save(fig, '1_trajectory.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
    axes[0].plot(n.t, n.WpDist, color='tab:blue'); axes[0].set_ylabel('WpDist [m]')
    axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS 3 m'); axes[0].legend(fontsize=8)
    axes[0].set_title('Distance to the active waypoint')
    axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
    axes[1].set_ylabel('Cross-track [m]'); axes[1].set_xlabel('t [s]  (boot-relative)')
    for tt in (T_WP1, T_WP2, T_WP3):
        axes[0].axvline(tt, c='tab:green', ls=':', lw=1)
        axes[1].axvline(tt, c='tab:green', ls=':', lw=1)
    _save(fig, '2_cte.png')

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.2), sharex=True)
    axes[0].plot(n.t, n.brg_deg, color='tab:orange', lw=1.2, label='LOS bearing to WP (NTUN.WpBrg)')
    axes[0].plot(a.t, a.Yaw, color='tab:blue', lw=.9, label='reported heading (ATT.Yaw)')
    axes[0].plot(mc.t, mc.GCrs, color='tab:green', lw=1.0, alpha=.8, label='GNSS course (GPS.GCrs)')
    axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8)
    axes[0].set_title('Heading: reported vs GNSS course (anomaly C1)')
    axes[1].plot(g.t, g.Spd, color='tab:green', lw=.9, label='GPS speed (Doppler)')
    axes[1].plot(th.t, th.DesSpeed, color='tab:red', lw=1.0, ls='--', label='commanded')
    axes[1].plot(th.t, th.Speed, color='tab:blue', lw=.8, alpha=.7, label='EKF speed')
    axes[1].set_ylabel('m/s'); axes[1].legend(fontsize=8)
    axes[2].plot(mc.t, mc.err, color='tab:red', lw=.8)
    axes[2].axhline(0, c='k', lw=.7, ls=':')
    axes[2].axhline(20, c='gray', lw=.7, ls='--'); axes[2].axhline(-20, c='gray', lw=.7, ls='--')
    axes[2].set_ylabel('Yaw - course [deg]'); axes[2].set_xlabel('t [s]')
    _save(fig, '3_heading_speed.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    axes[0].plot(r.t, r.C1, lw=.9, label='C1 ThrottleRight (73)')
    axes[0].plot(r.t, r.C3, lw=.9, label='C3 ThrottleLeft (74, reversed)')
    axes[0].axhline(1500, c='k', lw=.7, ls=':'); axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8)
    axes[0].set_title('Thruster PWM and differential')
    axes[1].plot(r.t, r.C1 - r.C3, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.7, ls=':')
    axes[1].set_ylabel('C1 - C3 [us]'); axes[1].set_xlabel('t [s]')
    _save(fig, '4_pwm.png')

    fig, axes = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True)
    axes[0].plot(b.t, b.Volt, color='tab:red'); axes[0].set_ylabel('Pack [V]')
    axes[0].set_title(f'Power and GNSS — {M["run"]["energy_wh"]} Wh (lower bound), {M["run"]["sats_mean"]} sats avg')
    axes[1].plot(b.t, b.Curr, color='tab:orange'); axes[1].set_ylabel('Current [A]')
    axes[2].plot(g.t, g.NSats, color='tab:blue'); axes[2].set_ylabel('Sats')
    ax2 = axes[2].twinx(); ax2.plot(g.t, g.HDop, color='tab:gray', lw=.8); ax2.set_ylabel('HDOP')
    axes[2].set_xlabel('t [s]')
    _save(fig, '5_power_gnss.png')

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8))
    ax = axes[0]
    sc = ax.scatter(dl.brg, dl.thr_c, c=dl.act_c, cmap='viridis', s=70, edgecolor='k', lw=.4)
    for _, l in dl.iterrows():
        ax.annotate(f'{l.run}{l.leg}', (l.brg, l.thr_c), textcoords='offset points', xytext=(5, 4), fontsize=7)
    bb = np.linspace(0, 360, 181)
    ax.plot(bb, cf['c0'] + cf['c_sin'] * np.sin(np.radians(bb)) + cf['c_cos'] * np.cos(np.radians(bb)),
            color='tab:red', lw=1.4, label=f"fit: {cf['c_sin']:+.2f} sin, R²={cf['r2']}")
    ax.set_xlabel('leg bearing [deg]'); ax.set_ylabel('mean throttle out [%]')
    ax.set_title('Thrust required vs heading (mid-leg, 12 legs)'); ax.legend(fontsize=8); ax.grid(alpha=.3)
    plt.colorbar(sc, ax=ax, label='achieved speed [m/s]')
    ax = axes[1]
    for d in M['drift']:
        ax.annotate('', xy=(d['ve'] * 1000, d['vn'] * 1000), xytext=(0, 0),
                    arrowprops=dict(arrowstyle='-|>', color='tab:blue', lw=1.2, alpha=.8))
        ax.annotate(f"{d['window']}\n{d['mag']:.3f} m/s", (d['ve'] * 1000, d['vn'] * 1000),
                    textcoords='offset points', xytext=(6, 4), fontsize=7)
    ax.axhline(0, c='k', lw=.7); ax.axvline(0, c='k', lw=.7)
    ax.set_xlabel('drift east [mm/s]'); ax.set_ylabel('drift north [mm/s]')
    ax.set_title('Free-drift displacement per quiet window'); ax.grid(alpha=.3); ax.set_aspect('equal')
    _save(fig, '6_current.png')

    return M
