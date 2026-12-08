#!/usr/bin/env python3
"""Macchi M.33 (1925 Schneider Trophy racing flying boat) built procedurally (thread "Build Macchi M.33 flying boat",
2026-12-05).  Kuoyi asked for "the Porco Rosso plane"; its real-world prototype is the Macchi M.33, so this is the
real historical aircraft (not the film's design) in our own red racing livery with a generic pilot.

Real size at 10 SH units per metre (FA scale): length 8.55 m, span 9.74 m, height 2.68 m, wing area 15 m^2
(Wikipedia "Macchi M.33" specifications).  Single-step wooden hull, cantilever shoulder wing, Curtiss D-12 in a
streamlined nacelle on struts above the wing driving a 2-blade tractor propeller, stabilising floats under the wing.

Container: SH/F51.SH (like the Bf 109 generator, ../bf109): PE wrapper, header ops and imports; whole shape new.
  * open cockpit (no canopy, Kuoyi): F51.SH's own pilot picture + cockpit pictures (faces + texture) reused, glass dropped
  * real 2-blade propeller that stops when unpowered (rotor_stop.py rules: power = thrust obj+0x1EE >= 3 % and HP > 0,
    or airborne; spin up 8 s, down 15 s): blades = C4 part with the roll set by x86 below 2.5 rev/s, blur disc above
  * flying boat: no landing gear; it rests on the keel (ground = keel)
Metres: s = aft from the hull bow, x right, z up from the keel at the step.
Usage: m33.py OUTDIR [NAME]  ->  OUTDIR/NAME.SH (default M33), OUTDIR/_M33.PIC, OUTDIR/pic_preview.png"""
import os, sys, struct, json
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
for p in (os.path.join(HERE, '..', 'shuttle'), os.path.join(HERE, '..', 'u2'), os.path.join(HERE, '..', 'bf109'), HERE):
    sys.path.insert(0, p)
import numpy as np
import u2_core as core, geo, bsp
bsp.EPS = float(os.environ.get('EPS', '1.0'))      # 0.6 left thin split slivers on the wing root (1-unit rounding); 2.5 drew the wing over the nacelle
bsp.CO_NORMAL = 0.95                                 # thin strut faces near a plane are not coplanar with it (M33_4)
from mesh import Mesh
from bsp import Face

U = 10.0                       # SH units per metre (1 unit = 1 FA ft at F51's shift 8)
S0, Z0 = 2.9, 1.0              # model origin: wing quarter chord, 1 m above the keel
PIC_NAME = '_M33.PIC'


def P(s, x=0.0, z=0.0): return (x * U, (S0 - s) * U, (z - Z0) * U)


# ------------------------------------------------------------------ hull (single step V-bottom)
#      s     w     zt    zg    zc    zk        w half beam, zt deck crown, zg gunwale, zc chine, zk keel
HULL = [(0.12, 0.16, 0.80, 0.74, 0.66, 0.60),
        (0.45, 0.36, 0.95, 0.80, 0.46, 0.32),
        (1.00, 0.48, 1.02, 0.84, 0.32, 0.15),
        (1.70, 0.54, 1.05, 0.90, 0.25, 0.05),
        (2.10, 0.56, 1.06, 0.96, 0.22, 0.01),
        (3.00, 0.56, 1.06, 0.97, 0.22, 0.00),
        (3.74, 0.55, 1.05, 0.95, 0.22, 0.00),     # step: keel jumps up 0.1 m
        (3.76, 0.54, 1.04, 0.93, 0.28, 0.11),
        (4.00, 0.53, 1.00, 0.97, 0.29, 0.13),     # open cockpit: flat deck (pilot + cockpit pictures sit on it)
        (5.25, 0.42, 0.99, 0.96, 0.36, 0.26),     # M33_3 (Kuoyi): narrower behind the cockpit
        (5.55, 0.45, 1.00, 0.86, 0.39, 0.31),
        (6.40, 0.34, 0.97, 0.82, 0.50, 0.46),
        (7.30, 0.23, 0.95, 0.83, 0.62, 0.60),
        (8.05, 0.11, 0.93, 0.86, 0.74, 0.73)]
HULL_NOSE, HULL_TAIL = (0.0, 0.70), (8.30, 0.86)
CK_S = (4.0, 5.25)


def hull_par(s, k): return float(np.interp(s, [h[0] for h in HULL], [h[k] for h in HULL]))
def hull_w(s): return hull_par(s, 1) if HULL[0][0] <= s <= HULL[-1][0] else 0.0


def hull_ring(s, w, zt, zg, zc, zk):
    """top, deck x 2, gunwale, side, chine, bottom, keel, then the left side back up (14 points)."""
    R = [(0.45 * w, zt - 0.22 * (zt - zg)), (0.80 * w, zt - 0.62 * (zt - zg)), (w, zg), (w, 0.5 * (zg + zc)),
         (0.97 * w, zc), (0.5 * w, zk + 0.55 * (zc - zk))]
    pts = [(0.0, zt)] + R + [(0.0, zk)] + [(-x, z) for x, z in R[::-1]]
    return [P(s, x, z) for x, z in pts]


def hull_top(s, x):
    """z of the hull's upper surface at station s, half-width x (m), along the ring polyline."""
    h = [hull_par(s, k) for k in range(1, 6)]
    w, zt, zg = h[0], h[1], h[2]
    xs = [0.0, 0.45 * w, 0.80 * w, w]; zs = [zt, zt - 0.22 * (zt - zg), zt - 0.62 * (zt - zg), zg]
    return float(np.interp(x, xs, zs))


def hull(M):
    rings = [hull_ring(*h) for h in HULL]
    geo.loft(M, rings, 'BODY', False, P(HULL_NOSE[0], 0, HULL_NOSE[1]), P(HULL_TAIL[0], 0, HULL_TAIL[1]))


# ------------------------------------------------------------------ wing (cantilever shoulder wing), 2 deg dihedral
#   x     LE s   TE s    t (m)
WING = [(0.00, 2.00, 3.90, 0.27), (2.00, 2.08, 3.74, 0.22), (3.50, 2.17, 3.60, 0.17), (4.30, 2.24, 3.50, 0.14),
        (4.68, 2.36, 3.38, 0.11), (4.87, 2.62, 3.14, 0.07)]
RAISE = 0.40                   # M33_4 (Kuoyi): wing + nacelle + struts + prop raised, cabane struts below the wing
WROOT_H, DIHEDRAL = 1.13 + RAISE, np.radians(2.0)


SWEEP = np.radians(20.0)       # M33_7 (Kuoyi 2026-12-08): wing swept back 20 deg (every station sheared aft by |x| tan)
SWT = float(np.tan(SWEEP))


def wing_h(x): return WROOT_H + abs(x) * np.tan(DIHEDRAL)
def sw(x): return abs(x) * SWT          # aft shift (m) of the wing at span x


AF6 = [(0.0, 0.0, 0.0), (0.06, 0.62, -0.42), (0.25, 1.0, -0.62), (0.55, 0.78, -0.45), (0.75, 0.47, -0.27), (1.0, 0.06, -0.04)]
AIL_X = (2.95, 4.45)           # aileron span (m)
AIL_F = 0.75                   # hinge at 75 % chord
CTL_MAX = 20.0                 # deg, every surface


def wing_sec(x):
    le, te, t = (float(np.interp(abs(x), [w[0] for w in WING], [w[k] for w in WING])) for k in (1, 2, 3))
    return le + sw(x), te + sw(x), t


def wing_ring(x):
    """full airfoil ring at span x (m): LE, upper .06 .25 .55 .75, TE, lower .75 .55 .25 .06 (mesh units)."""
    le, te, t = wing_sec(x)
    r = geo.airfoil((S0 - le) * U, (te - le) * U, t * U, (wing_h(x) - Z0) * U, AF6)
    return [(x * U, y, h) for y, h in r]


def wings(M):
    """wing in three spanwise pieces per side: inner (full chord), aileron bay (chord to the hinge), tip (full chord).
    Shared ring points coincide (dedupe), the aft triangle of the full ring at each end of the bay is capped."""
    def loft(rings, side):
        ids = [[M.add(p) for p in r] for r in rings]
        K = len(ids[0])
        for a, b in zip(ids, ids[1:]):
            for k in range(K):
                f = [a[k], a[(k + 1) % K], b[(k + 1) % K], b[k]]
                Pp = np.array([M.V[i] for i in f]); c = Pp.mean(0)
                cl = (np.mean([M.V[i] for i in a], 0) + np.mean([M.V[i] for i in b], 0)) / 2
                n = c - cl; n[0] = 0; n /= (np.linalg.norm(n) or 1)
                M.F.append((f, 'BODY', False, tuple(n)))
        return ids
    xs_in = [0.0, 2.0, AIL_X[0]]; xs_bay = [AIL_X[0], 3.5, 4.3, AIL_X[1]]; xs_tip = [AIL_X[1], 4.68, 4.87]
    for sx in (1, -1):
        mir = lambda r: [(sx * p[0], p[1], p[2]) for p in r]
        loft([mir(wing_ring(x)) for x in xs_in], sx)
        loft([mir([p for k, p in enumerate(wing_ring(x)) if k != 5]) for x in xs_bay], sx)     # drop the TE point
        tip = loft([mir(wing_ring(x)) for x in xs_tip], sx)
        M.F.append((list(tip[-1]), 'BODY', False, (sx, 0, 0)))
        for x, d in ((AIL_X[0], 1), (AIL_X[1], -1)):                     # side walls of the aileron bay
            r = mir(wing_ring(x))
            M.F.append(([M.add(r[4]), M.add(r[5]), M.add(r[6])], 'BODY', False, (sx * d, 0, 0)))


def aileron_mesh(sx):
    """aileron (aft 25 %) in world mesh coords, its hinge pivot and heading (C4 units)."""
    M = Mesh()
    xs = [AIL_X[0] + 0.02, 3.5, 4.3, AIL_X[1] - 0.02]
    rings = [[(sx * p[0], p[1], p[2]) for p in (r[4], r[5], r[6])] for r in (wing_ring(x) for x in xs)]
    ids = [[M.add(p) for p in r] for r in rings]
    for a, b in zip(ids, ids[1:]):
        for k in range(3):
            f = [a[k], a[(k + 1) % 3], b[(k + 1) % 3], b[k]]
            Pp = np.array([M.V[i] for i in f]); c = Pp.mean(0)
            cl = (np.mean([M.V[i] for i in a], 0) + np.mean([M.V[i] for i in b], 0)) / 2
            n = c - cl; n[0] = 0; n /= (np.linalg.norm(n) or 1)
            M.F.append((f, 'BODY', False, tuple(n)))
    M.F.append((list(ids[0]), 'BODY', False, (-sx, 0, 0))); M.F.append((list(ids[-1]), 'BODY', False, (sx, 0, 0)))
    h0 = (np.array(rings[0][0]) + np.array(rings[0][2])) / 2; h1 = (np.array(rings[-1][0]) + np.array(rings[-1][2])) / 2
    d = (h1 - h0) * sx                                   # pointing +x
    hdg = np.arctan2(-d[1], d[0])
    pivot = (h0 + h1) / 2
    return M, pivot, hdg


def wing_lower(x, s):
    """z of the wing's lower surface (m) at span x, chord station s (approx.)."""
    le, te, t = wing_sec(x)
    f = (s - le) / (te - le)
    lo = np.interp(f, [a[0] for a in geo.AF], [a[2] for a in geo.AF])
    return wing_h(x) + lo * t / 2 * 1.6


# ------------------------------------------------------------------ engine nacelle on struts (Curtiss D-12)
NZ = 2.15 + RAISE              # thrust line height above the keel
#       s     w     zt     zb
NAC = [(0.92, 0.10, 0.10, -0.10), (1.02, 0.20, 0.20, -0.20), (1.14, 0.27, 0.27, -0.27),      # spinner
       (1.20, 0.33, 0.38, -0.40), (1.55, 0.37, 0.46, -0.47), (2.30, 0.38, 0.47, -0.46),
       (2.95, 0.34, 0.42, -0.40), (3.45, 0.24, 0.29, -0.27), (3.80, 0.12, 0.14, -0.13)]
ENG_CUT = 0.60                  # M33_12 (Kuoyi): engine 6 units shorter, prop 6 units aft; nose + tail fairings kept,
NAC_MID = (1.55, 2.95)          # the mid barrel (s 1.55..2.95) is shortened


def nac_s(s):
    """original nacelle station -> shortened one."""
    a, b = NAC_MID
    if s <= a: return s + ENG_CUT
    if s <= b: return a + ENG_CUT + (s - a) * (b - a - ENG_CUT) / (b - a)
    return s


def nac_s_inv(s):
    a, b = NAC_MID
    if s <= a + ENG_CUT: return s - ENG_CUT
    if s <= b: return a + (s - a - ENG_CUT) * (b - a) / (b - a - ENG_CUT)
    return s


NAC = [(nac_s(s_), w, zt, zb) for s_, w, zt, zb in NAC]
NAC_NOSE, NAC_TAIL = nac_s(0.86), 4.02
PROP_S, PROP_R = nac_s(0.98), 1.05     # propeller plane, radius (2.1 m)
EXH_S = (nac_s(1.45) - 0.05, nac_s(2.75) + 0.10)   # exhaust row on the shortened engine


def nacelle(M):
    rings = [geo.ring_pts((S0 - s) * U, w * U, (NZ + zt - Z0) * U, (NZ + zb - Z0) * U, (NZ - Z0) * U, 12, 2.3) for s, w, zt, zb in NAC]
    geo.loft(M, rings, 'BODY', False, P(NAC_NOSE, 0, NZ), P(NAC_TAIL, 0, NZ))
    # radiator under the engine
    z1 = NZ - 0.44
    box_loft(M, [(2.40, -0.22, 0.22, z1 - 0.02, z1 + 0.05), (2.55, -0.24, 0.24, z1 - 0.16, z1 + 0.05),
                 (2.90, -0.24, 0.24, z1 - 0.16, z1 + 0.05), (3.05, -0.20, 0.20, z1 - 0.03, z1 + 0.05)])   # M33_11: under the shorter engine


STRUT = 157
CABANE_S = (2.35, 3.25)
def struts(M):
    """two inverted-V pairs each side from the wing / hull top to the nacelle bottom, plus float struts."""
    zn = NZ - 0.40
    for sx in (1, -1):
        for s_top, s_bot in ((2.07, 2.63), (2.75, 3.30)):     # M33_4: front pair aft, foot just behind the wing LE
            xb = sx * 0.62
            d = sw(0.62)                                       # feet follow the swept wing
            if s_top < 2.5:                                    # M33_14 (Kuoyi): rear pair keeps only its front leg
                geo.strut(M, P(s_top, sx * 0.20, zn), P(s_bot + d, xb, wing_h(0.62) + 0.17), 0.45, STRUT)
            geo.strut(M, P(s_top, sx * 0.20, zn), P(s_top + 0.05 + d, xb, wing_h(0.62) + 0.18), 0.40, STRUT)
        for s_ in CABANE_S:                                  # cabane: hull top -> wing underside (about half the nacelle struts)
            s_ += sw(0.40)
            geo.strut(M, P(s_, sx * 0.25, hull_top(s_, 0.25)), P(s_ + 0.04, sx * 0.40, wing_lower(0.40, s_ + 0.04) + 0.04), 0.40, STRUT)


# ------------------------------------------------------------------ wing floats
FL_X, FL_Z = 3.35, 0.52
#        s     r_top  r_bot
FLOAT = [(2.08, 0.06, 0.05), (2.25, 0.14, 0.12), (2.55, 0.18, 0.15), (3.10, 0.17, 0.12), (3.55, 0.10, 0.05)]


def floats(M):
    for sx in (1, -1):
        rings = [geo.ring_pts((S0 - s) * U, rt * U * 0.95, (FL_Z + rt - Z0) * U, (FL_Z - rb - Z0) * U, (FL_Z - Z0) * U, 10, 2.2, 1.6)
                 for s, rt, rb in ((s + sw(FL_X), rt, rb) for s, rt, rb in FLOAT)]
        rings = [[(sx * U * FL_X + p[0], p[1], p[2]) for p in r] for r in rings]
        geo.loft(M, rings, 'BODY', False, P(1.98 + sw(FL_X), sx * FL_X, FL_Z), P(3.72 + sw(FL_X), sx * FL_X, FL_Z + 0.04))
        for s_ in (2.45 + sw(FL_X), 3.15 + sw(FL_X)):
            zt = wing_lower(FL_X, s_) + 0.02
            geo.strut(M, P(s_, sx * FL_X, FL_Z + 0.15), P(s_ - 0.06, sx * FL_X, zt), 0.45, STRUT)
            si = s_ - 0.75 * SWT
            geo.strut(M, P(s_, sx * (FL_X - 0.05), FL_Z + 0.15), P(si, sx * (FL_X - 0.75), wing_lower(FL_X - 0.75, si) + 0.02), 0.35, STRUT)


# ------------------------------------------------------------------ tail: zero-thickness two-sided plates (ALZ / Bf 109 style)
FIN_OUT = [(6.85, 0.95), (7.10, 1.30), (7.30, 1.60), (7.40, 1.80), (7.70, 2.10), (8.00, 2.20),   # LE as Kuoyi rounded it (M33_3; M33_14 knee 7.35 -> 7.40)
           (8.20, 2.22), (8.35, 2.24), (8.48, 2.16), (8.56, 1.98), (8.58, 1.60), (8.55, 1.15), (8.45, 0.88),
           (8.20, 0.89)]      # (s, z); the top runs on smoothly over the hinge (8.20), rudder TE aft
FIN_C = (7.95, 1.40)
TP_Z = 1.02
TP_OUT = [(6.95, 0.0), (7.00, 0.45), (7.08, 0.90), (7.20, 1.20), (7.36, 1.38), (7.56, 1.45), (7.76, 1.42),
          (7.92, 1.28), (8.02, 1.00), (8.07, 0.55), (8.08, 0.0)]                                 # (s, |x|)
TP_C = (7.55, 0.70)
RUDDER_HINGE = 8.20           # vertical rudder hinge (s, m)
ELEV_HINGE = 7.70             # elevator hinge (unswept s', m)
TPX = 1.45                    # tailplane half span (m)
# M33_8 (Kuoyi): tailplane LE / TE swept like the wing (s = s' + |x| tan 20), straight tip side; outlines below are in
# the unswept frame (s', |x|) and sheared by tp_shear()
TP_TIP_LE = 7.80 - TPX * SWT   # Kuoyi M33_10: tip leading corner moved 3 units aft (world s 7.80)
TP_RECT = [(6.95, 0.0), (TP_TIP_LE, TPX), (8.08, TPX), (8.08, 0.0)]
TP_ROUND = (0.20, 0.30)        # M33_16 (Kuoyi): outer tip corners slightly rounded; r in the swept (world) frame


def round_corners(poly, idx, r):
    """replaces each corner poly[i] (i in idx) by a small arc, worked out in the sheared (world) frame so the
    points stay distinct after FA's whole-unit rounding: obtuse corner -> 3 points, acute corner -> a chamfer."""
    W = [np.array((s_ + x * SWT, x)) for s_, x in poly]
    out = []
    for i, p in enumerate(W):
        if i not in idx: out.append(poly[i]); continue
        r_ = r[idx.index(i)]
        A, B = W[i - 1], W[(i + 1) % len(W)]
        ua, ub = (A - p) / np.linalg.norm(A - p), (B - p) / np.linalg.norm(B - p)
        a, b = p + r_ * ua, p + r_ * ub
        pts = [a, b] if np.dot(ua, ub) > -0.1 else [a, (a + b) / 2 + (p - (a + b) / 2) * 0.41, b]   # <~95 deg: chamfer
        out += [(q[0] - q[1] * SWT, q[1]) for q in pts]
    return out


TP_RECT = round_corners(TP_RECT, [1, 2], TP_ROUND)
EL_TIP = 0.10                 # elevator tip sits 1 unit inside the fixed tip cap (cap 2 units wide, ctl-surface cap rule)


def tp_shear(poly): return [(s_ + x * SWT, x) for s_, x in poly]


def clip(poly, k, val, keep_le):
    """Sutherland-Hodgman: keep the part of a 2D polygon with p[k] <= val (keep_le) or >= val."""
    ins = lambda p: (p[k] <= val + 1e-9) if keep_le else (p[k] >= val - 1e-9)
    out = []
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        if ins(b):
            if not ins(a): t = (val - a[k]) / (b[k] - a[k]); out.append(tuple(a[j] + t * (b[j] - a[j]) for j in range(2)))
            out.append(b)
        elif ins(a): t = (val - a[k]) / (b[k] - a[k]); out.append(tuple(a[j] + t * (b[j] - a[j]) for j in range(2)))
    return out


def tp_poly(sx):
    """closed outline of one tailplane half (unswept s', |x|) including the root edge."""
    return list(TP_RECT)


def elev_poly():
    """elevator (unswept frame), its tip 1 unit inside the cap."""
    return clip(clip(tp_poly(1), 0, ELEV_HINGE - EL_TIP, False), 1, TPX - EL_TIP, True)   # LE 1 unit under the fixed part:
    # the swept hinge is rounded in the part's rotated frame, a flush joint opened a sliver gap


def elev_cap():
    """fixed strip along the tailplane tip behind the hinge, 2 units wide (unswept frame)."""
    return clip(clip(tp_poly(1), 0, ELEV_HINGE - EL_TIP, False), 1, TPX - 2 * EL_TIP, False)


def fin_fixed(): return clip(FIN_OUT, 0, RUDDER_HINGE, True)
CAP_S = 8.565                 # fixed fin cap over the rudder top: hinge .. here
CAP_H = 0.20                  # cap depth (2 units); the rudder top sits 1 unit into it


def fin_rudder():
    """rudder outline; its top (hinge .. CAP_S) sits 0.1 m (1 unit) under the fin top, inside the fixed cap: FA draws
    C4 parts with +-1 unit of jitter against the body (M33_4 showed the rudder a step high, M33_5 a step low), the cap
    keeps the silhouette and hides the joint either way."""
    return [(s_, z - 0.10 if s_ <= CAP_S and z > 1.9 else z) for s_, z in clip(FIN_OUT, 0, RUDDER_HINGE, False)]


def fin_cap():
    """thin fixed plate along the fin top over the rudder (hinge .. CAP_S), CAP_H deep."""
    top = sorted(set((s_, z) for s_, z in clip(FIN_OUT, 0, RUDDER_HINGE, False) if s_ <= CAP_S and z > 1.9))
    return top, [(s_, z - CAP_H) for s_, z in top]


def fan_plate(M, pts3, c3, nrm):
    ids = [M.add(p) for p in pts3]; c = M.add(c3); n = np.array(nrm, float)
    for k in range(len(ids)):
        t = [c, ids[k], ids[(k + 1) % len(ids)]]
        M.F.append((t, 'BODY', False, tuple(n))); M.F.append((t[::-1], 'BODY', False, tuple(-n)))


def centroid(poly): return tuple(np.mean(np.array(poly), 0))


def tail(M):
    fx = fin_fixed(); c = centroid(fx)
    fan_plate(M, [P(s_, 0.0, z) for s_, z in fx], P(c[0], 0.0, c[1]), (1, 0, 0))
    top, bot = fin_cap()                                     # strip of quads (the band curves down aft)
    for k in range(len(top) - 1):
        q = [M.add(P(top[k][0], 0.0, top[k][1])), M.add(P(top[k + 1][0], 0.0, top[k + 1][1])),
             M.add(P(bot[k + 1][0], 0.0, bot[k + 1][1])), M.add(P(bot[k][0], 0.0, bot[k][1]))]
        M.F.append((q, 'BODY', False, (1, 0, 0))); M.F.append((q[::-1], 'BODY', False, (-1, 0, 0)))
    for sx in (1, -1):
        for poly in (clip(tp_poly(sx), 0, ELEV_HINGE, True), elev_cap()):
            poly = tp_shear(poly); c = centroid(poly)
            fan_plate(M, [P(s_, sx * x, TP_Z) for s_, x in poly], P(c[0], sx * c[1], TP_Z), (0, 0, 1))
        geo.strut(M, P(7.45 + 0.95 * SWT, sx * 0.95, TP_Z - 0.01), P(7.25 + 0.20 * SWT, sx * 0.20, 0.72), 0.3, STRUT)   # tailplane brace


def box_loft(M, sec):
    """sec: [(s, x0, x1, z0, z1)] rectangles going aft -> closed loft (m)."""
    rings = [[P(s, x0, z1), P(s, x1, z1), P(s, x1, z0), P(s, x0, z0)] for s, x0, x1, z0, z1 in sec]
    ids = [[M.add(p) for p in r] for r in rings]
    for a, b in zip(ids, ids[1:]):
        for k in range(4):
            f = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            M.F.append((f, 'BODY', False, [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)][k]))
    M.F.append((ids[0][::-1], 'BODY', False, (0, 1, 0))); M.F.append((ids[-1], 'BODY', False, (0, -1, 0)))


# ------------------------------------------------------------------ open cockpit from F51.SH (pilot + cockpit pictures, no glass)
# f51_cockpit.json (../bf109) = F51.SH's cockpit faces (F51 units: x, fwd, up).  Kept: the pilot side picture (one copy,
# on x 0), the instrument panel shroud and the floor / seat pictures; dropped: every glass face (Kuoyi: no canopy).
CK_KX, CK_KY, CK_KZ = 0.075, 0.075, 0.105       # m per F51 unit
CK_FWD0, CK_S0, CK_UP0 = 12.0, 4.05, 1.0        # F51 fwd 12 -> s 4.05 m ; F51 up 1 -> the cockpit deck
F51_ROWS = [(16, 81, 384), (150, 226, 450)]
PILOT_KEEP, PILOT_DROP = (0x1650, 0x17B4), (0x18A9, 0x18CA)


def ck_uv(u, v):
    for a, b, d in F51_ROWS:
        if a <= v <= b: return (u, v - a + d)
    raise ValueError(('F51 uv outside the copied rows', u, v))


def cockpit_faces(M):
    F = json.load(open(os.path.join(HERE, '..', 'bf109', 'f51_cockpit.json')))
    key, recs = {}, []
    for f in F:
        if f['o'] in PILOT_DROP: continue
        pilot = f['o'] in PILOT_KEEP
        if f['col'] == 0 and not pilot: continue                 # glass
        if f['col'] == 159 and min(p[1] for p in f['pts']) >= 9: continue     # M33_2: black panel shroud -> windscreen
        ids = []
        for p in f['pts']:
            s = CK_S0 + (CK_FWD0 - p[1]) * CK_KY
            zd = hull_par(s, 3) + 0.012                          # the flat cockpit deck (gunwale height)
            q = P(s, 0.0 if pilot else p[0] * CK_KX, zd + (p[2] - CK_UP0) * CK_KZ)
            q = tuple(int(round(c)) for c in q)
            if q not in key: key[q] = M.add(q)
            ids.append(key[q])
        uv = [ck_uv(u, v) for u, v in f['uv']]
        keep = [k for k in range(len(ids)) if ids[k] != ids[k - 1]]
        ids, uv = [ids[k] for k in keep], [uv[k] for k in keep]
        if len(set(ids)) < 3: continue
        recs.append(dict(ids=ids, uv=uv, fl=f['fl'], col=f['col'], pilot=pilot))
    return recs + windscreen(M)


# M33_2 (Kuoyi): clear windscreen with a red frame where F51's black panel shroud was (about the same size).
# Texture block WS_UV (64 x 64 in the free part of the prop rows): red frame, 0xFF (transparent) glass, a few glints.
WS_UV = (192, 320, 64)


def windscreen(M):
    u0, v0, n = WS_UV; uv = [(u0, v0 + n - 1), (u0 + n - 1, v0 + n - 1), (u0 + n - 1, v0), (u0, v0)]   # BL BR TR TL
    def pt(s_, x, dz):
        return M.add(tuple(int(round(c)) for c in P(s_, x, hull_par(s_, 3) + 0.012 + dz)))
    panes = [[(4.08, -0.26, 0), (4.08, 0.26, 0), (4.19, 0.21, 0.30), (4.19, -0.21, 0.30)]]
    for sx in (1, -1):
        panes.append([(4.36, sx * 0.28, 0), (4.08, sx * 0.26, 0), (4.19, sx * 0.21, 0.30), (4.30, sx * 0.24, 0.24)])
    recs = []
    for q in panes:
        ids = [pt(*c) for c in q]
        recs.append(dict(ids=ids, uv=list(uv), fl=0x34c, col=0, pilot=False, glass=True))
        recs.append(dict(ids=ids[::-1], uv=list(uv[::-1]), fl=0x34c, col=0, pilot=False, glass=True))
    return recs


def cockpit_bytes(recs, V):
    """FC bytes in F51's own flags / colour (u16 indices 0x400, u16 UVs, i16 plane point); floor and panel first,
    then the pilot."""
    out = [[], [], []]
    for r in recs:
        Pp = np.array([V[i] for i in r['ids']], float)
        n = Face(r['ids'], Pp, 0).n
        fl = (r['fl'] | 0x400) & ~0x300
        c = Pp.mean(0); pt = [int(round(c[0])), int(round(c[2])), int(round(c[1]))]
        nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
        b = struct.pack('<BHH', 0xFC, fl, r['col']) + struct.pack('<3h', *nn) + struct.pack('<3h', *pt)
        b += bytes([len(r['ids'])]) + b''.join(struct.pack('<H', i) for i in r['ids'])
        b += b''.join(struct.pack('<HH', u, v) for u, v in r['uv'])
        out[2 if r.get('glass') else 1 if r['pilot'] else 0].append(b)
    return b''.join(out[0] + out[1] + out[2])


class CockpitOrder(core.DeepOrder):
    """adds the cockpit object to the main painter tree, and closes the T-junction cracks of the BSP splits:
    a split puts a new (integer-rounded) vertex on an edge; the face on the other side of that edge, if it was not
    split by the same plane, gets the vertex inserted too (else FA shows a thin crack along the edge)."""
    pending = None

    def __init__(s, V, add_vertex):
        s.spl = {}
        def addv(p, i, j, t):
            k = add_vertex(p, i, j, t)
            a, b = (i, j) if i < j else (j, i)
            s.spl.setdefault((a, b), []).append((t if i < j else 1 - t, k))
            return k
        super().__init__(V, addv)

    def on_edge(s, a, b, depth=0):
        """vertices strictly between a and b (from a to b) created by splits of this edge or of its pieces."""
        lo, hi = (a, b) if a < b else (b, a)
        L = sorted(s.spl.get((lo, hi), []))
        if not L or depth > 8: return []
        if a > b: L = [(1 - t, k) for t, k in L][::-1]
        out, prev = [], a
        for t, k in L:
            out += s.on_edge(prev, k, depth + 1) + [k]; prev = k
        return out + s.on_edge(prev, b, depth + 1)

    def tjfix(s, tree):
        seen, n = set(), 0; s.flipped = 0
        def fx(f):
            nonlocal n
            if id(f) in seen: return
            seen.add(id(f)); ids = []
            for k in range(len(f.ids)):
                a, b = f.ids[k], f.ids[(k + 1) % len(f.ids)]
                ids.append(a)
                for m in s.on_edge(a, b):
                    if tuple(s.V[m]) not in (tuple(s.V[ids[-1]]), tuple(s.V[b])) and m not in ids: ids.append(m); n += 1
            # a split piece whose rounded vertices turned its winding over is culled from the side it faces
            g = Face(ids, [s.V[i] for i in ids], 0)
            if np.isfinite(g.n).all() and np.dot(g.n, f.n) < 0: ids = ids[::-1]; s.flipped += 1
            f.ids = ids
        def walk(t):
            if t[0] == 'list':
                for e in t[1]:
                    if isinstance(e, Face): fx(e)
                return
            if t[0] == 'leaf': return
            for f in t[5] + t[6]: fx(f)
            walk(t[3]); walk(t[4])
        walk(tree)
        print('T-junction vertices inserted:', n, 'split pieces turned back:', s.flipped)

    def build(s, faces, objs, depth=0):
        if depth == 0 and CockpitOrder.pending is not None and len(s.V) > 300:
            recs = CockpitOrder.pending; CockpitOrder.pending = None
            Pp = np.array([s.V[i] for r in recs for i in r['ids']], float); V = s.V
            objs = list(objs) + [bsp.Obj('cockpit', Pp.min(0) - 0.3, Pp.max(0) + 0.3, lambda a: a.emit(cockpit_bytes(recs, V)))]
        t = super().build(faces, objs, depth)
        if depth == 0: s.tjfix(t)
        return t


core.DeepOrder = CockpitOrder


# ------------------------------------------------------------------ texture: planar projections
PIC_W, PIC_H = 256, 527
KS = 29.5                      # px per metre along s
KSV, ZTOP = 28.0, 2.80         # side regions: v = v0 + (ZTOP - z) * KSV
KX = 16.0                      # top / bottom: px per metre across (mirrored)
REG = {'R0': 0, 'L0': 80, 'T': 160, 'B': 240}
ROWS = 80
PROP_V = 320

RED, RED2, MAROON, CREAM, WHITE, BLACK, METAL, DGREY = 179, 178, 177, 70, 144, 159, 150, 157
DARKER = {179: 178, 178: 177, 177: 176, 70: 71, 144: 146, 159: 159, 150: 152, 157: 158, 161: 179}


def uv_of(kind, v):
    x, s, z = v[0] / U, S0 - v[1] / U, v[2] / U + Z0
    u = s * KS
    vv = REG[kind] + ((ZTOP - z) * KSV if kind[0] in 'RL' else abs(x) * KX)
    return (int(round(min(max(u, 0), PIC_W - 1))), int(round(min(max(vv, REG[kind]), REG[kind] + ROWS - 1))))


def classify(M):
    out = []
    for ids, col, sm, n in M.F:
        if col != 'BODY': out.append((ids, col, sm, n)); continue
        Pm = np.array([M.V[i] for i in ids]).mean(0)
        x, s, z = Pm[0] / U, S0 - Pm[1] / U, Pm[2] / U + Z0
        n = np.array(n, float); n /= (np.linalg.norm(n) or 1)
        nx, nz = n[0], n[2]
        wingish = abs(nx) < 0.9 and 0.9 + RAISE < z < 1.5 + RAISE
        spinner = z > 1.45 + RAISE and s < nac_s(1.16) + 0.01     # M33_13: whole spinner from the side texture (all METAL)
        if spinner: k = 'R0' if (nx > 0.03 or (abs(nx) <= 0.03 and x >= 0)) else 'L0'
        elif wingish: k = 'T' if nz >= 0 else 'B'
        elif nz > 0.80: k = 'T'
        elif nz < -0.80: k = 'B'
        else: k = 'R0' if (nx > 0.03 or (abs(nx) <= 0.03 and x >= 0)) else 'L0'
        out.append((ids, ('proj', k), False, tuple(n)))
    M.F = out


PARTS = {}                     # moving part name -> (pivot (mesh units, rounded), heading rad): part-local -> world


def to_world(name, v):
    (px, pf, pu), h = PARTS[name]
    x, f, z = v
    return (px + x * np.cos(h) + f * np.sin(h), pf - x * np.sin(h) + f * np.cos(h), pu + z)


class TexTree(core.Tree):
    def face(s, a, f):
        col, flat = f.col
        if isinstance(col, tuple) and col[0] == 'proj':
            W = (lambda i: s.V[i]) if len(col) == 2 else (lambda i: to_world(col[2], s.V[i]))
            a.emit(core.tex_face(f.ids, s.V, f.n, [uv_of(col[1], W(i)) for i in f.ids]))
        else: super().face(a, f)


core.Tree = TexTree
_tex_face = core.tex_face


def tex_face_t(ids, V, nrm, uv):
    b = _tex_face(ids, V, nrm, uv)
    if all(PROP_V <= v < PROP_V + 64 and u < 192 for u, v in uv):          # propeller blur: 0xFF = transparent
        b = bytearray(b); struct.pack_into('<H', b, 1, struct.unpack_from('<H', b, 1)[0] | 0x10); b = bytes(b)
    return b


core.tex_face = tex_face_t


# ------------------------------------------------------------------ paint (own racing livery)
def glyph_mask(ch, h_px):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(h_px * 1.35))
    im = Image.new('L', (int(h_px * 1.6) + 4, int(h_px * 1.8) + 4), 0)
    ImageDraw.Draw(im).text((0, 0), ch, fill=255, font=f)
    a = np.array(im) > 127; ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


NUM = {}


def number(ds, dz, H, ch='7'):
    """1 inside the digit (H m tall, centred at ds = dz = 0)."""
    if ch not in NUM: NUM[ch] = glyph_mask(ch, 200)
    g = NUM[ch]; h, w = g.shape; k = h / H
    i, j = int((H / 2 - dz) * k), int((ds + w / k / 2) * k)
    return 0 <= i < h and 0 <= j < w and g[i, j]


def chine_z(s): return hull_par(s, 4) if s <= HULL[-1][0] else 0.75


def side_col(s, z, left):
    if z > 1.45 + RAISE and s < 4.1:                                 # nacelle (paint in the original stations)
        if z < NZ - 0.40: return DGREY                                # radiator
        if abs(z - (NZ + 0.13)) < 0.045 and EXH_S[0] < s < EXH_S[1]:   # 6 exhaust stubs (new stations)
            k = (s - EXH_S[0]) / ((EXH_S[1] - EXH_S[0]) / 6) % 1.0
            return BLACK if 0.15 < k < 0.8 else RED
        s = nac_s_inv(s)
        if s < 1.16: return METAL                                    # spinner
        if abs(z - (NZ + 0.36)) < 0.012 and 1.2 < s < 3.4: return RED2           # cowling panel line
        if any(abs(s - p) < 0.012 for p in (1.30, 2.85)): return RED2
        if z < NZ - 0.40: return DGREY                                # radiator
        return RED
    if s > 6.7 and z > 1.05:                                          # fin / rudder
        if abs(s - RUDDER_HINGE) < 0.015: return RED2
        if s > RUDDER_HINGE and z > 1.5:          # cream rudder band (own design)
            return CREAM if 1.62 < z < 1.80 else RED
        return RED
    if z < chine_z(s) + 0.01: return MAROON                           # planing bottom
    zg = hull_par(s, 3) if s < 8.1 else 0.86
    if abs(z - (zg - 0.07)) < 0.022 and 0.3 < s < 8.0: return CREAM   # gunwale cheat line
    if abs(z - (chine_z(s) + 0.05)) < 0.015 and 0.3 < s < 8.0: return CREAM   # boot top
    # racing number "7": cream disc with a dark red digit, aft of the cockpit
    dsn, dzn = s - 6.05, z - 0.66
    if np.hypot(dsn, dzn * 1.0) < 0.27:
        return MAROON if number(dsn if left else -dsn, dzn, 0.34) else CREAM      # right side: u runs aft = image right-to-left
    if any(abs(s - p) < 0.012 for p in (1.05, 2.0, 3.0, 5.4, 6.8)) and z > chine_z(s) + 0.1: return RED2
    return RED


def top_col(s, ax, bottom=False):
    on_hull = ax < hull_w(s) + 0.02 and s < 8.4 and not (2.0 < s < 3.9)
    if on_hull:
        if bottom: return MAROON
        if CK_S[0] - 0.05 < s < CK_S[1] + 0.05 and ax < 0.42: return BLACK      # cockpit opening
        return RED
    s = s - sw(ax) if ax > 0.4 else s                                 # paint in the unswept wing frame
    if 2.0 <= s <= 4.0 and ax > 0.4:                                  # wing
        if ax > 4.55: return CREAM                                    # cream wing tips (own design)
        if not bottom and any(abs(ax - p) < 0.02 for p in (1.6, 3.0)): return RED2
        if not bottom and abs(s - 3.25 - 0.0 * ax) < 0.012 and ax < 4.3: return RED2   # aileron / flap line
    return RED2 if bottom else RED


def paint(path, png=None):
    from PIL import Image
    img = np.full((PIC_H, PIC_W), 0xFF, np.uint8)
    for kind, v0 in REG.items():
        for r in range(ROWS):
            for u in range(PIC_W):
                s = (u + 0.5) / KS
                if kind[0] in 'RL': c = side_col(s, ZTOP - (r + 0.5) / KSV, kind[0] == 'L')
                else: c = top_col(s, (r + 0.5) / KX, kind == 'B')
                img[v0 + r, u] = c
    # propeller blur frames (3 x 64): faint 2-blade discs, transparent elsewhere
    for k in range(3):
        u0 = 64 * k; c = 31.5
        for y in range(64):
            for x in range(64):
                dx, dy = x - c, y - c; rr = np.hypot(dx, dy)
                if rr > 31.5: continue
                ph = (np.degrees(np.arctan2(dy, dx)) + k * 60) % 180
                if ph < 12 and rr > 4: img[PROP_V + y, u0 + x] = 152 if (x + y) % 2 == 0 or ph < 6 else 0xFF
                elif (x * 7 + y * 3 + k) % 6 == 0 and rr > 6: img[PROP_V + y, u0 + x] = 155
    u0, v0, n = WS_UV
    for y in range(n):
        for x in range(n):
            edge = min(x, y, n - 1 - x, n - 1 - y)
            if edge < 4: img[v0 + y, u0 + x] = RED2 if edge == 0 else RED
            elif abs((x - y) - 10) < 2 and (x + y) % 2 == 0 and 12 < x < 50: img[v0 + y, u0 + x] = 147     # glint
            else: img[v0 + y, u0 + x] = 0xFF
    f51 = readpic(os.path.join(REPO, 'PIC', '_F51.PIC'))
    for a, b, d in F51_ROWS: img[d:d + b - a + 1, :] = f51[a:b + 1, :256]
    tub = img[F51_ROWS[1][2]:F51_ROWS[1][2] + F51_ROWS[1][1] - F51_ROWS[1][0] + 1, 180:230]
    tub[tub == 59] = RED          # M33_15 (Kuoyi): cockpit deck background -> red side walls, instruments/seat/pilot kept
    write_pic(path, img)
    if png:
        b = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
        if max(b) < 64: b = bytes(min(255, x * 4) for x in b)
        im = Image.fromarray(img, 'P'); im.putpalette(list(b)); im.convert('RGB').resize((PIC_W * 3, PIC_H * 3), 0).save(png)


def readpic(path):
    d = open(path, 'rb').read(); w, h, po = struct.unpack_from('<III', d, 2)
    return np.frombuffer(d, np.uint8, w * h, po).reshape(h, w)[::-1]


def write_pic(path, img):
    H, W = img.shape
    ref = open(os.path.join(REPO, 'PIC', '_F86.PIC'), 'rb').read()
    px = img.tobytes()
    po = 0x40; ps = W * H; rt = po + ps; pal = rt + 4 * H
    hdr_ = bytearray(ref[:0x40])
    struct.pack_into('<HIIIIII', hdr_, 0, 0, W, H, po, ps, pal, 768)
    struct.pack_into('<II', hdr_, 0x22, rt, 4 * H)
    body = b''.join(px[(H - 1 - r) * W:(H - r) * W] for r in range(H))
    table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    palb = ref[struct.unpack_from('<I', ref, 18)[0]:][:768]
    open(path, 'wb').write(bytes(hdr_) + body + table + palb)


# ------------------------------------------------------------------ propeller: real blades that stop (rotor_stop rules)
import keystone
KSA = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
REV = lambda r: int(round(r * 65536))
WMAX = REV(10.0); ACC = round(WMAX / (8 * 256)); DEC = round(WMAX / (15 * 256)); SHOW = REV(2.5)
TBL_N = 32                     # per-object state: 32 x 16 bytes (id, clock, angle, rate), then the mode byte
MODE_OFF = TBL_N * 16
PH = 0x12345678


def blades_mesh():
    """2 blades in the hub frame (x right, y fwd, z up), frame 0 = vertical; polished metal, slight twist."""
    M = Mesh()
    st = [(1.6, 1.3), (3.0, 2.0), (7.5, 1.8), (10.0, 1.2), (PROP_R * U, 0.6)]          # (radius, chord) units
    for sgn in (1, -1):
        for (r0, c0), (r1, c1) in zip(st, st[1:]):
            tw0, tw1 = 0.5 - 0.25 * r0 / 10.5, 0.5 - 0.25 * r1 / 10.5                      # chord tilt (fwd per x)
            q = [(-c0 / 2, -c0 / 2 * tw0 * sgn, sgn * r0), (c0 / 2, c0 / 2 * tw0 * sgn, sgn * r0),
                 (c1 / 2, c1 / 2 * tw1 * sgn, sgn * r1), (-c1 / 2, -c1 / 2 * tw1 * sgn, sgn * r1)]
            geo.plate(M, q, (0, 1, 0), 149, 151)
    geo.prism(M, geo.ngon(1.7, 6, 0, 0), 1, -0.8, 0.8, 152)                                # hub
    return M


def prop_x86(c4_disp, agl):
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        call nxt
    nxt:
        pop ebx
        mov edi, {PH}
        mov byte ptr [edi + {MODE_OFF}], 0
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz fin
        cmp cx, word ptr [0x553838]
        jae fin
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz fin
        xor edx, edx
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {agl}
        jg prun
        cmp word ptr [esi + 0xe], 0
        je pstop
        cmp dword ptr [esi + 0x1ee], {3 << 8}
        jl pstop
    prun:
        inc edx
    pstop:
        mov eax, ecx
        and eax, {TBL_N - 1}
        shl eax, 4
        add edi, eax
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne pinit
        mov ebp, eax
        sub ebp, dword ptr [edi + 4]
        cmp ebp, 256
        ja pinit
        mov dword ptr [edi + 4], eax
        mov eax, dword ptr [edi + 12]
        test edx, edx
        jz pslow
        mov esi, ebp
        imul esi, esi, {ACC}
        add eax, esi
        cmp eax, {WMAX}
        jle pstw
        mov eax, {WMAX}
        jmp pstw
    pslow:
        mov esi, ebp
        imul esi, esi, {DEC}
        sub eax, esi
        jns pstw
        xor eax, eax
    pstw:
        mov dword ptr [edi + 12], eax
        imul eax, ebp
        sar eax, 8
        add dword ptr [edi + 8], eax
        jmp pout
    pinit:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov dword ptr [edi + 8], 0
        neg edx
        and edx, {WMAX}
        mov dword ptr [edi + 12], edx
    pout:
        mov eax, dword ptr [edi + 8]
        mov word ptr [ebx + {c4_disp}], ax
        cmp dword ptr [edi + 12], {SHOW}
        jge fin
        mov edi, {PH}
        mov byte ptr [edi + {MODE_OFF}], 1
    fin:
        popad
        popfd
    """, 0)[0])


def make_prop_emit(hub, disc_ids, V_of, agl):
    """F0: update this object's propeller state; blades (C4, roll = angle) if slow, else the blur disc frames."""
    frames = [(0, PROP_V, 64), (64, PROP_V, 64), (128, PROP_V, 64)]
    TAIL = 7 + 2 + 11 + 11
    def emit(a):
        V = V_of()
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            c4_at = P0 + 2 + nb + TAIL
            body = prop_x86(c4_at + 0x0C - nxt_at, agl)
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('prop x86 size did not settle')
        ph = struct.pack('<I', PH); assert body.count(ph) == 2
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        k = -1
        for _ in range(2):
            k = body.find(ph, k + 1); a.abs.append((st + k, 'SPIN_TBL', 0))
        L_bl, L_disc, L_end = a.new('PB'), a.new('PD'), a.new('PE')
        a.emit(b'\xF6\x05'); a.abs32('SPIN_TBL', MODE_OFF); a.emit(b'\x01')      # test byte [mode], 1
        a.emit(b'\x74\x0B')                                                      # jz -> resume at the disc
        a.f0_resume(L_bl, 'RESUME'); a.f0_resume(L_disc, 'RESUME')
        a.label(L_bl); assert a.here() == c4_at
        a.c4((hub[0], hub[2], hub[1]), (0, 0, 0), 'part_BLADES'); a.jmp(L_end)
        a.label(L_disc)
        for sgn in (1, -1):
            n = np.array([0, 1.0, 0]) * sgn
            q = list(disc_ids); flip = np.dot(Face(q, [V[i] for i in q], 0).n, n) < 0
            if flip: q = q[::-1]
            labs = [a.new('F') for _ in frames]
            a.emit(struct.pack('<BBH', 0x40, 0, len(frames)))
            for L in labs: a.rel16(L, -2)
            L_next = a.new('N')
            for L, (u0, v0, sz) in zip(labs, frames):
                a.label(L)
                uv = [(u0 + sz - 1, v0), (u0, v0), (u0, v0 + sz - 1), (u0 + sz - 1, v0 + sz - 1)]
                if flip: uv = uv[::-1]
                a.emit(core.tex_face(q, V, n, uv))
                a.emit(b'\x48\x00'); a.rel16(L_next)
            a.label(L_next)
        a.label(L_end)
    return emit


# ------------------------------------------------------------------ moving control surfaces (C4 parts)
# Deflection d (-256..256), the B-17 rules (b17_ctl.calc_src): pitch = player stick 0x5451EC, AI (G - 1) x 2;
# roll = player stick 0x5451E8, AI bank rate obj+0x21 per object (128 x 8 bytes after the prop table).
# Rudder: FA's own _PLrudder (-1 / 0 / 1, as F51.SH uses it) x full deflection.
# C4 angle = d x CTL_MAX / 256; ailerons / elevators turn in pitch about their hinge (part frame), rudder in heading.
sys.path.insert(0, os.path.join(HERE, '..', 'b17'))
ROLL_OFF = MODE_OFF + 16
PH2 = 0x23456780
KDEG = int(round(CTL_MAX * 65536 / 360))


def part_from_world(name, Mw, pivot, hdg=0.0):
    """world-space mesh -> part mesh (local frame at the rounded pivot, heading hdg) with projected texture tags."""
    classify(Mw)
    piv = tuple(int(round(c)) for c in pivot)
    PARTS[name] = (piv, hdg)
    c, s_ = np.cos(hdg), np.sin(hdg)
    Ml = Mesh()
    for v in Mw.V:
        qx, qf, qz = v[0] - piv[0], v[1] - piv[1], v[2] - piv[2]
        Ml.add((qx * c - qf * s_, qx * s_ + qf * c, qz))
    Ml.F = [(ids, (col[0], col[1], name) if isinstance(col, tuple) and col[0] == 'proj' else col, sm,
             (n[0] * c - n[1] * s_, n[0] * s_ + n[1] * c, n[2])) for ids, col, sm, n in Mw.F]
    return Ml, piv


def ctl_x86(kind, coef, disp):
    from b17_ctl import calc_src
    if kind == 'rudder':
        get = (f"movsx eax, word ptr [{PH2:#x}]\n        cmp eax, 1\n        jle r1\n        mov eax, 1\n    r1:\n"
               "        cmp eax, -1\n        jge r2\n        mov eax, -1\n    r2:\n        imul eax, eax, 256")     # clamp to -1..1
        calc = ''
    else:
        get = 'call calc'
        calc = 'calc:\n' + calc_src(kind, PH2)
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        call nxt
    nxt:
        pop ebx
        {get}
        imul eax, eax, {coef}
        sar eax, 8
        mov word ptr [ebx + {disp}], ax
        jmp fin
    {calc}
    fin:
        popad
        popfd
    """, 0)[0])


def make_ctl_emit(name, kind, sign, field, piv, hdg):
    """F0: deflection -> the C4's angle field, then the C4 that draws part `name`."""
    coef = sign * KDEG
    rot = (int(round(hdg * 65536 / (2 * np.pi))), 0, 0)
    def emit(a):
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            c4_at = P0 + 2 + nb + 11
            body = ctl_x86(kind, coef, c4_at + field - nxt_at)
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('ctl x86 size did not settle')
        ph = struct.pack('<I', PH2); assert body.count(ph) == (0 if kind == 'pitch' else 1)
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        if kind == 'rudder': a.abs.append((st + body.find(ph), 'RUDDER', 0))
        elif kind == 'roll': a.abs.append((st + body.find(ph), 'SPIN_TBL', ROLL_OFF))
        L = a.new('CS'); a.f0_resume(L, 'RESUME'); a.label(L)
        assert a.here() == c4_at
        a.c4((piv[0], piv[2], piv[1]), rot, 'part_' + name)
    return emit


def ctl_gears():
    G = []
    for sx, nm in ((1, 'AILR'), (-1, 'AILL')):
        Mw, pivot, hdg = aileron_mesh(sx)
        Ml, piv = part_from_world(nm, Mw, pivot, hdg)
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_ctl_emit(nm, 'roll', -sx, 0x0A, piv, hdg)       # + right roll: right TE up (pitch -)
        G.append(g)
    for sx, nm in ((1, 'ELR'), (-1, 'ELL')):
        Mw = Mesh(); el = tp_shear(elev_poly()); c = centroid(el)
        fan_plate(Mw, [P(s_, sx * x, TP_Z) for s_, x in el], P(c[0], sx * c[1], TP_Z), (0, 0, 1))
        hdg = sx * SWEEP                                                   # hinge swept like the tailplane
        Ml, piv = part_from_world(nm, Mw, P(ELEV_HINGE + 0.7 * SWT, sx * 0.7, TP_Z), hdg)
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_ctl_emit(nm, 'pitch', -1, 0x0A, piv, hdg)        # pull: TE up
        G.append(g)
    Mw = Mesh(); rd = fin_rudder(); c = centroid(rd)
    fan_plate(Mw, [P(s_, 0.0, z) for s_, z in rd], P(c[0], 0.0, c[1]), (1, 0, 0))
    Ml, piv = part_from_world('RUD', Mw, P(RUDDER_HINGE, 0.0, 1.55))
    g = core.Gear('RUD', Ml, piv, anim=False)
    g.emit_fn = make_ctl_emit('RUD', 'rudder', -1, 0x08, piv, 0.0)          # _PLrudder 1 = right: TE right (hdg -)
    G.append(g)
    return G


# ------------------------------------------------------------------ build
def dedupe(M):
    key, remap, V = {}, [], []
    for v in M.V:
        k = tuple(int(round(x)) for x in v)
        if k not in key: key[k] = len(V); V.append(v)
        remap.append(key[k])
    F = []
    for ids, col, sm, n in M.F:
        q = [remap[i] for i in ids]
        q = [q[k] for k in range(len(q)) if q[k] != q[k - 1]]
        if len(set(q)) >= 3: F.append((q, col, sm, n))
    M.V, M.F = V, F
    return M


def triangulate_nonplanar(M, tol=0.25):
    """split quads / polygons that are not flat (twisted wing strips): FA culls a whole face by one normal, so a
    twisted face vanishes from some angles (seen as a wedge-shaped hole on the wing top)."""
    out, n = [], 0
    for ids, col, sm, nh in M.F:
        if len(ids) > 3:
            Pp = np.array([M.V[i] for i in ids], float); c = Pp.mean(0)
            nn = np.zeros(3)
            for k in range(len(ids)): nn += np.cross(Pp[k] - c, Pp[(k + 1) % len(ids)] - c)
            nn /= (np.linalg.norm(nn) or 1)
            if np.abs((Pp - c) @ nn).max() > tol:
                for k in range(1, len(ids) - 1): out.append(([ids[0], ids[k], ids[k + 1]], col, sm, nh))
                n += 1; continue
        out.append((ids, col, sm, nh))
    M.F = out
    print('non-planar faces triangulated:', n)


DZU = RAISE * U
EDITS = {(20, 8, 2): (20, 9, 2), (35, 7, 3): (35, 8, 2), (44, 6, 3): (45, 6, 3)}   # Kuoyi's M33_3 wing LE fixes (unraised)


EDITS_SW = {(47, -22, 7): (49, -24, 7), (49, -16, 8): (49, -16, 7)}    # Kuoyi's M33_8 wing tip pull (final frame)


def apply_edits(M):
    if SWEEP:                         # M33_3 LE nudges were for the straight wing; M33_8 tip edits for the swept one
        for (x, y, z), (nx, ny, nz) in EDITS_SW.items():
            for sx in (1, -1):
                key = np.array([sx * x, y, z]); d = [np.abs(np.array(v) - key).max() for v in M.V]
                i = int(np.argmin(d)); assert d[i] <= 0.5 + 1e-6, (key, d[i])
                M.V[i] = (sx * nx, ny, nz)
        return
    for (x, y, z), (nx, ny, nz) in EDITS.items():
        for sx in (1, -1):
            key = np.array([sx * x, y, z + DZU]); d = [np.abs(np.array(v) - key).max() for v in M.V]
            i = int(np.argmin(d)); assert d[i] <= 0.5 + 1e-6, (key, d[i])
            M.V[i] = (sx * nx, ny, nz + DZU)


def body_mesh():
    M = Mesh()
    hull(M); wings(M); nacelle(M); floats(M); tail(M)
    classify(M)
    struts(M)                                     # struts keep their flat colour
    dedupe(M)
    apply_edits(M)
    triangulate_nonplanar(M)
    CockpitOrder.pending = cockpit_faces(M)
    return M


def build(outdir, name='M33'):
    os.makedirs(outdir, exist_ok=True)
    core.WHEELS.clear(); core.SPIN_TBL_SIZE = ROLL_OFF + 128 * 8
    M = body_mesh()
    hub = tuple(int(round(c)) for c in P(PROP_S, 0, NZ))
    R = PROP_R * U
    disc_ids = [M.add((hub[0] + dx, hub[1], hub[2] + dz)) for dx, dz in ((-R, R), (R, R), (R, -R), (-R, -R))]
    print('verts', len(M.V), 'faces', len(M.F))
    G = core.Gear('BLADES', blades_mesh(), hub, anim=False)
    Vr = [tuple(int(round(x)) for x in p) for p in M.V]
    agl = int(round((Z0 * U + 8))) << 8
    G.emit_fn = make_prop_emit(hub, disc_ids, lambda: Vr, agl)
    out = os.path.join(outdir, name + '.SH')
    paint(os.path.join(outdir, PIC_NAME), os.path.join(outdir, 'pic_preview.png'))
    core.build(os.path.join(REPO, 'SH', 'F51.SH'), out, M, [G] + ctl_gears(), [], pic_name=PIC_NAME.lower().replace('.pic', '.PIC'),
               smooth_ok=lambda c: False, grow=0x7000, ground=int(round(-Z0 * U)) + 1)
    fix_header(out)
    return out


def fix_header(path):
    from sh_subdivide import pe_sections
    d = bytearray(open(path, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c0 = code['ro']
    R = struct.unpack_from('<H', d, c0 + 4)[0]
    p78 = d.find(b'\x78\x00', c0 + 0x40, c0 + 0x60)
    if p78 >= 0: struct.pack_into('<3h', d, p78 + 4, R, R, R)
    T = 0x12 + struct.unpack_from('<h', d, c0 + 0x10)[0]
    assert d[c0 + T - 3] == 0x38, 'F2 must point at the trailer copy'
    struct.pack_into('<i', d, c0 + T, R << 8)
    open(path, 'wb').write(d)
    print('header: radius', R)


if __name__ == '__main__':
    build(*sys.argv[1:])
