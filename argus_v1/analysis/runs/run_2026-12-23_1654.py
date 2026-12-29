"""2026-12-23_1654 — 23 Dec 2026, 16:54 — three-waypoint mission.

Computation lives in `usvlib.py`; this module is only what is specific to this
flight: its timeline (arm/AUTO/waypoint instants from the MSG transcript), its
plan, the keys its report quotes, and its figures. Figures go to
`figures/2026-12-23_1654/` because `_save` is bound to RUN_ID.

    uv run python analysis/metrics.py --run 2026-12-23_1654
"""
from functools import partial

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import usvlib as U
from plotutil import save_fig

RUN_ID = '2026-12-23_1654'
_save = partial(save_fig, run_id=RUN_ID)

def run():
    s = U.session('2026-12-23')
    pos, gps, att = U.load(s, 'POS'), U.load(s, 'GPS'), U.load(s, 'ATT')
    ntun, bat, rcou = U.load(s, 'NTUN'), U.load(s, 'BAT'), U.load(s, 'RCOU')
    thr, vibe = U.load(s, 'THR'), U.load(s, 'VIBE')
    ntun = U.add_nav(ntun)

    T_ARM, T_AUTO = 2704.780, 2724.820
    T_WP1, T_WP2, T_WP3 = 2793.660, 2846.260, 2935.200
    RUN0, RUN1 = T_ARM, T_WP3
    MOT0, MOT1 = T_AUTO, T_WP3

    run = U.win(pos, RUN0, RUN1)
    mis = U.win(pos, MOT0, MOT1)
    g = U.win(gps, MOT0, MOT1)
    n = U.win(ntun, MOT0, MOT1)
    a = U.win(att, MOT0, MOT1)
    th = U.win(thr, MOT0, MOT1)
    r = U.win(rcou, MOT0, MOT1)
    b = U.win(bat, MOT0, MOT1)

    path = U.path_len(run, s['lat'])
    disp = float(np.hypot(mis.Lat.iloc[-1] - mis.Lat.iloc[0],
                          (mis.Lng.iloc[-1] - mis.Lng.iloc[0]) * np.cos(np.radians(s['lat']))) * U.M_PER_DEG)
    yr_rms, yr_max = U.yaw_rate(a)

    M = {'run': {
        'start': str(U.utc(s, RUN0)), 'end': str(U.utc(s, RUN1)),
        'armed_s': round(RUN1 - RUN0, 1), 'mission_s': round(MOT1 - MOT0, 1),
        'arm_to_auto_s': round(MOT0 - RUN0, 1),
        'wp1': str(U.utc(s, T_WP1)), 'wp2': str(U.utc(s, T_WP2)), 'wp3': str(U.utc(s, T_WP3)),
        'leg12_s': round(T_WP2 - T_WP1, 1), 'leg23_s': round(T_WP3 - T_WP2, 1),
        'leg01_s': round(T_WP1 - MOT0, 1),
        'path_m': round(path, 2), 'displacement_m': round(disp, 2),
        'path_disp_ratio': round(path / disp, 3),
        **U.speed_block(g, th),
        **U.cte_block(n),
        'herr_absmean': None, 'herr_rms': None, 'herr_max': None, 'herr_cruise_mean': None,
        'yawrate_rms': yr_rms, 'yawrate_max': yr_max,
        'thr_out_min': round(float(th.ThrOut.min()), 1), 'thr_out_max': round(float(th.ThrOut.max()), 1),
        **U.pwm_block(r),
        'authority_pct': U.authority_pct(r),
        **U.battery_block(b),
        **U.gnss_block(g),
        **U.vibe_block(vibe, MOT0, MOT1),
    }}

    LEGS = {'leg0 AUTO->WP1': (MOT0, T_WP1), 'leg1 WP1->WP2': (T_WP1, T_WP2),
            'leg2 WP2->WP3': (T_WP2, T_WP3)}
    legs = {}
    for k, (t0, t1) in LEGS.items():
        d = U.win(n, t0, t1)
        s_ = d[d.WpDist > 2.0]
        e_ = s_.h_err
        legs[k] = {'n': int(len(s_)),
                   'h_err_mean': round(float(e_.mean()), 1),
                   'h_err_rms': round(float(np.sqrt((e_ ** 2).mean())), 1),
                   'h_err_max': round(float(e_.abs().max()), 1),
                   'cte_rms': round(float(np.sqrt((s_.XTrack ** 2).mean())), 3),
                   'cte_max': round(float(s_.XTrack.abs().max()), 3),
                   'brg_med': round(float(s_.brg_deg.median()), 1),
                   'yaw_med': round(float(s_.yaw_deg.median()), 1)}
    M['legs'] = legs

    # ---------------------------------------------------------------- figures
    lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()
    enu = lambda df: U.enu(df, lat0, lon0)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    ctx = U.win(pos, MOT0 - 60, MOT1 + 30)
    ax.plot(*enu(ctx), lw=1.0, color='tab:gray', alpha=.6, label='session context')
    ax.plot(*enu(mis), lw=2.2, color='tab:blue', label='AUTO 3-WP run')
    for tt, lab in ((T_AUTO, 'AUTO'), (T_WP1, 'WP1'), (T_WP2, 'WP2'), (T_WP3, 'WP3')):
        row = pos.iloc[[(pos.t - tt).abs().argmin()]]
        ex, ny = enu(row)
        ax.plot(ex.iloc[0], ny.iloc[0], 'o', ms=7)
        ax.annotate(lab, (ex.iloc[0], ny.iloc[0]), textcoords='offset points', xytext=(6, 6), fontsize=8)
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title('23 Dec 2026 16:54 — three-waypoint mission (ENU)'); ax.legend(fontsize=8)
    _save(fig, '1_trajectory.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
    axes[0].plot(n.t, n.WpDist, color='tab:blue'); axes[0].set_ylabel('WpDist [m]')
    axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS 3 m'); axes[0].legend(fontsize=8)
    axes[0].set_title('Distance to the active waypoint')
    axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
    axes[1].set_ylabel('Cross-track [m]'); axes[1].set_xlabel('t [s]  (boot-relative)')
    for tt in (T_WP1, T_WP2):
        axes[0].axvline(tt, c='tab:green', ls=':', lw=1)
        axes[1].axvline(tt, c='tab:green', ls=':', lw=1)
    _save(fig, '2_cte.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    axes[0].plot(n.t, n.brg_deg, color='tab:orange', lw=1.2, label='LOS bearing (WpBrg)')
    axes[0].plot(a.t, a.Yaw, color='tab:blue', lw=.9, label='heading (ATT.Yaw)')
    axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8); axes[0].set_title('Heading vs line-of-sight bearing')
    axes[1].plot(g.t, g.Spd, color='tab:green', lw=.9, label='GPS speed (Doppler)')
    axes[1].plot(th.t, th.DesSpeed, color='tab:red', lw=1.0, ls='--', label='commanded')
    axes[1].set_ylabel('m/s'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8)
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
    axes[0].set_title(f'Power and GNSS — {M["run"]["energy_wh"]} Wh, {M["run"]["sats_mean"]} sats avg')
    axes[1].plot(b.t, b.Curr, color='tab:orange'); axes[1].set_ylabel('Current [A]')
    axes[2].plot(g.t, g.NSats, color='tab:blue'); axes[2].set_ylabel('Sats')
    ax2 = axes[2].twinx(); ax2.plot(g.t, g.HDop, color='tab:gray', lw=.8); ax2.set_ylabel('HDOP')
    axes[2].set_xlabel('t [s]')
    _save(fig, '5_power_gnss.png')

    return M
