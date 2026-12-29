"""argus_v1 — the single home of every metric used in the reports.

Why this file exists: before it, the same formula (cross-track RMS, differential,
energy, GNSS spread, drift vector, harmonic fit) was written 3-4 times inside
`0[5-9]_metrics_*.py`, and re-derived a 5th time inside the notebook builders.
Every divergence found in the 2026-12-29 review (+0.0002 vs -0.0020 m/s,
45.33 vs 43.92 m, 94.9 vs 95.0 s, 34.23 vs 34.19 m) came from that. A metric is
now defined exactly once, with its unit in the key or in the docstring.

Two rules, so that the file stays useful:
  * no plotting here  — this module never imports matplotlib;
  * no paths from the cwd — `paths.py` resolves everything from ROOT, so
    scripts run from anywhere (`uv run python analysis/metrics.py --run ...`).

Units are in the key names: `_m` metre, `_s` second, `_wh` watt-hour, `_us`
microsecond, `_deg` degree, `pct` percent of full scale, `_ms` m/s.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import paths as P

ROOT, FIG, REPORTS, CACHE = P.ROOT, P.FIG, P.REPORTS, P.CACHE

M_PER_DEG = 111_320.0          # local flat-earth scale, good to 0.1 % over 1 km

# --------------------------------------------------------------------------- sessions
# UTC anchors are least-squares fits of GPS.GWk/GMS against boot-relative t; the
# residual sigma is 13 ms (23 Dec) and 14 ms (26 Dec). The slope is not 1.0 because
# the FMU clock runs ~2e-5 fast.
SESSIONS = {
    '2026-12-23': dict(day='2026-12-23', slope=1.000023, off=58159.627, lat=41.5047,
                       cache='2026-12-23', tlog='2026-12-23', note='sigma 13 ms'),
    '2026-12-26': dict(day='2026-12-26', slope=1.0000211, off=59183.221, lat=41.5052,
                       cache='2026-12-26', tlog='2026-12-26', note='sigma 14 ms'),
}


def session(name: str) -> dict:
    s = dict(SESSIONS[name])
    s['day'] = pd.Timestamp(s['day'])
    s['dir'] = CACHE / s['cache']        # data/cache/<date>/
    s['raw'] = P.RAW / s['tlog']          # data/raw/<date>/
    return s


# The message types the cache holds: the union of what the 5 runs and their
# notebooks read. One list, so a cache built by any entry point serves all of them
# (`make clean` must not be able to leave a half-populated cache behind).
MSGS = ['POS', 'GPS', 'ATT', 'BAT', 'RCOU', 'RCIN', 'NTUN', 'THR', 'MODE', 'MSG',
        'VIBE', 'ERR', 'PIDS', 'CMD', 'ORGN', 'POWR', 'PARM', 'PARAM']


def build_cache(s: dict, verbose: bool = True):
    """Parse the session's .BIN into data/cache/<date>/ (idempotent, ~2 min)."""
    bins = sorted(s['raw'].glob('*.BIN'))
    if not bins:
        raise FileNotFoundError(f'nenhum .BIN em {P.rel(s["raw"])}')
    if verbose:
        print(f'cache ausente: a analisar {P.rel(bins[0])} ...')
    return parse(bins[0], s['dir'], MSGS, verbose=verbose)


def load(s: dict, name: str) -> pd.DataFrame:
    """Read one message type from the CSV cache, building the cache if absent."""
    csv = s['dir'] / f'{name}.csv'
    if not csv.exists():
        build_cache(s)
    if not csv.exists():
        raise FileNotFoundError(
            f'{P.rel(csv)} does not exist — message {name!r} is not in the .BIN '
            f'de {s["cache"]}; ver MSGS em analysis/usvlib.py')
    return pd.read_csv(csv)


def parse(bin_path, out_dir, types, verbose=True):
    """DataFlash `.BIN` -> one CSV per message type, with t = 0 at the first TimeUS.

    Kept here (not in a separate script) because the cache layout is a library
    detail: `make metrics` and the notebooks both go through `build_cache`/`load`,
    so `make clean && make metrics` regenerates it from data/raw/ alone.
    """
    from pymavlink import mavutil
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = {k: [] for k in types}
    base = None
    mlog = mavutil.mavlink_connection(str(bin_path))
    while True:
        m = mlog.recv_match(type=types)
        if m is None:
            break
        tu = m.TimeUS
        if base is None:
            base = tu
        d = m.to_dict()
        d.pop('mavpackettype', None)
        d['t'] = (tu - base) * 1e-6
        rows[m.get_type()].append(d)
    for k, v in rows.items():
        if v:
            pd.DataFrame(v).to_csv(out_dir / f'{k}.csv', index=False)
            if verbose:
                print(f'{k}: {len(v)} rows')
    if verbose:
        print(f'base TimeUS = {base}')
    return base


# ------------------------------------------------------------------------- time base
def utc(s, t, slope=None, off=None):
    """Boot-relative seconds -> absolute UTC (pandas Timestamp)."""
    sl = s['slope'] if slope is None else slope
    of = s['off'] if off is None else off
    t = np.asarray(t, dtype=float)
    return s['day'] + pd.to_timedelta(sl * t + of, unit='s')


def utc_s(s, t) -> float:
    """Seconds since local midnight, for window arithmetic on absolute times."""
    return float((pd.Timestamp(t) - s['day']).total_seconds())


def hms(s, t):
    """HH:MM:SS, or a list of them."""
    u = utc(s, t)
    if np.ndim(t) == 0:
        return u.strftime('%H:%M:%S')
    return [x.strftime('%H:%M:%S') for x in u]


def fit_timebase(s, gps=None):
    """Least-squares UTC anchor from GPS.GWk/GMS — measured, not assumed.

    Returns (slope, off, residual_sigma_ms). Used by the 1650 try-out metrics,
    which deliberately carries no hard-coded offset.
    """
    g = load(s, 'GPS') if gps is None else gps
    epoch = pd.Timestamp('1980-01-06')
    tabs = (epoch + pd.to_timedelta(g.GWk * 7, unit='D')
            + pd.to_timedelta(g.GMS, unit='ms') - s['day']).dt.total_seconds().to_numpy()
    A = np.vstack([g.t.to_numpy(), np.ones(len(g))]).T
    slope, off = np.linalg.lstsq(A, tabs, rcond=None)[0]
    resid = tabs - (slope * g.t.to_numpy() + off)
    return float(slope), float(off), float(resid.std() * 1e3)


# --------------------------------------------------------------------------- geometry
def win(df, a, b):
    """[a, b] closed slice on the boot-relative clock."""
    return df[(df.t >= a) & (df.t <= b)].copy()


def win_open(df, a, b):
    """[a, b) slice — used where a sample on the boundary would be counted twice."""
    return df[(df.t >= a) & (df.t < b)].copy()


def enu(df, lat0, lon0):
    """Local east/north in metres for a lat/lng frame."""
    return ((df.Lng - lon0) * M_PER_DEG * np.cos(np.radians(lat0)),
            (df.Lat - lat0) * M_PER_DEG)


def dist_m(p, q, lat):
    """Distance between two (lat, lng) points, in metres."""
    return float(np.hypot((q[0] - p[0]) * M_PER_DEG,
                          (q[1] - p[1]) * M_PER_DEG * np.cos(np.radians(lat))))


def path_len(df, lat):
    """Path length from consecutive positions — the flown distance."""
    s = np.hypot(np.diff(df.Lat.values) * M_PER_DEG,
                 np.diff(df.Lng.values) * M_PER_DEG * np.cos(np.radians(lat)))
    return float(s.sum())


def path_from_speed(g):
    """Path length by integrating GPS ground speed — used where the position trace
    is noisier than the Doppler speed (short, slow legs)."""
    dt = np.diff(g.t.to_numpy(), prepend=g.t.iloc[0])
    return float(np.sum(g.Spd.to_numpy() * dt))


def planned_legs(plan, keys, lat):
    """Leg lengths from the uploaded plan, as {item: (lat, lng)}."""
    return [dist_m(plan[keys[i]], plan[keys[i + 1]], lat) for i in range(len(keys) - 1)]


# --------------------------------------------------------------------------- nav frame
def add_nav(ntun):
    """Add yaw_deg / brg_deg / h_err to an NTUN frame.

    NTUN.Yaw is centi-degrees, NTUN.WpBrg is degrees in this build (V4.7.3); the
    asymmetry is real and is the classic source of a 100x heading error.
    """
    ntun = ntun.copy()
    ntun['yaw_deg'] = ntun.Yaw / 100.0
    ntun['brg_deg'] = ntun.WpBrg
    ntun['h_err'] = ((ntun.yaw_deg - ntun.brg_deg + 180) % 360) - 180
    return ntun


def yaw_rate(att):
    """(RMS, peak) yaw rate in deg/s from ATT.Yaw."""
    if len(att) < 10:
        return (None, None)
    y = np.unwrap(np.radians(att.Yaw.to_numpy()))
    r = np.degrees(np.gradient(y, att.t.to_numpy()))
    return (round(float(np.sqrt((r ** 2).mean())), 2), round(float(np.abs(r).max()), 2))


def course_match(att, gps, min_spd=0.13):
    """ATT.Yaw against GPS.GCrs, sample by sample (nearest within 300 ms).

    Only samples above `min_spd` count: GCrs is undefined when the hull is still.
    Returns a frame with columns t, GCrs, Spd, Yaw, err (deg, wrapped to +-180).
    """
    mc = pd.merge_asof(gps[['t', 'GCrs', 'Spd']].sort_values('t'),
                       att[['t', 'Yaw']].sort_values('t'), on='t',
                       direction='nearest', tolerance=0.3)
    mc['err'] = ((mc.Yaw - mc.GCrs + 180) % 360) - 180
    return mc[mc.Spd > min_spd].copy()


def tls_resid(df):
    """Total-least-squares straightness of a leg: (rms, max) perpendicular residual, m.

    A crab (hull pointing off the track) moves the position trace off the straight
    line; a 45 deg crab over a 14 m leg would leave metres, not millimetres.
    """
    M = np.column_stack([df.E.to_numpy(), df.N.to_numpy()])
    Mc = M - M.mean(0)
    _, _, vt = np.linalg.svd(Mc, full_matrices=False)
    r = Mc @ vt[1]
    return float(r.std()), float(np.abs(r).max())


# ------------------------------------------------------------------- metric blocks
def _r(x, n):
    return round(float(x), n)


def cte_block(n, abs_key='cte_absmean'):
    """Cross-track error statistics, m. `abs_key` keeps each report's spelling."""
    return {'cte_mean': _r(n.XTrack.mean(), 3),
            abs_key: _r(n.XTrack.abs().mean(), 3),
            'cte_rms': _r(np.sqrt((n.XTrack ** 2).mean()), 3),
            'cte_max': _r(n.XTrack.abs().max(), 3)}


def speed_block(g, th):
    """Speed, m/s: GNSS Doppler, commanded and EKF-fused."""
    return {'spd_mean': _r(g.Spd.mean(), 3), 'spd_max': _r(g.Spd.max(), 3),
            'spd_p95': _r(g.Spd.quantile(.95), 3),
            'cmd_spd_mean': _r(th.DesSpeed.mean(), 3),
            'ekf_spd_mean': _r(th.Speed.mean(), 3), 'ekf_spd_max': _r(th.Speed.max(), 3)}


def pwm_block(r):
    """C1/C3 PWM statistics in microseconds; authority is % of the +-400 us band."""
    d = r.C1 - r.C3
    return {'c1_min': int(r.C1.min()), 'c1_max': int(r.C1.max()), 'c1_mean': _r(r.C1.mean(), 1),
            'c3_min': int(r.C3.min()), 'c3_max': int(r.C3.max()), 'c3_mean': _r(r.C3.mean(), 1),
            'diff_min': int(d.min()), 'diff_max': int(d.max()), 'diff_mean': _r(d.mean(), 1)}


def authority_pct(r, band=400):
    """Peak |C1-C3| as a percentage of the +-400 us half-band."""
    return _r(np.abs(r.C1 - r.C3).max() / band * 100, 1)


def battery_block(b):
    """Pack statistics over the window; EnrgTot is ArduPilot's own Wh counter."""
    return {'volt_start': _r(b.Volt.iloc[0], 2), 'volt_end': _r(b.Volt.iloc[-1], 2),
            'volt_min': _r(b.Volt.min(), 2),
            'curr_mean': _r(b.Curr.mean(), 2), 'curr_max': _r(b.Curr.max(), 2),
            'energy_wh': _r(b.EnrgTot.iloc[-1] - b.EnrgTot.iloc[0], 3)}


def gnss_block(g):
    """Satellite count, HDOP and fix status (3 = 3D, 4 = DGPS, 6 = RTK fixed)."""
    return {'sats_min': int(g.NSats.min()), 'sats_mean': _r(g.NSats.mean(), 1),
            'sats_max': int(g.NSats.max()),
            'hdop_min': _r(g.HDop.min(), 2), 'hdop_max': _r(g.HDop.max(), 2),
            'fix_status': sorted(int(x) for x in g.Status.unique())}


def vibe_block(vibe, t0, t1):
    """Vibration peak and clip count — a clip is the accelerometer saturating."""
    v = win(vibe, t0, t1)
    return {'vibe_max': _r(v[['VibeX', 'VibeY', 'VibeZ']].max().max(), 3),
            'vibe_clip': int(v.Clip.sum())}


def attitude_block(att, t0, t1, stat='sd'):
    """Roll/pitch spread. `stat='median'` or `'sd'` — whichever the report quotes."""
    a = win(att, t0, t1)
    if stat == 'median':
        return {'roll_med': _r(a.Roll.median(), 2), 'roll_sd': _r(a.Roll.std(), 2),
                'pitch_med': _r(a.Pitch.median(), 2), 'pitch_sd': _r(a.Pitch.std(), 2)}
    return {'roll_sd': _r(a.Roll.std(), 2), 'roll_max': _r(a.Roll.abs().max(), 2),
            'pitch_sd': _r(a.Pitch.std(), 2), 'pitch_max': _r(a.Pitch.abs().max(), 2)}


def yaw_course_block(mc, prefix='yaw_course_err'):
    """Heading minus GNSS course, deg — the C1 anomaly metric."""
    return {f'{prefix}_mean': _r(mc.err.mean(), 1), f'{prefix}_sd': _r(mc.err.std(), 1),
            f'{prefix}_p5': _r(np.percentile(mc.err, 5), 1),
            f'{prefix}_p95': _r(np.percentile(mc.err, 95), 1),
            f'{prefix}_gt20_pct': _r((mc.err.abs() > 20).mean() * 100, 1)}


# ------------------------------------------------------------------------ per leg
def leg_stats(ntun, thr, rcou, mc, gps, t0, t1, lat,
              drop_wpdist=2.0, plan_m=None, with_path=False):
    """One leg, measured two ways.

    `whole` = corner to corner with samples closer than `drop_wpdist` removed (the
    arrival manoeuvre is not cruising); `cruise` = the middle 40 % of the leg, the
    only window that is comparable between runs of different corner density.
    """
    d = t1 - t0
    w = ntun[(ntun.t >= t0) & (ntun.t <= t1)]
    w = w[w.WpDist > drop_wpdist]
    c = ntun[(ntun.t >= t0 + 0.35 * d) & (ntun.t <= t0 + 0.75 * d)]
    cc = mc[(mc.t >= t0 + 0.35 * d) & (mc.t <= t0 + 0.75 * d)]
    tt = thr[(thr.t >= t0 + 0.35 * d) & (thr.t <= t0 + 0.75 * d)]
    rr = rcou[(rcou.t >= t0 + 0.35 * d) & (rcou.t <= t0 + 0.75 * d)]
    out = dict(dur=_r(d, 1), n=int(len(w)),
               brg=_r(w.brg_deg.median(), 1),
               h_mean_w=_r(w.h_err.mean(), 1),
               h_rms_w=_r(np.sqrt((w.h_err ** 2).mean()), 1),
               h_max_w=_r(w.h_err.abs().max(), 1),
               cte_rms_w=_r(np.sqrt((w.XTrack ** 2).mean()), 3),
               cte_max_w=_r(w.XTrack.abs().max(), 3),
               h_mean_c=_r(c.h_err.mean(), 1) if len(c) else None,
               h_rms_c=_r(np.sqrt((c.h_err ** 2).mean()), 1) if len(c) else None,
               cte_rms_c=_r(np.sqrt((c.XTrack ** 2).mean()), 3),
               cte_mean_c=_r(c.XTrack.mean(), 3),
               cog_c=_r(cc.GCrs.mean(), 1) if len(cc) else None,
               yaw_c=_r(cc.Yaw.mean(), 1) if len(cc) else None,
               err_c=_r(cc.err.mean(), 1) if len(cc) else None,
               tar_c=_r(tt.DesSpeed.mean(), 3),
               act_c=_r(tt.Speed.mean(), 3),
               thr_c=_r(tt.ThrOut.mean(), 2),
               diff_c=_r((rr.C1 - rr.C3).mean(), 1))
    if plan_m is not None:
        out['plan_m'] = _r(plan_m, 2)
    if with_path:
        s = win(gps, t0, t1)
        out['path_m'] = _r(path_len(s, lat), 2)
        if plan_m:
            out['ratio'] = _r(path_len(s, lat) / plan_m, 2)
    return out


def legs_table(ntun, thr, rcou, mc, gps, windows, lat, names=None, **kw):
    """Several legs of one or more runs, as a list of dicts (report table shape).

    `windows` maps a run label -> (t_AUTO, t_WP1, ... , t_WPn). Pass `names` to
    carry the run label into each row (the 12-leg pooled analysis needs it).
    """
    rows = []
    for label, T in windows.items():
        for i in range(len(T) - 1):
            row = leg_stats(ntun, thr, rcou, mc, gps, T[i], T[i + 1], lat,
                            plan_m=(kw['plan'][i] if kw.get('plan') else None),
                            with_path=kw.get('with_path', False))
            row['leg'] = i + 1
            if names:
                row['run'] = label
            rows.append(row)
    return rows


# ------------------------------------------------------------------------- ambient
def drift_windows(pos, rcou, windows, lat, min_rows=50, min_s=30.0):
    """Free-drift vector per quiet window: (list of dicts, duration-weighted mean).

    The hull is unpowered, so a coherent displacement is current plus residual
    momentum. Windows shorter than `min_s` or with a POS gap are dropped, not
    averaged — a 3 s window is pure noise.
    """
    out = []
    for w in windows:
        t0, t1, label = w[0], w[1], w[2]
        s = pos[(pos.t >= t0) & (pos.t <= t1)]
        if len(s) < min_rows or (s.t.iloc[-1] - s.t.iloc[0]) < min_s:
            continue
        e = (s.Lng - s.Lng.iloc[0]) * M_PER_DEG * np.cos(np.radians(lat))
        nn = (s.Lat - s.Lat.iloc[0]) * M_PER_DEG
        dt = s.t.iloc[-1] - s.t.iloc[0]
        ve, vn = float(e.iloc[-1] / dt), float(nn.iloc[-1] / dt)
        rr = rcou[(rcou.t >= t0) & (rcou.t <= t1)]
        out.append(dict(window=label, dur_s=_r(dt, 1), ve=_r(ve, 4), vn=_r(vn, 4),
                        mag=_r(np.hypot(ve, vn), 4),
                        dir_deg=round(float((np.degrees(np.arctan2(ve, vn)) + 360) % 360), 0),
                        pwm_c1=round(float(rr.C1.mean()), 0) if len(rr) else None,
                        pwm_c3=round(float(rr.C3.mean()), 0) if len(rr) else None))
    if not out:
        return out, None
    wts = np.array([d['dur_s'] for d in out])
    ve = float(np.sum([d['ve'] * d['dur_s'] for d in out]) / wts.sum())
    vn = float(np.sum([d['vn'] * d['dur_s'] for d in out]) / wts.sum())
    mean = dict(ve=_r(ve, 4), vn=_r(vn, 4), mag=_r(np.hypot(ve, vn), 4),
                dir_deg=round(float((np.degrees(np.arctan2(ve, vn)) + 360) % 360), 0),
                n_windows=len(out), total_s=_r(wts.sum(), 0))
    return out, mean


def kept_windows(windows, pos, min_rows=50, min_s=30.0):
    """The subset of `windows` that `drift_windows` did not drop — same test, one place."""
    out = []
    for w in windows:
        s = pos[(pos.t >= w[0]) & (pos.t <= w[1])]
        if len(s) >= min_rows and (s.t.iloc[-1] - s.t.iloc[0]) >= min_s:
            out.append(w)
    return out


def harmonic_fit(df, y, xcol='brg'):
    """First-harmonic fit y = c0 + c_sin sin(bearing) + c_cos cos(bearing).

    Used for 'thrust needed vs heading': a real current shows up as a sinusoidal
    term whose amplitude is 0.5 * rho * Cd * A * |u|^2 in thrust units.
    """
    th = np.radians(np.asarray(df[xcol], dtype=float))
    X = np.column_stack([np.ones(len(df)), np.sin(th), np.cos(th)])
    y = np.asarray(y, dtype=float)
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ c
    return dict(c0=_r(c[0], 3), c_sin=_r(c[1], 3), c_cos=_r(c[2], 3),
                mag=_r(np.hypot(c[1], c[2]), 3),
                dir_deg=round(float((np.degrees(np.arctan2(c[1], c[2])) + 360) % 360), 0),
                r2=_r(1 - res.var() / y.var(), 2), res_sd=_r(res.std(), 4))


def linear_fit(x, y):
    """y = slope*x + intercept with R^2 — the thruster-differential law."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = np.column_stack([x, np.ones(len(x))])
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ c
    return dict(slope=_r(c[0], 2), intercept=_r(c[1], 1), r2=_r(1 - res.var() / y.var(), 5),
                resid_sd=_r(res.std(), 2), n=int(len(x)))


def handover_ladder(ntun, handovers, before=1.0, after=0.6):
    """How close to the waypoint the firmware declares arrival.

    `handovers` is [(label, t_end)] read from MSG ("Reached waypoint #n"). Returns
    WpDist 1 s before, at the last sample, and the peak in the 0.6 s after the
    switch — this is what showed that WP_RADIUS (3 m) is *not* the criterion.
    """
    out = []
    for label, tw in handovers:
        w = ntun[(ntun.t >= tw - before) & (ntun.t < tw)]
        post = ntun[(ntun.t >= tw) & (ntun.t <= tw + after)]
        out.append(dict(handover=label, t_end=_r(tw, 2),
                        wpdist_1s_before=_r(w.WpDist.iloc[0], 2) if len(w) else None,
                        wpdist_last=_r(w.WpDist.iloc[-1], 2) if len(w) else None,
                        wpdist_after_switch=_r(post.WpDist.max(), 2) if len(post) else None))
    return out
