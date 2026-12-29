"""2026-12-26_1714 — 26 Dec 2026, 17:14 — four waypoints, then SmartRTL.

Computation lives in `usvlib.py`; this module is only what is specific to this
flight: its timeline (arm/AUTO/waypoint instants from the MSG transcript), its
plan, the keys its report quotes, and its figures. Figures go to
`figures/2026-12-26_1714/` because `_save` is bound to RUN_ID.

    uv run python analysis/metrics.py --run 2026-12-26_1714
"""
from functools import partial

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import usvlib as U
from plotutil import save_fig

RUN_ID = '2026-12-26_1714'
_save = partial(save_fig, run_id=RUN_ID)

def run():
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
        # `path_len` sums |Δposition| at 50 Hz and therefore also sums the position
        # noise (~20 % on this slow track). `path_from_speed` integrates the GNSS
        # (Doppler) speed, which has no such bias: it is the honest measure of the distance flown.
        'path_a_doppler_m': round(U.path_from_speed(ga), 2),
        'path_b_doppler_m': round(U.path_from_speed(gb), 2),
        'ratio_a_doppler': round(U.path_from_speed(ga) / sum(planned), 2),
        'ratio_b_doppler': round(U.path_from_speed(gb) / U.path_from_speed(ga), 2),
        'path_jitter_m': round(pa - U.path_from_speed(ga), 2),
        'path_jitter_pct': round(100 * (pa - U.path_from_speed(ga)) / U.path_from_speed(ga), 0),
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
        pd_ = U.path_from_speed(U.win(gps, t0, t1))
        legs.append(dict(
            leg=i + 1, dur=round(d, 1), n=int(len(wc)),
            plan_m=round(planned[i], 2), path_m=round(pl, 2), ratio=round(pl / planned[i], 2),
            path_dop_m=round(pd_, 2), ratio_dop=round(pd_ / planned[i], 2),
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
    _save(fig, '1_trajectory.png')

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
    _save(fig, '2_smartrtl.png')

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
    _save(fig, '3_guidance.png')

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
    _save(fig, '4_power.png')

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
    _save(fig, '5_health.png')

    return M
