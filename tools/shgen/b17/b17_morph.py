#!/usr/bin/env python3
"""B-17 step 3: reshape stock A47.SH (Breguet Atlantic) to the B-17 three-view (overlay method, 10 units/m).

Every byte stays where it is (same file size); only coordinates, normals and plane values change:
  * main LOD (253 vertices): explicit per-region rules measured on the three-view
      fuselage  - stations remapped in fwd, cross-section scaled into the B-17 envelope (top/bottom/half width)
      wing      - span remapped, chord fraction kept between the new LE/TE lines, dihedral 0.04
      nacelle   - rigid: centre x 45 -> 30.9, length x0.58, section x0.82
      propeller - disc radius x0.69 about the hub
      tailplane / fin - explicit corner targets
  * everything else (medium / low LOD, gear, node planes, wing-tip lines, 7A point) through a thin-plate RBF
    fitted to the main-LOD old -> new pairs (symmetric in x)
  * gear (C4 parts + medium-LOD gear buffer): moved only sideways / fore-aft, height kept (wheels on ground)
  * FC normals and plane points recomputed from the new vertices, F6 vertex normals and BSP planes (06, 0C,
    0E, 10, 6C) transformed with the inverse-transpose Jacobian at a point on the plane
  * F2 bbox / header ranges updated
Writes the geometry the 4-engine generator needs (a47_4eng.py --geom) as JSON next to the output.

Usage: python3 b17_morph.py SH/A47.SH out.SH geom.json
"""
import json, math, os, struct, sys
import numpy as np
from scipy.interpolate import RBFInterpolator
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections

h = lambda c, p: struct.unpack_from('<h', c, p)[0]
H = lambda c, p: struct.unpack_from('<H', c, p)[0]
pw = lambda v: int(math.floor(abs(v) + 0.5)) * (1 if v >= 0 else -1)

# ---------------------------------------------------------------- measurements (three-view, 10 units/m)
F_OLD = [-194, -154, -149, -73, -5, 64, 70, 84, 100, 104]
F_NEW = [-162, -158, -155, -95, -42, 22, 27, 40, 60, 63]
ENV_OLD = [(-194, 13, 10, 1), (-149, 17, 4, 5), (-73, 20, -18, 14), (-5, 20, -18, 14), (64, 20, -18, 14),
           (70, 14, -17, 14), (84, 9, -15, 12), (100, 3, -9, 5), (104, -3, -3, 1)]      # f, top, bottom, half w
ENV_NEW = [(-162, 5, -1, 3), (-155, 6.5, -2.5, 6.6), (-139, 9, -4, 7.9), (-112, 12, -7, 10), (-95, 13, -9, 11),
           (-42, 14.7, -12.9, 12), (22, 14.7, -12.9, 12), (31, 14.4, -12.9, 11.5), (41, 11, -12.9, 11),
           (52, 8, -11, 10), (60, 6, -5, 7), (63, 2, 0, 1)]
SPAN_OLD = [13, 45, 95, 173, 184]
SPAN_NEW = [11.4, 30.9, 65.9, 155, 160]
LE_N = lambda X: 14.7 + (X - 11.4) * (-20.5 / 142)
TE_N = lambda X: -42 + (X - 11.4) * (12.4 / 142)
LE_O = lambda x: 23 + (x - 12) * (7 - 23) / 161
TE_O = lambda x: np.interp(x, [12, 123, 173], [-18, -14, -12])
DIHED = 0.04
WING_U = lambda u, X: 0.75 * u - 0.3 + DIHED * (X - 11.4)     # thickness x0.75 like the fuselage section
NAC_X, NAC_F0, NAC_FS, NAC_S = 30.9, 33.6, 0.58, 0.82       # nacelle: centre x, cowl front (old f 58), scales
NAC_U = lambda u: -3.72 + (u + 2.5) * NAC_S
PROP_S = 0.69
OUTER_X, OUTER_F = 65.9, 27.4                                # outer nacelle centre / cowl front
FUS = set()
WROOT = {37, 38, 43, 46, 58, 79, 183, 182, 185, 211, 200, 210}
PROP = set(range(95, 113)) | set(range(231, 252))
STAB = {88: (8, -107.4), 89: (6, -146.8), 87: (64, -120), 90: (64, -136),
        168: (-8, -107.4), 167: (-6, -146.8), 165: (-64, -120), 166: (-64, -136)}
STAB_U = 9.5
FIN = {124: (-40, 14.7), 120: (-106, 19), 121: (-106, 12.3), 117: (-127, 47.5), 118: (-138, 46),
       123: (-145.5, 44), 119: (-141, 13), 122: (-155, 12), 125: (-157, 9)}     # 120 per Kuoyi B17_4
FIX = {159: (0, 22, 18)}           # Kuoyi B17_4: cockpit roof up
# wing tip pods (A47 ECM pods) -> small rounded wing tip
TIP = {115: (155.5, -4.5), 113: (159.5, -8), 114: (159.5, -27), 116: (155.5, -31)}
OLDTIP = {115: (173, 15), 113: (184, 15), 114: (184, -17), 116: (173, -17)}
JUNC = set()                       # nacelle-box vertices that wing faces use: follow the wing, not the nacelle


def env(tab, f):
    fs = [t[0] for t in tab]
    return [float(np.interp(f, fs, [t[k] for t in tab])) for k in (1, 2, 3)]


def fmap(f): return float(np.interp(f, F_OLD, F_NEW, left=F_NEW[0] + (f - F_OLD[0]) * 0.8))


def main_rule(i, v):
    x, f, u = v; ax = abs(x); sx = -1 if x < 0 else 1
    if i in FIX: return FIX[i]
    if ax > 172 and abs(u) < 1 and (f > 8 or f < -13):          # tip pod corners (both sides)
        k = min(TIP, key=lambda t: abs(OLDTIP[t][0] - ax) + abs(OLDTIP[t][1] - f))
        return (sx * TIP[k][0], TIP[k][1], WING_U(u, TIP[k][0]))
    if i in FIN:
        F, U = FIN[i]; return (0, F, U)
    if i in STAB:
        X, F = STAB[i]; return (X, F, STAB_U)
    nac = (35 <= ax <= 60 and -18 <= f <= 70 and u > -13) and i not in JUNC
    if i in PROP:
        F = NAC_F0 + (f - 58) * NAC_FS
        return (sx * (NAC_X + (ax - 45) * PROP_S), F, NAC_U(-3) + (u + 3) * PROP_S)
    if nac:
        if f <= -16:      # rear ring (ends mid-chord on the B-17): pinch it to a point inside the wing
            um = WING_U(-4.5, NAC_X)
            return (sx * (NAC_X + (ax - 45) * NAC_S * 0.3), NAC_F0 + (f - 58) * NAC_FS, um + (NAC_U(u) - NAC_U(-2.5)) * 0.3)
        return (sx * (NAC_X + (ax - 45) * NAC_S), NAC_F0 + (f - 58) * NAC_FS, NAC_U(u))
    if ax <= 14 and i not in WROOT:                               # fuselage
        F = fmap(f); to, bo, wo = env(ENV_OLD, f); tn, bn, wn = env(ENV_NEW, F)
        if to - bo < 1: U = (tn + bn) / 2
        else: U = bn + (u - bo) / (to - bo) * (tn - bn)
        return (x * wn / max(wo, 1), F, U)
    # wing (incl. roots, tip pods, under-wing patch)
    X = float(np.interp(ax, SPAN_OLD, SPAN_NEW))
    lo, to = LE_O(ax), float(TE_O(ax)); c = (lo - f) / (lo - to)
    if ax > 172: c = min(1, max(0, c))
    F = LE_N(X) - c * (LE_N(X) - TE_N(X))
    if i in WROOT:        # root: stays on the fuselage side (same cross-section map as the fuselage at F)
        to_, bo, wo = env(ENV_OLD, f); tn, bn, wn = env(ENV_NEW, F)
        return (x * wn / wo, F, bn + (u - bo) / (to_ - bo) * (tn - bn))
    return (sx * X, F, WING_U(u, X))


# ---------------------------------------------------------------- bytecode walk with vertex-buffer state
def walk(c, starts):
    """DFS like FA's interpreter.  Returns dict of records keyed by address with the slot table and C4 frame."""
    rec = {}; seen = set()
    stack = [(s, {}, None) for s in starts]
    while stack:
        p, slots, frame = stack.pop()
        while True:
            if p in seen or not (0 <= p < len(c) - 1): break
            seen.add(p); op = c[p]
            if op == 0x1E: break
            if op == 0xBC: p += 2; continue
            if op == 0x38: stack.append((p + 3 + h(c, p + 1), slots, frame)); break
            if op not in (0xFC, 0xF6) and c[p + 1] != 0: raise SystemExit('unknown op at %x' % p)
            if op == 0: break
            if op == 0x82:
                n, t = H(c, p + 2), H(c, p + 4)
                slots = dict(slots)
                for k in range(n): slots[t // 8 + k] = (p, k)
                rec[p] = ('82', frame, n, t // 8); p += 6 + 6 * n
            elif op == 0xFC:
                fl = H(c, p + 1); q = p + 5
                if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
                k = c[q]; q += 1
                idx = [H(c, q + 2 * j) for j in range(k)] if fl & 0x400 else list(c[q:q + k])
                q += 2 * k if fl & 0x400 else k
                if fl & 4: q += k * (2 if fl & 0x100 else 4)
                rec[p] = ('FC', frame, [slots.get(i) for i in idx]); p = q
            elif op == 0xF6: rec[p] = ('F6', frame, slots.get(H(c, p + 1))); p += 7
            elif op == 0x06:
                rec[p] = ('06', frame, p + 16 + h(c, p + 14), p + 18 + h(c, p + 16))
                stack += [(p + 16 + h(c, p + 14), slots, frame), (p + 18 + h(c, p + 16), slots, frame)]; p += 18
            elif op in (0x0C, 0x0E, 0x10):
                rec[p] = ('%02X' % op, frame, p + 12 + h(c, p + 10), p + 14 + h(c, p + 12))
                stack += [(p + 12 + h(c, p + 10), slots, frame), (p + 14 + h(c, p + 12), slots, frame)]; p += 14
            elif op == 0x6C:
                rec[p] = ('6C', frame, p + 8 + h(c, p + 6), p + 10 + h(c, p + 8))
                stack += [(p + 8 + h(c, p + 6), slots, frame), (p + 10 + h(c, p + 8), slots, frame)]; p += 10
            elif op == 0x12: stack.append((p + 4 + h(c, p + 2), slots, frame)); p += 4
            elif op == 0x48: stack.append((p + 4 + h(c, p + 2), slots, frame)); break
            elif op == 0x40:
                n = H(c, p + 2)
                for j in range(n): q = p + 4 + 2 * j; stack.append((q + h(c, q), slots, frame))
                break
            elif op == 0xC4:
                rec[p] = ('C4', frame); t = p + 16 + h(c, p + 14)
                stack.append((t, slots, p)); p += 16
            elif op == 0xC8: stack.append((p + 8 + h(c, p + 6), slots, frame)); p += 8
            elif op == 0xA6: stack.append((p + 6 + h(c, p + 2), slots, frame)); p += 6
            elif op == 0x96: p += 6
            elif op in (0xD0, 0xE0): p += 4
            elif op == 0x7A: rec[p] = ('7A', frame); p += 10
            elif op == 0x78: p += 12
            elif op == 0x42:
                q = p + 2
                while c[q]: q += 1
                p = q + 1
            elif op == 0xE2: p += 16
            elif op == 0xCE: rec[p] = ('CE', frame); p += 0x28
            elif op == 0xF2: rec[p] = ('F2', frame); p += 4
            elif op == 0xF0:
                # stock A47 F0 stubs: follow every push imm32 that points into the bytecode (not the thunk)
                import capstone
                for ins in capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(bytes(c[p + 2:p + 400]), p + 2):
                    if ins.mnemonic == 'push' and ins.op_str.startswith('0x'):
                        v = int(ins.op_str, 16) - 0x1000
                        if 0 < v < len(c) and c[v:v + 2] != b'\xff\x25': stack.append((v, slots, frame))
                    if ins.mnemonic == 'ret': break
                break
            else: raise SystemExit('unhandled op %02x at %x' % (op, p))
    return rec


def reach_faces(c, rec, starts):
    """face records (from the full walk) reachable from the given addresses"""
    sub = walk(c, starts)
    return [rec[p] for p, r in sub.items() if r[0] == 'FC' and p in rec]


def main():
    src, dst, gj = sys.argv[1:4]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    ro = code['ro']; c = bytearray(d[ro:ro + code['vs']]); c0 = bytes(c)
    rec = walk(c, [0x80, 0x2fb3, 0x3bee, 0x0e, 0x12, 0x44])
    bufs = {p: r for p, r in rec.items() if r[0] == '82'}
    V = {}      # (buf, k) -> old local position (x, f, u)
    for p, r in bufs.items():
        for k in range(r[2]): V[(p, k)] = np.array(struct.unpack_from('<3h', c, p + 6 + 6 * k), float)
    # ---- main LOD explicit targets
    MAIN = 0x80
    old = np.array([V[(MAIN, k)] for k in range(253)])
    from sh_subdivide import parse_face as _pf
    for p, r in rec.items():
        if r[0] == 'FC' and r[1] is None and all(k and k[0] == MAIN for k in r[2]) and c0[p + 3] == 108:
            for k in r[2]:
                x_, f_, u_ = old[k[1]]
                if 35 <= abs(x_) <= 60 and k[1] not in PROP: JUNC.add(k[1])
    print('junction vertices (wing rule)', sorted(JUNC))
    new = np.array([main_rule(k, old[k]) for k in range(253)])
    # T-junctions: a vertex that lay on another face's edge in the stock model stays on that edge
    edges = set()
    for p, r in rec.items():
        if r[0] == 'FC' and r[1] is None and all(k and k[0] == MAIN for k in r[2]):
            ks = [k[1] for k in r[2]]
            for j in range(len(ks)): edges.add(tuple(sorted((ks[j], ks[(j + 1) % len(ks)]))))
    tj = []
    for i in range(253):
        if i in FIX or i in FIN or i in PROP or i in STAB or i in WROOT: continue
        x_, f_, u_ = old[i]
        if not (i in JUNC or (abs(x_) > 14 and not (35 <= abs(x_) <= 60 and -18 <= f_ <= 70 and u_ > -13))): continue
        for e0, e1 in edges:
            if i in (e0, e1): continue
            A, B = old[e0], old[e1]; d_ = B - A; L2 = d_ @ d_
            if L2 < 1: continue
            t = (old[i] - A) @ d_ / L2
            if not 0.02 < t < 0.98: continue
            if np.linalg.norm(A + t * d_ - old[i]) < 0.75: tj.append((i, e0, e1, t))
    for _ in range(4):
        for i, e0, e1, t in tj: new[i] = new[e0] + t * (new[e1] - new[e0])
    print('T-junction vertices kept on their edge', sorted({t[0] for t in tj}))
    # flat quads: a moved root / T-junction vertex goes onto the plane of the other three corners (up only)
    movable = set()          # (moving a T-junction vertex off its edge opens a crack: report only)
    quads = [[k[1] for k in r[2]] for p, r in rec.items()
             if r[0] == 'FC' and r[1] is None and len(r[2]) == 4 and all(k and k[0] == MAIN for k in r[2])]
    for _ in range(3):
        for q in quads:
            mv = [i for i in q if i in movable]
            if not mv: continue
            P = new[q]; nrm = np.cross(P[1] - P[0], P[2] - P[0]) + np.cross(P[2] - P[0], P[3] - P[0])
            dev = np.abs((P - P.mean(0)) @ (nrm / np.linalg.norm(nrm))).max()
            if dev < 0.6: continue
            i = mv[0]; o3 = [new[j] for j in q if j != i]
            n3 = np.cross(o3[1] - o3[0], o3[2] - o3[0])
            if abs(n3[2]) < 1e-6: continue
            new[i][2] = o3[0][2] - (n3[0] * (new[i][0] - o3[0][0]) + n3[1] * (new[i][1] - o3[0][1])) / n3[2]
            print('flattened quad', q, 'moved', i, 'dev was %.1f' % dev)
    # RBF on unique pairs, symmetric
    P = np.r_[old, old * [-1, 1, 1]]; Q = np.r_[new - old, (new - old) * [-1, 1, 1]]
    _, ui = np.unique(np.round(P, 3), axis=0, return_index=True)
    rbf = RBFInterpolator(P[ui], Q[ui], kernel='thin_plate_spline', smoothing=2.0)
    M = lambda p: np.asarray(p, float) + rbf(np.atleast_2d(np.asarray(p, float)))[0]

    def J(p):
        p = np.asarray(p, float); e = 1.0
        return np.array([(M(p + e * np.eye(3)[k]) - M(p - e * np.eye(3)[k])) / (2 * e) for k in range(3)]).T

    # frames: C4 positions (x, u, f) -> (x, f, u)
    def c4pos(p): x, u, f = struct.unpack_from('<3h', c0, p + 2); return np.array([x, f, u], float)
    gear_c4 = [p for p, r in rec.items() if r[0] == 'C4']
    newc4 = {}
    for p in gear_c4:
        q = c4pos(p); m = M(q); newc4[p] = np.array([m[0], m[1], q[2]])     # height kept
        struct.pack_into('<3h', c, p + 2, pw(m[0]), pw(q[2]), pw(m[1]))
    # vertices
    NV = {}
    MEDGEAR = 0x3a6e
    gpts = {g: c4pos(g) for g in gear_c4}
    for p, r in bufs.items():
        fr = r[1]
        for k in range(r[2]):
            v = V[(p, k)]
            if p == MAIN: nv = new[k]
            elif fr is not None: nv = v.copy()                     # gear part: rigid, local
            elif p == MEDGEAR:
                g = min(gear_c4, key=lambda g: np.linalg.norm((gpts[g] - v)[:2]))
                dv = newc4[g] - gpts[g]; nv = v + [dv[0], dv[1], 0]
            else:
                dd = np.linalg.norm(old - v, axis=1); j = int(dd.argmin())
                if dd[j] < 0.6: nv = new[j].copy()                 # same point as a main-LOD vertex
                else:
                    nv = None
                    for e0, e1 in edges:                            # on a main-LOD edge: stay on it
                        A, B = old[e0], old[e1]; d_ = B - A; L2 = d_ @ d_
                        if L2 < 1: continue
                        t = (v - A) @ d_ / L2
                        if 0 < t < 1 and np.linalg.norm(A + t * d_ - v) < 0.6: nv = new[e0] + t * (new[e1] - new[e0]); break
                    if nv is None: nv = M(v)
            NV[(p, k)] = nv
            struct.pack_into('<3h', c, p + 6 + 6 * k, *[pw(t) for t in nv])
    NVi = {key: np.array(struct.unpack_from('<3h', c, key[0] + 6 + 6 * key[1]), float) for key in NV}
    world_old = lambda key, fr: V[key] + (c4pos(fr) if fr else 0)

    def jac_at(p, fr):
        if fr is None: return J(p)
        return np.eye(3)
    # ---- FC faces
    nfix = 0
    for p, r in rec.items():
        if r[0] != 'FC': continue
        fl = H(c, p + 1)
        if not fl & 0x60: continue
        keys = r[2]
        Pn = np.array([NVi[k] for k in keys]); Po = np.array([V[k] for k in keys])
        nold = np.array(struct.unpack_from('<3h', c0, p + 5), float)           # (x, up, fwd)
        # Newell in (x, f, u); FA normal = -(newell) as (x, u, f)
        nw = np.zeros(3)
        for a in range(len(Pn)): nw += np.cross(Pn[a], Pn[(a + 1) % len(Pn)])
        nn = -nw; nn = np.array([nn[0], nn[2], nn[1]])
        L = np.linalg.norm(nn)
        if L < 1e-6:
            continue
        nn /= L
        if np.dot(nn, nold) < 0: nn = -nn; nfix += 1; print("flipped face", hex(p), [k[1] for k in keys])
        nI = [int(round(t * 32767)) for t in nn]
        struct.pack_into('<3h', c, p + 5, *nI)
        q = p + 11
        if fl & 0x200: ptold = np.array(struct.unpack_from('<3b', c0, q), float)
        else: ptold = np.array(struct.unpack_from('<3h', c0, q), float)
        # plane point (x, up, fwd): a vertex of the face if the old one was, else the centroid
        hit = [j for j in range(len(Po)) if np.allclose([Po[j][0], Po[j][2], Po[j][1]], ptold)]
        src_ = Pn[hit[0]] if hit else Pn.mean(0)
        pt = [src_[0], src_[2], src_[1]]
        if fl & 0x200:
            pt = [pw(t) for t in pt]
            if max(abs(t) for t in pt) > 127:
                cand = sorted(Pn, key=lambda v: max(abs(v)))
                pt = [pw(t) for t in (cand[0][0], cand[0][2], cand[0][1])]
                if max(abs(t) for t in pt) > 127:
                    dq = sum(nI[i] * pt[i] for i in range(3)); l1 = sum(abs(k) for k in nI)
                    pt = [pw(dq / l1 * np.sign(k)) for k in nI]
                assert max(abs(t) for t in pt) <= 127, hex(p)
            struct.pack_into('<3b', c, q, *pt)
        else: struct.pack_into('<3h', c, q, *[pw(t) for t in pt])
    # ---- F6 vertex normals
    for p, r in rec.items():
        if r[0] != 'F6': continue
        key, fr = r[2], r[1]
        n = np.array(struct.unpack_from('<3b', c0, p + 4), float)              # (x, up, fwd)
        if fr is not None: continue
        Jm = J(V[key]); nx = np.linalg.inv(Jm).T @ np.array([n[0], n[2], n[1]])
        nx = np.array([nx[0], nx[2], nx[1]]); L = np.linalg.norm(nx)
        if L < 1e-9: continue
        nx = nx / L * np.linalg.norm(n)
        struct.pack_into('<3b', c, p + 4, *[max(-127, min(127, pw(t))) for t in nx])
    # ---- plane / eye nodes
    allfaces = [r for r in rec.values() if r[0] == 'FC']

    def centroid(r):
        fs = reach_faces(c0, rec, [r[2], r[3]])
        pts = [world_old(k, f[1]) for f in fs for k in f[2]]
        return np.mean(pts, 0) if pts else None
    for p, r in sorted(rec.items()):
        t = r[0]
        if t not in ('06', '0C', '0E', '10', '6C'): continue
        if r[1] is not None: continue                                       # inside a gear part
        cen = centroid(r)
        if t == '06':
            n = np.array([h(c0, p + 2 + 4 * i) for i in range(3)], float)       # x, up, fwd
            dd = np.array([h(c0, p + 4 + 4 * i) for i in range(3)], float)
            pt = -dd
        elif t in ('0C', '0E', '10'):
            axes = {'0C': (1, 2), '0E': (0, 2), '10': (0, 1)}[t]
            n = np.zeros(3); pt = np.zeros(3) if cen is None else np.array([cen[0], cen[2], cen[1]])
            for j, a in enumerate(axes):
                n[a] = h(c0, p + 2 + 4 * j); pt[a] = -h(c0, p + 4 + 4 * j)
        else:
            var, val = h(c0, p + 2), h(c0, p + 4)
            if var not in (6, 8, 10): continue
            a = {6: 0, 8: 1, 10: 2}[var]
            pt = np.zeros(3) if cen is None else np.array([cen[0], cen[2], cen[1]]); pt[a] = val
            m = M([pt[0], pt[2], pt[1]]); m = [m[0], m[2], m[1]]
            struct.pack_into('<h', c, p + 4, pw(m[a])); continue
        # project centroid onto the plane for the Jacobian point
        nu = n / np.linalg.norm(n)
        if cen is not None:
            cc = np.array([cen[0], cen[2], cen[1]])
            if t != '06':
                for a in range(3):
                    if n[a] == 0: pt[a] = cc[a]
            p0 = cc - nu * np.dot(cc - pt, nu)
        else: p0 = pt
        P0 = np.array([p0[0], p0[2], p0[1]])
        Jm = J(P0); nn = np.linalg.inv(Jm).T @ np.array([n[0], n[2], n[1]]); nn = np.array([nn[0], nn[2], nn[1]])
        m = M(P0); m = np.array([m[0], m[2], m[1]])
        if t == '06':
            nn = nn / np.linalg.norm(nn) * np.linalg.norm(n)
            for i in range(3):
                struct.pack_into('<h', c, p + 2 + 4 * i, max(-32767, min(32767, pw(nn[i]))))
                struct.pack_into('<h', c, p + 4 + 4 * i, pw(-m[i]))
        else:
            axes = {'0C': (1, 2), '0E': (0, 2), '10': (0, 1)}[t]
            v2 = np.array([nn[a] for a in axes]); v2 = v2 / np.linalg.norm(v2) * np.linalg.norm(n)
            for j, a in enumerate(axes):
                struct.pack_into('<h', c, p + 2 + 4 * j, max(-32767, min(32767, pw(v2[j]))))
                struct.pack_into('<h', c, p + 4 + 4 * j, pw(-m[a]))
    # ---- CE (wing-tip lines etc., int32 x256 (x, up, fwd)), 7A point (x, f, u)
    for p, r in rec.items():
        if r[0] == 'CE':
            for o in (2, 2 + 0xE, 2 + 0x1A):
                v = np.array(struct.unpack_from('<3i', c0, p + o), float) / 256
                if not v.any(): continue
                m = M([v[0], v[2], v[1]]); struct.pack_into('<3i', c, p + o, *[pw(t * 256) for t in (m[0], m[2], m[1])])
        elif r[0] == '7A':
            v = np.array(struct.unpack_from('<3h', c0, p + 2), float)
            struct.pack_into('<3h', c, p + 2, *[pw(t) for t in M(v)])
    # ---- F2 bbox (x, x, u, u, f, f), keep ground; header ranges scaled
    W = np.array([NVi[(MAIN, k)] for k in range(253)])
    for p, r in rec.items():
        if r[0] != 'F2': continue
        f2 = p + 4 + h(c0, p + 2); bb = list(struct.unpack_from('<6h', c0, f2 + 4))
        nb = [pw(W[:, 0].min()), pw(W[:, 0].max()), bb[2], pw(W[:, 2].max()), pw(W[:, 1].min()), pw(W[:, 1].max())]
        struct.pack_into('<6h', c, f2 + 4, *nb)
        rad = struct.unpack_from('<i', c0, f2)[0]
        r0 = np.abs(old).max(); r1 = np.abs(W).max()
        struct.pack_into('<i', c, f2, pw(rad * r1 / r0)); print('F2', bb, '->', nb)
    print('FC normals flipped back', nfix)
    d[ro:ro + len(c)] = c
    open(dst, 'wb').write(d)
    # ---- geometry for the 4-engine generator
    def fit(ids):
        A = np.array([[W[i][0], W[i][1], 1] for i in ids]); b = np.array([W[i][2] for i in ids])
        return list(np.linalg.lstsq(A, b, rcond=None)[0])
    hub = new[111] * [1, 0, 0] + [0, 0, 0]
    hubx, hubf, hubu = NAC_X, NAC_F0 + (59 - 58) * NAC_FS, NAC_U(-3)
    geom = dict(DX=round(OUTER_X - NAC_X), DF=round(OUTER_F - NAC_F0), DZ=round((OUTER_X - NAC_X) * DIHED),
                U_PL=fit([38, 42, 47, 44, 43]), L_PL=fit([58, 68, 78, 79, 80]),
                NAC_X=NAC_X, NAC_FMID=NAC_F0 + (10 - 58) * NAC_FS, HUB=(hubx, round(hubu), round(hubf)),
                MED_PF=round(NAC_F0), NAC_XR=(NAC_X + (36 - 45) * NAC_S - 1, NAC_X + (60 - 45) * NAC_S + 1),
                PROP_S=PROP_S)
    json.dump(geom, open(gj, 'w'), indent=1); print(geom)
    print('wrote', dst, len(d))


if __name__ == '__main__':
    main()
