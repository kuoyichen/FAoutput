"""stock MR5.SH (Mirage 5) -> Mirage 2000-5 (Kuoyi's colour 3-view, length 144 units).
p = [x, fwd, up] SH units. Source nose fwd 97, tail -59; target nose fwd 88, tail -56 (station s = 88 - fwd')."""
import json, sys, numpy as np
NOSE = 88.0
def pl(t, v): t = sorted(t); return float(np.interp(v, [a for a, b in t], [b for a, b in t]))
# fuselage stations: source fwd -> target station s (from the nose)
FY = [(97, 0), (67, 18), (59, 24), (48, 46), (46, 54), (31, 59), (-35, 121), (-53, 141), (-59, 144), (-90, 172.6)]
CAN = [(59, 31), (44, 50)]                       # canopy / windscreen points (|x|<=4, up>=7, 44..59)
KX = [(0, 1.0), (18, 1.05), (26, 1.28), (40, 1.25), (200, 1.25)]   # fuselage width factor by target station
KZ_UP, KZ_DN = 1.45, 0.95                       # height factor above / below the fwd axis (up 0)
# wing planform: source root x 7, LE fwd 31 -> tip x 39 LE -27, TE -35; target root x 8.75 s 59 -> tip x 40.3 s 117, TE s 121
SRC_R, SRC_T, SRC_LE_R, SRC_LE_T, SRC_TE = 7.0, 39.0, 31.0, -27.0, -35.0
TGT_R, TGT_T, TGT_LE_R, TGT_LE_T, TGT_TE = 8.75, 40.3, 59.0, 117.0, 121.0
# fin: source root up 7 (LE fwd -12), tip up 28 (LE -50), TE fwd -59; target root up 9.5 s 99.5, tip up 33.5 s 134, TE s 143
FIN = dict(z0=7.0, z1=28.0, le0=-12.0, le1=-50.0, te=-59.0, Z0=10.15, Z1=33.5, LE0=99.5, LE1=134.0, TE=143.0)
def zmap(z): return z * (KZ_UP if z > 0 else KZ_DN)
def fus(x, y, z):
    if abs(x) <= 4 and z >= 7 and 44 <= y <= 59: s = pl(CAN, y)
    else: s = pl(FY, y)
    return [x * pl(KX, s), NOSE - s, zmap(z)]
def wing(x, y, z):
    sg = 1 if x >= 0 else -1; ax = abs(x)
    t = (ax - SRC_R) / (SRC_T - SRC_R)
    le = SRC_LE_R + t * (SRC_LE_T - SRC_LE_R); u = (le - y) / (le - SRC_TE)
    LE = TGT_LE_R + t * (TGT_LE_T - TGT_LE_R); s = LE + u * (TGT_TE - LE)
    return [sg * (TGT_R + t * (TGT_T - TGT_R)), NOSE - s, zmap(z)]
def fin(x, y, z):
    f = FIN; h = (z - f['z0']) / (f['z1'] - f['z0'])
    le = f['le0'] + h * (f['le1'] - f['le0']); u = (le - y) / (le - f['te'])
    LE = f['LE0'] + h * (f['LE1'] - f['LE0']); s = LE + u * (f['TE'] - LE)
    return [x, NOSE - s, f['Z0'] + h * (f['Z1'] - f['Z0'])]
def kind(x, y, z):
    if abs(x) <= 1 and z > 7.5 and y <= -10: return 'fin'
    if y <= 31 and (abs(x) > 8 or (abs(x) == 8 and z <= -2)): return 'wing'
    return 'fus'
FIN_BUFS = (4, 5, 6)                              # rudder poses (neutral / left / right)
def F(p, buf=0):
    x, y, z = [float(c) for c in p]
    if buf in FIN_BUFS: return fin(x, y, z)
    return {'fin': fin, 'wing': wing, 'fus': fus}[kind(x, y, z)](x, y, z)
# C4 gear pivots (x, up, fwd) and LOD1 gear points move with the point they hang from
def gear_shift(x, y, z):
    q = F([x, y, z]); return [q[0] - x, q[1] - y, q[2] - z]
def rnd(v): return int(np.floor(v + 0.5))
GEAR_BUFS = (1, 2, 3)
LOD1_GEAR = 14
if __name__ == '__main__':
    m = json.load(open(sys.argv[1])); out = {}
    pivots = {'R': (19, -2, -3), 'L': (-19, -2, -3), 'N': (0, 50, -5)}   # (x, fwd, up)
    for v in m['verts']:
        b = v['buf']
        if b in GEAR_BUFS: continue
        x, y, z = v['p']
        if b == LOD1_GEAR:   # LOD1 gear legs: rigid shift of their pivot
            k = 'N' if abs(x) < 6 else ('R' if x > 0 else 'L'); d = gear_shift(*pivots[k]); q = [x + d[0], y + d[1], z + d[2]]
        else: q = F(v['p'], b)
        q = [rnd(c) for c in q]
        if q != v['p']: out[v['id']] = q
    json.dump(out, open(sys.argv[2], 'w')); print(len(out), 'moved', file=sys.stderr)
