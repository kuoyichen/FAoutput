#!/usr/bin/env python3
"""Curtiss R3C-3 (1926 Schneider Trophy racing seaplane) built procedurally on the Macchi M.33 pipeline (../m33)
(thread "Build Curtiss R3C seaplane", Kuoyi 2026-12-08).

Kuoyi: navy overall, wings navy with yellow stripes, yellow rudder, yellow float bottoms, an M.33-style cockpit and
windscreen, gull bends on the upper and lower wings.  Shape from the 3-view Kuoyi supplied (overlay method), at the
real size (Wikipedia "Curtiss R3C": length 6.71 m (float tip to rudder), span 6.71 m, height 3.15 m, wing area 13.4 m^2).

Everything not specific to the shape is m33.py's machinery (imported and re-pointed here): F51.SH container, F51
open-cockpit pilot pictures, the 3-pane windscreen, the propeller that stops (rotor_stop rules), C4 control
surfaces with their F0s, the painter tree with T-junction fixes and the projected textures.
Metres: s = aft from the spinner tip, x right, z up from the float keel.
Usage: r3c.py OUTDIR [NAME]  ->  OUTDIR/NAME.SH (default R3C), OUTDIR/_R3C.PIC, OUTDIR/pic_preview.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'm33'))
import numpy as np
import m33 as m
from m33 import core, geo, Mesh, clip, fan_plate, centroid, dedupe, triangulate_nonplanar

U = m.U
m.S0, m.Z0 = 1.80, 1.50          # model origin: about the wing quarter chord, mid fuselage
P = m.P
m.PIC_NAME = PIC_NAME = '_R3C.PIC'

# ------------------------------------------------------------------ fuselage (from the 3-view side + top views)
#        s     w     zt    zb
FUS = [(0.12, 0.13, 2.14, 1.87), (0.25, 0.20, 2.23, 1.78), (0.43, 0.26, 2.31, 1.69), (0.67, 0.30, 2.36, 1.62),
       (0.91, 0.32, 2.39, 1.55), (1.26, 0.33, 2.41, 1.48), (1.74, 0.34, 2.45, 1.44), (2.34, 0.33, 2.47, 1.44),
       (2.78, 0.31, 2.45, 1.48), (3.05, 0.29, 2.44, 1.53), (3.35, 0.26, 2.43, 1.61), (3.70, 0.22, 2.47, 1.70),
       (4.01, 0.17, 2.42, 1.79), (4.37, 0.14, 2.37, 1.89), (4.73, 0.11, 2.32, 1.97), (5.20, 0.08, 2.27, 2.06),
       (5.68, 0.05, 2.22, 2.11)]
FUS_NOSE, FUS_TAIL = (0.0, 2.00), (5.94, 2.16)
NZ = 2.00                        # thrust line
CK_S = (2.95, 3.66)              # cockpit opening (behind the windscreen), headrest behind it
DECK_DZ = 0.03


def fus_par(s, k): return float(np.interp(s, [f[0] for f in FUS], [f[k] for f in FUS]))


def deck_z(s): return fus_par(s, 2) - DECK_DZ


def fuselage(M):
    rings = [geo.ring_pts((m.S0 - s) * U, w * U, (zt - m.Z0) * U, (zb - m.Z0) * U, None, 10,
                          3.2 if CK_S[0] - 0.3 < s < CK_S[1] + 0.1 else 2.3) for s, w, zt, zb in FUS]
    geo.loft(M, rings, 'BODY', False, P(FUS_NOSE[0], 0, FUS_NOSE[1]), P(FUS_TAIL[0], 0, FUS_TAIL[1]))


# ------------------------------------------------------------------ wings: two gull wings (Kuoyi), rounded tips
GULL, DIH, KNEE = np.radians(13.0), np.radians(1.5), 0.85      # inner panel 13 deg up to the knee, then 1.5 deg
#               LE    TE    root z  half span  t root  t tip
UPPER = dict(le=1.42, te=2.75, z=2.42, half=3.35, t0=0.13, t1=0.07, ail=(1.75, 2.62))
LOWER = dict(le=1.65, te=2.65, z=1.46, half=3.10, t0=0.12, t1=0.07, ail=None)
AF6 = m.AF6
AIL_F = 0.75


def tip_r(W): return (W['te'] - W['le']) / 2


def tip0(W): return W['half'] - tip_r(W)


def wing_h(W, x):
    a = abs(x)
    return W['z'] + min(a, KNEE) * np.tan(GULL) + max(a - KNEE, 0.0) * np.tan(DIH)


def wing_sec(W, x):
    a = abs(x); r = tip_r(W); mid = (W['le'] + W['te']) / 2
    hc = r if a <= tip0(W) else r * np.sqrt(max(1 - ((a - tip0(W)) / r) ** 2, 0.0))
    t = W['t0'] + (W['t1'] - W['t0']) * min(a / W['half'], 1.0)
    return mid - hc, mid + hc, t


def wing_ring(W, x):
    le, te, t = wing_sec(W, x)
    r = geo.airfoil((m.S0 - le) * U, (te - le) * U, t * U, (wing_h(W, x) - m.Z0) * U, AF6)
    return [(x * U, y, h) for y, h in r]


def tip_xs(W):
    r = tip_r(W)
    return [tip0(W) + r * np.sin(np.radians(a)) for a in (35, 62, 82)]


def wing_loft(M, rings, sx):
    ids = [[M.add(p) for p in r] for r in rings]
    K = len(ids[0])
    for a, b in zip(ids, ids[1:]):
        for k in range(K):
            f = [a[k], a[(k + 1) % K], b[(k + 1) % K], b[k]]
            Pp = np.array([M.V[i] for i in f]); c = Pp.mean(0)
            cl = (np.mean([M.V[i] for i in a], 0) + np.mean([M.V[i] for i in b], 0)) / 2
            n = c - cl; n[0] = 0; n /= (np.linalg.norm(n) or 1)
            M.F.append((f, 'WING', False, tuple(n)))
    return ids


def wings(M):
    for W in (UPPER, LOWER):
        for sx in (1, -1):
            mir = lambda r: [(sx * p[0], p[1], p[2]) for p in r]
            if W['ail']:
                a0, a1 = W['ail']
                wing_loft(M, [mir(wing_ring(W, x)) for x in (0.0, KNEE, a0)], sx)
                wing_loft(M, [mir([p for k, p in enumerate(wing_ring(W, x)) if k != 5]) for x in (a0, (a0 + a1) / 2, a1)], sx)
                tip = wing_loft(M, [mir(wing_ring(W, x)) for x in [a1, tip0(W)] + tip_xs(W)], sx)
                for x, d in ((a0, 1), (a1, -1)):                 # side walls of the aileron bay
                    r = mir(wing_ring(W, x))
                    M.F.append(([M.add(r[4]), M.add(r[5]), M.add(r[6])], 'WING', False, (sx * d, 0, 0)))
            else:
                tip = wing_loft(M, [mir(wing_ring(W, x)) for x in [0.0, KNEE, 1.9, tip0(W)] + tip_xs(W)], sx)
            M.F.append((list(tip[-1]), 'WING', False, (sx, 0, 0)))


def aileron_mesh(sx):
    W = UPPER; a0, a1 = W['ail']
    M = Mesh()
    xs = [a0 + 0.02, (a0 + a1) / 2, a1 - 0.02]
    rings = [[(sx * p[0], p[1], p[2]) for p in (r[4], r[5], r[6])] for r in (wing_ring(W, x) for x in xs)]
    ids = [[M.add(p) for p in r] for r in rings]
    for a, b in zip(ids, ids[1:]):
        for k in range(3):
            f = [a[k], a[(k + 1) % 3], b[(k + 1) % 3], b[k]]
            Pp = np.array([M.V[i] for i in f]); c = Pp.mean(0)
            cl = (np.mean([M.V[i] for i in a], 0) + np.mean([M.V[i] for i in b], 0)) / 2
            n = c - cl; n[0] = 0; n /= (np.linalg.norm(n) or 1)
            M.F.append((f, 'WING', False, tuple(n)))
    M.F.append((list(ids[0]), 'WING', False, (-sx, 0, 0))); M.F.append((list(ids[-1]), 'WING', False, (sx, 0, 0)))
    h0 = (np.array(rings[0][0]) + np.array(rings[0][2])) / 2; h1 = (np.array(rings[-1][0]) + np.array(rings[-1][2])) / 2
    d = (h1 - h0) * sx
    hdg = np.arctan2(-d[1], d[0])
    return M, (h0 + h1) / 2, hdg


def wing_lower(W, x, s):
    le, te, t = wing_sec(W, x)
    f = min(max((s - le) / (te - le), 0.0), 1.0)
    lo = np.interp(f, [a[0] for a in geo.AF], [a[2] for a in geo.AF])
    return wing_h(W, x) + lo * t / 2 * 1.6


def wing_upper(W, x, s):
    le, te, t = wing_sec(W, x)
    f = min(max((s - le) / (te - le), 0.0), 1.0)
    up = np.interp(f, [a[0] for a in geo.AF], [a[1] for a in geo.AF])
    return wing_h(W, x) + up * t / 2 * 1.6


# ------------------------------------------------------------------ twin floats on V struts
FL_X = 1.15
#         s      zt    zb    w
FLOAT = [(-0.66, 0.57, 0.33, 0.20), (-0.45, 0.61, 0.21, 0.27), (0.00, 0.63, 0.08, 0.30), (0.60, 0.63, 0.02, 0.30),
         (1.20, 0.63, 0.00, 0.30), (2.20, 0.62, 0.00, 0.30), (2.22, 0.62, 0.10, 0.30), (3.00, 0.60, 0.16, 0.24),
         (3.70, 0.56, 0.24, 0.15), (4.20, 0.52, 0.31, 0.07)]
FL_NOSE, FL_TAIL = (-0.77, 0.47), (4.38, 0.44)
STRUT, WIRE = 143, 157


def floats(M):
    for sx in (1, -1):
        rings = [geo.ring_pts((m.S0 - s) * U, w * U, (zt - m.Z0) * U, (zb - m.Z0) * U, (zt * 0.4 + zb * 0.6 - m.Z0) * U, 8, 2.4, 3.2)
                 for s, zt, zb, w in FLOAT]
        rings = [[(sx * U * FL_X + p[0], p[1], p[2]) for p in r] for r in rings]
        geo.loft(M, rings, 'FLOAT', False, P(FL_NOSE[0], sx * FL_X, FL_NOSE[1]), P(FL_TAIL[0], sx * FL_X, FL_TAIL[1]))


def struts(M):
    """V struts from the fuselage bottom to the float tops, spreader bars, and the flying / landing wires
    (thin bars, the 3-view has no interplane struts)."""
    for (s_f, zf), s_fl in (((1.42, 1.47), 0.99), ((3.25, 1.57), 2.74)):
        for sx in (1, -1):
            geo.strut(M, P(s_f, sx * 0.08, zf + 0.03), P(s_fl, sx * (FL_X - 0.08), 0.61), 0.9, STRUT)
        geo.strut(M, P(s_fl, FL_X - 0.12, 0.60), P(s_fl, -(FL_X - 0.12), 0.60), 0.5, STRUT)
    xw = 2.33
    for sx in (1, -1):
        for s_w, s_fl in ((1.62, 1.05), (2.45, 2.68)):
            # flying wire: float top -> upper wing underside; landing wire: upper wing root -> lower wing
            geo.strut(M, P(s_fl, sx * FL_X, 0.62), P(s_w, sx * xw, wing_lower(UPPER, xw, s_w)), 0.35, WIRE, 3)
            geo.strut(M, P(s_w, sx * 0.30, wing_lower(UPPER, 0.3, s_w)), P(s_w, sx * xw, wing_upper(LOWER, xw, s_w)), 0.35, WIRE, 3)
        geo.strut(M, P(2.0, sx * xw, wing_upper(LOWER, xw, 2.0)), P(2.0, sx * xw, wing_lower(UPPER, xw, 2.0)), 0.35, WIRE, 3)


# ------------------------------------------------------------------ tail: zero-thickness plates (as M.33)
FIN_OUT = [(4.30, 2.30), (4.49, 2.36), (4.73, 2.51), (4.92, 2.70), (5.11, 2.86), (5.32, 2.98), (5.56, 3.03),
           (5.80, 3.01), (5.92, 2.91), (5.95, 2.70), (5.95, 2.40), (5.93, 2.22), (5.47, 2.22)]
RUDDER_HINGE = 5.47
CAP_S, CAP_H = 5.93, 0.20        # fixed fin cap over the rudder top (ctl-surface cap rule), rudder top 1 unit into it
TP_Z = 2.13
TP_OUT = [(4.40, 0.0), (4.47, 0.12), (4.68, 0.78), (5.00, 1.10), (5.20, 1.20), (5.41, 1.23), (5.57, 1.20),
          (5.72, 1.08), (5.81, 0.94), (5.85, 0.46), (5.85, 0.0)]          # (s, |x|) from the top view
ELEV_HINGE, TPX, EL_TIP = 5.41, 1.23, 0.10


def fin_fixed(): return clip(FIN_OUT, 0, RUDDER_HINGE, True)


def fin_rudder():
    return [(s_, z - 0.10 if s_ <= CAP_S and z > 2.85 else z) for s_, z in clip(FIN_OUT, 0, RUDDER_HINGE, False)]


def fin_cap():
    top = sorted(set((s_, z) for s_, z in clip(FIN_OUT, 0, RUDDER_HINGE, False) if s_ <= CAP_S and z > 2.85))
    return top, [(s_, z - CAP_H) for s_, z in top]


def elev_poly(): return clip(clip(TP_OUT, 0, ELEV_HINGE - EL_TIP, False), 1, TPX - EL_TIP, True)
def elev_cap(): return clip(clip(TP_OUT, 0, ELEV_HINGE - EL_TIP, False), 1, TPX - 2 * EL_TIP, False)


def tail(M):
    fx = fin_fixed(); c = centroid(fx)
    fan_plate(M, [P(s_, 0.0, z) for s_, z in fx], P(c[0], 0.0, c[1]), (1, 0, 0))
    top, bot = fin_cap()
    for k in range(len(top) - 1):
        q = [M.add(P(top[k][0], 0.0, top[k][1])), M.add(P(top[k + 1][0], 0.0, top[k + 1][1])),
             M.add(P(bot[k + 1][0], 0.0, bot[k + 1][1])), M.add(P(bot[k][0], 0.0, bot[k][1]))]
        M.F.append((q, 'BODY', False, (1, 0, 0))); M.F.append((q[::-1], 'BODY', False, (-1, 0, 0)))
    for sx in (1, -1):
        for poly in (clip(TP_OUT, 0, ELEV_HINGE, True), elev_cap()):
            if len(poly) < 3: continue
            c = centroid(poly)
            fan_plate(M, [P(s_, sx * x, TP_Z) for s_, x in poly], P(c[0], sx * c[1], TP_Z), (0, 0, 1))


def ctl_gears():
    G = []
    for sx, nm in ((1, 'AILR'), (-1, 'AILL')):
        Mw, pivot, hdg = aileron_mesh(sx)
        Ml, piv = m.part_from_world(nm, Mw, pivot, hdg)
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = m.make_ctl_emit(nm, 'roll', -sx, 0x0A, piv, hdg)
        G.append(g)
    for sx, nm in ((1, 'ELR'), (-1, 'ELL')):
        Mw = Mesh(); el = elev_poly(); c = centroid(el)
        fan_plate(Mw, [P(s_, sx * x, TP_Z) for s_, x in el], P(c[0], sx * c[1], TP_Z), (0, 0, 1))
        Ml, piv = m.part_from_world(nm, Mw, P(ELEV_HINGE, sx * 0.6, TP_Z), 0.0)
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = m.make_ctl_emit(nm, 'pitch', -1, 0x0A, piv, 0.0)
        G.append(g)
    Mw = Mesh(); rd = fin_rudder(); c = centroid(rd)
    fan_plate(Mw, [P(s_, 0.0, z) for s_, z in rd], P(c[0], 0.0, c[1]), (1, 0, 0))
    Ml, piv = m.part_from_world('RUD', Mw, P(RUDDER_HINGE, 0.0, 2.6))
    g = core.Gear('RUD', Ml, piv, anim=False)
    g.emit_fn = m.make_ctl_emit('RUD', 'rudder', -1, 0x08, piv, 0.0)
    G.append(g)
    return G


# ------------------------------------------------------------------ cockpit: M.33's (F51 pilot + 3-pane windscreen)
WS_S = 2.78                      # windscreen foot, just behind the upper wing trailing edge
m.CK_S0 = WS_S - 0.03
m.CK_KX, m.CK_KY, m.CK_KZ = 0.045, 0.06, 0.095      # F51 cockpit scaled into the narrow R3C fuselage
_hull_par = m.hull_par
m.hull_par = lambda s, k: deck_z(s) - 0.012 if k == 3 else _hull_par(s, k)


def windscreen(M):
    u0, v0, n = m.WS_UV; uv = [(u0, v0 + n - 1), (u0 + n - 1, v0 + n - 1), (u0 + n - 1, v0), (u0, v0)]
    def pt(s_, x, dz): return M.add(tuple(int(round(c)) for c in P(s_, x, deck_z(s_) + dz)))
    panes = [[(WS_S, -0.21, 0), (WS_S, 0.21, 0), (WS_S + 0.10, 0.16, 0.24), (WS_S + 0.10, -0.16, 0.24)]]
    for sx in (1, -1):
        panes.append([(WS_S + 0.26, sx * 0.22, 0), (WS_S, sx * 0.21, 0), (WS_S + 0.10, sx * 0.16, 0.24), (WS_S + 0.20, sx * 0.19, 0.19)])
    recs = []
    for q in panes:
        ids = [pt(*c) for c in q]
        recs.append(dict(ids=ids, uv=list(uv), fl=0x34c, col=0, pilot=False, glass=True))
        recs.append(dict(ids=ids[::-1], uv=list(uv[::-1]), fl=0x34c, col=0, pilot=False, glass=True))
    return recs


m.windscreen = windscreen
PILOT_K = 0.5                    # R3C_3 (Kuoyi): pilot picture half size, feet kept on the seat
_cockpit_faces = m.cockpit_faces


def cockpit_faces(M):
    recs = _cockpit_faces(M)
    P_ = [r for r in recs if r['pilot'] and not r.get('glass')]
    V = np.array([M.V[i] for r in P_ for i in r['ids']], float)
    anchor = np.array([0.0, V[:, 1].mean(), V[:, 2].min()])
    new = {}
    for r in P_:
        ids = []
        for i in r['ids']:
            if i not in new: new[i] = M.add(tuple(int(round(c)) for c in anchor + (np.array(M.V[i]) - anchor) * PILOT_K))
            ids.append(new[i])
        r['ids'] = ids
    return recs


m.cockpit_faces = cockpit_faces

# ------------------------------------------------------------------ texture projections
m.KS = KS = 37.0                 # px per m along s (u = (s + S_UV) * KS)
S_UV = 0.85
m.KSV, m.ZTOP = KSV, ZTOP = 25.0, 3.12
m.KX = KX = 23.0
REG, ROWS, PIC_W = m.REG, m.ROWS, m.PIC_W


def uv_of(kind, v):
    x, s, z = v[0] / U, m.S0 - v[1] / U, v[2] / U + m.Z0
    u = (s + S_UV) * KS
    vv = REG[kind] + ((ZTOP - z) * KSV if kind[0] in 'RL' else abs(x) * KX)
    return (int(round(min(max(u, 0), PIC_W - 1))), int(round(min(max(vv, REG[kind]), REG[kind] + ROWS - 1))))


def classify(M):
    out = []
    for ids, col, sm, n in M.F:
        if col not in ('BODY', 'WING', 'FLOAT'): out.append((ids, col, sm, n)); continue
        Pm = np.array([M.V[i] for i in ids]).mean(0); x = Pm[0] / U
        n = np.array(n, float); n /= (np.linalg.norm(n) or 1)
        nx, nz = n[0], n[2]
        side = lambda xc: 'R0' if (nx > 0.03 or (abs(nx) <= 0.03 and x >= xc)) else 'L0'
        if col == 'FLOAT': k = side(np.sign(x) * FL_X)          # floats only from the side (keeps the wings' B free)
        elif col == 'WING': k = 'T' if nz >= 0 else 'B'
        elif nz > 0.80: k = 'T'
        elif nz < -0.80: k = 'B'
        else: k = side(0.0)
        out.append((ids, ('proj', k), False, tuple(n)))
    M.F = out


m.uv_of, m.classify = uv_of, classify

# ------------------------------------------------------------------ paint (Kuoyi: navy, yellow stripes / rudder / float bottoms)
NAVY, NAVY2, YEL, YEL2, METAL, BLACK = 143, 72, 188, 187, 150, 159
m.RED, m.RED2 = METAL, 157       # windscreen frame: bare metal
FL_YEL = 0.30                    # float sides yellow below this height (the photo: yellow bottom and lower sides)


def side_col(su, z, left):
    s = su - S_UV
    if z < 0.75:                                                     # floats
        return YEL if z < FL_YEL else NAVY
    if s > RUDDER_HINGE - 0.01 and z > 2.19:                         # rudder
        return NAVY2 if abs(s - RUDDER_HINGE) < 0.02 else YEL
    if any(abs(s - p) < 0.012 for p in (0.30, 1.2, 4.2)) and z > 1.5: return NAVY2       # panel lines
    if abs(z - (NZ + 0.12)) < 0.03 and 0.45 < s < 1.30: return BLACK if int((s - 0.45) / 0.14) % 2 == 0 else NAVY   # exhaust stubs
    return NAVY


def stripe(s, ax, W):
    """yellow decoration on a wing (top and bottom): a slanted band across the chord near the tip and a thin
    stripe along the leading edge of the outer panel (after the photo)."""
    le, te, _ = wing_sec(W, ax)
    if not (le - 0.02 <= s <= te + 0.02) or ax < 0.4: return False
    f = (s - le) / max(te - le, 1e-3)
    band = tip0(W) - 0.55 + 0.25 * f
    if band <= ax <= band + 0.30: return True
    if ax > KNEE + 0.1 and 0.07 < f < 0.14 and ax < band: return True
    return False


def top_col(su, ax, bottom=False):
    s = su - S_UV
    if ax < 0.36 and not (UPPER['le'] < s < UPPER['te']):           # fuselage top / bottom
        if not bottom and CK_S[0] < s < CK_S[1] and ax < 0.20: return BLACK
        return NAVY
    for W in (UPPER, LOWER):
        if stripe(s, ax, W): return YEL
    a0, a1 = UPPER['ail']
    if not bottom and a0 < ax < a1:
        le, te, _ = wing_sec(UPPER, ax)
        if abs(s - (le + AIL_F * (te - le))) < 0.015: return NAVY2   # aileron hinge line
    return NAVY


m.side_col, m.top_col = side_col, top_col


# ------------------------------------------------------------------ build
def body_mesh():
    M = Mesh()
    fuselage(M); wings(M); floats(M); tail(M)
    classify(M)
    struts(M)
    dedupe(M)
    triangulate_nonplanar(M)
    m.CockpitOrder.pending = m.cockpit_faces(M)
    return M


PROP_S = 0.26
m.PROP_R = 1.22                  # 2.44 m two-blade metal propeller


def build(outdir, name='R3C'):
    import struct
    os.makedirs(outdir, exist_ok=True)
    core.WHEELS.clear(); core.SPIN_TBL_SIZE = m.ROLL_OFF + 128 * 8
    M = body_mesh()
    hub = tuple(int(round(c)) for c in P(PROP_S, 0, NZ))
    R = m.PROP_R * U
    disc_ids = [M.add((hub[0] + dx, hub[1], hub[2] + dz)) for dx, dz in ((-R, R), (R, R), (R, -R), (-R, -R))]
    print('verts', len(M.V), 'faces', len(M.F))
    G = core.Gear('BLADES', m.blades_mesh(), hub, anim=False)
    Vr = [tuple(int(round(x)) for x in p) for p in M.V]
    agl = int(round((m.Z0 * U + 8))) << 8
    G.emit_fn = m.make_prop_emit(hub, disc_ids, lambda: Vr, agl)
    out = os.path.join(outdir, name + '.SH')
    m.paint(os.path.join(outdir, PIC_NAME), os.path.join(outdir, 'pic_preview.png'))
    # M33_15 turns F51's dark cockpit tub background into m.RED (M.33 body red, here the windscreen metal): the R3C
    # keeps the dark F51 walls (as R3C_1, before M33_15)
    pic = os.path.join(outdir, PIC_NAME); img = m.readpic(pic).copy()
    a0, b0, d0 = m.F51_ROWS[1]
    f51 = m.readpic(os.path.join(m.REPO, 'PIC', '_F51.PIC'))[a0:b0 + 1, 180:230]
    tub = img[d0:d0 + b0 - a0 + 1, 180:230]; tub[f51 == 59] = 59
    m.write_pic(pic, img)
    core.build(os.path.join(m.REPO, 'SH', 'F51.SH'), out, M, [G] + ctl_gears(), [], pic_name=PIC_NAME.lower().replace('.pic', '.PIC'),
               smooth_ok=lambda c: False, grow=0x7000, ground=int(round(-m.Z0 * U)) + 1)
    m.fix_header(out)
    return out


if __name__ == '__main__':
    build(*sys.argv[1:])
