#!/usr/bin/env python3
"""KITE: an original four-wing starfighter for FA (thread "Pick base SH for X-wing", 2026-12-05).

Original design (not a copy of any film craft): a wide chined lifting-body fuselage with a blunt arrowhead nose,
bubble canopy, twin engines buried in the tail, a small dorsal fin, and four forward-swept wings with canted
winglets.  The four wings are C4 parts hinged along the fuselage axis: closed (stacked flat) while the gear is
down, spread into an X (+-22.5 deg roll) when the gear comes up, following _PLgearPos (0 down .. 32767 up, >> 3).

Container: SH/F104.SH (imports _PLafterBurner, _PLgearDown, _PLgearPos, ...).  Scale U = 10.04 SH units per metre
(F-14 scale).  Coordinates: s = metres aft of the nose tip, x right, z up.
Usage: kite.py OUTDIR [NAME]  ->  OUTDIR/NAME.SH, OUTDIR/_KITE.PIC, OUTDIR/pic_preview.png"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'shuttle')); sys.path.insert(0, HERE)
import numpy as np
import kite_core as core, geo, bsp
bsp.EPS = float(os.environ.get('EPS', '1.5'))
from mesh import Mesh

U = 10.04
S0 = 7.6                         # origin (CG) 7.6 m aft of the nose tip
PIC_NAME = '_KITE.PIC'
DONOR = 'F104.SH'                # KITE_3: wings on the hook key (_PLhook); F104.SH imports hook + AB + gear (KITE_2 used T50 for the bay doors)
OPEN_SHIFT = 3                   # C4 roll = _PLgearPos >> 3: 0 .. 4095 (22.5 deg)
OPEN_DEG = 22.5
GZ = -1.75                       # ground (wheel bottoms), m
SINK = 1
NOZ, GLOW, DARK, TEAL, STRUT, TYRE = 158, 168, 157, 140, 150, 159


def P(s, x=0.0, z=0.0): return (x * U, (S0 - s) * U, z * U)


# ------------------------------------------------------------------ fuselage (chined, 12-point rings)
#      s      w      zt     zch    zb
FUS = [(0.45, 0.20, 0.09, -0.05, -0.13),
       (1.6, 0.56, 0.28, -0.05, -0.28),
       (3.2, 0.93, 0.48, -0.03, -0.42),
       (4.6, 1.12, 0.62, 0.00, -0.50),
       (6.2, 1.25, 0.72, 0.02, -0.55),
       (8.0, 1.32, 0.74, 0.02, -0.58),
       (10.0, 1.30, 0.70, 0.02, -0.56),
       (11.6, 1.16, 0.62, 0.02, -0.50),
       (12.4, 1.06, 0.58, 0.02, -0.46)]


def ring(s, w, zt, zc, zb):
    half = [(0.0, zt), (0.48 * w, 0.97 * zt + 0.03 * zc), (0.86 * w, zc + 0.45 * (zt - zc)), (w, zc),
            (0.82 * w, zc + 0.55 * (zb - zc)), (0.42 * w, zb), (0.0, zb)]
    pts = half + [(-x, z) for x, z in half[-2:0:-1]]
    return [P(s, x, z) for x, z in pts]


def fus_at(s, k): return float(np.interp(s, [f[0] for f in FUS], [f[k] for f in FUS]))


def fuselage(M):
    rings = [ring(*f) for f in FUS]
    geo.loft(M, rings, 'FUS', False, P(0.0, 0.0, -0.02), 'cap')
    M.F[-1] = (M.F[-1][0], NOZ, False, M.F[-1][3])              # tail plate (dark)
    for sx in (1, -1):                                           # twin nozzles out of the tail plate
        cx, cz = sx * 0.52, 0.06
        r0, r1 = geo.prism(M, geo.ngon(0.36 * U, 8, cx * U, cz * U, np.pi / 8), 1, (S0 - 12.2) * U, (S0 - 12.85) * U, NOZ)
        M.F[-1] = (M.F[-1][0], GLOW, False, M.F[-1][3])          # glowing exit disc
    # chin cannons
    for sx in (1, -1):
        geo.strut(M, P(1.4, sx * 0.50, -0.20), P(3.6, sx * 0.72, -0.22), 1.0, DARK)


def canopy(M):
    C = [(3.4, 0.06, 0.46), (4.0, 0.42, 0.92), (4.9, 0.55, 1.10), (5.9, 0.52, 1.12), (6.8, 0.36, 0.98), (7.5, 0.06, 0.78)]
    rs = []
    for s, w, zt in C:
        zb = fus_at(s, 2) - 0.03
        r = geo.ring_pts((S0 - s) * U, w * U, zt * U, zb * U, zb * U, 12, 2.2)
        rs.append([r[k] for k in (9, 10, 11, 0, 1, 2, 3)])
    geo.loft(M, rs, 'CAN', False, None, None)


# ------------------------------------------------------------------ F-104 cockpit (Kuoyi KITE_2: transparent canopy,
# interior and pilot taken from FA's own F104.SH / _F104.PIC)
CK_SCALE = 1.15
CK_FRONT_S = 3.8                 # windscreen tip (F-104 fwd 69) sits here
CK_DZ = 7.4                      # F-104 up 4 (cockpit sill) -> 0.66 m
# F-104 PIC blocks copied into rows 256.. of _KITE.PIC: (u0, v0, u1, v1) in F104 -> new (u0, v0)
CK_BLOCKS = [((0, 174, 199, 226), (0, 256)), ((9, 97, 36, 138), (200, 256)), ((231, 28, 248, 97), (230, 256))]
PIC_H = 328


def ck_uv(uv):
    for (a0, b0, a1, b1), (n0, m0) in CK_BLOCKS:
        if all(a0 <= u <= a1 and b0 <= v <= b1 for u, v in uv):
            return [(u - a0 + n0, v - b0 + m0) for u, v in uv]
    raise ValueError(f'uv outside the copied blocks: {uv}')


def f104_cockpit():
    import kite_view as kv
    c = kv.load_code(os.path.join(REPO, 'SH', 'F104.SH')); kv.STATE.clear()
    out = []
    for P_, col, n, fl, uv in kv.run(c, (300, 400, 200), {}):
        m = P_.mean(0)
        if not (fl & 4 and 40 <= m[1] <= 70 and abs(m[0]) < 8 and m[2] > 1 and col in (0, 159)): continue
        out.append((P_, col, n, fl, uv))
    return out


def cockpit(M):
    y0 = (S0 - CK_FRONT_S) * U
    for P_, col, n, fl, uv in f104_cockpit():
        ids = [M.add(((x * CK_SCALE), (y - 69) * CK_SCALE + y0, (z - 4) * CK_SCALE + CK_DZ)) for x, y, z in P_]
        nn = np.array(n, float); nn /= (np.linalg.norm(nn) or 1)
        M.F.append((ids, ('texf', ck_uv(uv), fl, col), False, tuple(nn)))


def dorsal_fin(M):
    def F(z, le, ch, t): return dict(s=z * U, le=(S0 - le) * U, chord=ch * U, h=0.0, t=t * U)
    geo.surface(M, [F(0.6, 9.4, 2.9, 0.16), F(1.25, 10.7, 1.7, 0.11), F(1.62, 11.6, 0.9, 0.07)], TEAL, mirror=False, vertical=True)


# ------------------------------------------------------------------ wings (C4 parts, hinge frame)
HINGE_S = 9.0
HINGES = {'UR': (1.12, 0.32, 1), 'UL': (-1.12, 0.32, 1), 'LR': (1.10, -0.36, -1), 'LL': (-1.10, -0.36, -1)}
#             span   LE     chord  t
WING = [(0.0, 7.55, 3.15, 0.24), (2.2, 7.15, 2.35, 0.17), (4.45, 6.75, 1.45, 0.10)]


def wing_part(up):
    """right-hand wing in the hinge frame (x outward), winglet up (upper wing) or down (lower wing)."""
    M = Mesh()
    def W(sp, le, ch, t): return dict(s=sp * U, le=(HINGE_S - le) * U, chord=ch * U, h=0.0, t=t * U)
    geo.surface(M, [W(*w) for w in WING], 'WING', mirror=False, tipcap=True, rootcap=True)
    sp, le, ch, _ = WING[-1]
    zz = 0.78 * up; cant = 0.22
    pts = [(sp * U, (HINGE_S - le) * U, 0), (sp * U, (HINGE_S - le - ch) * U, 0),
           ((sp + cant) * U, (HINGE_S - le - ch - 0.25) * U, zz * U), ((sp + cant) * U, (HINGE_S - le - 0.75) * U, zz * U)]
    geo.plate(M, pts, (1.0, 0, -cant * up), 'WLET')
    # small sensor pod under/over the root (hinge fairing), dark
    return M


def mirror_x(M):
    N = Mesh(); N.V = [(-x, y, z) for x, y, z in M.V]
    N.F = [(ids[::-1], c, sm, (-n[0], n[1], n[2]) if n is not None else None) for ids, c, sm, n in M.F]
    return N


def swept_box(M, sgn):
    """box over the closed and open angles of a part (roll about the fwd axis)."""
    P_ = np.array(M.V, float); out = []
    for deg in np.linspace(0, OPEN_DEG, 6):
        a = np.radians(deg) * sgn; c, s = np.cos(a), np.sin(a)
        out.append(np.c_[P_[:, 0] * c - P_[:, 2] * s, P_[:, 1], P_[:, 0] * s + P_[:, 2] * c])
    A = np.vstack(out)
    return A.min(0) - 1, A.max(0) + 1


# ------------------------------------------------------------------ gear
WHEELS_M = {'N': (0.30, 0.10), 'M': (0.36, 0.13)}
HUBS = {'N': (200, 182, 32), 'M': (200, 182, 32)}


def tyre_band(M, cx, cy, cz, kind):
    r, _ = [v * U for v in WHEELS_M[kind]]
    R = r / np.cos(np.pi / core.NG)
    hwu = core.WHEELS[kind][1]
    geo.prism(M, geo.ngon(R, core.NG, cy, cz, np.pi / core.NG), 0, cx - hwu, cx + hwu, TYRE)
    del M.F[-2:]


def gear_part(L, xs, kind):
    M = Mesh(); Lu = L * U
    geo.strut(M, (0, 0, 0), (0, 0, -Lu), 1.2, STRUT)
    xa = max(abs(x) for x in xs) * U
    if xa > 1: geo.strut(M, (-xa, 0, -Lu), (xa, 0, -Lu), 1.0, STRUT, n=4)
    geo.strut(M, (0, -0.5 * U, -0.1 * U), (0, 0, -0.65 * Lu), 1.0, STRUT)
    wheels = []
    for x in xs:
        tyre_band(M, x * U, 0.0, -Lu, kind); wheels.append((x * U, 0.0, -Lu, kind))
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, wheels


def ab_part():
    """afterburner glow: two crossed plates behind each nozzle (drawn while _PLafterBurner == 1)."""
    M = Mesh()
    for sx in (1, -1):
        cx, cz = sx * 0.52 * U, 0.06 * U; y0, y1 = (S0 - 12.9) * U, (S0 - 14.6) * U
        r = 0.30 * U
        geo.plate(M, [(cx - r, y0, cz), (cx + r, y0, cz), (cx, y1, cz)], (0, 0, 1), GLOW, 169)
        geo.plate(M, [(cx, y0, cz - r), (cx, y0, cz + r), (cx, y1, cz)], (1, 0, 0), GLOW, 169)
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M


# ------------------------------------------------------------------ texture atlas (256 x 256)
#   TOP  rows   0- 63: u = s (20 px/m), v = x (-1.4..1.4)      BOT rows 64-127 same
#   SIDE rows 128-175: u = s, v = z (1.25 .. -0.65)
#   WING rows 176-215 upper / 216-255 lower: u = span (0..4.75 m, 40 px/m), v = s 6.5 .. 10.9
#   hub disc at (200,182) 32x32, winglet patch (200,220) 48x32
PX_S = 20.0
def u_s(s): return int(round(np.clip(4 + s * PX_S, 0, 255)))
def v_x(x, r0): return int(round(np.clip(r0 + 31.5 + x / 1.4 * 31.5, r0, r0 + 63)))
def v_z(z): return int(round(np.clip(128 + (1.25 - z) / 1.9 * 47, 128, 175)))
def u_sp(sp): return int(round(np.clip(2 + sp * 40, 0, 191)))
def v_c(s, r0): return int(round(np.clip(r0 + (s - 6.5) / 4.4 * 39, r0, r0 + 39)))


def to_m(p): return (p[0] / U, S0 - p[1] / U, p[2] / U)        # mesh units -> (x, s, z) metres


def texture_main(M):
    for i, (ids, col, sm, n) in enumerate(M.F):
        if col not in ('FUS', 'CAN'): continue
        nz = n[2] if n is not None else 0
        if abs(n[1]) > 0.8 and col == 'FUS':
            M.F[i] = (ids, 154, False, n); continue
        pts = [to_m(M.V[k]) for k in ids]
        if nz > 0.55: uv = [(u_s(s), v_x(x, 0)) for x, s, z in pts]
        elif nz < -0.55: uv = [(u_s(s), v_x(x, 64)) for x, s, z in pts]
        else: uv = [(u_s(s), v_z(z)) for x, s, z in pts]
        M.F[i] = (ids, ('tex', uv), False, n)


def geo_normal(M, ids, hint):
    P_ = np.array([M.V[k] for k in ids], float); n = np.zeros(3)
    for k in range(len(P_)): n += np.cross(P_[k], P_[(k + 1) % len(P_)])
    n /= (np.linalg.norm(n) or 1)
    if hint is not None and np.dot(n, hint) < 0: n = -n
    return n


def texture_part(M, hinge_s):
    for i, (ids, col, sm, n) in enumerate(M.F):
        if col == 'WLET':
            pts = [M.V[k] for k in ids]
            uv = [(200 + int(round(np.clip((hinge_s - p[1] / U - 6.4) / 2.0 * 47, 0, 47))), 220 + int(round(np.clip(abs(p[2]) / U / 0.8 * 31, 0, 31)))) for p in pts]
            M.F[i] = (ids, ('tex', uv), False, n); continue
        if col != 'WING': continue
        n = geo_normal(M, ids, n)
        if abs(n[1]) > 0.7 or abs(n[0]) > 0.7:                 # root / tip caps
            M.F[i] = (ids, 154, False, n); continue
        r0 = 176 if n[2] >= 0 else 216
        uv = [(u_sp(abs(p[0]) / U), v_c(hinge_s - p[1] / U, r0)) for p in (M.V[k] for k in ids)]
        M.F[i] = (ids, ('tex', uv), False, n)


def paint_pic(path, png=None):
    from PIL import Image, ImageDraw
    W, H = 256, PIC_H
    rng = np.random.default_rng(7)
    im = Image.new('P', (W, H), 152); dr = ImageDraw.Draw(im)
    _rect = dr.rectangle
    def rect(b, **kw):
        x0, y0, x1, y1 = b; _rect([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], **kw)
    dr.rectangle = rect
    px = im.load()
    # weathered base: small blotches of 151..153
    for y in range(H):
        for x in range(W):
            r = rng.random()
            px[x, y] = 151 if r < 0.10 else (153 if r < 0.18 else 152)
    def S(s): return u_s(s)
    # ---- TOP (rows 0-63) and BOTTOM (64-127)
    for r0, top in ((0, True), (64, False)):
        for s in (1.6, 3.2, 4.6, 8.0, 10.0, 11.6):                         # frame lines
            dr.line([(S(s), r0), (S(s), r0 + 63)], fill=155)
        for x in (-0.75, 0.75):                                             # longitudinal panel lines
            dr.line([(S(2.0), v_x(x, r0)), (S(12.4), v_x(x, r0))], fill=155)
        dr.line([(S(0), v_x(0, r0)), (S(3.4), v_x(0, r0))], fill=155)
        if top:
            dr.polygon([(S(0.0), v_x(0, 0)), (S(3.4), v_x(-0.62, 0)), (S(3.4), v_x(0.62, 0))], fill=157)      # anti-glare
            for k in range(4):                                              # dorsal vents behind the canopy
                dr.rectangle([S(7.9 + 0.32 * k), v_x(-0.45, 0), S(8.05 + 0.32 * k), v_x(-0.2, 0)], fill=158)
                dr.rectangle([S(7.9 + 0.32 * k), v_x(0.2, 0), S(8.05 + 0.32 * k), v_x(0.45, 0)], fill=158)
            for sx in (-1, 1):                                              # teal chevrons on the shoulders
                dr.polygon([(S(4.2), v_x(sx * 1.25, 0)), (S(5.4), v_x(sx * 0.95, 0)), (S(6.0), v_x(sx * 0.95, 0)), (S(4.8), v_x(sx * 1.25, 0))], fill=TEAL)
            # cockpit opening under the transparent F-104 canopy: dark tub
            y0 = CK_FRONT_S; y1 = CK_FRONT_S + 26 * CK_SCALE / U
            dr.ellipse([S(y0 - 0.1), v_x(-0.52, 0), S(y1 + 0.15), v_x(0.52, 0)], fill=158)
        else:
            dr.rectangle([S(2.2), v_x(-0.22, 64), S(3.2), v_x(0.22, 64)], fill=156)                        # nose gear doors
            for sx in (-1, 1):
                dr.rectangle([S(8.1), v_x(sx * 0.95, 64), S(9.4), v_x(sx * 0.55, 64)], fill=156)
            dr.rectangle([S(5.0), v_x(-0.15, 64), S(6.5), v_x(0.15, 64)], fill=157)
    # ---- SIDE (rows 128-175)
    for s in (1.6, 3.2, 8.0, 10.0, 11.6):
        dr.line([(S(s), v_z(0.6)), (S(s), v_z(-0.55))], fill=155)
    dr.line([(S(0.5), v_z(0.0)), (S(12.4), v_z(0.0))], fill=156)                                           # chine line
    dr.polygon([(S(0.3), v_z(-0.02)), (S(12.4), v_z(-0.02)), (S(12.4), v_z(-0.16)), (S(1.5), v_z(-0.16))], fill=TEAL)   # teal chine stripe
    dr.polygon([(S(9.6), v_z(0.45)), (S(10.6), v_z(0.45)), (S(10.2), v_z(0.2)), (S(9.2), v_z(0.2))], fill=157)          # intake grille
    for k in range(3): dr.line([(S(9.35 + 0.35 * k), v_z(0.42)), (S(9.2 + 0.35 * k), v_z(0.24))], fill=159)
    # symmetric unit emblem (teal diamond in a dark ring) - reads the same on both mirrored sides
    cx, cy = S(2.3), v_z(0.30)
    dr.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=157)
    dr.polygon([(cx, cy - 5), (cx + 4, cy), (cx, cy + 5), (cx - 4, cy)], fill=TEAL)
    dr.rectangle([S(11.9), v_z(0.62), S(12.4), v_z(-0.5)], fill=156)                                       # tail ring
    # ---- WINGS (176-215 upper, 216-255 lower)
    for r0, upper in ((176, True), (216, False)):
        for sp in (1.1, 2.2, 3.3): dr.line([(u_sp(sp), r0), (u_sp(sp), r0 + 39)], fill=155)
        dr.line([(u_sp(0), v_c(8.6, r0)), (u_sp(4.45), v_c(7.5, r0))], fill=155)                          # spar line
        # dark leading edge band and a hinge line for the flaperon (polygons along the span)
        sps = np.linspace(0, 4.45, 12)
        le = np.interp(sps, [w[0] for w in WING], [w[1] for w in WING]); ch = np.interp(sps, [w[0] for w in WING], [w[2] for w in WING])
        band = [(u_sp(a), v_c(b - 0.05, r0)) for a, b in zip(sps, le)] + [(u_sp(a), v_c(b + 0.16, r0)) for a, b in zip(sps[::-1], le[::-1])]
        dr.polygon(band, fill=156)
        dr.line([(u_sp(a), v_c(b + c_ * 0.74, r0)) for a, b, c_ in zip(sps[1:], le[1:], ch[1:])], fill=155)
        if upper:
            dr.polygon([(u_sp(3.55), r0), (u_sp(3.9), r0), (u_sp(3.9), r0 + 39), (u_sp(3.55), r0 + 39)], fill=TEAL)   # tip band
            dr.polygon([(u_sp(0.25), v_c(7.8, r0)), (u_sp(1.0), v_c(7.6, r0)), (u_sp(1.0), v_c(8.2, r0)), (u_sp(0.25), v_c(8.4, r0))], fill=157)
        else:
            dr.polygon([(u_sp(3.55), r0), (u_sp(3.75), r0), (u_sp(3.75), r0 + 39), (u_sp(3.55), r0 + 39)], fill=156)
    # ---- winglet patch: teal with a light leading stripe
    dr.rectangle([200, 220, 247, 251], fill=TEAL)
    dr.rectangle([200, 220, 206, 251], fill=138)
    # ---- wheel hub
    u0, v0, sz = HUBS['M']; c = (sz - 1) / 2.0
    for y in range(sz):
        for x in range(sz):
            rr = np.hypot(x - c, y - c); a = np.arctan2(y - c, x - c)
            if rr > c + 0.3: col = 0xFF
            elif rr > 0.72 * c: col = 159 if rr < c - 1.2 else 157
            elif rr > 0.64 * c: col = 151
            elif rr < 0.16 * c: col = 147
            else:
                k = (a / (2 * np.pi) * 6) % 1.0
                col = 158 if (abs(k - 0.5) < 0.15 and 0.3 * c < rr < 0.55 * c) else 152
            px[u0 + x, v0 + y] = col
    # F-104 canopy frames / pilot / windscreen / tub (FF stays transparent on the colour-0 faces)
    f104 = load_f104_pic()
    for (a0, b0, a1, b1), (n0, m0) in CK_BLOCKS:
        for yy in range(b0, b1 + 1):
            for xx in range(a0, a1 + 1):
                px[xx - a0 + n0, yy - b0 + m0] = int(f104[yy, xx])
    write_pic(path, im, png)


def load_f104_pic():
    d = open(os.path.join(REPO, 'PIC', '_F104.PIC'), 'rb').read()
    W, H, po = struct.unpack_from('<III', d, 2)
    return np.frombuffer(d[po:po + W * H], np.uint8).reshape(H, W)[::-1]


def write_pic(path, im, png=None):
    W, H = im.size
    ref = open(os.path.join(REPO, 'PIC', '_F86.PIC'), 'rb').read()
    px = im.tobytes()
    po = 0x40; ps = W * H; rt = po + ps; pal = rt + 4 * H
    hdr_ = bytearray(ref[:0x40])
    struct.pack_into('<HIIIIII', hdr_, 0, 0, W, H, po, ps, pal, 768)
    struct.pack_into('<II', hdr_, 0x22, rt, 4 * H)
    body = b''.join(px[(H - 1 - r) * W:(H - r) * W] for r in range(H))           # rows bottom-up
    table = b''.join(struct.pack('<I', po + r * W) for r in range(H))
    palb = ref[struct.unpack_from('<I', ref, 18)[0]:][:768]
    open(path, 'wb').write(bytes(hdr_) + body + table + palb)
    if png:
        b = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
        if max(b) < 64: b = bytes(min(255, x * 4) for x in b)
        im2 = im.copy(); im2.putpalette(list(b)); im2.convert('RGB').resize((W * 3, H * 3), 0).save(png)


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


def make_parts():
    """-> list of (Gear, mesh) for the four wings (meshes in the hinge frame, textured)."""
    g = []
    base = {1: wing_part(1), -1: wing_part(-1)}
    for name, (hx, hz, up) in HINGES.items():
        Mw = Mesh(); Mw.V = list(base[up].V); Mw.F = list(base[up].F)
        if hx < 0: Mw = mirror_x(Mw)
        dedupe(Mw); texture_part(Mw, HINGE_S)
        # roll sign: + lifts the x>0 tip (F18 fold).  Upper wings open tip-up, lower tip-down.
        tip_up = up > 0
        neg = (hx > 0) != tip_up
        G = core.Gear(name, Mw, P(HINGE_S, hx, hz), field=0x0C, neg=neg, shift=OPEN_SHIFT, var='ALWAYS')
        # KITE_3 (Kuoyi): wings follow the hook key. _PLhook is 0/1: ax = -hook & 4095 -> 0 closed / 22.5 deg open
        G.posvar = 'HOOK'
        G.ops = b'\x66\xF7\xD8' + b'\x66\x25' + struct.pack('<H', 4095) + (b'\x66\xF7\xD8' if neg else b'')
        sgn = 1 if tip_up else -1
        G.box = swept_box(Mw, sgn if hx > 0 else -sgn)
        g.append(G)
    return g


def build(outdir, name='KITE'):
    os.makedirs(outdir, exist_ok=True)
    core.WHEELS.clear()
    for k, (r, hw) in WHEELS_M.items(): core.WHEELS[k] = (r * U, max(1, int(round(hw * U))))
    core.HUB_UV = dict(HUBS)
    M = Mesh()
    fuselage(M); dorsal_fin(M)
    dedupe(M); texture_main(M); cockpit(M)
    print('main verts', len(M.V), 'faces', len(M.F))
    g = make_parts()
    # gear: nose (single wheel) retracts forward, mains (single wheels) retract forward
    rN = WHEELS_M['N'][0]; pz = -0.36
    Mn, wn = gear_part(pz - (GZ + rN), (0.0,), 'N')
    G = core.Gear('N', Mn, P(2.7, 0, pz), field=0x0A, neg=False); G.wheels = wn; g.append(G)
    rM = WHEELS_M['M'][0]
    for sx in (1, -1):
        pz = -0.50
        Mm, wm = gear_part(pz - (GZ + rM), (0.0,), 'M')
        G = core.Gear('M' + 'RL'[sx < 0], Mm, P(8.7, sx * 0.78, pz), field=0x0A, neg=False); G.wheels = wm; g.append(G)
    g.append(core.Gear('AB', ab_part(), (0, 0, 0), var='AB', anim=False))
    out = os.path.join(outdir, name + '.SH')
    paint_pic(os.path.join(outdir, PIC_NAME), os.path.join(outdir, 'pic_preview.png'))
    if os.environ.get('DRY'): return M, g
    core.build(os.path.join(REPO, 'SH', DONOR), out, M, g, [], pic_name=PIC_NAME.lower().replace('.pic', '.PIC'),
               smooth_ok=lambda c: False, grow=0x5000, ground=int(round(GZ * U)) + SINK)
    fix_header(out)
    return out


def fix_header(path):
    """shuttle lessons: trailer radius stored << 8 (SHUT-21) and the op 78 box must cover the model (SHUT-23)."""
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
