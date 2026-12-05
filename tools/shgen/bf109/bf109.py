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


def wings(M):
    secs = [dict(s=x * U, le=(S0 - le) * U, chord=(te - le) * U, h=wing_h(x) * U, t=t * U) for x, le, te, t in WING]
    R, L = surface(M, secs, smooth=False, tipcap=True)
    # BF109F4_4: the root ring (x 1.2) hangs 0.06 ft under the belly and was open -> holes seen from below.
    # Close the underside across the belly: the root rings' lower airfoil points joined right to left.
    a, b = R[0], L[0]; K = len(a); lo = [4, 5, 6, 7, 0]            # TE, lower x3, LE (shuttle geo.airfoil ring order)
    for i, j in zip(lo, lo[1:]):
        f = [a[i], a[j], b[j], b[i]]
        P_ = np.array([M.V[k] for k in f]); n = np.cross(P_[1] - P_[0], P_[3] - P_[0]); n /= np.linalg.norm(n)
        if n[2] > 0: f, n = f[::-1], -n
        M.F.append((f, 'BODY', False, tuple(n)))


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


def tail(M):
    fan_plate(M, [P(s_, 0.0, z) for s_, z in FIN_OUT], P(FIN_C[0], 0.0, FIN_C[1]), (1, 0, 0))
    for sx in (1, -1):
        fan_plate(M, [P(s_, sx * x, TP_Z) for s_, x in TP_OUT], P(TP_C[0], sx * TP_C[1], TP_Z), (0, 0, 1))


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
MAIN_PIVOT = (7.9, 1.05, -1.90)          # s, x, z of the right leg's hinge
MAIN_AXLE = (6.86, 2.85, -4.26)          # leg end (side view wheel centre s, front view track +-3.1 ft)


def tyre_band(M, cx, cy, cz, kind):
    r = WHEELS_FT[kind][0] * U
    R = r / np.cos(np.pi / core.NG)
    hwu = core.WHEELS[kind][1]
    geo.prism(M, geo.ngon(R, core.NG, cy, cz, np.pi / core.NG), 0, cx - hwu, cx + hwu, TYRE)
    del M.F[-2:]


def main_leg(sx):
    """right (sx 1) / left (sx -1) leg in the hinge frame: oleo strut from the hinge to the axle, wheel just outboard."""
    M = Mesh()
    ps, px, pz = MAIN_PIVOT; as_, ax, az = MAIN_AXLE
    d = np.array([sx * (ax - px), (ps - as_), az - pz]) * U        # (x, fwd, up) units
    geo.strut(M, (0, 0, 0), tuple(d * 0.55), 1.1, STRUT)              # upper leg (thicker)
    geo.strut(M, tuple(d * 0.5), tuple(d), 0.8, 150)                  # chromed oleo
    wc = d + np.array([sx * 0.45 * U, 0, 0])
    geo.strut(M, tuple(d), tuple(wc), 0.6, 150, n=4)                  # axle stub
    # gear door: thin plate on the outer side of the leg, two-sided
    o = np.array([sx * 0.6, 0, 0]) * U
    n = np.cross(d, [0, 1.0, 0]); n /= np.linalg.norm(n)
    q = [o + d * 0.05 + [0, 0.55 * U, 0], o + d * 0.05 - [0, 0.55 * U, 0], o + d * 0.62 - [0, 0.55 * U, 0], o + d * 0.62 + [0, 0.55 * U, 0]]
    geo.plate(M, [tuple(p) for p in q], tuple(n * sx), 133, 133)
    tyre_band(M, wc[0], wc[1], wc[2], 'M')
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, [(wc[0], wc[1], wc[2], 'M')]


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
            objs = list(objs) + [bsp.Obj('cockpit', P.min(0) - 0.3, P.max(0) + 0.3, lambda a: a.emit(cockpit_bytes(recs, V)))]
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


class TexTree(core.Tree):
    def face(s, a, f):
        col, flat = f.col
        if isinstance(col, tuple) and col[0] == 'proj':
            a.emit(core.tex_face(f.ids, s.V, f.n, [uv_of(col[1], s.V[i]) for i in f.ids]))
        else: super().face(a, f)


core.Tree = TexTree
_tex_face = core.tex_face


def tex_face_t(ids, V, nrm, uv):
    b = _tex_face(ids, V, nrm, uv)
    if all(v >= PROP_V and u < 192 for u, v in uv):           # propeller blur: 0xFF = transparent
        b = bytearray(b); struct.pack_into('<H', b, 1, struct.unpack_from('<H', b, 1)[0] | 0x10); b = bytes(b)
    return b


core.tex_face = tex_face_t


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
    sc, zc = 19.4, -0.05                                          # fuselage cross
    c = cross(s - sc, z - zc, 1.2)
    if c: return {1: WHITE, 2: BLACK, 3: BLACK}[c]
    f = five(s - 16.85, z - 0.25)
    if f: return {1: WHITE, 3: BLACK}[f]
    base = SAND if z > demarc(s) else BLUE
    if base == SAND and any(abs(s - p) < 0.05 for p in (14.9, 17.6, 21.3, 24.6)): return 87   # panel lines
    return base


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
        if s < 9.1: return YEL
        return BLUE if bottom else SAND
    # wings / tailplane
    if ax > TIP_X and s < 14: return YEL
    if s < 14:
        c = wing_cross(s, ax, not bottom)
        if c: return {1: WHITE, 2: BLACK, 3: BLACK}[c]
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


def body_mesh():
    M = Mesh()
    fuselage(M); wings(M); tail(M); radiators(M); trop_filter(M); mast(M)
    classify(M)
    dedupe(M)
    CockpitOrder.pending = cockpit_faces(M)
    return M


class PropDisc(core.Disc):
    pass


def build(outdir, name='BF109F4'):
    os.makedirs(outdir, exist_ok=True)
    core.WHEELS.clear()
    for k, (r, hw) in WHEELS_FT.items(): core.WHEELS[k] = (r * U, max(1, int(round(hw * U))))
    core.HUB_UV = dict(HUBS)
    M = body_mesh()
    print('verts', len(M.V), 'faces', len(M.F))
    g = []
    for sx, nm in ((1, 'R'), (-1, 'L')):
        Mm, wm = main_leg(sx)
        ps, px, pz = MAIN_PIVOT
        G = core.Gear('M' + nm, Mm, P(ps, sx * px, pz), field=0x0C, neg=(sx < 0), shift=2)
        G.wheels = wm; g.append(G)
    Mt, wt = tail_leg()
    G = core.Gear('T', Mt, P(26.1, 0, 0.10), var='GEARDOWN', anim=False); G.wheels = wt; g.append(G)
    R = 4.9 * U; sp = (S0 - 1.0) * U
    disc = core.Disc('PROP', [(-R, sp, R), (R, sp, R), (R, sp, -R), (-R, sp, -R)], (0, 1, 0),
                     [(0, PROP_V, 64), (64, PROP_V, 64), (128, PROP_V, 64)])
    out = os.path.join(outdir, name + '.SH')
    paint(os.path.join(outdir, PIC_NAME), os.path.join(outdir, 'pic_preview.png'))
    core.build(os.path.join(REPO, 'SH', 'F51.SH'), out, M, g, [disc], pic_name=PIC_NAME.lower().replace('.pic', '.PIC'),
               smooth_ok=lambda c: False, grow=0x5000, ground=int(round(GZ * U)) + SINK)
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
