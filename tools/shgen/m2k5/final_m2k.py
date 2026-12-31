"""MR5 -> M2K5 morph final pass: F2 bbox/radius, CE wing-tip points, gear C4 pivots, 6C eye tests,
BSP node planes refit (06/0C/0E/10; nodes inside the gear C4 parts are local and left alone).
usage: final_m2k.py MORPHED.SH OUT.SH faces_src.json faces_new.json SRC.SH"""
import sys, json, math, struct, numpy as np, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../a4', H + '/../a6m', H + '/..']
from shlib import load, h
import morph_m2k as MO
src, dst, oldf_json, newf_json, orig = sys.argv[1:6]
dS, roS, vsS, cS, opsS = load(orig)
d, ro, vs, c, ops = load(src)
w16 = lambda p, v: struct.pack_into('<h', c, p, int(round(v)))
w32 = lambda p, v: struct.pack_into('<i', c, p, int(round(v)))
rep = {}
GEAR_CODE = (0x3863, 0x3AF6)                      # bufs 1..3 (C4 parts in local coordinates) and their nodes
NF = {f['o']: f for f in json.load(open(newf_json))}
P = np.array([q for f in NF.values() if f['lod'] == 0 and f['buf'] not in MO.GEAR_BUFS for q in f['P']], float)
mn, mx = P.min(0), P.max(0)
f2 = 0x0E + 4 + h(c, 0x10)
R = float(np.sqrt((P ** 2).sum(1)).max())
w32(f2, max(struct.unpack_from('<i', cS, f2)[0], R * 256))
for i, v in enumerate([mn[0], mx[0], min(mn[2] - 8, h(cS, f2 + 8)), mx[2], mn[1], mx[1]]):   # up min: gear (stock value or lower)
    w16(f2 + 4 + 2 * i, math.floor(v) if i % 2 == 0 else math.ceil(v))
rep['F2 at'] = hex(f2); rep['bbox'] = [h(c, f2 + 4 + 2 * i) for i in range(6)]
for k in range(2):
    p = 0x22 + 12 * k; x, up, fw = [struct.unpack_from('<i', cS, p + 4 * i)[0] / 256 for i in range(3)]
    q = MO.F([x, fw, up]); w32(p, q[0] * 256); w32(p + 4, q[2] * 256); w32(p + 8, q[1] * 256); rep.setdefault('CE', []).append([round(v) for v in q])
# gear C4 pivots (x, up, fwd)
for p, o in opsS.items():
    if o == 'C4':
        x, up, fw = [h(cS, p + 2 + 2 * i) for i in range(3)]
        q = MO.F([x, fw, up]); w16(p + 2, q[0]); w16(p + 4, q[2]); w16(p + 6, q[1]); rep.setdefault('C4', []).append((hex(p), [round(q[0]), round(q[2]), round(q[1])]))
# 6C axis tests: p+2 axis (6 x, 8 up, 10 fwd), p+4 value
for p, o in opsS.items():
    if o != '6C' or GEAR_CODE[0] <= p < GEAR_CODE[1]: continue
    ax, v = h(cS, p + 2), h(cS, p + 4)
    if ax == 6: nv = MO.F([v, 0 if abs(v) > 8 else 30, -3 if abs(v) > 8 else 0])[0]
    elif ax == 8: nv = MO.zmap(v)
    elif ax == 10: nv = MO.NOSE - MO.pl(MO.FY, v)
    else: continue
    w16(p + 4, nv); rep.setdefault('6C', []).append((hex(p), ax, v, round(nv)))
OF = json.load(open(oldf_json))
def plane(Pp):
    Pp = np.array(Pp, float); n = np.zeros(3)
    for i in range(len(Pp)): n += np.cross(Pp[i], Pp[(i + 1) % len(Pp)])
    L = np.linalg.norm(n)
    if L < 1e-6: return None
    return n / L, Pp.mean(0)
pairs = []
for f in OF:
    if f['o'] not in NF or f['buf'] in MO.GEAR_BUFS: continue
    a = plane(f['P']); b = plane(NF[f['o']]['P'])
    if a and b: pairs.append((a, b))
F3 = lambda q: np.array(MO.F([q[0], q[1], q[2]]))
for p, o in opsS.items():
    if o not in ('06', '0C', '0E', '10') or GEAR_CODE[0] <= p < GEAR_CODE[1]: continue
    if o == '06': n = [h(cS, p + 2 + 4 * i) for i in range(3)]; dd = [h(cS, p + 4 + 4 * i) for i in range(3)]
    else:
        a = [h(cS, p + 2 + 2 * i) for i in range(4)]; ax = {'0C': (1, 2), '0E': (0, 2), '10': (0, 1)}[o]
        n = [0, 0, 0]; dd = [0, 0, 0]; n[ax[0]] = a[0]; dd[ax[0]] = a[1]; n[ax[1]] = a[2]; dd[ax[1]] = a[3]
    nu = np.array([n[0], n[2], n[1]], float)
    if np.linalg.norm(nu) == 0: continue
    nu /= np.linalg.norm(nu); P0 = -np.array([dd[0], dd[2], dd[1]], float)
    best = None
    for (fn, fc), (gn, gc) in pairs:
        dot = nu @ fn
        if abs(dot) < 0.985: continue
        dist = abs(nu @ (fc - P0))
        if dist < 1.0 and (best is None or dist < best[0]): best = (dist, dot, gn, gc)
    if best:
        _, dot, gn, gc = best; N = gn * (1 if dot > 0 else -1); A = F3(P0); pt = A - (N @ (A - gc)) * N; rep['face'] = rep.get('face', 0) + 1
    else:
        t1 = np.cross(nu, [0, 0, 1] if abs(nu[2]) < 0.9 else [1, 0, 0]); t1 /= np.linalg.norm(t1); t2 = np.cross(nu, t1)
        A = F3(P0); B = F3(P0 + 6 * t1); C = F3(P0 + 6 * t2); N = np.cross(B - A, C - A); N /= np.linalg.norm(N)
        if N @ nu < 0: N = -N
        pt = A; rep['frame'] = rep.get('frame', 0) + 1
    Nf = [N[0], N[2], N[1]]; pf = [pt[0], pt[2], pt[1]]
    if o == '06':
        for i in range(3): w16(p + 2 + 4 * i, Nf[i] * 32767); w16(p + 4 + 4 * i, -pf[i])
    else:
        ax = {'0C': (1, 2), '0E': (0, 2), '10': (0, 1)}[o]; v = [Nf[ax[0]], Nf[ax[1]]]; L = math.hypot(*v) or 1
        w16(p + 2, v[0] / L * 32767); w16(p + 4, -pf[ax[0]]); w16(p + 6, v[1] / L * 32767); w16(p + 8, -pf[ax[1]])
d[ro:ro + vs] = c; open(dst, 'wb').write(d); print(rep)
