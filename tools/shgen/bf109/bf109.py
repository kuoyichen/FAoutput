#!/usr/bin/env python3
"""Bf 109F-4/Trop built procedurally (thread "Build Bf 109F-4 Trop from F51.SH", 2026-12-05).

Container: SH/F51.SH (FA's "F-51D" prop fighter: PE wrapper, header ops, imports _PLgearDown/_PLgearPos/flaps/
rudder, no afterburner).  F51.SH itself is not changed (IL10/YAK9 also use it): the result is a new BF109F4.SH.
Shape measured on the Bf 109F-2 3-view (overlay method, see bf109_overlay.py): length 29.3 ft, span 32.5 ft.
Scale U = 3.06 SH units per foot (F-14 scale, like the U-2 / shuttle generators).
Paint: desert scheme of a 1./JG 27 F-4/Trop (sand upper, light blue under, yellow nose / wing tips / rudder,
white fuselage band, black-white crosses, white "5"), our own planar-projection texture _BF109F4.PIC.
Feet: s = aft from the spinner tip, x right, z up (thrust line z 0).
Usage: bf109.py OUTDIR [NAME]  ->  OUTDIR/NAME.SH (default BF109F4), OUTDIR/_BF109F4.PIC, OUTDIR/pic_preview.png"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'shuttle')); sys.path.insert(0, os.path.join(HERE, '..', 'u2')); sys.path.insert(0, HERE)
import numpy as np
import u2_core as core, geo, bsp
bsp.EPS = float(os.environ.get('EPS', '1.0'))
from mesh import Mesh

U = 3.06
S0 = 10.0                      # model origin 10 ft aft of the spinner tip (about the wing quarter chord / CG)
PIC_NAME = '_BF109F4.PIC'
TYRE, STRUT = 159, 133
GZ = -5.3                      # main wheel bottoms (ft below the thrust line), from the side view
SINK = 1


def P(s, x=0.0, z=0.0): return (x * U, (S0 - s) * U, z * U)


# ------------------------------------------------------------------ fuselage (side + top view of the 3-view)
#      s      w     zt     zb    n_up  n_lo
FUS = [(0.30, 0.38, 0.38, -0.38, 2.0, 2.0),      # spinner
       (0.70, 0.75, 0.75, -0.75, 2.0, 2.0),
       (1.30, 1.04, 1.04, -1.04, 2.0, 2.0),      # spinner back plate
       (1.70, 1.30, 1.14, -1.12, 2.2, 2.2),      # cowling front
       (2.50, 1.50, 1.35, -1.46, 2.3, 2.2),
       (3.60, 1.56, 1.47, -1.80, 2.4, 2.0),
       (5.40, 1.57, 1.56, -2.00, 2.4, 1.9),      # chin oil cooler
       (7.50, 1.62, 1.58, -1.88, 2.4, 2.2),
       (9.45, 1.64, 1.60, -1.88, 2.4, 2.4),      # windshield base
       (10.15, 1.62, 1.45, -1.88, 5.0, 2.4),     # cockpit deck (BF109F4_2: F51's own glass + pilot sit on it)
       (12.2, 1.55, 1.42, -1.84, 5.0, 2.4),
       (13.9, 1.45, 1.45, -1.78, 5.0, 2.4),      # rear of the hood
       (14.6, 1.38, 2.39, -1.72, 2.0, 2.4),
       (16.5, 1.27, 2.36, -1.58, 2.2, 2.4),
       (18.6, 1.12, 2.28, -1.30, 2.2, 2.4),
       (20.6, 0.97, 2.18, -1.00, 2.2, 2.3),
       (22.6, 0.80, 2.02, -0.66, 2.2, 2.3),
       (24.4, 0.60, 1.84, -0.25, 2.2, 2.2),
       (26.3, 0.42, 1.72, 0.18, 2.1, 2.1),
       (28.0, 0.25, 1.62, 0.62, 2.0, 2.0),
       (29.1, 0.12, 1.58, 0.90, 2.0, 2.0)]
K_FUS = 14
# BF109F4_10 slab tail only: rings on the hinge planes (no splits)
FUS_SLAB = [(27.0, 0.35, 1.679, 0.361, 2.059, 2.059), (27.6, 0.29, 1.644, 0.516, 2.024, 2.024)]
# BF109F4_12: Kuoyi's BF109F4_11 is built on _9, so the _9 tail (plate fin/rudder, lens tailplanes/elevators) is the
# default again; BF_TAIL=slab rebuilds the _10 slab tail (+ fin cap, forced hinge planes).
TAIL = os.environ.get('BF_TAIL', 'lens')


def fus_w(s): return float(np.interp(s, [f[0] for f in FUS], [f[1] for f in FUS]))
def fus_zt(s): return float(np.interp(s, [f[0] for f in FUS], [f[2] for f in FUS]))
def fus_zb(s): return float(np.interp(s, [f[0] for f in FUS], [f[3] for f in FUS]))


def fuselage(M):
    rings = []
    for s, w, zt, zb, nu, nl in FUS:
        zc = 0.0 if s < 1.4 else (zt + zb) / 2 if s < 9 else min(1.0, (zt + zb) / 2)
        rings.append(geo.ring_pts((S0 - s) * U, w * U, zt * U, zb * U, zc * U, K_FUS, nu, nl))
    geo.loft(M, rings, 'BODY', False, P(0.0, 0.0, 0.0), P(29.4, 0.0, 1.25))


# ------------------------------------------------------------------ wing / tail (top view, span scaled to 32.5 ft)
#   x (ft)   LE s   TE s    t (ft)
WING = [(1.2, 6.72, 13.65, 0.98), (4.0, 6.90, 13.10, 0.86), (8.0, 7.08, 12.25, 0.72), (12.0, 7.33, 11.35, 0.56),
        (14.5, 7.50, 10.74, 0.46), (15.5, 7.85, 10.45, 0.40), (16.05, 8.45, 10.0, 0.30), (16.25, 9.0, 9.45, 0.22)]
WROOT_Z, DIHEDRAL = -1.45, np.radians(5.5)
TIP_X = 14.6                    # yellow wing tips outboard of this


def wing_h(x): return WROOT_Z + (abs(x) - 1.2) * np.tan(DIHEDRAL)


def surface(M, secs, **kw):
    return geo.surface(M, secs, 'BODY', **kw)


# BF109F4_7 (Kuoyi: moving control surfaces): ailerons, split elevators and rudder are C4 parts (M.33 method).
AF6 = [(0.0, 0.0, 0.0), (0.06, 0.62, -0.42), (0.25, 1.0, -0.62), (0.55, 0.78, -0.45), (0.75, 0.47, -0.27), (1.0, 0.06, -0.04)]
AIL_X = (8.6, 14.2)            # aileron span (ft); Kuoyi's tip edits (BF109F4_5) stay outboard in the fixed tip
CTL_MAX = 20.0                 # deg, every surface
RUDDER_HINGE = 27.6            # vertical rudder hinge (s, ft)
ELEV_HINGE = 27.0              # straight elevator hinge (s, ft)
ELEV_X0 = 0.35                 # elevators start this far out (rudder between)


def wing_sec(x):
    W = WING
    le, te, t = (float(np.interp(abs(x), [w[0] for w in W], [w[k] for w in W])) for k in (1, 2, 3))
    return le, te, t


def wing_ring(x):
    """airfoil ring at span x (ft, >= 1.2): LE, upper .06 .25 .55 .75, TE, lower .75 .55 .25 .06 (mesh units)."""
    le, te, t = wing_sec(x)
    r = geo.airfoil((S0 - le) * U, (te - le) * U, max(t * U, 1.2), wing_h(x) * U, AF6)
    return [(x * U, y, h) for y, h in r]


def _loft(M, rings):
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


def wings(M):
    """per side: inner (full chord), aileron bay (chord to the 75 % hinge), tip (full chord); shared ring points
    coincide (dedupe), the aft triangle of the full ring at each end of the bay is capped."""
    xs = [w[0] for w in WING]
    xs_in = [x for x in xs if x < AIL_X[0]] + [AIL_X[0]]
    xs_bay = [AIL_X[0]] + [x for x in xs if AIL_X[0] < x < AIL_X[1]] + [AIL_X[1]]
    xs_tip = [AIL_X[1]] + [x for x in xs if x > AIL_X[1]]
    roots = {}
    for sx in (1, -1):
        mir = lambda r: [(sx * p[0], p[1], p[2]) for p in r]
        roots[sx] = _loft(M, [mir(wing_ring(x)) for x in xs_in])[0]
        bay = [mir([p for k, p in enumerate(wing_ring(x)) if k != 5]) for x in xs_bay]
        _loft(M, bay)      # drop the TE point
        if AIL_GROUP:      # BF109F4_12: bay + aileron one object ordered by the hinge plane (see ail_group)
            rp = lambda p: tuple(int(round(c)) for c in p)
            walls = {rp(p) for x in AIL_X for p in mir([wing_ring(x)[k] for k in (4, 5, 6)])}
            AIL_POS[sx] = ({rp(p) for r in bay for p in r}, walls)
        if TIP_SLAB:
            r44 = tip_ring(sx)
            tip = _loft(M, [mir(wing_ring(AIL_X[1])), r44])
            tip_slab(M, sx, tip[-1])
        else:
            tip = _loft(M, [mir(wing_ring(x)) for x in xs_tip])
            M.F.append((list(tip[-1]), 'BODY', False, (sx, 0, 0)))
        for x, d in ((AIL_X[0], 1), (AIL_X[1], -1)):                     # side walls of the aileron bay
            r = mir(wing_ring(x))
            # BF109F4_15: his _14 pulled the outer bay's TE corner in to the aileron's cut-back end; that end wall
            # then lay open on the tip underside and was drawn over it (tan sliver from below-behind): left out
            if x == AIL_X[1] and NEW and not TIP_SLAB: continue
            M.F.append(([M.add(r[4]), M.add(r[5]), M.add(r[6])], 'BODY', False, (sx * d, 0, 0)))
    # BF109F4_4: the root ring (x 1.2) hangs 0.06 ft under the belly and was open -> holes seen from below.
    # Close the underside across the belly: the root rings' lower airfoil points joined right to left.
    a, b = roots[1], roots[-1]; lo = [5, 6, 7, 8, 9, 0]                 # TE, lower x4, LE
    for i, j in zip(lo, lo[1:]):
        f = [a[i], a[j], b[j], b[i]]
        P_ = np.array([M.V[k] for k in f]); n = np.cross(P_[1] - P_[0], P_[3] - P_[0]); n /= np.linalg.norm(n)
        if n[2] > 0: f, n = f[::-1], -n
        M.F.append((f, 'BODY', False, tuple(n)))


# BF109F4_12 (Kuoyi: wing tips uneven, make them like the Zero's tailplane tips): outboard of the 14.5 ft ring the tip
# is a flat slab, top z = TIP_Z[0], bottom TIP_Z[1] (whole units, Kuoyi flattened the tips to these in _5/_11), with a
# rounded convex planform of whole-unit points (TIP_OUT, LE -> tip -> TE, x >= 45) and vertical side walls.
# BF_TIP: k11 (default, BF109F4_13: Kuoyi's _11 tip loft + his edits, with the _12 fixes and seams), slab (_12 flat
# Zero-style tip; Kuoyi 2026-12-10: did not suit the main wing), old (plain _9 / _10 rebuilds)
TIP_MODE = os.environ.get('BF_TIP', 'k11')
TIP_SLAB = TIP_MODE == 'slab'
NEW = TIP_MODE != 'old'                 # _11 edits, aileron painter fix, seams
TIP_X0 = 14.5                  # ft: last loft ring
TIP_Z = (0, -1)
TIP_OUT = [(46, 8), (47, 7), (48, 7), (49, 6), (50, 4), (50, 2), (49, 0), (48, -1), (46, -2)]


def tip_ring(sx):
    """the 14.5 ft airfoil ring rounded, its upper half (LE, upper, TE) on TIP_Z[0], lower half on TIP_Z[1]."""
    r = [tuple(int(round(c)) for c in p) for p in wing_ring(TIP_X0)]
    out = []
    for k, (x, f, z) in enumerate(r):
        out.append((sx * x, f, TIP_Z[0] if k <= 5 else TIP_Z[1]))
    return out


def tip_slab(M, sx, ring):
    """ring = ids of the 14.5 ft ring (LE, upper x4, TE, lower x4).  Flat top / bottom fans + vertical walls."""
    zt, zb = TIP_Z
    x0 = abs(M.V[ring[0]][0])
    le, te = M.V[ring[0]], M.V[ring[5]]
    up = [ring[k] for k in range(6)]                       # LE .. TE on the top plane
    lo = [ring[0]] + [ring[k] for k in (9, 8, 7, 6)] + [ring[5]]   # LE, lower .06 .. .75, TE (lower plane)
    leb = M.add((le[0], le[1], zb)); teb = M.add((te[0], te[1], zb))
    lo[0], lo[-1] = leb, teb
    ot = [M.add((sx * x, f, zt)) for x, f in TIP_OUT]
    ob = [M.add((sx * x, f, zb)) for x, f in TIP_OUT]
    T = [up[0]] + ot + [up[-1]] + up[-2:0:-1]              # top outline loop: LE, tip outline, TE, ring back to LE
    B = [lo[0]] + ob + [lo[-1]] + lo[-2:0:-1]
    ctr = np.mean([M.V[i] for i in ot], 0)
    ct = M.add((ctr[0], ctr[1], zt)); cb = M.add((ctr[0], ctr[1], zb))
    for L, c, nz in ((T, ct, 1), (B, cb, -1)):
        for a, b in zip(L, L[1:] + L[:1]):
            f = [c, a, b]
            P_ = np.array([M.V[i] for i in f]); n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
            if np.linalg.norm(n) < 1e-6: continue
            if n[2] * nz < 0: f = f[::-1]
            M.F.append((f, ('proj', 'T' if nz > 0 else 'B'), False, (0, 0, nz)))
    wt = [up[0]] + ot + [up[-1]]; wb = [lo[0]] + ob + [lo[-1]]
    for k in range(len(wt) - 1):                             # vertical walls (top colour)
        q = [wt[k], wt[k + 1], wb[k + 1], wb[k]]
        P_ = np.array([M.V[i] for i in q]); e = P_[1] - P_[0]; n = np.array([e[1], -e[0], 0.0]) * sx
        n /= (np.linalg.norm(n) or 1)
        if np.dot(n, P_.mean(0) - np.array([ctr[0], ctr[1], P_[0][2]])) < 0: n = -n
        if np.dot(np.cross(P_[1] - P_[0], P_[2] - P_[0]), n) < 0: q = q[::-1]
        M.F.append((q, ('proj', 'T'), False, tuple(n)))
    for a, b, c in ((ring[0], leb, ring[9]), (ring[5], teb, ring[6])):   # closing triangles in the ring plane
        for f in ([a, b, c], [a, c, b]):
            P_ = np.array([M.V[i] for i in f]); n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
            if np.linalg.norm(n) < 1e-6: break
            M.F.append((f, ('proj', 'T'), False, tuple(n / np.linalg.norm(n))))


AIL_GROUP = NEW          # BF109F4_12 painter fix (off for the _9 / _10 rebuilds)
AIL_POS = {}


def ail_group(sx, name, h0, h1):
    """BF109F4_12: the aileron bay faces and the aileron are one object split by the vertical plane through the
    hinge line (bay = front side): eye aft -> bay then aileron, eye ahead -> aileron then bay.  Left in the tree the
    aileron was drawn after the bay's hinge wall from ahead / below (grey patch over the wing) and the hinge wall over
    the aileron from behind.  The bay end walls are drawn before the aileron from any side."""
    bay, walls = (set(map(edited, S)) for S in AIL_POS[sx])
    e = np.array(h1, float) - np.array(h0, float); e[2] = 0
    n = np.cross(e, (0.0, 0.0, 1.0)); n /= np.linalg.norm(n)
    if n[1] < 0: n = -n
    core.GROUPS.append(('AIL' + name, bay, name, tuple(n), float(np.dot(n, h0))))
    core.GROUP_PRE['AIL' + name] = walls


def edited(p):
    for (x, y, z), new in EDITS.items():
        for sx in (1, -1):
            if p == (sx * x, y, z): return (sx * new[0], new[1], new[2])
    return p


def aileron_mesh(sx):
    """aileron (aft 25 %) in world mesh coords, its hinge pivot and heading (radians)."""
    M = Mesh()
    xs = [AIL_X[0] + 0.07] + [w[0] for w in WING if AIL_X[0] < w[0] < AIL_X[1]] + [AIL_X[1] - 0.07]
    rings = [[(sx * p[0], p[1], p[2]) for p in (r[4], r[5], r[6])] for r in (wing_ring(x) for x in xs)]
    ids = [[M.add(p) for p in r] for r in rings]
    for a, b in zip(ids, ids[1:]):
        for k in range(3):
            f = [a[k], a[(k + 1) % 3], b[(k + 1) % 3], b[k]]
            Pp = np.array([M.V[i] for i in f]); c = Pp.mean(0)
            cl = (np.mean([M.V[i] for i in a], 0) + np.mean([M.V[i] for i in b], 0)) / 2
            n = c - cl; n[0] = 0; n /= (np.linalg.norm(n) or 1)
            M.F.append((f, 'BODY', False, tuple(n)))
    M.F.append((list(ids[0]), 'BODY', False, (-sx, 0, 0)))
    if not (NEW and not TIP_SLAB):          # BF109F4_15: the cut-back outer end sits inside the tip (painted over it)
        M.F.append((list(ids[-1]), 'BODY', False, (sx, 0, 0)))
    h0 = (np.array(rings[0][0]) + np.array(rings[0][2])) / 2; h1 = (np.array(rings[-1][0]) + np.array(rings[-1][2])) / 2
    d = (h1 - h0) * sx
    hdg = np.arctan2(-d[1], d[0])
    if AIL_GROUP: ail_group(sx, 'AILR' if sx > 0 else 'AILL', h0, h1)
    return M, (h0 + h1) / 2, hdg


# BF109F4_3 (Kuoyi: "tail too thick, follow ALZ.SH"): fin and tailplane are zero-thickness two-sided plates (ALZ.SH
# does the same), outlines with more points for smooth curves; each side is a fan of triangles from an inner point.
FIN_OUT = [(23.35, 1.70), (24.10, 2.15), (24.75, 2.75), (25.25, 3.35), (25.65, 3.85), (26.00, 4.25), (26.40, 4.55),
           (26.85, 4.70), (27.30, 4.70), (27.75, 4.55), (28.15, 4.25), (28.50, 3.85), (28.80, 3.30), (29.02, 2.70),
           (29.17, 2.05), (29.24, 1.45), (29.22, 0.95), (28.60, 1.10)]          # (s, z) ft, LE up, rudder TE down
FIN_C = (27.0, 2.6)
TP_OUT = [(25.05, 0.0), (25.15, 1.40), (25.28, 2.40), (25.45, 3.20), (25.70, 3.80), (26.00, 4.20), (26.35, 4.42),
          (26.75, 4.45), (27.10, 4.30), (27.42, 3.95), (27.68, 3.40), (27.85, 2.60), (27.93, 1.60), (27.95, 0.0)]   # (s, |x|)
TP_C, TP_Z = (26.5, 2.0), 2.25


def fan_plate(M, pts3, c3, nrm):
    """two-sided fan: triangles (centre, p_k, p_k+1) on both faces."""
    ids = [M.add(p) for p in pts3]; c = M.add(c3); n = np.array(nrm, float)
    for k in range(len(ids)):                   # BF109F4_4: closed outline (the root segment made the triangle holes)
        t = [c, ids[k], ids[(k + 1) % len(ids)]]
        M.F.append((t, 'BODY', False, tuple(n))); M.F.append((t[::-1], 'BODY', False, tuple(-n)))


LENS_T = 1.0      # BF109F4_9: half thickness (units) of the tail surfaces at their centre (0 at the outline)


def fan_lens(M, pts3, c3, nrm, t=None, root_x=None):
    """thin closed surface: the outline (zero thickness) joined to an apex t units above and below c3.
    Kuoyi (BF109F4_8): the zero-thickness tailplanes looked like a jumble from the side (fin and tailplanes one flat
    shade, no edges).  Triangles are always flat (no twisted faces).  root_x: the outline edges lying on x = root_x
    (against the fin) are left open, as they would sit in the fin plane."""
    t = LENS_T if t is None else t
    ids = [M.add(p) for p in pts3]; n = np.array(nrm, float)
    for sg in (1, -1):
        c = M.add(tuple(np.array(c3, float) + sg * t * n))
        for k in range(len(ids)):
            e = [ids[k], ids[(k + 1) % len(ids)]]
            if root_x is not None and all(abs(M.V[i][0] - root_x) < 1e-6 for i in e): continue
            tri = [c] + e
            P_ = np.array([M.V[i] for i in tri], float)
            g = np.cross(P_[1] - P_[0], P_[2] - P_[0]); g /= (np.linalg.norm(g) or 1)
            if np.dot(g, n) * sg < 0: g = -g
            M.F.append((tri, 'BODY', False, tuple(g)))


SLAB_H = 1.0      # BF109F4_10: half thickness (units) of every tail surface (Kuoyi: one even thickness)


def slab(M, pts3, c3, nrm, h=None, open_edge=None):
    """BF109F4_10: tail surface of even thickness: the outline moved +-h along nrm (top/bottom = fans of flat
    triangles from c3) closed by flat side walls.  open_edge(p, q) -> True leaves that wall out (it sits inside
    another surface)."""
    h = SLAB_H if h is None else h
    n = np.array(nrm, float); c = np.array(c3, float)
    P0 = [np.array(p, float) for p in pts3]
    top = [M.add(tuple(p + h * n)) for p in P0]; bot = [M.add(tuple(p - h * n)) for p in P0]
    ct, cb = M.add(tuple(c + h * n)), M.add(tuple(c - h * n))
    pos = {tuple(int(round(x)) for x in M.V[i]) for i in top + bot + [ct, cb]}
    K = len(P0)
    for k in range(K):
        j = (k + 1) % K
        M.F.append(([ct, top[k], top[j]], 'BODY', False, tuple(n)))
        M.F.append(([cb, bot[j], bot[k]], 'BODY', False, tuple(-n)))
        if open_edge is not None and open_edge(P0[k], P0[j]): continue
        e = P0[j] - P0[k]; w = np.cross(e, n); w /= (np.linalg.norm(w) or 1)
        if np.dot(w, (P0[k] + P0[j]) / 2 - c) < 0: w = -w
        M.F.append(([top[k], bot[k], bot[j], top[j]], 'BODY', False, tuple(w)))
    return pos


def root_mid(poly2, xr):
    """centre of the root chord (points with |x| == xr) of a 2D (s, x) outline."""
    r = [p for p in poly2 if abs(p[1] - xr) < 1e-6]
    return (float(np.mean([p[0] for p in r])), xr)


def clip2(poly, k, val, keep_le):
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


def centroid(poly): return tuple(np.mean(np.array(poly), 0))
def fin_fixed(): return clip2(FIN_OUT, 0, RUDDER_HINGE, True)


def fin_rudder():
    """rudder outline; its top sits 1 unit under the fin top (C4 parts jitter up to 1 unit against the body: a
    flush top showed a step on the M.33)."""
    # BF109F4_10 (M33_6 rule, Kuoyi 2026-12-06): FA draws C4 parts +-1 unit off the body, so the rudder top showed
    # a step / notch.  Its top (hinge .. CAP_S) sits 1 unit inside a fixed cap 2 units deep.
    if TAIL == 'lens': return [(s_, z - 1.0 / U if z > 4.0 else z) for s_, z in clip2(FIN_OUT, 0, RUDDER_HINGE, False)]
    return [(s_, z - 1.0 / U if s_ <= CAP_S + 1e-6 and z > CAP_Z else z) for s_, z in clip2(FIN_OUT, 0, RUDDER_HINGE, False)]


CAP_S, CAP_Z = 28.5, 3.8      # fin cap over the rudder top: hinge .. CAP_S (ft), outline points above CAP_Z


def fin_cap():
    top = sorted(set((s_, z) for s_, z in clip2(FIN_OUT, 0, RUDDER_HINGE, False) if s_ <= CAP_S + 1e-6 and z > CAP_Z))
    return top, [(s_, z - 2.0 / U) for s_, z in top]


def tp_fixed(): return clip2(TP_OUT, 0, ELEV_HINGE, True)


def tp_elev(): return clip2(clip2(TP_OUT, 0, ELEV_HINGE, False), 1, ELEV_X0, False)


def tail(M):
    fx = fin_fixed(); c = centroid(fx)
    if TAIL == 'lens':                  # BF109F4_9 tail
        fan_plate(M, [P(s_, 0.0, z) for s_, z in fx], P(c[0], 0.0, c[1]), (1, 0, 0))
        for sx in (1, -1):              # tailplanes thickest at the root (apex on the root chord)
            tp = tp_fixed(); c = root_mid(tp, 0.0)
            fan_lens(M, [P(s_, sx * x, TP_Z) for s_, x in tp], P(c[0], 0.0, TP_Z), (0, 0, 1), root_x=0.0)
        return
    pos = slab(M, [P(s_, 0.0, z) for s_, z in fx], P(c[0], 0.0, c[1]), (1, 0, 0))
    top, bot = fin_cap()                 # fixed cap, same thickness, open underneath (inside the rudder)
    h = SLAB_H; cap = set(); idsT, idsB = [], []
    for side in (1, -1):
        for (s0, z0), (s1, z1), (b0, w0), (b1, w1) in zip(top, top[1:], bot, bot[1:]):
            q = [M.add(P(s0, side * h / U, z0)), M.add(P(s1, side * h / U, z1)), M.add(P(b1, side * h / U, w1)),
                 M.add(P(b0, side * h / U, w0))]
            M.F.append((q, 'BODY', False, (side, 0, 0))); cap |= {tuple(int(round(x)) for x in M.V[i]) for i in q}
    for (s0, z0), (s1, z1) in zip(top, top[1:]):         # top band
        q = [M.add(P(s0, h / U, z0)), M.add(P(s0, -h / U, z0)), M.add(P(s1, -h / U, z1)), M.add(P(s1, h / U, z1))]
        nrm = np.array([0.0, (z1 - z0), (s1 - s0)])          # (x, fwd, up): up and aft
        nrm /= np.linalg.norm(nrm) or 1
        M.F.append((q, 'BODY', False, tuple(nrm))); cap |= {tuple(int(round(x)) for x in M.V[i]) for i in q}
    (s0, z0), (b0, w0) = top[-1], bot[-1]                 # aft end wall
    q = [M.add(P(s0, h / U, z0)), M.add(P(b0, h / U, w0)), M.add(P(b0, -h / U, w0)), M.add(P(s0, -h / U, z0))]
    M.F.append((q, 'BODY', False, (0, -1, 0))); cap |= {tuple(int(round(x)) for x in M.V[i]) for i in q}
    # BF109F4_10 painter order: the main tree first splits at the elevator hinge plane, then (aft side) at the rudder
    # hinge plane; rudder + cap are one object aft of it, elevators are boxed aft of theirs (oclip)
    core.GROUPS.append(('RUDCAP', None, 'RUD', (0, 1, 0), P(RUDDER_HINGE, 0, 0)[1], cap))
    core.FORCE[:] = [((0, 1, 0), P(ELEV_HINGE, 0, 0)[1]), ((0, 1, 0), P(RUDDER_HINGE, 0, 0)[1])]
    xr = SLAB_H / U                     # tailplane roots on the fin's side face (no interpenetration)
    for sx, nm in ((1, 'ELR'), (-1, 'ELL')):
        tp = [(s_, max(x, xr)) for s_, x in tp_fixed()]; c = centroid(tp)
        pos = slab(M, [P(s_, sx * x, TP_Z) for s_, x in tp], P(c[0], sx * c[1], TP_Z), (0, 0, 1),
                   open_edge=lambda p, q: abs(abs(p[0]) - SLAB_H) < 1e-6 and abs(abs(q[0]) - SLAB_H) < 1e-6)



def box_loft(M, sec, cap_front=True, cap_back=True):
    """sec: [(s, x0, x1, z0, z1)] rectangles going aft -> closed loft."""
    rings = [[P(s, x0, z1), P(s, x1, z1), P(s, x1, z0), P(s, x0, z0)] for s, x0, x1, z0, z1 in sec]
    ids = [[M.add(p) for p in r] for r in rings]
    for a, b in zip(ids, ids[1:]):
        for k in range(4):
            f = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            n = [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)][k]
            M.F.append((f, 'BODY', False, n))
    if cap_front: M.F.append((ids[0][::-1], 'BODY', False, (0, 1, 0)))
    if cap_back: M.F.append((ids[-1], 'BODY', False, (0, -1, 0)))


def radiators(M):
    """shallow radiator baths under each inner wing, oil cooler is in the chin of the fuselage rings."""
    for sx in (1, -1):
        def R(s, d, a=2.45, b=4.35):
            zt = wing_h(3.4) - 0.40
            x0, x1 = (a, b) if sx > 0 else (-b, -a)
            return (s, x0, x1, zt - d, zt + 0.05)
        box_loft(M, [R(7.9, 0.05, 2.65, 4.15), R(8.4, 0.42), R(10.6, 0.42), R(11.3, 0.10, 2.6, 4.2)])


def trop_filter(M):
    """the "Trop" sand filter on the supercharger intake, left side of the cowling."""
    x0 = -fus_w(6.0) + 0.15
    box_loft(M, [(4.9, x0 - 0.30, x0, 0.05, 0.45), (5.4, x0 - 0.55, x0, -0.05, 0.62), (6.9, x0 - 0.55, x0, -0.05, 0.62),
                 (7.2, x0 - 0.25, x0, 0.05, 0.50)])


def mast(M):
    """radio mast behind the hood (two-sided thin plate)."""
    geo.plate(M, [P(13.95, 0, 2.35), P(14.45, 0, 2.35), P(14.75, 0, 3.85), P(14.55, 0, 3.85)], (1, 0, 0), 87, 87)


# ------------------------------------------------------------------ gear
WHEELS_FT = {'M': (1.04, 0.30), 'T': (0.42, 0.18)}
HUBS = {'M': (192, 420, 32), 'T': (224, 420, 32)}
# BF109F4_7 (Kuoyi + front photo of a Bf 109G): legs hinge further out under the wing root, splay 22 deg outward,
# wheels cambered 11 deg (tops inward), axle stub outboard of the leg.
MAIN_PIVOT = (7.9, 1.75, -1.85)          # s, x, z of the right leg's hinge (wing root underside)
SPLAY, CAMBER = np.radians(22.0), np.radians(11.0)
MAIN_AXLE = (6.86, 1.75 + np.tan(np.radians(22.0)) * (4.31 - 1.85), -4.31)   # leg end (s, x, z)
STUB = 0.45                               # ft from the leg end to the wheel centre, along the cambered axle


def tyre_band(M, cx, cy, cz, kind, cam=0.0):
    """tread band (octagon prism along x) around the wheel centre; cam = roll (rad, + = top toward -x)."""
    r = WHEELS_FT[kind][0] * U
    R = r / np.cos(np.pi / core.NG)
    hwu = core.WHEELS[kind][1]
    n0, f0 = len(M.V), len(M.F)
    geo.prism(M, geo.ngon(R, core.NG, cy, cz, np.pi / core.NG), 0, cx - hwu, cx + hwu, TYRE)
    del M.F[-2:]
    if cam:
        c, s_ = np.cos(cam), np.sin(cam)
        for i in range(n0, len(M.V)):
            x, y, z = M.V[i]; dx, dz = x - cx, z - cz
            M.V[i] = (cx + dx * c - dz * s_, y, cz + dx * s_ + dz * c)
        M.F = [(f[0], f[1], f[2], tuple((f[3][0] * c - f[3][2] * s_, f[3][1], f[3][0] * s_ + f[3][2] * c)))
               if k >= f0 else f for k, f in enumerate(M.F)]


def main_leg(sx):
    """right (sx 1) / left (sx -1) leg in the hinge frame: oleo strut from the hinge to the axle, stub axle and the
    cambered wheel just outboard (wheel plane tilted CAMBER, top inward)."""
    M = Mesh()
    ps, px, pz = MAIN_PIVOT; as_, ax, az = MAIN_AXLE
    d = np.array([sx * (ax - px), (ps - as_), az - pz]) * U        # (x, fwd, up) units
    geo.strut(M, (0, 0, 0), tuple(d * 0.55), 1.1, STRUT)              # upper leg (thicker)
    geo.strut(M, tuple(d * 0.5), tuple(d), 0.8, 150)                  # chromed oleo
    axv = np.array([sx * np.cos(CAMBER), 0, np.sin(CAMBER)])           # axle direction (outward, tilted up)
    wc = d + axv * STUB * U
    geo.strut(M, tuple(d), tuple(wc), 0.6, 150, n=4)                  # axle stub
    # gear door: thin plate on the outer side of the leg, two-sided
    o = np.array([sx * 0.6, 0, 0]) * U
    n = np.cross(d, [0, 1.0, 0]); n /= np.linalg.norm(n)
    q = [o + d * 0.05 + [0, 0.55 * U, 0], o + d * 0.05 - [0, 0.55 * U, 0], o + d * 0.62 - [0, 0.55 * U, 0], o + d * 0.62 + [0, 0.55 * U, 0]]
    geo.plate(M, [tuple(p) for p in q], tuple(n * sx), 133, 133)
    cam = sx * CAMBER                       # rotate the band about fwd: +x side up for the right wheel (top inward)
    # BF109F4_8: the tread band is drawn inside the camber C4 (u2_core.CAMBER_BAND), axis-aligned there; tilted in
    # the leg mesh its integer-rounded corners did not wrap the hub octagon (Kuoyi: 八角型沒包好)
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, [(wc[0], wc[1], wc[2], 'M', CAM_SIGN * int(round(np.degrees(cam) * 65536 / 360)))]


CAM_SIGN = 1                             # BF109F4_8: C4 roll +sx*CAMBER = top inward (checked in the emulator; -1 in _7 put the hub 11 deg outward)


def tail_leg():
    M = Mesh(); r = WHEELS_FT['T'][0]
    L = (0.10 - (-0.62)) * U
    geo.strut(M, (0, 0.3 * U, 0), (0, 0, -L), 0.8, STRUT)
    tyre_band(M, 0, 0, -L, 'T')
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, [(0, 0, -L, 'T')]


# ------------------------------------------------------------------ cockpit from F51.SH (Kuoyi 2026-12-05 rule)
# Generated shapes reuse the donor SH's transparent canopy glass, pilot, instrument panel and cockpit pictures
# (faces + texture).  f51_cockpit.json = node f51_cockpit_dump.cjs SH/F51.SH (57 faces, F51 units x, fwd, up).
CK_KX, CK_KY, CK_KZ = 0.83, 0.68, 0.62          # F51 canopy (10 x 22 x 6 units) -> Bf 109 hood (s 9.5 .. 14.4)
CK_Y0, CK_Z0 = 1.53, 5.0                        # F51 fwd 14 -> s 9.5 ; F51 up 1 (its deck) -> 1.63 ft, just above our deck
F51_ROWS = [(16, 81, 484), (150, 226, 550)]      # F51 PIC rows copied into our PIC (src v0, v1, dst v0)


def ck_map(p):
    x, y, z = p
    return (x * CK_KX, CK_Y0 + (y - 14) * CK_KY, CK_Z0 + (z - 1) * CK_KZ)


def ck_uv(u, v):
    for a, b, d in F51_ROWS:
        if a <= v <= b: return (u, v - a + d)
    raise ValueError(('F51 uv outside the copied rows', u, v))


PILOT_KEEP, PILOT_DROP = (0x1650, 0x17B4), (0x18A9, 0x18CA)   # F51 draws its pilot twice (x -3 and +2): keep one, on x 0
WS_X = 0.75                                                # windshield front base half width (ft), symmetric
SNAP_K = 0.9                                               # glass bottom edge -> 0.9 of the fuselage half width


def fus_surface(s, frac):
    """height (ft) of the fuselage ring's upper surface at x = frac * half width (superellipse as geo.ring_pts)."""
    S = [f[0] for f in FUS]
    w, zt, zb, nu = (float(np.interp(s, S, [f[k] for f in FUS])) for k in (1, 2, 3, 4))
    zc = min(1.0, (zt + zb) / 2)
    return zc + (zt - zc) * max(0.0, 1 - frac ** nu) ** (1 / nu), w


def cockpit_faces(M):
    """add the F51 cockpit vertices to M (main buffer); return face records for the cockpit object."""
    import json
    F = json.load(open(os.path.join(HERE, 'f51_cockpit.json')))
    key, recs = {}, []
    for f in F:
        if f['o'] in PILOT_DROP: continue
        pilot = f['o'] in PILOT_KEEP
        glass = f['col'] == 0 and not pilot
        ids = []
        for p in f['pts']:
            q = ck_map(p)
            if pilot: q = (0.0, q[1], q[2])
            if glass and p[2] <= 1:                         # bottom edge of the glass: down onto the fuselage, no gap
                s_ = S0 - q[1] / U
                z, w = fus_surface(s_, SNAP_K)
                q = (np.sign(p[0]) * SNAP_K * w * U if p[0] else 0.0, q[1], z * U - 0.3)
            elif glass and p[1] >= 13 and p[2] <= 2:        # BF109F4_4: windshield front base onto the cowling top
                s_ = S0 - q[1] / U
                x = np.sign(p[0]) * WS_X * U
                z, w = fus_surface(s_, WS_X / fus_w(s_))
                q = (x, q[1], z * U - 0.3)
            q = tuple(int(round(c)) for c in q)
            q = CK_EDITS.get(q, q)
            k = (glass,) + q
            if k not in key: key[k] = M.add(q)
            ids.append(key[k])
        uv = [ck_uv(u, v) for u, v in f['uv']]
        keep = [k for k in range(len(ids)) if ids[k] != ids[k - 1]]
        ids, uv = [ids[k] for k in keep], [uv[k] for k in keep]
        if len(set(ids)) < 3: continue
        recs.append(dict(ids=ids, uv=uv, fl=f['fl'], col=f['col'], glass=glass, pilot=pilot))
    return recs


def cockpit_bytes(recs, V):
    """FC bytes in F51's own flags/colour, re-encoded for big indices / UVs: idx u16 (0x400), UV u16 (no 0x100),
    plane point i16 (no 0x200); normal from the winding (FA rule: sum PxP points inward).
    Draw order inside the hood: inward-facing glass, cockpit pictures + panel, pilot, outward glass."""
    cen = np.mean([V[i] for r in recs for i in r['ids']], 0)
    def enc(r):
        Pp = np.array([V[i] for i in r['ids']], float)
        f = bsp.Face(r['ids'], Pp, 0); n = f.n
        fl = (r['fl'] | 0x400) & ~0x300
        c = Pp.mean(0); pt = [int(round(c[0])), int(round(c[2])), int(round(c[1]))]
        nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
        b = struct.pack('<BHH', 0xFC, fl, r['col']) + struct.pack('<3h', *nn) + struct.pack('<3h', *pt)
        b += bytes([len(r['ids'])]) + b''.join(struct.pack('<H', i) for i in r['ids'])
        b += b''.join(struct.pack('<HH', u, v) for u, v in r['uv'])
        out = np.dot(n, c - cen) > 0
        return b, out
    groups = [[], [], [], []]
    for r in recs:
        b, out = enc(r)
        if r['glass']: groups[3 if out else 0].append(b)
        elif r['pilot']: groups[2].append(b)                 # pilot side profile
        else: groups[1].append(b)                          # cockpit pictures, panel
    return b''.join(b for g in groups for b in g)


class CockpitOrder(core.DeepOrder):
    """adds the cockpit object to the main painter tree (the first build with the main buffer)."""
    pending = None

    def build(s, faces, objs, depth=0):
        if depth == 0 and CockpitOrder.pending is not None and len(s.V) > 300:
            recs = CockpitOrder.pending; CockpitOrder.pending = None
            P = np.array([s.V[i] for r in recs for i in r['ids']], float)
            V = s.V
            # BF109F4_6: the deck / hood faces under the glass are drawn first inside the cockpit object (the tree
            # sometimes drew the right half after the glass and hid it)
            lo, hi = P.min(0) - 0.6, P.max(0) + 0.6
            deck = [f for f in faces if isinstance(f.col[0], tuple) and f.n[2] > 0.3 and
                    all(abs(V[i][0]) <= 4.6 and -14.6 <= V[i][1] <= 2.6 and V[i][2] >= 1.5 for i in f.ids)]
            ds = set(map(id, deck)); faces = [f for f in faces if id(f) not in ds]
            def emit_ck(a, deck=deck, recs=recs, V=V):
                for f in deck:
                    a.emit(core.tex_face(f.ids, V, f.n, [uv_of(f.col[0][1], V[i]) for i in f.ids]))
                a.emit(cockpit_bytes(recs, V))
            print('cockpit object: deck faces', len(deck))
            objs = list(objs) + [bsp.Obj('cockpit', lo, hi, emit_ck)]
        return super().build(faces, objs, depth)


core.DeepOrder = CockpitOrder


# ------------------------------------------------------------------ texture: planar projections
PIC_W, PIC_H = 256, 627
KS = 8.6                       # side / top: px per ft along the fuselage
ZTOP = 4.85                    # side regions: v = v0 + (ZTOP - z) * KS  (z -2.47 .. 4.85)
KX = 5.0                       # top / bottom: px per ft across (|x| 0 .. 16.3, mirrored)
REG = {'R0': 0, 'R1': 64, 'L0': 128, 'L1': 192, 'T': 256, 'B': 338}
PROP_V = 420

SAND, BLUE, YEL, WHITE, BLACK, GREEN, GLASS, GREY, RED = 86, 132, 187, 144, 159, 110, 78, 151, 179
DARKER = {86: 88, 87: 89, 85: 87, 132: 134, 133: 135, 187: 186, 188: 187, 144: 146, 146: 148, 159: 159, 110: 111,
          78: 76, 151: 153, 179: 178, 88: 90, 134: 136}


def uv_of(kind, v):
    x, s, z = v[0] / U, S0 - v[1] / U, v[2] / U
    u = s * KS
    if kind[0] in 'RL': vv = REG[kind] + (ZTOP - z) * KS
    else: vv = REG[kind] + abs(x) * KX
    hi = REG[kind] + (63 if kind[0] in 'RL' else 81)
    return (int(round(min(max(u, 0), PIC_W - 1))), int(round(min(max(vv, REG[kind]), hi))))


def classify(M):
    """BODY faces -> ('proj', region): wings / tailplane by up/down, fuselage / fin by the face normal."""
    out = []
    for ids, col, sm, n in M.F:
        if col != 'BODY': out.append((ids, col, sm, n)); continue
        Pm = np.array([M.V[i] for i in ids]).mean(0)
        x, s, z = Pm[0] / U, S0 - Pm[1] / U, Pm[2] / U
        n = np.array(n, float); n /= (np.linalg.norm(n) or 1)
        nx, nz = n[0], n[2]
        wingish = abs(x) > fus_w(s) + 0.2 and abs(nx) < 0.9
        if wingish: k = 'T' if nz >= 0 else 'B'
        elif nz > 0.82: k = 'T'
        elif nz < -0.82: k = 'B'
        else:
            side = 'R' if (nx > 0.03 or (abs(nx) <= 0.03 and x >= 0)) else 'L'
            k = side + ('1' if nz < -0.3 else '0')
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
        if isinstance(col, tuple) and col[0] == 'pod':        # BF109F4_19 rocket pod front (part-local x, z)
            u0, v0, sz = POD_UV; c = (sz - 1) / 2.0
            a.emit(core.tex_face(f.ids, s.V, f.n, [(int(round(u0 + c + s.V[i][0] * 2.5)), int(round(v0 + c - (s.V[i][2] + 3.0) * 2.5)))
                                                    for i in f.ids]))
            return
        if isinstance(col, tuple) and col[0] == 'proj':
            W = (lambda i: s.V[i]) if len(col) == 2 else (lambda i: to_world(col[2], s.V[i]))
            a.emit(core.tex_face(f.ids, s.V, f.n, [uv_of(col[1], W(i)) for i in f.ids]))
        else: super().face(a, f)


core.Tree = TexTree
_tex_face = core.tex_face


def tex_face_t(ids, V, nrm, uv):
    b = _tex_face(ids, V, nrm, uv)
    if all(v >= PROP_V and u < 192 for u, v in uv):           # propeller blur: 0xFF = transparent
        b = bytearray(b); struct.pack_into('<H', b, 1, struct.unpack_from('<H', b, 1)[0] | 0x10); b = bytes(b)
    return b


core.tex_face = tex_face_t


# ------------------------------------------------------------------ propeller: real blades that stop (M.33 / F6F_5 rules)
# One F0 per frame keeps a per-object state (after the wheel-spin table in SPIN_TBL): powered = airborne, or alive and
# (thrust >= 20 % or rolling) (F6F_5: idle thrust is >= 3 %, so the old 3 % rule never stopped the prop);
# spin up 8 s, down 15 s.  Below 2.5 rev/s the real 3 blades (C4 part BLADES, roll = angle), above it the blur disc.
import keystone
KSA = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
REV = lambda r: int(round(r * 65536))
WMAX = REV(10.0); ACC = round(WMAX / (8 * 256)); DEC = round(WMAX / (15 * 256)); SHOW = REV(2.5)
TBL0 = 32 * 8                  # u2_core wheel-spin table comes first
TBL_N = 32                     # 32 x 16 bytes (id, clock, angle, rate), then the mode byte
MODE_OFF = TBL0 + TBL_N * 16
ROLL_OFF = MODE_OFF + 16       # b17_ctl roll-rate table (128 x 8)
PH, PH2 = 0x12345678, 0x23456780
PROP_S, PROP_R = 1.0, 4.9      # hub station, blade radius (ft)
POWER_THR = 20


def blades_mesh():
    """3 VDM blades in the hub frame (x right, y fwd, z up), frame 0 = one blade straight up; black-green, no tips."""
    M = Mesh()
    st = [(0.9, 0.55), (1.6, 0.78), (2.8, 0.80), (4.0, 0.62), (PROP_R, 0.38)]          # (radius, chord) ft
    for b in range(3):
        t = np.radians(120 * b); d = np.array([np.sin(t), 0, np.cos(t)]); w = np.array([np.cos(t), 0, -np.sin(t)])
        for (r0, c0), (r1, c1) in zip(st, st[1:]):
            tw0, tw1 = 0.55 - 0.3 * r0 / PROP_R, 0.55 - 0.3 * r1 / PROP_R          # chord tilt (fwd per chord)
            q = [r0 * d - c0 / 2 * w + [0, -c0 / 2 * tw0, 0], r0 * d + c0 / 2 * w + [0, c0 / 2 * tw0, 0],
                 r1 * d + c1 / 2 * w + [0, c1 / 2 * tw1, 0], r1 * d - c1 / 2 * w + [0, -c1 / 2 * tw1, 0]]
            geo.plate(M, [tuple(np.array(p) * U) for p in q], (0, 1, 0), 110, 110)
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
        cmp dword ptr [esi + 0x1ee], {POWER_THR << 8}
        jge prun
        mov eax, dword ptr [esi + 0x34]
        add eax, 0xff
        cmp eax, 0x1fe
        jbe pstop
    prun:
        inc edx
    pstop:
        mov eax, ecx
        and eax, {TBL_N - 1}
        shl eax, 4
        add edi, eax
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi + {TBL0}], cx
        jne pinit
        mov ebp, eax
        sub ebp, dword ptr [edi + {TBL0 + 4}]
        cmp ebp, 256
        ja pinit
        mov dword ptr [edi + {TBL0 + 4}], eax
        mov eax, dword ptr [edi + {TBL0 + 12}]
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
        mov dword ptr [edi + {TBL0 + 12}], eax
        imul eax, ebp
        sar eax, 8
        add dword ptr [edi + {TBL0 + 8}], eax
        jmp pout
    pinit:
        mov word ptr [edi + {TBL0}], cx
        mov dword ptr [edi + {TBL0 + 4}], eax
        mov dword ptr [edi + {TBL0 + 8}], 0
        neg edx
        and edx, {WMAX}
        mov dword ptr [edi + {TBL0 + 12}], edx
    pout:
        mov eax, dword ptr [edi + {TBL0 + 8}]
        mov word ptr [ebx + {c4_disp}], ax
        cmp dword ptr [edi + {TBL0 + 12}], {SHOW}
        jge fin
        mov edi, {PH}
        mov byte ptr [edi + {MODE_OFF}], 1
    fin:
        popad
        popfd
    """, 0)[0])


def make_prop_emit(hub, disc_ids, V_of, agl, frames):
    """F0: update this object's propeller state; blades (C4, roll = angle) if slow, else the blur disc frames."""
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
            q = list(disc_ids); flip = np.dot(bsp.Face(q, [V[i] for i in q], 0).n, n) < 0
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


# ------------------------------------------------------------------ moving control surfaces (M.33 method)
# Deflection d (-256..256), b17_ctl rules: pitch = player stick 0x5451EC, AI (G - 1) x gain; roll = player stick
# 0x5451E8, AI bank rate per object (table at ROLL_OFF).  Rudder: FA's _PLrudder (-1 / 0 / 1) x full deflection.
# C4 angle = d x CTL_MAX / 256; ailerons / elevators turn in pitch about their hinge, the rudder in heading.
sys.path.insert(0, os.path.join(HERE, '..', 'b17'))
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
               "        cmp eax, -1\n        jge r2\n        mov eax, -1\n    r2:\n        imul eax, eax, 256")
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
        if not TIP_SLAB: part_edits(nm, Ml)                          # BF109F4_15 (his _14 aileron corner)
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_ctl_emit(nm, 'roll', -sx, 0x0A, piv, hdg)       # + right roll: right TE up (pitch -)
        G.append(g)
    for sx, nm in ((1, 'ELR'), (-1, 'ELL')):
        Mw = Mesh(); el = tp_elev(); c = centroid(el)
        if TAIL == 'lens':
            c = root_mid(el, ELEV_X0)
            fan_lens(Mw, [P(s_, sx * x, TP_Z) for s_, x in el], P(c[0], sx * c[1], TP_Z), (0, 0, 1))
        else: slab(Mw, [P(s_, sx * x, TP_Z) for s_, x in el], P(c[0], sx * c[1], TP_Z), (0, 0, 1))
        Ml, piv = part_from_world(nm, Mw, P(ELEV_HINGE, sx * 1.5, TP_Z))
        part_edits(nm, Ml)
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_ctl_emit(nm, 'pitch', -1, 0x0A, piv, 0.0)        # pull: TE up
        if TAIL != 'lens': g.oclip = (1, -1e9, P(ELEV_HINGE, 0, 0)[1] - 0.05)  # BF109F4_10: ordering box aft of the hinge plane
        G.append(g)
    Mw = Mesh(); rd = fin_rudder(); c = centroid(rd)
    if TAIL == 'lens': fan_plate(Mw, [P(s_, 0.0, z) for s_, z in rd], P(c[0], 0.0, c[1]), (1, 0, 0))
    else: slab(Mw, [P(s_, 0.0, z) for s_, z in rd], P(c[0], 0.0, c[1]), (1, 0, 0))
    Ml, piv = part_from_world('RUD', Mw, P(RUDDER_HINGE, 0.0, 2.6))
    part_edits('RUD', Ml)
    g = core.Gear('RUD', Ml, piv, anim=False)
    g.emit_fn = make_ctl_emit('RUD', 'rudder', -1, 0x08, piv, 0.0)          # _PLrudder 1 = right: TE right (hdg -)
    G.append(g)
    return G


# ------------------------------------------------------------------ external stores (BF109F4_18)
# Kuoyi's BF109F4.PT (2026-12-10): hp3 centre (0, -10, 0) F150.GAS ($1701), hp4 pair (+-15, -9, 2) LAU10.JT ($1705);
# both allow fuel tanks and other stores (MK-82).  Each slot reads this object's station record (obj + [obj+0x114]
# + hp * 0x11: dword typedef, u16 count) and draws: GAS class 8 -> drop tank, JT "MK-8.." -> MK-82 bomb, any other
# JT -> rocket pod; nothing when empty.  Store top at the hardpoint (FA drops the weapon from there).
STORES = os.environ.get('BF_STORES', '1') == '1'
ST_TANK, ST_BOMB, ST_POD = 1, 2, 3
ST_OFF = ROLL_OFF + 128 * 8                           # one kind byte per slot after the roll table
# (name, hp, rank, default kind, (x, up, fwd)): the right store goes when 2 are left, the left one when 1 is
ST_SLOTS = [('C', 3, 1, ST_TANK, (0, -10, 0)), ('R', 4, 2, ST_POD, (15, -9, 2)), ('L', 4, 1, ST_POD, (-15, -9, 2))]
BOMB_ROLL = 45                                        # fins in an X (Kuoyi's F6F rule)
ST_F = (-13, 11)                                      # store fwd extent (tank -13..11, bomb -13..7, pod -12..10)
TANK_COL = int(os.environ.get('BF_TANKCOL', '158'))  # near-black so the faces still shade
POD_UV = (192, 452, 16)                               # free 16x16 PIC block under the tail-wheel hub: pod front


def under_z(M, x, f):
    """lowest skin of the body mesh on the vertical line (x, f) (None if none)"""
    zs = []
    for ids, col, sm, n in M.F:
        P_ = [M.V[i] for i in ids]
        for k in range(1, len(P_) - 1):
            a, b, c = np.array(P_[0]), np.array(P_[k]), np.array(P_[k + 1])
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9: continue
            l1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (f - a[1])) / d
            l2 = ((b[0] - a[0]) * (f - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
            if l1 < -1e-6 or l2 < -1e-6 or l1 + l2 > 1 + 1e-6: continue
            zs.append(a[2] + l1 * (b[2] - a[2]) + l2 * (c[2] - a[2]))
    return min(zs) if zs else None


def snug_slots(M):
    """BF109F4_19 (Kuoyi: no pylons drawn, so the stores must sit right on the fuselage / wing): store top = the
    lowest skin over the store's footprint (x +-1.5, fwd ST_F), whole units"""
    out = []
    for nm, hp, rank, dflt, (x, up, f) in ST_SLOTS:
        zs = [under_z(M, x + dx, f + df) for dx in (-1.5, 0, 1.5) for df in range(ST_F[0], ST_F[1] + 1)]
        zs = [z for z in zs if z is not None]
        top = int(np.floor(min(zs) + 0.3))
        print('store slot', nm, 'hp', hp, 'PT up', up, '-> top', top, '(skin %.2f)' % min(zs))
        out.append((nm, hp, rank, dflt, (x, top, f)))
    ST_SLOTS[:] = out


def _lathe(M, prof, n, col, zc):
    rings = []
    for f, r in prof:
        rings.append([(0.0, f, zc)] if r <= 0 else
                     [(r * np.cos(2 * np.pi * (k + 0.5) / n), f, zc + r * np.sin(2 * np.pi * (k + 0.5) / n)) for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            if len(A) == 1: q = [A[0], B[(k + 1) % n], B[k]]
            elif len(B) == 1: q = [A[k], A[(k + 1) % n], B[0]]
            else: q = [A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]
            m = np.mean(q, 0); o = m - np.array([0, m[1], zc])
            M.F.append(([M.add(v) for v in q], col, False, tuple(o / (np.linalg.norm(o) or 1))))
    for R_, nf in ((rings[0], 1), (rings[-1], -1)):
        if len(R_) > 1: M.F.append(([M.add(v) for v in R_], col if nf < 0 else col, False, (0, nf, 0)))


def store_mesh(kind):
    """part mesh (x right, y fwd, z up), top of the store at the origin"""
    M = Mesh()
    if kind == ST_TANK:                               # 300 l drop tank, black (Kuoyi, BF109F4_21; _18-_20 light blue)
        _lathe(M, [(11, 0), (8, 2.2), (4, 3.0), (-6, 2.8), (-12, 1.2), (-13, 0)], 8, TANK_COL, -3.0)
    elif kind == ST_BOMB:                             # FA's own MK82.SH (top at 0), rolled 45 deg
        sys.path.insert(0, os.path.join(HERE, '..'))
        import fa_weapons
        V, FF = fa_weapons.load('MK82.SH')
        c, s_ = np.cos(np.radians(BOMB_ROLL)), np.sin(np.radians(BOMB_ROLL)); zc = -3.0
        V = [(v[0] * c - (v[2] - zc) * s_, v[1], v[0] * s_ + (v[2] - zc) * c + zc) for v in V]
        for fl, col, q in FF:
            P_ = np.array([V[i] for i in q], float)
            n = np.cross(P_[1] - P_[0], P_[2] - P_[0]); n = n / (np.linalg.norm(n) or 1)
            M.F.append(([M.add(V[i]) for i in q], col, False, tuple(n)))
    else:                                             # rocket pod: 8-sided tube, dark front and rear
        _lathe(M, [(10, 3.0), (-12, 3.0)], 8, GREY, -3.0)
        # front: textured with the tube mouths (POD_UV), rear: dark
        M.F = [(ids, ('pod',) if n[1] > 0.9 else BLACK if n[1] < -0.9 else col, sm, n) for ids, col, sm, n in M.F]
    return M


def store_x86(hp, rank, dflt):
    stn = hp * 0x11
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        mov edi, {PH}
        mov byte ptr [edi], {dflt}
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz fin
        cmp cx, word ptr [0x553838]
        jae fin
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz fin
        mov byte ptr [edi], 0
        mov ebx, {stn}
        add ebx, dword ptr [esi + 0x114]
        add ebx, esi
        movzx edx, word ptr [ebx + 4]
        and edx, 0x7fff
        cmp edx, {rank}
        jb fin
        mov edx, dword ptr [ebx]
        test edx, edx
        jz fin
        cmp byte ptr [edx], 8
        jne j7
        mov byte ptr [edi], {ST_TANK}
        jmp fin
    j7:
        cmp byte ptr [edx], 7
        jne fin
        mov byte ptr [edi], {ST_POD}
        mov eax, dword ptr [edx + 5]
        test eax, eax
        jz fin
        cmp dword ptr [eax], 0x382d4b4d
        jne fin
        mov byte ptr [edi], {ST_BOMB}
    fin:
        popad
        popfd
    """, 0)[0])


def make_store_emit(si, hp, rank, dflt, pos):
    """F0: this object's store kind for the slot -> the C4 that draws that store (or nothing)"""
    def emit(a):
        body = store_x86(hp, rank, dflt); ph = struct.pack('<I', PH); assert body.count(ph) == 1
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        a.abs.append((st + body.find(ph), 'SPIN_TBL', ST_OFF + si))
        L_end = a.new('SE'); labs = []
        for k in (ST_TANK, ST_BOMB, ST_POD):
            L = a.new('SK'); labs.append((k, L))
            a.emit(b'\x80\x3D'); a.abs32('SPIN_TBL', ST_OFF + si); a.emit(bytes([k]))   # cmp byte [kind], k
            a.emit(b'\x75\x0B')                                                          # jne -> next test
            a.f0_resume(L, 'RESUME')
        a.f0_resume(L_end, 'RESUME')
        for k, L in labs:
            a.label(L); a.c4((pos[0], pos[1], pos[2]), (0, 0, 0), 'part_ST%d' % k); a.jmp(L_end)
        a.label(L_end)
    return emit


def store_gears():
    """one part per store kind; each Gear's object is one slot (box = its part at the slot)"""
    G = []
    for (nm, hp, rank, dflt, pos), k in zip(ST_SLOTS, (ST_TANK, ST_BOMB, ST_POD)):
        g = core.Gear('ST%d' % k, store_mesh(k), (pos[0], pos[2], pos[1]), anim=False)
        g.emit_fn = make_store_emit(ST_SLOTS.index((nm, hp, rank, dflt, pos)), hp, rank, dflt, pos)
        G.append(g)
    return G


# ------------------------------------------------------------------ paint
def cross(dx, dz, H):
    """Balkenkreuz: 2 black, 1 white, 3 thin black edge, 0 none; H = half size (ft)."""
    a, b = abs(dx), abs(dz)
    def inc(w, L): return (a <= w and b <= L) or (b <= w and a <= L)
    if inc(0.19 * H, H): return 2
    if inc(0.37 * H, H): return 1
    if inc(0.42 * H, H * 1.0): return 3
    return 0


def glyph_mask(ch, h_ft, px_per_ft):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(h_ft * px_per_ft * 1.35))
    im = Image.new('L', (int(h_ft * px_per_ft * 1.6), int(h_ft * px_per_ft * 1.8)), 0)
    ImageDraw.Draw(im).text((0, 0), ch, fill=255, font=f)
    a = np.array(im) > 127; ys, xs = np.nonzero(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return a


FIVE = None


def five(ds, dz, H=1.45):
    """white "5" with a thin black edge: ds, dz = offset from its centre (ft); 1 white, 3 edge, 0 none."""
    global FIVE
    if FIVE is None: FIVE = glyph_mask('5', H, 40)
    h, w = FIVE.shape; k = h / H
    def at(a, b):
        i, j = int((H / 2 - b) * k), int((a + w / k / 2) * k)
        return 0 <= i < h and 0 <= j < w and FIVE[i, j]
    if at(ds, dz): return 1
    e = 0.06
    if any(at(ds + p, dz + q) for p, q in ((e, 0), (-e, 0), (0, e), (0, -e))): return 3
    return 0


def demarc(s):
    """sand / blue line on the fuselage side (ft, z), with a slight wave."""
    z = float(np.interp(s, [8.5, 11, 15, 19, 22.5, 25.5, 27.5, 30], [-1.1, -0.75, -0.55, -0.35, -0.15, 0.25, 0.9, 1.0]))
    return z + 0.07 * np.sin(s * 2.1)


def hinge(z): return 27.75 - 0.12 * (z - 1.3)


CROSS_UP = os.environ.get('BF_CROSSUP', '1') == '1'


def side_col(s, z, left):
    # spinner
    if s < 0.95: return WHITE
    if s < 1.35: return GREEN
    # canopy glazing + frames
    if False:
        fr = (abs(s - 9.62) < 0.13 or abs(s - 10.42) < 0.09 or abs(s - 12.25) < 0.1 or abs(s - 13.95) < 0.12
              or s > 14.15 or abs(z - 2.18) < 0.06 or z < 1.86 or z > 2.5 and s > 10.3)
        if not fr: return GLASS
    if s > hinge(z) and z > 0.95: return YEL                       # rudder
    if 22.55 < s < 23.35: return WHITE                             # fuselage band
    noseend = 9.15 - 0.35 * max(0.0, -z) / 1.9
    if s < noseend:
        if 3.55 < s < 6.35 and -0.62 < z < -0.30:                  # exhaust stacks (6)
            k = (s - 3.55) / (2.8 / 6) % 1.0
            return RED if (0.25 < k < 0.6 and -0.52 < z < -0.40) else BLACK
        if left and 4.9 < s < 7.2 and -0.05 < z < 0.62: return GREY  # trop filter
        dx, dz = s - 3.9, z - 0.55                                 # unit badge (own design)
        r = np.hypot(dx, dz * 1.0)
        if r < 0.48: return BLACK if r > 0.40 or (r < 0.2 and dz > -0.05) else WHITE
        if s < 1.6: return GREEN
        return YEL
    # BF109F4_20 (Kuoyi: the lower part of the side cross was cut off): the side faces (R0 + R1) only reach down to
    # z -0.72 at s 19.4 (below that the belly faces take the bottom projection), so the cross and the "5" go up
    sc, zc, ch = (19.4, 0.55, 1.05) if CROSS_UP else (19.4, -0.05, 1.2)   # fuselage cross
    c = cross(s - sc, z - zc, ch)
    if c: return {1: WHITE, 2: BLACK, 3: BLACK}[c]
    f = five(s - 16.85, z - (0.6 if CROSS_UP else 0.25))
    if f: return {1: WHITE, 3: BLACK}[f]
    base = SAND if z > demarc(s) else BLUE
    if SEAMS: return seam_col(base, seam_side(s, z, left))
    if base == SAND and any(abs(s - p) < 0.05 for p in (14.9, 17.6, 21.3, 24.6)): return 87   # panel lines
    return base


# BF109F4_12 (Kuoyi: "add some skin lines like the Zero, from the drawing"): ZERO21_3 rule, some panel lines only,
# 1 texel wide: LINE (darker) = control-surface / flap / slat / gear-well outlines and cowling seams, FAINT = spar,
# panels, fuselage frames and longerons.  No lines through the crosses / the "5" (they are drawn first).
SEAMS = os.environ.get('BF_SEAMS', '1') == '1' and NEW
SEAM_C = {'L': {SAND: 90, BLUE: 136, YEL: 186}, 'F': {SAND: 88, BLUE: 134, YEL: 186}}
HS, HX = 0.06, 0.10            # half texel along s (side and top) and across x (top)


def seam_col(base, k): return SEAM_C[k].get(base, base) if k else base


def _chord(x, f):
    le, te, _ = wing_sec(x); return le + f * (te - le)


def _near_seg(s, x, a, b, h):
    """(s, x) within h (ft) of the segment a-b (both (s, x))."""
    p = np.array([s, x]); a = np.array(a, float); b = np.array(b, float); d = b - a
    t = float(np.clip(np.dot(p - a, d) / (np.dot(d, d) or 1), 0, 1))
    return np.linalg.norm(p - a - t * d) < h


WELL = (6.9, 4.35, 1.08)       # retracted main wheel well (s, x, r ft) under the wing
def seam_wing(s, ax, bottom):
    le, te, _ = wing_sec(ax)
    if not (le - 0.01 <= s <= te + 0.01) or ax < 1.3: return None
    c = te - le; f = (s - le) / c
    hs = HS
    # aileron (x 8.6 .. 14.2) and flap (root .. 8.6): one hinge line at 75 % chord, ends of the aileron
    if 1.45 < ax < AIL_X[1] and abs(s - _chord(ax, 0.75)) < hs: return 'L'
    if f > 0.75 and any(abs(ax - p) < HX for p in AIL_X): return 'L'
    if not bottom:
        if 7.6 < ax < 13.6 and abs(s - _chord(ax, 0.14)) < hs: return 'L'            # leading-edge slat
        if f < 0.14 and any(abs(ax - p) < HX for p in (7.6, 13.6)): return 'L'
    if 1.45 < ax < 14.3 and abs(s - _chord(ax, 0.40)) < hs: return 'F'                # spar
    if f < 0.75 and any(abs(ax - p) < HX for p in (4.6, 11.0)) and (bottom or f > 0.14 or ax < 7.6): return 'F'
    if bottom:
        ws, wx, wr = WELL                                                               # wheel well + leg slot
        if abs(np.hypot(s - ws, ax - wx) - wr) < 0.09: return 'L'
        a, b = (MAIN_PIVOT[0], MAIN_PIVOT[1]), (ws, wx - wr)
        d = np.array(b) - np.array(a); nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d) * 0.28
        for o in (nrm, -nrm):
            if _near_seg(s, ax, np.array(a) + o, np.array(b) + o, 0.07): return 'L'
        for xc in (6.3, 10.4):                                                          # access panels
            s0, s1 = _chord(xc, 0.46), _chord(xc, 0.62)
            if (abs(ax - (xc - 0.5)) < HX or abs(ax - (xc + 0.5)) < HX) and s0 <= s <= s1: return 'F'
            if abs(ax - xc) <= 0.5 and (abs(s - s0) < hs or abs(s - s1) < hs): return 'F'
    return None


def seam_tail(s, ax):
    if ax > ELEV_X0 and abs(s - ELEV_HINGE) < HS: return 'L'                           # elevator hinge
    return None


FRAMES = (14.9, 16.2, 17.6, 19.0, 21.3, 22.4, 24.6, 26.0)
def seam_fus_top(s, ax, bottom):
    if s < 9.1:
        if not bottom and 1.9 < s < 9.0 and abs(ax - 0.42) < HX: return 'L'            # cowling top panel
        if abs(s - 9.05) < HS: return 'L'                                               # cowling rear edge
        return None
    if s > 14.2 and any(abs(s - p) < HS for p in FRAMES) and not (22.55 < s < 23.35): return 'F'
    if bottom and 9.3 < s < 14.0 and abs(ax - 0.9) < HX: return 'F'                    # belly panel
    return None


def seam_side(s, z, left):
    if s < 9.15:
        if 1.8 < s < 9.0 and abs(z - 1.0) < HS: return 'L'                              # upper / lower cowling
        if 2.1 < s < 8.6 and abs(z + 0.95) < HS: return 'L'
        if abs(s - 9.05) < HS and z > -1.6: return 'L'
        return None
    if s > hinge(z) - 0.06 and s < hinge(z) + 0.06 and z > 0.95: return 'L'           # rudder hinge
    if s > 14.2 and any(abs(s - p) < HS for p in FRAMES): return 'F'
    if 14.4 < s < 26.5 and abs(z - 0.55) < HS: return 'F'                               # longeron
    if left and (abs(s - 15.3) < HS or abs(s - 16.1) < HS) and 0.75 < z < 1.55: return 'L'   # radio hatch
    if left and 15.3 < s < 16.1 and (abs(z - 0.75) < HS or abs(z - 1.55) < HS): return 'L'
    return None


def wing_cross(s, ax, top):
    xc = 10.3; sc = float(np.interp(xc, [w[0] for w in WING], [(w[1] + w[2]) / 2 for w in WING]))
    return cross(s - sc, ax - xc, 1.35)


def top_col(s, ax, bottom=False):
    if s < 0.95: return WHITE
    if s < 1.35: return GREEN
    on_fus = ax < fus_w(s) + 0.2
    if on_fus:
        if False:
            fr = abs(s - 9.62) < 0.13 or abs(s - 10.42) < 0.09 or abs(s - 12.25) < 0.1 or s > 13.85 or ax > 0.82
            if not fr: return GLASS
        if s > 27.8 and not bottom and ax < 0.25: return YEL
        if 22.55 < s < 23.35: return WHITE
        if s < 9.1: return seam_col(YEL, seam_fus_top(s, ax, bottom)) if SEAMS else YEL
        return seam_col(BLUE if bottom else SAND, seam_fus_top(s, ax, bottom)) if SEAMS else BLUE if bottom else SAND
    # wings / tailplane
    if ax > TIP_X and s < 14: return seam_col(YEL, seam_wing(s, ax, bottom)) if SEAMS else YEL
    if s < 14:
        c = wing_cross(s, ax, not bottom)
        if c: return {1: WHITE, 2: BLACK, 3: BLACK}[c]
    if SEAMS:
        k = seam_wing(s, ax, bottom) if s < 14.5 else seam_tail(s, ax)
        return seam_col(BLUE if bottom else SAND, k)
    if not bottom and s < 14 and any(abs(s - p) < 0.05 for p in (11.0,)) and ax < 13: return 87
    return BLUE if bottom else SAND


def paint(path, png=None):
    from PIL import Image
    img = np.full((PIC_H, PIC_W), 0xFF, np.uint8)
    for kind, v0 in REG.items():
        rows = 64 if kind[0] in 'RL' else 82
        for r in range(rows):
            for u in range(PIC_W):
                s = (u + 0.5) / KS
                if kind[0] in 'RL':
                    z = ZTOP - (r + 0.5) / KS
                    c = side_col(s, z, kind[0] == 'L')
                    if kind[1] == '1': c = DARKER.get(c, c)
                else:
                    ax = (r + 0.5) / KX
                    c = top_col(s, ax, kind == 'B')
                img[v0 + r, u] = c
    # propeller blur frames (3 x 64): faint 3-blade discs, transparent elsewhere
    for k in range(3):
        u0 = 64 * k; c = 31.5
        for y in range(64):
            for x in range(64):
                dx, dy = x - c, y - c; rr = np.hypot(dx, dy)
                if rr > 31.5: continue
                a = np.degrees(np.arctan2(dy, dx)) + k * 40
                ph = a % 120
                blade = ph < 14 and rr > 4
                tip = rr > 28.5 and ph < 14
                if tip: img[PROP_V + y, u0 + x] = YEL
                elif blade: img[PROP_V + y, u0 + x] = 158 if (x + y) % 2 == 0 or ph < 8 else 0xFF
                elif (x * 7 + y * 3 + k) % 5 == 0 and rr > 6: img[PROP_V + y, u0 + x] = 157
    # wheel hubs (light blue-grey, 5 holes)
    for kind, (u0, v0, sz) in HUBS.items():
        cc = (sz - 1) / 2.0
        for y in range(sz):
            for x in range(sz):
                dx, dy = x - cc, y - cc; rr = np.hypot(dx, dy); a = np.arctan2(dy, dx)
                if rr > cc + 0.3: col = 0xFF
                elif rr > 0.70 * cc: col = 159 if rr < cc - 1.2 else 157
                elif rr > 0.62 * cc: col = 135
                elif rr < 0.16 * cc: col = 136
                else:
                    kk = (a / (2 * np.pi) * 5) % 1.0
                    hole = abs(kk - 0.5) < 0.17 and 0.30 * cc < rr < 0.55 * cc
                    col = 159 if hole else 133
                img[v0 + y, u0 + x] = col
    if STORES:                     # BF109F4_19: rocket pod front, grey disc with 19 dark tube mouths (F6F pod style)
        u0, v0, sz = POD_UV; cc = (sz - 1) / 2.0
        holes = [(0, 0)] + [(3.2 * np.cos(a), 3.2 * np.sin(a)) for a in np.arange(6) * np.pi / 3] + \
                [(5.8 * np.cos(a), 5.8 * np.sin(a)) for a in np.arange(12) * np.pi / 6 + 0.26]
        for y in range(sz):
            for x in range(sz):
                rr = np.hypot(x - cc, y - cc)
                col = 155 if rr > 6.6 else 153
                if any(np.hypot(x - cc - hx, y - cc - hy) <= 0.95 for hx, hy in holes): col = 159
                img[v0 + y, u0 + x] = col
    f51 = readpic(os.path.join(REPO, 'PIC', '_F51.PIC'))
    for a, b, d in F51_ROWS: img[d:d + b - a + 1, :] = f51[a:b + 1, :256]
    write_pic(path, img)
    if png:
        b = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
        if max(b) < 64: b = bytes(min(255, x * 4) for x in b)
        im = Image.fromarray(img, 'P'); im.putpalette(list(b)); im.convert('RGB').resize((PIC_W * 3, PIC_H * 3), 0).save(png)


def readpic(path):
    d = open(path, 'rb').read(); w, h, po = struct.unpack_from('<III', d, 2)
    return np.frombuffer(d, np.uint8, w * h, po).reshape(h, w)[::-1]        # rows stored bottom-up


def write_pic(path, img):
    H, W = img.shape
    ref = open(os.path.join(REPO, 'PIC', '_F86.PIC'), 'rb').read()
    px = img.tobytes()
    po = 0x40; ps = W * H; rt = po + ps; pal = rt + 4 * H
    hdr_ = bytearray(ref[:0x40])
    struct.pack_into('<HIIIIII', hdr_, 0, 0, W, H, po, ps, pal, 768)
    struct.pack_into('<II', hdr_, 0x22, rt, 4 * H)
    body = b''.join(px[(H - 1 - r) * W:(H - r) * W] for r in range(H))           # rows bottom-up
    table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    palb = ref[struct.unpack_from('<I', ref, 18)[0]:][:768]
    open(path, 'wb').write(bytes(hdr_) + body + table + palb)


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


# Kuoyi's hand edits in BF109F4_5.SH (vs the generated _4), matched by rounded position (mesh units x, fwd, up)
EDITS = {(44, 8, -1): (44, 8, 0), (47, 5, 1): (47, 5, 0), (47, 2, 1): (47, 2, 0), (44, 5, 1): (44, 5, 0),
         (50, 2, 1): (50, 2, 0), (49, 2, 1): (49, 2, 0), (49, 4, 1): (49, 4, 0), (50, 3, 1): (50, 3, 0),
         (12, 9, -4): (12, 9, -3)}                                         # wing tips thinner, root LE point up
# BF109F4_12: Kuoyi's BF109F4_11 (hand-edited _9): LE at the 12 ft ring 1 unit forward, 14.2 ft ring flat on top, wing
# tip fuller (now TIP_OUT), tailplane tips 1 unit bigger (main buffer here, elevator / rudder parts in PART_EDITS)
EDITS_11 = {(37, 8, -1): (37, 9, -1), (37, 7, 0): (37, 8, 0), (43, 5, 1): (43, 5, 0),
            (10, -47, 7): (10, -48, 7), (12, -48, 7): (13, -49, 7), (13, -49, 7): (14, -51, 7), (14, -50, 7): (14, -51, 7),
            (14, -51, 7): (14, -52, 7), (13, -52, 7): (14, -52, 7)}
PART_EDITS_11 = {'ELR': {(8, 0, 0): (9, 0, 0), (7, -1, 0): (7, -2, 0), (5, -2, 0): (5, -3, 0), (-4, -3, 0): (-3, -3, 0)},
                 'RUD': {(0, 0, 5): (0, 0, 6), (0, -2, 4): (0, -2, 5), (0, -4, 0): (0, -5, 0)}}
PART_EDITS_11['AILR'] = {(8, -3, 0): (6, -3, 1)}                  # BF109F4_14: aileron outer TE corner
PART_EDITS_11['AILL'] = {(-8, -3, 0): (-6, -3, 1)}
PART_EDITS_11['ELL'] = {(-x, y, z): (-a, b, c) for (x, y, z), (a, b, c) in PART_EDITS_11['ELR'].items()}
EDITS_11_TIP = {(49, 5, 0): (49, 6, 0), (50, 3, 0): (50, 4, 0)}     # his _11 tip moves (after the _5 edits)
# BF109F4_15: Kuoyi's BF109F4_14 (hand-edited _13): wing tip / aileron-end points, applied after EDITS_11_TIP on the
# then-current positions (several land on one point: (43,8,-1) and (44,7,-1) both -> (43,9,-1))
EDITS_14 = {(43, 8, -1): (43, 9, -1), (43, -2, -1): (41, -3, 0), (44, 8, 0): (45, 8, 0), (44, 7, -1): (43, 9, -1),
            (49, 4, -1): (47, 4, -1), (50, 3, -1): (50, 3, 0)}
# BF109F4_17: Kuoyi's BF109F4_16 (hand-edited _15): antenna mast top lowered / leaned back (after EDITS_14)
MAST_16 = os.environ.get('BF_MAST16', '1') == '1'
EDITS_16 = {(0, -15, 12): (0, -15, 11), (0, -14, 12): (0, -15, 11), (0, -13, 10): (0, -14, 10)}
if TIP_SLAB:                    # the tip outboard of 14.5 ft is new (tip_slab): only Kuoyi's inboard edits stay
    EDITS = {k: v for k, v in EDITS.items() if k[0] < 44}
    EDITS.update(EDITS_11)
elif NEW:                       # BF109F4_13: _11 tip = old loft + _5 edits, then his _11 moves
    EDITS.update(EDITS_11)
PART_EDITS = PART_EDITS_11 if NEW else {}
# BF109F4_8: (44,5,1) went to -1 in _5 (onto the lower point of the new 6-point ring: upper skin dipped under the
# lower one -> triangle hole at the tip LE); now 0.  Edited points are no longer merged (dedupe), so upper and lower
# skins keep their own vertices where they touch.
CK_EDITS = {(0, 2, 7): (0, 2, 5), (2, 2, 6): (2, 2, 5), (-2, 2, 6): (-2, 2, 5), (0, -13, 7): (0, -14, 7),
            (2, -13, 7): (2, -14, 7), (-2, -13, 7): (-2, -14, 7), (3, -11, 6): (3, -12, 4), (-3, -11, 6): (-3, -12, 4)}


def apply_edits(M):
    n = 0; V0 = [np.round(v) for v in M.V]           # match on the original positions (_11 edits chain)
    for (x, y, z), new in EDITS.items():
        for sx in (1, -1):
            key = np.array([sx * x, y, z], float)
            for i, v in enumerate(V0):
                if np.abs(v - key).max() < 0.5:
                    M.V[i] = (sx * new[0], new[1], new[2]); n += 1
    if NEW and not TIP_SLAB:        # BF109F4_13: his _11 tip moves act on the edited (_5) positions
        V1 = [np.round(v) for v in M.V]
        for (x, y, z), new in EDITS_11_TIP.items():
            for sx in (1, -1):
                key = np.array([sx * x, y, z], float)
                for i, v in enumerate(V1):
                    if np.abs(v - key).max() < 0.5: M.V[i] = (sx * new[0], new[1], new[2]); n += 1
        V2 = [np.round(v) for v in M.V]
        for (x, y, z), new in list(EDITS_14.items()) + [(k, v) for k, v in EDITS_16.items() if MAST_16]:
            for sx in (1, -1):
                key = np.array([sx * x, y, z], float)
                for i, v in enumerate(V2):
                    if np.abs(v - key).max() < 0.5: M.V[i] = (sx * new[0], new[1], new[2]); n += 1
    print('Kuoyi edits applied to', n, 'vertices')
    # no dedupe here (BF109F4_8): coinciding upper/lower tip points stay separate


def part_edits(name, Ml):
    E = PART_EDITS.get(name, {}); n = 0
    for i, v in enumerate(Ml.V):
        k = tuple(int(round(c)) for c in v)
        if k in E: Ml.V[i] = E[k]; n += 1
    if E: print('Kuoyi part edits', name, n, 'of', len(E))


def drop_flat(M):
    """BF109F4_15: faces of zero area at rounded positions (his _14 moves put the tip end cap and two corner faces on
    a line); FA gets a face with no normal direction from them."""
    out = []
    for f in M.F:
        ids = list(f[0]); changed = True
        while changed and len(ids) > 3:              # back-tracking corners (v on the line prev-next, reversing)
            changed = False
            for k in range(len(ids)):
                a_, b_, c_ = (np.round(np.array(M.V[ids[(k + j) % len(ids)]], float)) for j in (-1, 0, 1))
                u, w = b_ - a_, c_ - b_
                if np.linalg.norm(np.cross(u, w)) < 1e-6 and np.dot(u, w) < 0:
                    del ids[k]; changed = True; break
        f = (ids,) + tuple(f[1:])
        Pp = np.round(np.array([M.V[i] for i in f[0]], float)); c = Pp[0]
        nn = sum((np.cross(Pp[k] - c, Pp[k + 1] - c) for k in range(1, len(Pp) - 1)), np.zeros(3))
        if np.linalg.norm(nn) > 1e-6: out.append(f)
    print('zero-area faces dropped:', len(M.F) - len(out)); M.F = out


def triangulate_nonplanar(M, tol=0.25):
    """split polygons that are not flat (FA culls a whole face by one normal: a twisted face vanishes from some
    angles).  Rounded positions are used, as in the SH."""
    out, n = [], 0
    for ids, col, sm, nh in M.F:
        if len(ids) > 3:
            Pp = np.round(np.array([M.V[i] for i in ids], float)); c = Pp.mean(0)
            nn = np.zeros(3)
            for k in range(len(ids)): nn += np.cross(Pp[k] - c, Pp[(k + 1) % len(ids)] - c)
            nn /= (np.linalg.norm(nn) or 1)
            if np.abs((Pp - c) @ nn).max() > tol:
                for k in range(1, len(ids) - 1): out.append(([ids[0], ids[k], ids[k + 1]], col, sm, nh))
                n += 1; continue
        out.append((ids, col, sm, nh))
    M.F = out
    print('non-planar faces triangulated:', n)


def body_mesh():
    M = Mesh()
    fuselage(M); wings(M); tail(M); radiators(M); trop_filter(M); mast(M)
    classify(M)
    dedupe(M)
    apply_edits(M)
    triangulate_nonplanar(M)
    if NEW and not TIP_SLAB: drop_flat(M)
    CockpitOrder.pending = cockpit_faces(M)
    return M


class PropDisc(core.Disc):
    pass


def build(outdir, name='BF109F4'):
    os.makedirs(outdir, exist_ok=True)
    if TAIL != 'lens' and FUS_SLAB[0] not in FUS:
        FUS[:] = sorted(FUS + FUS_SLAB)
    core.WHEELS.clear(); core.CAMBER.clear(); core.GROUPS.clear(); core.GROUP_PRE.clear(); core.GROUP_ZMIN.clear(); core.FORCE.clear(); PARTS.clear(); core.CAMBER_BAND = TYRE
    core.SPIN_TBL_SIZE = ROLL_OFF + 128 * 8 + (16 if STORES else 0)
    for k, (r, hw) in WHEELS_FT.items(): core.WHEELS[k] = (r * U, max(1, int(round(hw * U))))
    core.HUB_UV = dict(HUBS)
    M = body_mesh()
    hub = tuple(int(round(c)) for c in P(PROP_S, 0, 0))
    R = PROP_R * U
    disc_ids = [M.add((hub[0] + dx, hub[1], hub[2] + dz)) for dx, dz in ((-R, R), (R, R), (R, -R), (-R, -R))]
    print('verts', len(M.V), 'faces', len(M.F))
    g = []
    for sx, nm in ((1, 'R'), (-1, 'L')):
        Mm, wm = main_leg(sx)
        ps, px, pz = MAIN_PIVOT
        G = core.Gear('M' + nm, Mm, P(ps, sx * px, pz), field=0x0C, neg=(sx < 0), shift=2)
        G.wheels = wm; g.append(G)
    Mt, wt = tail_leg()
    G = core.Gear('T', Mt, P(26.1, 0, 0.10), var='GEARDOWN', anim=False); G.wheels = wt; g.append(G)
    # BF109F4_9: the tail wheel is drawn outside the painter tree: before the whole model when the eye is above the
    # fuselage bottom at the tail, after it otherwise (in the tree the slanted belly faces made a cycle and the
    # wheel showed through the fuselage from above)
    G.first_if_up = 1
    Gb = core.Gear('BLADES', blades_mesh(), hub, anim=False)
    Vr = [tuple(int(round(x)) for x in p) for p in M.V]
    agl = int(round(-GZ * U + 8)) << 8
    Gb.emit_fn = make_prop_emit(hub, disc_ids, lambda: Vr, agl, [(0, PROP_V, 64), (64, PROP_V, 64), (128, PROP_V, 64)])
    out = os.path.join(outdir, name + '.SH')
    paint(os.path.join(outdir, PIC_NAME), os.path.join(outdir, 'pic_preview.png'))
    gears = [g[2]] + ctl_gears()[::-1] + g[:2] + [Gb] if TAIL != 'lens' else g + [Gb] + ctl_gears()
    if STORES: snug_slots(M); gears += store_gears()                   # BF109F4_18 / _19
    core.build(os.path.join(REPO, 'SH', 'F51.SH'), out, M, gears, [], pic_name=PIC_NAME.lower().replace('.pic', '.PIC'),
               smooth_ok=lambda c: False, grow=(0x9000 if STORES else 0x8000) if TAIL != 'lens' else (0x9000 if STORES else 0x7000), ground=int(round(GZ * U)) + SINK)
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
    else: print('no op 78 in the header')
    T = 0x12 + struct.unpack_from('<h', d, c0 + 0x10)[0]
    assert d[c0 + T - 3] == 0x38, 'F2 must point at the trailer copy'
    struct.pack_into('<i', d, c0 + T, R << 8)
    open(path, 'wb').write(d)
    print('header: radius', R, 'op78', p78 - c0 if p78 >= 0 else None, 'trailer', R << 8)


if __name__ == '__main__':
    build(*sys.argv[1:])
