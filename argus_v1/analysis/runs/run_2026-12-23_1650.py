"""2026-12-23_1650 — 23 Dec 2026, 16:50 — one-waypoint tryout.

Computation lives in `usvlib.py`; this module is only what is specific to this
flight: its timeline (arm/AUTO/waypoint instants from the MSG transcript), its
plan, the keys its report quotes, and its figures. Figures go to
`figures/2026-12-23_1650/` because `_save` is bound to RUN_ID.

    uv run python analysis/metrics.py --run 2026-12-23_1650
"""
from functools import partial

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import usvlib as U
from plotutil import save_fig

RUN_ID = '2026-12-23_1650'
_save = partial(save_fig, run_id=RUN_ID)

def run():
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
    _save(fig, '1_trajectory.png')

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
    _save(fig, '2_xtrack.png')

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
    _save(fig, '3_heading_speed.png')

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
    _save(fig, '4_actuators.png')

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
    _save(fig, '5_power_gnss.png')

    return M
