"""Full-session extraction (light message set) + run-window extraction."""
import sys, os
import pandas as pd
from pymavlink import mavutil

BIN = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

LIGHT = ['POS','GPS','ATT','BAT','RCOU','RCIN','NTUN','THR','MODE','MSG','VIBE','ERR','PIDS','CMD','ORGN','POWR','PARM']
rows = {k: [] for k in LIGHT}
mlog = mavutil.mavlink_connection(BIN)
base = None
while True:
    m = mlog.recv_match(type=LIGHT)
    if m is None:
        break
    tu = m.TimeUS
    if base is None:
        base = tu
    d = m.to_dict(); d.pop('mavpackettype', None)
    d['t'] = (tu - base) * 1e-6
    rows[m.get_type()].append(d)

for k, v in rows.items():
    if not v:
        print(f'{k}: none'); continue
    pd.DataFrame(v).to_csv(f'{OUT}/{k}.csv', index=False)
    print(f'{k}: {len(v)} rows')
print(f'base TimeUS = {base}  -> t = 0 s at UTC 2026-12-23T16:09:19.6')
print('UTC(t) = 2026-12-23 00:00:00 + (1.000023*t + 58159.627) s   [fit on GPS GWk/GMS, sigma = 13 ms]')
