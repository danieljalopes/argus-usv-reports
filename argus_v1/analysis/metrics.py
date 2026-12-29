"""Every reported metric and figure, in one place.

    uv run python analysis/metrics.py --all
    uv run python analysis/metrics.py --run 2026-12-26_1637
    uv run python analysis/metrics.py --list

Replaces `05_run_metrics.py … 09_metrics_smartrtl.py`. Those five files carried
three to four verbatim copies of the same statistics blocks (cross-track, PWM
differential, battery, GNSS, vibration) and two different copies of the UTC
anchor; the copies had already drifted apart. The computation now lives in
`usvlib.py` and each run below is only *what is specific to that flight*: its
timeline, its plan, the keys its report quotes, and its figures.

JSON keeps the historical file names (`metrics_1650.json`, …) and the historical
key spellings, because the reports cite them. Outputs are byte-stable: running
this file twice gives the same JSON, and the same JSON as the 2026-12-29 commit.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import usvlib as U

FIG = U.FIG


def _r(x, n=3):
    return round(float(x), n)


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=140)
    plt.close(fig)


# ============================================================== 23 Dec 16:50 tryout
# One waypoint. The report quotes raw floats, not rounded ones, so this run keeps
# its own assembly; it is also the only run whose UTC anchor is *fitted at run time*
# instead of taken from usvlib.SESSIONS.
def run_1650():
    s = U.session('2026-12-23')
    plt.style.use('seaborn-v0_8-whitegrid')
    plt.rcParams.update({'figure.figsize': (11, 5), 'axes.titlesize': 12,
                         'axes.labelsize': 10, 'font.size': 9})

    gps0 = U.load(s, 'GPS')
    slope, off, sig = U.fit_timebase(s, gps=gps0)
    print(f'time base: UTC = 2026-12-23 00:00 + ({slope:.6f}*t + {off:.3f}) s '
          f'| fit residual std {sig:.1f} ms')

    def utc(t):
        return U.utc(s, t, slope=slope, off=off)

    def hms(t):
        return U.hms(s, t) if np.ndim(t) == 0 else [u.strftime('%H:%M:%S') for u in utc(t)]

    def loadt(n):
        d = U.load(s, n)
        d['utc'] = utc(d['t'])
        return d

    T_ARM = 2441.560      # 16:50:01.2 "Throttle armed"
    T_AUTO = 2455.100     # 16:50:14.7 "Mission: 1 WP"
    T_ARRIVE = 2532.320   # 16:51:31.9 "Reached waypoint #1" / Mission Complete
    T_DISARM = 2552.321   # 16:51:51.9
    RUN0, RUN1 = T_ARM, T_DISARM
    MOT0, MOT1 = T_AUTO, T_ARRIVE

    pos, gps, att = loadt('POS'), loadt('GPS'), loadt('ATT')
    ntun, thr = loadt('NTUN'), loadt('THR')
    rcou, bat, pids = loadt('RCOU'), loadt('BAT'), loadt('PIDS')
    vibe, mode, rcin = loadt('VIBE'), loadt('MODE'), loadt('RCIN')

    lat0, lon0 = pos.Lat.iloc[0], pos.Lng.iloc[0]
    pos['N'] = (pos.Lat - lat0) * U.M_PER_DEG
    pos['E'] = (pos.Lng - lon0) * U.M_PER_DEG * np.cos(np.radians(lat0))
    ntun = U.add_nav(ntun)

    ph = U.win
    W, X = {}, {}

    W['run_start'] = hms(RUN0)
    W['run_end'] = hms(RUN1)
    W['duration_s'] = RUN1 - RUN0
    W['transit_s'] = MOT1 - MOT0

    g = ph(gps, MOT0, MOT1)
    W['path_len_m'] = U.path_from_speed(g)
    W['gps_spd_mean'] = float(g.Spd.mean())
    W['gps_spd_max'] = float(g.Spd.max())
    W['gps_spd_p95'] = float(g.Spd.quantile(.95))

    p = ph(pos, MOT0, MOT1)
    W['disp_m'] = float(np.hypot(p.E.iloc[-1] - p.E.iloc[0], p.N.iloc[-1] - p.N.iloc[0]))

    n = ph(ntun, MOT0, MOT1)
    W['cte_mean'] = float(n.XTrack.mean())
    W['cte_abs_mean'] = float(n.XTrack.abs().mean())
    W['cte_rms'] = float(np.sqrt((n.XTrack ** 2).mean()))
    W['cte_max'] = float(n.XTrack.abs().max())
    W['wpdist_start'] = float(n.WpDist.iloc[0])
    W['wpdist_min'] = float(ph(ntun, RUN0, RUN1).WpDist.min())
    W['wpdist_end'] = float(ntun[ntun.t <= RUN1].WpDist.iloc[-1])

    ap = n[n.WpDist > 2.0]
    W['appr_hdg_abs_mean'] = float(ap.h_err.abs().mean())
    W['appr_hdg_rms'] = float(np.sqrt((ap.h_err ** 2).mean()))
    W['appr_hdg_max'] = float(ap.h_err.abs().max())
    W['appr_cte_rms'] = float(np.sqrt((ap.XTrack ** 2).mean()))
    W['appr_cte_abs_mean'] = float(ap.XTrack.abs().mean())
    W['all_hdg_rms'] = float(np.sqrt((n.h_err ** 2).mean()))
    W['all_hdg_max'] = float(n.h_err.abs().max())

    a = ph(att, MOT0, MOT1)
    rate = np.degrees(np.gradient(np.unwrap(np.radians(a.Yaw.to_numpy())), a.t.to_numpy()))
    W['yaw_rate_rms'] = float(np.sqrt((rate ** 2).mean()))
    W['yaw_rate_max'] = float(np.abs(rate).max())

    t_ = ph(thr, MOT0, MOT1)
    W['speed_cmd_mean'] = float(t_.DesSpeed.mean())
    W['speed_act_mean'] = float(t_.Speed.mean())
    W['speed_act_max'] = float(t_.Speed.max())
    W['throut_min'] = float(t_.ThrOut.min())
    W['throut_max'] = float(t_.ThrOut.max())
    W['throut_abs_mean'] = float(t_.ThrOut.abs().mean())

    r = ph(rcou, MOT0, MOT1)
    for ch in ('C1', 'C3'):
        W[f'pwm_{ch}_min'] = float(r[ch].min())
        W[f'pwm_{ch}_max'] = float(r[ch].max())
        W[f'pwm_{ch}_mean'] = float(r[ch].mean())
    W['pwm_diff_mean'] = float((r.C1 - r.C3).mean())
    W['pwm_diff_min'] = float((r.C1 - r.C3).min())
    W['pwm_diff_max'] = float((r.C1 - r.C3).max())
    W['pwm_authority_pct'] = float(100 * max(abs(r.C1 - 1500).max(), abs(r.C3 - 1500).max()) / 400)

    pc = ph(pids, MOT0, MOT1)
    W['pids_err_rms'] = float(np.sqrt((pc.Err ** 2).mean()))
    W['pids_err_max'] = float(pc.Err.abs().max())
    W['pids_I_mean'] = float(pc.I.mean())

    b = ph(bat, RUN0, RUN1)
    W['v_start'] = float(b.Volt.iloc[0])
    W['v_end'] = float(b.Volt.iloc[-1])
    W['v_min'] = float(b.Volt.min())
    W['i_mean'] = float(b.Curr.mean())
    W['i_max'] = float(b.Curr.max())
    W['energy_wh'] = float(b.EnrgTot.iloc[-1] - b.EnrgTot.iloc[0])
    W['charge_mah'] = float(b.CurrTot.iloc[-1] - b.CurrTot.iloc[0])
    W['rempct'] = float(b.RemPct.iloc[0])

    gg = ph(gps, RUN0, RUN1)
    W['sats_min'] = int(gg.NSats.min())
    W['sats_mean'] = float(gg.NSats.mean())
    W['sats_max'] = int(gg.NSats.max())
    W['hdop_min'] = float(gg.HDop.min())
    W['hdop_max'] = float(gg.HDop.max())
    W['hdop_mean'] = float(gg.HDop.mean())
    W['gps_status'] = sorted(set(gg.Status.astype(int)))

    vv = ph(vibe, MOT0, MOT1)
    W['vibe_max'] = float(vv[['VibeX', 'VibeY', 'VibeZ']].max().max())
    W['vibe_clip'] = int(vv.Clip.max())
    W['imu_temp'] = None

    rc = ph(rcin, RUN0, RUN1)
    W['rcin_c1'] = sorted(set(rc.C1.astype(int)))
    W['rcin_c3'] = sorted(set(rc.C3.astype(int)))

    # (a) free drift over every disarmed window: no coherent bearing -> the current
    # can only be bounded, not measured. (b) the steady-state segment of the run.
    UNARMED = [(252.7, 309.4), (1138.5, 1218.5), (2395.9, T_ARM),
               (2552.3, 2664.6), (2699.2, 2724.8)]
    drifts = []
    for a_, b_ in UNARMED:
        d = ph(pos, a_, b_)
        dE = d.E.iloc[-1] - d.E.iloc[0]
        dN = d.N.iloc[-1] - d.N.iloc[0]
        drifts.append({'window': f'{hms(a_)}–{hms(b_)}', 'dur_s': round(b_ - a_, 0),
                       'dist_m': round(float(np.hypot(dE, dN)), 2),
                       'speed': round(float(np.hypot(dE, dN) / (b_ - a_)), 4),
                       'bearing': round(float((np.degrees(np.arctan2(dE, dN)) + 360) % 360), 0)})
    X['drift_windows'] = drifts
    X['drift_speed_max'] = max(w['speed'] for w in drifts)
    X['run_bearing'] = float(n.WpBrg.iloc[0])

    ss = ph(ntun, 2496.0, 2527.0)
    her = ss.h_err
    X['ss_start'] = hms(2496.0)
    X['ss_end'] = hms(2527.0)
    X['ss_hdg_mean'] = float(her.mean())
    X['ss_hdg_min'] = float(her.min())
    X['ss_hdg_max'] = float(her.max())
    X['ss_cte_mean'] = float(ss.XTrack.mean())
    X['ss_cte_min'] = float(ss.XTrack.min())
    X['ss_cte_max'] = float(ss.XTrack.max())
    X['hdg_overshoot'] = float(a.Yaw.max() - n.WpBrg.iloc[0])
    X['hdg_peak'] = float(a.Yaw.max())
    X['speed_peak'] = float(t_.Speed.max())
    X['desspeed_peak'] = float(t_.DesSpeed.max())
    X['speed_overshoot_pct'] = float(100 * (t_.Speed.max() - t_.DesSpeed.max()) / t_.DesSpeed.max())
    X['roll_std'] = float(a.Roll.std())
    X['roll_max'] = float(a.Roll.abs().max())
    X['pitch_std'] = float(a.Pitch.std())
    X['pitch_max'] = float(a.Pitch.abs().max())
    X['t_to_3m'] = 2512.75 - T_AUTO
    X['t_3m_to_arrive'] = T_ARRIVE - 2512.75

    # the 3-WP block that follows in the same log (analysed in full by run_1654)
    M2 = (2724.770, 2935.150)
    m2n, m2t = ph(ntun, *M2), ph(thr, *M2)
    m2b, m2r, m2g = ph(bat, *M2), ph(rcou, *M2), ph(gps, *M2)
    X['m2_start'] = hms(M2[0])
    X['m2_end'] = hms(M2[1])
    X['m2_cte_rms'] = float(np.sqrt((m2n.XTrack ** 2).mean()))
    X['m2_cte_max'] = float(m2n.XTrack.abs().max())
    X['m2_speed_mean'] = float(m2t.Speed.mean())
    X['m2_speed_max'] = float(m2t.Speed.max())
    X['m2_desspeed_mean'] = float(m2t.DesSpeed.mean())
    X['m2_pwm_min'] = float(min(m2r.C1.min(), m2r.C3.min()))
    X['m2_pwm_max'] = float(max(m2r.C1.max(), m2r.C3.max()))
    X['m2_v_start'] = float(m2b.Volt.iloc[0])
    X['m2_v_end'] = float(m2b.Volt.iloc[-1])
    X['m2_energy_wh'] = float(m2b.EnrgTot.iloc[-1] - m2b.EnrgTot.iloc[0])
    X['m2_sats_mean'] = float(m2g.NSats.mean())
    X['m2_hdop_max'] = float(m2g.HDop.max())
    X['m2_path_len_m'] = U.path_from_speed(m2g)

    S = {}
    S['start'] = hms(gps.t.iloc[0])
    S['end'] = hms(gps.t.iloc[-1])
    S['dur_min'] = float((gps.t.iloc[-1] - gps.t.iloc[0]) / 60)
    S['path_len_m'] = U.path_from_speed(gps)
    S['energy_wh'] = float(bat.EnrgTot.iloc[-1] - bat.EnrgTot.iloc[0])
    S['v_start'] = float(bat.Volt.iloc[0])
    S['v_end'] = float(bat.Volt.iloc[-1])
    S['v_min'] = float(bat.Volt.min())
    S['i_mean'] = float(bat.Curr.mean())
    S['i_max'] = float(bat.Curr.max())
    S['i_max_utc'] = hms(bat.loc[bat.Curr.idxmax(), 't'])
    S['sats_min'] = int(gps.NSats.min())
    S['sats_mean'] = float(gps.NSats.mean())
    S['hdop_max'] = float(gps.HDop.max())
    S['spd_max'] = float(gps.Spd.max())
    S['spd_max_utc'] = hms(gps.loc[gps.Spd.idxmax(), 't'])

    BLOCKS = [('16:11:13', '16:25:15', 'MANUAL'), ('16:25:18', '16:28:33', 'MANUAL/HOLD'),
              ('16:33:02', '16:39:38', 'AUTO'), ('16:50:01', '16:51:52', 'AUTO (this run)'),
              ('16:53:44', '16:58:14', 'AUTO')]
    blocks = []
    for a_, b_, lbl in BLOCKS:
        ta = (U.utc_s(s, f'2026-12-23 {a_}') - off) / slope
        tb = (U.utc_s(s, f'2026-12-23 {b_}') - off) / slope
        gb = ph(gps, ta, tb)
        blocks.append({'window': f'{a_}–{b_}', 'mode': lbl, 'spd_max': round(float(gb.Spd.max()), 2),
                       'spd_p95': round(float(gb.Spd.quantile(.95)), 2)})
    S['blocks'] = blocks

    M = {'run': W, 'env': X, 'session': S}

    # ---------------------------------------------------------------- figures
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    ax = axes[0]
    sc = ax.scatter(pos.E, pos.N, c=pos.t, cmap='viridis', s=4, alpha=.85)
    ax.scatter(pos.E.iloc[0], pos.N.iloc[0], s=70, c='green', marker='o', zorder=5, label='first fix')
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]')
    ax.set_title('A. Whole session 16:08–17:02 (all 5 runs)'); ax.axis('equal'); ax.legend(fontsize=8)
    plt.colorbar(sc, ax=ax, label='t [s]')
    ax = axes[1]
    p1 = ph(pos, RUN0, RUN1)
    ax.plot(p1.E, p1.N, lw=1.3, color='tab:blue', label='executed')
    ax.scatter(p1.E.iloc[0], p1.N.iloc[0], s=70, c='green', marker='o', zorder=5, label='armed 16:50:01')
    ax.scatter(p1.E.iloc[-1], p1.N.iloc[-1], s=80, c='red', marker='X', zorder=5, label='disarmed 16:51:51')
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]')
    ax.set_title('B. 16:50 try-out (armed 16:50:01 → disarmed 16:51:51)')
    ax.legend(fontsize=8); ax.axis('equal')
    _save(fig, 'fig1_trajectory.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    n2 = ph(ntun, RUN0 - 25, RUN1 + 10)
    axes[0].plot(n2.t, n2.WpDist, color='tab:blue', label='distance to WP1 [m]')
    axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS = 3 m')
    axes[0].set_ylabel('WpDist [m]'); axes[0].set_title('Waypoint range (AUTO engaged 16:50:14)')
    axes[0].legend(fontsize=8, loc='upper right')
    axes[1].plot(n2.t, n2.XTrack, color='tab:purple', label='cross-track error [m]')
    axes[1].axhline(0, c='k', lw=.8, ls=':'); axes[1].set_ylabel('XTrack [m]'); axes[1].set_xlabel('t [s]')
    axes[1].legend(fontsize=8, loc='upper right')
    for ax in axes:
        ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
    _save(fig, 'fig2_xtrack.png')

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.4), sharex=True)
    a3 = ph(att, RUN0 - 25, RUN1 + 10); n3 = ph(ntun, RUN0 - 25, RUN1 + 10)
    axes[0].plot(a3.t, a3.Yaw, lw=1.1, label='heading (ATT.Yaw)')
    axes[0].plot(n3.t, n3.WpBrg, lw=1.1, ls='--', label='bearing to WP1 (NTUN.WpBrg)')
    axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8, loc='upper right')
    axes[0].set_title('Heading vs. bearing to waypoint')
    axes[1].plot(n3.t, n3.h_err, lw=1.0, color='tab:red', label='heading error (yaw − bearing)')
    axes[1].axhline(0, c='k', lw=.8, ls=':'); axes[1].set_ylabel('deg')
    axes[1].legend(fontsize=8, loc='upper right')
    t3 = ph(thr, RUN0 - 25, RUN1 + 10)
    axes[2].plot(t3.t, t3.DesSpeed, lw=1.3, label='commanded speed [m/s]')
    axes[2].plot(t3.t, t3.Speed, lw=1.0, label='EKF speed [m/s]')
    axes[2].set_ylabel('m/s'); axes[2].set_xlabel('t [s]'); axes[2].legend(fontsize=8, loc='upper right')
    for ax in axes:
        ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
    _save(fig, 'fig3_heading_speed.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True)
    r4 = ph(rcou, RUN0 - 25, RUN1 + 10)
    axes[0].plot(r4.t, r4.C1, lw=1.2, label='C1 — right thruster (SERVO1_FN=73)')
    axes[0].plot(r4.t, r4.C3, lw=1.2, label='C3 — left thruster (SERVO3_FN=74, reversed)')
    axes[0].axhline(1500, c='gray', ls='--', lw=.9, label='neutral 1500 µs')
    axes[0].set_ylabel('PWM [µs]'); axes[0].legend(fontsize=8, loc='upper right')
    axes[0].set_title('Thruster PWM outputs')
    axes[1].plot(r4.t, r4.C1 - r4.C3, lw=1.1, color='tab:orange', label='differential C1 − C3 [µs]')
    axes[1].axhline(0, c='k', lw=.8, ls=':'); axes[1].set_ylabel('µs'); axes[1].set_xlabel('t [s]')
    axes[1].legend(fontsize=8, loc='upper right')
    for ax in axes:
        ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
    _save(fig, 'fig4_actuators.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True)
    b5 = ph(bat, RUN0 - 25, RUN1 + 10)
    ax = axes[0]; ax.plot(b5.t, b5.Volt, color='tab:red', lw=1.3, label='pack voltage [V]')
    ax.set_ylabel('V', color='tab:red'); axb = ax.twinx()
    axb.plot(b5.t, b5.Curr, color='tab:purple', lw=1.0, label='current [A]')
    axb.set_ylabel('A', color='tab:purple'); ax.set_title('Battery telemetry')
    g5 = ph(gps, RUN0 - 25, RUN1 + 10)
    axes[1].plot(g5.t, g5.NSats, color='tab:blue', lw=1.1, label='satellites')
    axes[1].set_ylabel('sats'); axg = axes[1].twinx()
    axg.plot(g5.t, g5.HDop, color='tab:green', lw=1.0, label='HDOP')
    axg.set_ylabel('HDOP', color='tab:green'); axes[1].set_xlabel('t [s]'); axes[1].set_title('GNSS quality')
    for ax in axes:
        ax.axvspan(MOT0, MOT1, color='tab:green', alpha=.07)
    _save(fig, 'fig5_power_gnss.png')

    return M, 'metrics_1650.json', 'fig1..fig5'


# ======================================================= 23 Dec 16:54 — 3 waypoints
def run_1654():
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
    _save(fig, '3wp_1_trajectory.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
    axes[0].plot(n.t, n.WpDist, color='tab:blue'); axes[0].set_ylabel('WpDist [m]')
    axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS 3 m'); axes[0].legend(fontsize=8)
    axes[0].set_title('Distance to the active waypoint')
    axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
    axes[1].set_ylabel('Cross-track [m]'); axes[1].set_xlabel('t [s]  (boot-relative)')
    for tt in (T_WP1, T_WP2):
        axes[0].axvline(tt, c='tab:green', ls=':', lw=1)
        axes[1].axvline(tt, c='tab:green', ls=':', lw=1)
    _save(fig, '3wp_2_cte.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    axes[0].plot(n.t, n.brg_deg, color='tab:orange', lw=1.2, label='LOS bearing (WpBrg)')
    axes[0].plot(a.t, a.Yaw, color='tab:blue', lw=.9, label='heading (ATT.Yaw)')
    axes[0].set_ylabel('deg'); axes[0].legend(fontsize=8); axes[0].set_title('Heading vs line-of-sight bearing')
    axes[1].plot(g.t, g.Spd, color='tab:green', lw=.9, label='GPS speed (Doppler)')
    axes[1].plot(th.t, th.DesSpeed, color='tab:red', lw=1.0, ls='--', label='commanded')
    axes[1].set_ylabel('m/s'); axes[1].set_xlabel('t [s]'); axes[1].legend(fontsize=8)
    _save(fig, '3wp_3_heading_speed.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    axes[0].plot(r.t, r.C1, lw=.9, label='C1 ThrottleRight (73)')
    axes[0].plot(r.t, r.C3, lw=.9, label='C3 ThrottleLeft (74, reversed)')
    axes[0].axhline(1500, c='k', lw=.7, ls=':'); axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8)
    axes[0].set_title('Thruster PWM and differential')
    axes[1].plot(r.t, r.C1 - r.C3, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.7, ls=':')
    axes[1].set_ylabel('C1 - C3 [us]'); axes[1].set_xlabel('t [s]')
    _save(fig, '3wp_4_pwm.png')

    fig, axes = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True)
    axes[0].plot(b.t, b.Volt, color='tab:red'); axes[0].set_ylabel('Pack [V]')
    axes[0].set_title(f'Power and GNSS — {M["run"]["energy_wh"]} Wh, {M["run"]["sats_mean"]} sats avg')
    axes[1].plot(b.t, b.Curr, color='tab:orange'); axes[1].set_ylabel('Current [A]')
    axes[2].plot(g.t, g.NSats, color='tab:blue'); axes[2].set_ylabel('Sats')
    ax2 = axes[2].twinx(); ax2.plot(g.t, g.HDop, color='tab:gray', lw=.8); ax2.set_ylabel('HDOP')
    axes[2].set_xlabel('t [s]')
    _save(fig, '3wp_5_power_gnss.png')

    return M, 'metrics_3wp.json', '3wp_1..3wp_5'


# ======================================================= 26 Dec 16:37 — 4 waypoints
def run_1637():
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
                  for d, w in zip(drift, _kept(DRIFT, pos, drift))]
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
    _save(fig, '4wp_1_trajectory.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True)
    axes[0].plot(n.t, n.WpDist, color='tab:blue'); axes[0].set_ylabel('WpDist [m]')
    axes[0].axhline(3.0, ls='--', c='gray', lw=.9, label='WP_RADIUS 3 m'); axes[0].legend(fontsize=8)
    axes[0].set_title('Distance to the active waypoint')
    axes[1].plot(n.t, n.XTrack, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.8, ls=':')
    axes[1].set_ylabel('Cross-track [m]'); axes[1].set_xlabel('t [s]  (boot-relative)')
    for tt in (T_WP1, T_WP2, T_WP3):
        axes[0].axvline(tt, c='tab:green', ls=':', lw=1)
        axes[1].axvline(tt, c='tab:green', ls=':', lw=1)
    _save(fig, '4wp_2_cte.png')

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
    _save(fig, '4wp_3_heading_speed.png')

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    axes[0].plot(r.t, r.C1, lw=.9, label='C1 ThrottleRight (73)')
    axes[0].plot(r.t, r.C3, lw=.9, label='C3 ThrottleLeft (74, reversed)')
    axes[0].axhline(1500, c='k', lw=.7, ls=':'); axes[0].set_ylabel('PWM [us]'); axes[0].legend(fontsize=8)
    axes[0].set_title('Thruster PWM and differential')
    axes[1].plot(r.t, r.C1 - r.C3, color='tab:purple', lw=.9); axes[1].axhline(0, c='k', lw=.7, ls=':')
    axes[1].set_ylabel('C1 - C3 [us]'); axes[1].set_xlabel('t [s]')
    _save(fig, '4wp_4_pwm.png')

    fig, axes = plt.subplots(3, 1, figsize=(11, 7.4), sharex=True)
    axes[0].plot(b.t, b.Volt, color='tab:red'); axes[0].set_ylabel('Pack [V]')
    axes[0].set_title(f'Power and GNSS — {M["run"]["energy_wh"]} Wh (lower bound), {M["run"]["sats_mean"]} sats avg')
    axes[1].plot(b.t, b.Curr, color='tab:orange'); axes[1].set_ylabel('Current [A]')
    axes[2].plot(g.t, g.NSats, color='tab:blue'); axes[2].set_ylabel('Sats')
    ax2 = axes[2].twinx(); ax2.plot(g.t, g.HDop, color='tab:gray', lw=.8); ax2.set_ylabel('HDOP')
    axes[2].set_xlabel('t [s]')
    _save(fig, '4wp_5_power_gnss.png')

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
    _save(fig, '4wp_6_current.png')

    return M, 'metrics_4wp.json', '4wp_1..4wp_6'


def _kept(windows, pos, kept):
    """The windows that survived drift_windows()' gap test, in order."""
    out = []
    for w in windows:
        s_ = pos[(pos.t >= w[0]) & (pos.t <= w[1])]
        if len(s_) >= 50 and (s_.t.iloc[-1] - s_.t.iloc[0]) >= 30:
            out.append(w)
    return out


# ========================================================= 26 Dec 17:02 — survey
def run_1702():
    s = U.session('2026-12-26')
    pos, gps, att = U.load(s, 'POS'), U.load(s, 'GPS'), U.load(s, 'ATT')
    ntun, bat, rcou = U.load(s, 'NTUN'), U.load(s, 'BAT'), U.load(s, 'RCOU')
    thr, vibe = U.load(s, 'THR'), U.load(s, 'VIBE')
    ntun = U.add_nav(ntun)

    T_AUTO = 2172.0
    T_WP2, T_WP3, T_WP5, T_WP7 = 2318.2, 2384.7, 2430.1, 2490.6
    T_DONE = 2575.2
    MOT0, MOT1 = T_AUTO, T_WP7
    RUN0, RUN1 = T_AUTO, T_DONE

    PLAN = {1: (41.505140, -8.162568), 2: (41.505322, -8.162313), 3: (41.505242, -8.162369),
            5: (41.505180, -8.162412), 7: (41.505100, -8.162468)}
    planned = [U.dist_m(PLAN[a], PLAN[b], s['lat']) for a, b in ((1, 2), (2, 3), (3, 5), (5, 7))]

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
    dif = r.C1 - r.C3

    M = {'run': {
        'start': str(U.utc(s, RUN0)), 'end': str(U.utc(s, RUN1)),
        'armed_s': round(RUN1 - RUN0, 1), 'mission_s': round(MOT1 - MOT0, 1),
        'rtl_s': round(T_DONE - T_WP7, 1),
        'wp2': str(U.utc(s, T_WP2)), 'wp3': str(U.utc(s, T_WP3)),
        'wp5': str(U.utc(s, T_WP5)), 'wp7': str(U.utc(s, T_WP7)),
        'leg_s': [round(T_WP2 - MOT0, 1), round(T_WP3 - T_WP2, 1),
                  round(T_WP5 - T_WP3, 1), round(T_WP7 - T_WP5, 1)],
        'path_m': round(U.path_len(run, s['lat']), 2),
        'mission_path_m': round(U.path_len(mis, s['lat']), 2),
        'planned_legs_m': [round(x, 2) for x in planned], 'planned_total_m': round(sum(planned), 2),
        **U.speed_block(g, th),
        **U.cte_block(n),
        'yawrate_rms': yr_rms, 'yawrate_max': yr_max,
        **U.yaw_course_block(mc),
        'thr_out_min': round(float(th.ThrOut.min()), 1), 'thr_out_max': round(float(th.ThrOut.max()), 1),
        **U.pwm_block(r),
        'diff_sd': round(float(dif.std()), 1),
        'authority_pct': U.authority_pct(r),
        **U.battery_block(b),
        **U.gnss_block(g),
        **U.vibe_block(vibe, MOT0, MOT1),
        **U.attitude_block(att, MOT0, MOT1, stat='median'),
    }}

    rows = U.legs_table(ntun, thr, rcou, mc_all, gps,
                        dict(A=(MOT0, T_WP2, T_WP3, T_WP5, T_WP7)), s['lat'], plan=planned)
    for row, (t0, t1) in zip(rows, [(MOT0, T_WP2), (T_WP2, T_WP3), (T_WP3, T_WP5), (T_WP5, T_WP7)]):
        d = t1 - t0
        gg = gps[(gps.t >= t0 + 0.35 * d) & (gps.t <= t0 + 0.75 * d)]
        row['gps_c'] = round(float(gg.Spd.mean()), 3)
        row.pop('h_mean_c', None); row.pop('h_rms_c', None)
    M['legs'] = rows
    dl = pd.DataFrame(rows)

    DRIFT = [(310, 360, 'pre-session'), (421, 592, 'pre-session'), (1920, 2100, 'before this run'),
             (2596, 2680, 'after RTL'), (3380, 3420, 'post-session')]
    drift, dmean = U.drift_windows(pos, rcou, DRIFT, s['lat'])
    kept = _kept(DRIFT, pos, drift)
    M['drift'] = [{'window': d['window'], 't0': str(U.utc(s, w[0])),
                   **{k: v for k, v in d.items() if k != 'window'}}
                  for d, w in zip(drift, kept)]
    M['drift_mean'] = {'ve': dmean['ve'], 'vn': dmean['vn'], 'n_windows': dmean['n_windows'],
                       'total_s': dmean['total_s'],
                       'mag': round(float(np.hypot(dmean['ve'], dmean['vn'])), 4)}
    M['drift_mean']['dir_deg'] = round(float((np.degrees(np.arctan2(dmean['ve'], dmean['vn'])) + 360) % 360), 0)

    cf4 = U.harmonic_fit(dl, dl.thr_c.values)
    M['current_fit_this_run'] = {
        'c0': cf4['c0'], 'c_sin': cf4['c_sin'], 'c_cos': cf4['c_cos'],
        'res_sd': round(cf4['res_sd'], 3),
        'note': '4 legs only — not a current estimate; the session value (12 legs) is 0.0081 m/s @ 266 deg'}

    # ---------------------------------------------------------------- figures
    lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()
    enu = lambda df: U.enu(df, lat0, lon0)

    fig, ax = plt.subplots(figsize=(7.8, 5.6))
    ax.plot(*enu(U.win(pos, 667.0, 1007.6)), lw=1.0, color='tab:gray', alpha=.6, label='run A 16:37 (context)')
    ax.plot(*enu(U.win(pos, 2930.7, 3129.3)), lw=1.0, color='tab:olive', alpha=.6, label='run C 17:15 (context)')
    ax.plot(*enu(mis), lw=2.4, color='tab:blue', label='this run — 17:02 AUTO legs')
    ax.plot(*enu(run), lw=1.2, color='tab:red', ls='--', label='RTL return (item 8)')
    for tt, lab in ((T_AUTO, 'AUTO'), (T_WP2, 'item 2'), (T_WP3, 'item 3'),
                    (T_WP5, 'item 5'), (T_WP7, 'item 7')):
        row = pos.iloc[[(pos.t - tt).abs().argmin()]]
        ex, ny = enu(row)
        ax.plot(ex.iloc[0], ny.iloc[0], 'o', ms=7, color='tab:blue')
        ax.annotate(lab, (ex.iloc[0], ny.iloc[0]), textcoords='offset points', xytext=(6, 6), fontsize=8)
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title('26 Dec 2026 17:02 — survey mission (ENU)'); ax.legend(fontsize=8)
    _save(fig, '17h02_1_trajectory.png')

    fig, ax = plt.subplots(figsize=(7.8, 5.4))
    items = [(1, 'TAKEOFF (home)', PLAN[1], 'ks'), (2, 'item 2', PLAN[2], 'o'), (3, 'item 3', PLAN[3], 'o'),
             (5, 'item 5', PLAN[5], 'o'), (7, 'item 7', PLAN[7], 'o')]
    xs = [(p[1] - lon0) * U.M_PER_DEG * np.cos(np.radians(lat0)) for _, _, p, _ in items]
    ys = [(p[0] - lat0) * U.M_PER_DEG for _, _, p, _ in items]
    ax.plot(xs, ys, '-', color='tab:blue', lw=1.6)
    ax.plot(*enu(U.win(pos, T_WP3, T_WP5)), lw=3.5, color='tab:green', alpha=.8,
            label='camera-trigger window (items 4–6, 10 m spacing)')
    for (i, lab, p, mk), x, y in zip(items, xs, ys):
        ax.plot(x, y, mk, ms=8, color='tab:blue')
        ax.annotate(f'#{i} {lab}', (x, y), textcoords='offset points', xytext=(7, 6), fontsize=8)
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title('Planned items vs the only leg with camera triggering'); ax.legend(fontsize=8)
    _save(fig, '17h02_2_survey_geometry.png')

    fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.4), sharex=True)
    axs[0].plot(ntun.t, ntun.XTrack, lw=.9); axs[0].axhline(0, color='k', lw=.5)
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
    _save(fig, '17h02_3_guidance.png')

    fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.0), sharex=True)
    axs[0].plot(rcou.t, rcou.C1, lw=.7, label='C1 (right, 73)')
    axs[0].plot(rcou.t, rcou.C3, lw=.7, label='C3 (left, 74 rev)')
    axs[0].axhline(1500, color='k', lw=.5); axs[0].set_ylabel('PWM [µs]'); axs[0].legend(fontsize=8)
    axs[1].plot(rcou.t, rcou.C1 - rcou.C3, lw=.7, color='tab:red'); axs[1].axhline(0, color='k', lw=.5)
    axs[1].axhline(dif.mean(), color='tab:red', ls='--', lw=.8, label=f'mean {dif.mean():+.1f} µs')
    axs[1].set_ylabel('C1−C3 [µs]'); axs[1].legend(fontsize=8)
    axs[2].plot(bat.t, bat.Volt, lw=.9, color='tab:purple', label='voltage')
    ax2 = axs[2].twinx(); ax2.plot(bat.t, bat.Curr, lw=.7, color='tab:brown', label='current')
    axs[2].set_ylabel('V'); ax2.set_ylabel('A'); axs[2].set_xlabel('boot time [s]')
    axs[2].legend(fontsize=8, loc='lower left'); ax2.legend(fontsize=8, loc='lower right')
    for ax in axs:
        for tt in (T_WP2, T_WP3, T_WP5, T_WP7):
            ax.axvline(tt, color='gray', ls=':', lw=.8)
        ax.grid(alpha=.3)
    axs[0].set_title('Thrusters and power — 17:02 run')
    _save(fig, '17h02_4_power.png')

    fig, axs = plt.subplots(3, 1, figsize=(8.6, 6.4), sharex=True)
    axs[0].plot(gps.t, gps.NSats, lw=.8, label='sats'); axs[0].set_ylabel('n')
    ax0 = axs[0].twinx(); ax0.plot(gps.t, gps.HDop, lw=.8, color='tab:red', label='HDOP'); ax0.set_ylabel('HDOP')
    axs[0].legend(fontsize=8, loc='lower left'); ax0.legend(fontsize=8, loc='lower right')
    axs[1].plot(vibe.t, vibe.VibeX, lw=.7, label='VibeX')
    axs[1].plot(vibe.t, vibe.VibeY, lw=.7, label='VibeY')
    axs[1].plot(vibe.t, vibe.VibeZ, lw=.7, label='VibeZ'); axs[1].set_ylabel('vibration')
    axs[1].legend(fontsize=8); axs[1].set_ylim(0, max(1.0, vibe.VibeX.max() * 1.1))
    axs[2].plot(att.t, att.Roll, lw=.7, label='roll'); axs[2].plot(att.t, att.Pitch, lw=.7, label='pitch')
    axs[2].set_ylabel('deg'); axs[2].legend(fontsize=8); axs[2].set_xlabel('boot time [s]')
    axs[0].set_title('GNSS quality, vibration, attitude — 17:02 run')
    for ax in axs:
        ax.grid(alpha=.3)
    _save(fig, '17h02_5_health.png')

    return M, 'metrics_17h02.json', '17h02_1..17h02_5'


# ================================================= 26 Dec 17:14 — 4 WP + SmartRTL
def run_1714():
    s = U.session('2026-12-26')
    pos, gps, att = U.load(s, 'POS'), U.load(s, 'GPS'), U.load(s, 'ATT')
    ntun, bat, rcou = U.load(s, 'NTUN'), U.load(s, 'BAT'), U.load(s, 'RCOU')
    thr, vibe = U.load(s, 'THR'), U.load(s, 'VIBE')
    ntun = U.add_nav(ntun)

    T_UPLOAD, T_ARM, T_MANUAL = 2856.88, 2903.76, 2921.72
    T_AUTO = 2930.74
    T_WP1, T_WP2, T_WP3, T_WP4 = 2988.42, 3031.78, 3082.68, 3129.28
    T_SRTL, T_DEST, T_MAN2, T_HOLD, T_END = 3139.30, 3360.66, 3421.98, 3467.96, 3517.18
    A0, A1 = T_AUTO, T_WP4
    B0, B1 = T_SRTL, T_DEST
    RUN0, RUN1 = T_ARM, T_HOLD

    PLAN = {1: (41.5051610, -8.1625641), 2: (41.5051604, -8.1624894),
            3: (41.5051202, -8.1624155), 4: (41.5051638, -8.1623251),
            5: (41.5052155, -8.1623664)}
    planned = [U.dist_m(PLAN[i], PLAN[i + 1], s['lat']) for i in range(1, 5)]

    run = U.win(pos, RUN0, RUN1)
    a = U.win(pos, A0, A1)
    bb = U.win(pos, B0, B1)
    ga, gb = U.win(gps, A0, A1), U.win(gps, B0, B1)
    ta, tb = U.win(thr, A0, A1), U.win(thr, B0, B1)
    na, nb = U.win(ntun, A0, A1), U.win(ntun, B0, B1)

    arm_pos = (float(pos.iloc[[(pos.t - T_ARM).abs().argmin()]].Lat.iloc[0]),
               float(pos.iloc[[(pos.t - T_ARM).abs().argmin()]].Lng.iloc[0]))
    dest_pos = (float(bb.Lat.iloc[-1]), float(bb.Lng.iloc[-1]))
    lat = s['lat']

    pa, pb = U.path_len(a, lat), U.path_len(bb, lat)
    M = {'run': {
        'part_a_start': str(U.utc(s, A0)), 'part_a_end': str(U.utc(s, A1)),
        'part_a_s': round(A1 - A0, 1),
        'part_b_start': str(U.utc(s, B0)), 'part_b_end': str(U.utc(s, B1)),
        'part_b_s': round(B1 - B0, 1),
        'armed_s': round(T_HOLD - T_ARM, 1),
        'wp1': str(U.utc(s, T_WP1)), 'wp2': str(U.utc(s, T_WP2)),
        'wp3': str(U.utc(s, T_WP3)), 'wp4': str(U.utc(s, T_WP4)),
        'leg_s': [round(T_WP1 - A0, 1), round(T_WP2 - T_WP1, 1),
                  round(T_WP3 - T_WP2, 1), round(T_WP4 - T_WP3, 1)],
        'planned_legs_m': [round(x, 2) for x in planned], 'planned_total_m': round(sum(planned), 2),
        'path_a_m': round(pa, 2), 'path_b_m': round(pb, 2),
        'ratio_a': round(pa / sum(planned), 2),
        'closed_loop_m': round(U.dist_m(PLAN[1], PLAN[5], lat), 2),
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
        'home_to_dest_m': round(U.dist_m(PLAN[1], dest_pos, lat), 2),
        'arm_to_dest_m': round(U.dist_m(arm_pos, dest_pos, lat), 2),
        **U.attitude_block(att, A0, A1, stat='median'),
        'roll_med_a': round(float(U.win(att, A0, A1).Roll.median()), 2),
        'roll_sd_a': round(float(U.win(att, A0, A1).Roll.std()), 3),
        'pitch_med_a': round(float(U.win(att, A0, A1).Pitch.median()), 2),
        'pitch_sd_a': round(float(U.win(att, A0, A1).Pitch.std()), 3),
        'roll_med_b': round(float(U.win(att, B0, B1).Roll.median()), 2),
        'roll_sd_b': round(float(U.win(att, B0, B1).Roll.std()), 3),
        'pitch_med_b': round(float(U.win(att, B0, B1).Pitch.median()), 2),
        'pitch_sd_b': round(float(U.win(att, B0, B1).Pitch.std()), 3),
        'hold_roll_sd': round(float(att[att.t >= T_HOLD].Roll.std()), 2),
        'hold_pitch_sd': round(float(att[att.t >= T_HOLD].Pitch.std()), 2),
    }}
    for k in ('roll_med', 'roll_sd', 'roll_max', 'pitch_sd', 'pitch_max', 'pitch_med'):
        M['run'].pop(k, None)

    mc_all = U.course_match(att, gps)

    # part A, per leg — this run keeps the whole-leg CTE and the ratio per leg
    legs = []
    T = (A0, T_WP1, T_WP2, T_WP3, T_WP4)
    for i in range(4):
        t0, t1 = T[i], T[i + 1]
        d = t1 - t0
        w = U.win(ntun, t0, t1)
        wc = w[w.WpDist > 2.0]
        c = U.win(ntun, t0 + 0.35 * d, t0 + 0.75 * d)
        cc = U.win(mc_all, t0 + 0.35 * d, t0 + 0.75 * d)
        tt = U.win(thr, t0 + 0.35 * d, t0 + 0.75 * d)
        rr = U.win(rcou, t0 + 0.35 * d, t0 + 0.75 * d)
        pl = U.path_len(U.win(pos, t0, t1), lat)
        legs.append(dict(
            leg=i + 1, dur=round(d, 1), n=int(len(wc)),
            plan_m=round(planned[i], 2), path_m=round(pl, 2), ratio=round(pl / planned[i], 2),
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
            spd=round(float(U.win(gps, t0, t1).Spd.mean()), 3),
            cmd=round(float(tt.DesSpeed.mean()), 3),
            thr=round(float(tt.ThrOut.mean()), 2),
            diff=round(float((rr.C1 - rr.C3).mean()), 1)))
    M['legs'] = legs
    dl = pd.DataFrame(legs)

    # part B and the whole powered block
    ra, rb = U.win(rcou, A0, A1), U.win(rcou, B0, B1)
    yr_rms, yr_max = U.yaw_rate(U.win(att, A0, A1))
    M['run'].update({
        'yawrate_rms_a': yr_rms, 'yawrate_max_a': yr_max,
        'c1_mean_a': round(float(ra.C1.mean()), 1), 'c3_mean_a': round(float(ra.C3.mean()), 1),
        'diff_mean_a': round(float((ra.C1 - ra.C3).mean()), 1),
        'diff_sd_a': round(float((ra.C1 - ra.C3).std()), 1),
        'diff_mean_b': round(float((rb.C1 - rb.C3).mean()), 1),
        'diff_sd_b': round(float((rb.C1 - rb.C3).std()), 1),
        'auth_a': U.authority_pct(ra), 'auth_b': U.authority_pct(rb),
    })
    for lab, (t0, t1) in (('a', (A0, A1)), ('b', (B0, B1))):
        mc = U.win(mc_all, t0, t1)
        gg, vv = U.win(gps, t0, t1), U.win(vibe, t0, t1)
        M['run'].update({f'yaw_course_{lab}_mean': round(float(mc.err.mean()), 1),
                         f'yaw_course_{lab}_sd': round(float(mc.err.std()), 1),
                         f'yaw_course_{lab}_p5': round(float(np.percentile(mc.err, 5)), 1),
                         f'yaw_course_{lab}_p95': round(float(np.percentile(mc.err, 95)), 1),
                         f'yaw_course_{lab}_gt20': round(float((mc.err.abs() > 20).mean() * 100), 1),
                         f'yaw_course_{lab}_n': int(len(mc)),
                         f'sats_{lab}': [int(gg.NSats.min()), round(float(gg.NSats.mean()), 1),
                                          int(gg.NSats.max())],
                         f'hdop_{lab}': [round(float(gg.HDop.min()), 2), round(float(gg.HDop.max()), 2)],
                         f'vibe_{lab}': round(float(vv[['VibeX', 'VibeY', 'VibeZ']].max().max()), 2),
                         f'clip_{lab}': int(vv.Clip.sum())})

    # retrace fidelity: distance from each return sample to the nearest outbound sample
    lat0, lon0 = pos.Lat.mean(), pos.Lng.mean()
    OA = np.column_stack(U.enu(a, lat0, lon0))
    RB = np.column_stack(U.enu(bb, lat0, lon0))[::10]
    dev = np.array([np.min(np.hypot(OA[:, 0] - p[0], OA[:, 1] - p[1])) for p in RB])
    M['srtl'] = {'retrace_dev_mean': round(float(dev.mean()), 2),
                 'retrace_dev_median': round(float(np.median(dev)), 2),
                 'retrace_dev_p90': round(float(np.percentile(dev, 90)), 2),
                 'retrace_dev_max': round(float(dev.max()), 2),
                 'path_b_m': round(pb, 2), 'path_a_m': round(pa, 2),
                 'dur_s': round(B1 - B0, 1),
                 'spd_mean': round(float(gb.Spd.mean()), 3),
                 'final_to_home_m': round(U.dist_m(PLAN[1], dest_pos, lat), 2),
                 'final_to_arm_m': round(U.dist_m(arm_pos, dest_pos, lat), 2),
                 'accuracy_param': 2.0, 'points_param': 300}

    for lab, (t0, t1) in (('a', (A0, A1)), ('b', (B0, B1)), ('block', (T_ARM, T_END))):
        blk = U.battery_block(U.win(bat, t0, t1))
        blk['wh'] = blk.pop('energy_wh')       # this report spells it `wh`
        M.setdefault('power', {})[lab] = blk
    M['power']['a']['wh_per_m'] = round(1000 * M['power']['a']['wh'] / pa, 2)
    M['power']['b']['wh_per_m'] = round(1000 * M['power']['b']['wh'] / pb, 2)

    # thruster differential vs throttle — 8 legs of two runs through one code path
    T1702 = (2172.0, 2318.2, 2384.7, 2430.1, 2490.6)
    X, Y = [], []
    for TT in (T1702, T):
        for i in range(4):
            d = TT[i + 1] - TT[i]
            tt = U.win(thr, TT[i] + 0.35 * d, TT[i] + 0.75 * d)
            rr = U.win(rcou, TT[i] + 0.35 * d, TT[i] + 0.75 * d)
            X.append(float(tt.ThrOut.mean()))
            Y.append(float((rr.C1 - rr.C3).mean()))
    lf = U.linear_fit(X, Y)
    M['thruster_fit'] = {'slope_us_per_pct': lf['slope'], 'intercept': lf['intercept'],
                         'r2': lf['r2'], 'resid_sd': lf['resid_sd'], 'n_legs': lf['n'],
                         'note': '4 legs of the 17:02 run + 4 legs of this run; the differential is '
                                 'proportional to throttle, i.e. the asymmetry is thrust-dependent'}
    mm = pd.merge_asof(rcou[['t', 'C1', 'C3']].sort_values('t'),
                       thr[['t', 'ThrOut']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.05)
    mm = mm[(mm.t >= A0) & (mm.t <= A1)]
    sl = U.linear_fit(mm.ThrOut.values, (mm.C1 - mm.C3).values)
    M['thruster_fit'].update(sample_slope=sl['slope'], sample_r2=round(sl['r2'], 4),
                             sample_resid_sd=sl['resid_sd'], sample_n=sl['n'])

    s_ = U.win(pos, 3475, T_END)
    e_ = (s_.Lng - s_.Lng.iloc[0]) * U.M_PER_DEG * np.cos(np.radians(lat))
    n_ = (s_.Lat - s_.Lat.iloc[0]) * U.M_PER_DEG
    dt = s_.t.iloc[-1] - s_.t.iloc[0]
    M['coast'] = {'dur_s': round(dt, 1),
                  'disp_m': round(float(np.hypot(e_.iloc[-1], n_.iloc[-1])), 2),
                  'mean_mag': round(float(np.hypot(e_.iloc[-1], n_.iloc[-1]) / dt), 4),
                  'dir_deg': round(float((np.degrees(np.arctan2(e_.iloc[-1], n_.iloc[-1])) + 360) % 360), 0),
                  'note': 'upper bound including residual momentum; not a current estimate. '
                          'Session value from USV-20261226-02 is 0.0092 m/s toward 280 deg'}

    # ---------------------------------------------------------------- figures
    enu = lambda df: U.enu(df, lat0, lon0)

    fig, ax = plt.subplots(figsize=(8.0, 5.8))
    ax.plot(*enu(U.win(pos, 2172, 2575)), lw=0.9, color='tab:gray', alpha=.5,
            label='17:02 survey run (context)')
    ax.plot(*enu(a), lw=2.4, color='tab:blue', label='part A — 4 waypoints (AUTO)')
    ax.plot(*enu(bb), lw=2.2, color='tab:green', label='part B — SmartRTL retrace')
    for tt, lab, dy in ((A0, 'AUTO', 6), (T_WP1, '#1', 6), (T_WP2, '#2', 6), (T_WP3, '#3', 6),
                        (T_WP4, '#4', 6), (T_SRTL, 'SMART_RTL', -14), (T_DEST, 'destination', -14)):
        row = pos.iloc[[(pos.t - tt).abs().argmin()]]
        x, y = enu(row)
        ax.plot(x.iloc[0], y.iloc[0], 'o', ms=7)
        ax.annotate(lab, (x.iloc[0], y.iloc[0]), textcoords='offset points', xytext=(6, dy), fontsize=8)
    px = [(p[1] - lon0) * U.M_PER_DEG * np.cos(np.radians(lat0)) for p in PLAN.values()]
    py = [(p[0] - lat0) * U.M_PER_DEG for p in PLAN.values()]
    ax.plot(px, py, 's--', ms=5, lw=.9, color='k', alpha=.55, label='planned items 1–4 (home → 4)')
    ax.set_xlabel('East [m]'); ax.set_ylabel('North [m]'); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title('26 Dec 2026 17:15 — 4-waypoint mission + SmartRTL (ENU)'); ax.legend(fontsize=8)
    _save(fig, '17h14_1_trajectory.png')

    fig, axs = plt.subplots(1, 2, figsize=(10.4, 4.8))
    axs[0].plot(*enu(a), lw=2.0, color='tab:blue', alpha=.85, label='outbound (part A)')
    sc = axs[0].scatter(*enu(bb), c=bb.t.values, s=4, cmap='viridis', label='return (part B)')
    axs[0].set_xlabel('East [m]'); axs[0].set_ylabel('North [m]'); axs[0].set_aspect('equal')
    axs[0].grid(alpha=.3); axs[0].legend(fontsize=8)
    axs[0].set_title('SmartRTL follows the outbound track')
    cb = plt.colorbar(sc, ax=axs[0], shrink=.8); cb.set_label('boot time [s]', fontsize=8)
    axs[1].hist(dev, bins=24, color='tab:green', alpha=.8)
    axs[1].axvline(dev.mean(), color='k', ls='--', lw=1, label=f'mean {dev.mean():.2f} m')
    axs[1].axvline(M['srtl']['accuracy_param'], color='tab:red', ls=':', lw=1,
                   label='SRTL_ACCURACY = 2 m')
    axs[1].set_xlabel('distance from the outbound track [m]'); axs[1].set_ylabel('samples')
    axs[1].legend(fontsize=8); axs[1].grid(alpha=.3)
    axs[1].set_title(f'Retrace error — median {np.median(dev):.2f} m, max {dev.max():.2f} m')
    _save(fig, '17h14_2_smartrtl.png')

    fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.4), sharex=True)
    axs[0].plot(ntun.t, ntun.XTrack, lw=.9); axs[0].axhline(0, color='k', lw=.5)
    axs[0].set_ylabel('CTE [m]')
    axs[1].plot(att.t, att.Yaw, lw=.8, label='reported heading')
    axs[1].plot(gps[gps.Spd > 0.13].t, gps[gps.Spd > 0.13].GCrs, lw=.8, alpha=.7, label='GNSS course')
    axs[1].set_ylabel('deg'); axs[1].legend(fontsize=8)
    axs[2].plot(gps.t, gps.Spd, lw=.8, color='tab:green', label='GPS speed')
    axs[2].plot(thr.t, thr.Speed, lw=.8, color='tab:orange', label='EKF speed')
    axs[2].plot(thr.t, thr.DesSpeed, lw=.8, color='k', ls='--', label='commanded')
    axs[2].set_ylabel('m/s'); axs[2].set_xlabel('boot time [s]'); axs[2].legend(fontsize=8)
    for ax in axs:
        for tt in (T_WP1, T_WP2, T_WP3, T_WP4):
            ax.axvline(tt, color='gray', ls=':', lw=.8)
        ax.axvline(T_SRTL, color='tab:green', lw=1.0)
        ax.grid(alpha=.3)
    axs[0].set_title('Cross-track, heading vs course, speed — 17:15 waypoint part')
    _save(fig, '17h14_3_guidance.png')

    fig, axs = plt.subplots(3, 1, figsize=(8.6, 7.6), sharex=True)
    w = U.win(rcou, T_ARM, T_END)
    axs[0].plot(w.t, w.C1, lw=.7, label='C1 (right, 73)')
    axs[0].plot(w.t, w.C3, lw=.7, label='C3 (left, 74 rev)')
    axs[0].axhline(1500, color='k', lw=.5); axs[0].set_ylabel('PWM [µs]'); axs[0].legend(fontsize=8)
    axs[1].plot(w.t, w.C1 - w.C3, lw=.7, color='tab:red'); axs[1].axhline(0, color='k', lw=.5)
    axs[1].set_ylabel('C1−C3 [µs]'); axs[1].grid(alpha=.3)
    axs[1].annotate(f'AUTO mean {M["run"]["diff_mean_a"]:+.1f} µs',
                    (A0 + 5, M['run']['diff_mean_a']), fontsize=8, color='tab:red')
    bw = U.win(bat, T_ARM, T_END)
    axs[2].plot(bw.t, bw.Volt, lw=.9, color='tab:purple', label='voltage')
    ax2 = axs[2].twinx(); ax2.plot(bw.t, bw.Curr, lw=.7, color='tab:brown', label='current')
    axs[2].set_ylabel('V'); ax2.set_ylabel('A'); axs[2].set_xlabel('boot time [s]')
    axs[2].legend(fontsize=8, loc='lower left'); ax2.legend(fontsize=8, loc='lower right')
    for ax in axs:
        for tt, c, ls in ((A0, 'tab:blue', ':'), (T_WP4, 'tab:blue', ':'), (B0, 'tab:green', '-'),
                          (B1, 'tab:green', '-'), (T_MAN2, 'tab:orange', '--'), (T_HOLD, 'tab:red', '--')):
            ax.axvline(tt, color=c, ls=ls, lw=1.0)
        ax.grid(alpha=.3)
    axs[0].set_title('Thrusters and power — arming to radio failsafe')
    _save(fig, '17h14_4_power.png')

    fig, axs = plt.subplots(3, 1, figsize=(8.6, 6.6), sharex=True)
    gw = U.win(gps, T_ARM, T_END)
    axs[0].plot(gw.t, gw.NSats, lw=.8, label='sats'); axs[0].set_ylabel('n')
    ax0 = axs[0].twinx(); ax0.plot(gw.t, gw.HDop, lw=.8, color='tab:red', label='HDOP'); ax0.set_ylabel('HDOP')
    axs[0].legend(fontsize=8, loc='lower left'); ax0.legend(fontsize=8, loc='lower right')
    v = U.win(vibe, T_ARM, T_END)
    axs[1].plot(v.t, v.VibeX, lw=.7, label='VibeX'); axs[1].plot(v.t, v.VibeY, lw=.7, label='VibeY')
    axs[1].plot(v.t, v.VibeZ, lw=.7, label='VibeZ'); axs[1].set_ylabel('vibration')
    axs[1].legend(fontsize=8); axs[1].set_ylim(0, 1.0)
    at = U.win(att, T_ARM, T_END)
    axs[2].plot(at.t, at.Roll, lw=.7, label='roll'); axs[2].plot(at.t, at.Pitch, lw=.7, label='pitch')
    axs[2].axhline(11.65, color='tab:blue', ls=':', lw=.8, label='+11.65° mount offset')
    axs[2].set_ylabel('deg'); axs[2].legend(fontsize=8); axs[2].set_xlabel('boot time [s]')
    for ax in axs:
        for tt, c in ((B0, 'tab:green'), (B1, 'tab:green'), (T_HOLD, 'tab:red')):
            ax.axvline(tt, color=c, ls='--' if c == 'tab:red' else '-', lw=1.0)
        ax.grid(alpha=.3)
    axs[0].set_title('GNSS quality, vibration, attitude — 17:14 block')
    _save(fig, '17h14_5_health.png')

    return M, 'metrics_smartrtl.json', '17h14_1..17h14_5'


RUNS = {
    '2026-12-23_1650': run_1650,
    '2026-12-23_1654': run_1654,
    '2026-12-26_1637': run_1637,
    '2026-12-26_1702': run_1702,
    '2026-12-26_1714': run_1714,
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', action='append', default=None, help='run id, e.g. 2026-12-26_1637')
    ap.add_argument('--all', action='store_true', help='every run')
    ap.add_argument('--list', action='store_true', help='list the run ids')
    args = ap.parse_args(argv)

    if args.list:
        for k in RUNS:
            print(k)
        return 0
    ids = list(RUNS) if (args.all or not args.run) else args.run
    unknown = [i for i in ids if i not in RUNS]
    if unknown:
        print(f'unknown run(s): {", ".join(unknown)}; known: {", ".join(RUNS)}', file=sys.stderr)
        return 2

    for rid in ids:
        M, json_name, figs = RUNS[rid]()
        out = U.ROOT / 'analysis' / json_name
        with open(out, 'w') as f:
            json.dump(M, f, indent=2)
        print(f'{rid}: {out.relative_to(U.ROOT)}  figures {figs}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
