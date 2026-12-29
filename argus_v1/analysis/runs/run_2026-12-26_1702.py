"""2026-12-26_1702 — 26 Dec 2026, 17:02 — survey (lawnmower).

Computation lives in `usvlib.py`; this module is only what is specific to this
flight: its timeline (arm/AUTO/waypoint instants from the MSG transcript), its
plan, the keys its report quotes, and its figures. Figures go to
`figures/2026-12-26_1702/` because `_save` is bound to RUN_ID.

    uv run python analysis/metrics.py --run 2026-12-26_1702
"""
from functools import partial

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import usvlib as U
from plotutil import save_fig

RUN_ID = '2026-12-26_1702'
_save = partial(save_fig, run_id=RUN_ID)

def run():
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
    kept = U.kept_windows(DRIFT, pos)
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
    _save(fig, '1_trajectory.png')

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
    _save(fig, '2_survey_geometry.png')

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
    _save(fig, '3_guidance.png')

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
    _save(fig, '4_power.png')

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
    _save(fig, '5_health.png')

    return M
