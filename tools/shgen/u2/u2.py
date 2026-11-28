#!/usr/bin/env python3
"""U-2S "Dragon Lady" built procedurally like the SR-71 (thread "打造擬真 U-2", 2026-11-28).

Container: SH/U2DR.SH (FA's own U-2R: PE wrapper, header ops, imports _PLgearDown/_PLgearPos/flaps, no
afterburner; PT/U2.PT already names shape "u2dr.SH").  Scale U = 3.06 SH units per foot (F-14 scale).
Real size (U-2S): length 63 ft, span 103 ft, height 16 ft, wing area 1000 sq ft.
  * slim fuselage with long pointed nose, bubble canopy, half-round side intakes, dark exhaust
  * long straight high-aspect wing (tapered, slight dihedral), wing "superpods" at 18.5 ft, tip skids
  * T-less conventional tail: tall swept fin, small tailplane
  * bicycle gear: twin main wheels under the cockpit and twin tail wheels, both retract forward (pitch)
  * pogo wheels under each wing at 30 ft: drawn while the gear is down and the speed is under ~60 kts
    (they fall away on the take-off roll, like the real ones)
  * every wheel = F-14 style spinning round hub texture (u2_core.emit_spin_c4) inside a black tyre band
Feet: s = aft from the nose tip, x right, z up (fuselage axis z 0).
Usage: u2.py OUTDIR [NAME]  ->  OUTDIR/NAME.SH (default U2DR), OUTDIR/_U2DR.PIC, OUTDIR/NAME.png"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'shuttle')); sys.path.insert(0, HERE)
import numpy as np
import u2_core as core, geo, bsp
bsp.EPS = float(os.environ.get('EPS', '1.5'))
from mesh import Mesh

U = 3.06                       # SH units per foot (F-14: 192 units / 62.7 ft)
S0 = 31.0                      # origin 31 ft aft of the nose tip (mid wing chord)
BODY, DUCT, NOZ, GLASS = 158, 159, 160, 74      # U2DR_2: black like the real U-2S (v1 156 looked grey)
TYRE, STRUT = 158, 150
GZ = -5.0                      # ground (wheel bottoms), ft; U2DR_4: longer gear (was -4.3)
GEAR_DROP = 1.5                # U2DR_6: v5 in game the main + tail wheels hung above the runway -> reach 1.5 ft lower
PIC_NAME = '_U2DR.PIC'         # U2DR_8: Kuoyi wants the stock name back (v1-v4 hollow hubs were the winding bug, not the name)
LY = 63.0 / 61.8               # U2DR_3: stretch fore/aft so the overall length is exactly 63 ft (v2 measured 61.8)
SINK = 1                       # U2DR_3: tyres pressed 1 unit (0.33 ft) into the ground so they look loaded
POGO_BOW = 1.3                 # pogo leaf spring: axle this far (ft) ahead of the socket, curved, not straight
HUBS = {'M': (8, 8, 32), 'T': (8, 8, 32), 'P': (48, 8, 32)}      # pogo hubs are orange like the real ones


def P(s, x=0.0, z=0.0): return (x * U, (S0 - s) * U, z * U)
def PG(s, x=0.0, z=0.0): return (x * U, (S0 - s) * U * LY, z * U)      # part positions in the stretched model


# ------------------------------------------------------------------ fuselage
#      s     w      zt     zb
# U2DR_2 (Kuoyi + photos): blunt rounded nose, not a point: big tip radius, almost cylindrical nose barrel
FUS = [(0.25, 0.55, 0.45, -0.55),
       (0.9, 0.95, 0.85, -0.95),
       (2.0, 1.28, 1.17, -1.30),
       (4.0, 1.55, 1.42, -1.60),
       (8.0, 1.80, 1.62, -1.85),
       (12.0, 2.10, 1.95, -2.15),
       (17.0, 2.45, 2.30, -2.45),
       (22.0, 2.62, 2.50, -2.58),
       (29.0, 2.70, 2.60, -2.60),
       (36.0, 2.62, 2.55, -2.45),
       (44.0, 2.30, 2.30, -2.15),
       (52.0, 1.85, 1.95, -1.70),
       (57.5, 1.45, 1.60, -1.30),
       (61.5, 1.10, 1.20, -0.95)]
FUS_S = [f[0] for f in FUS]
K_FUS = 12


def fus_w(s): return float(np.interp(s, FUS_S, [f[1] for f in FUS]))
def fus_zt(s): return float(np.interp(s, FUS_S, [f[2] for f in FUS]))
def fus_zb(s): return float(np.interp(s, FUS_S, [f[3] for f in FUS]))


def edge_hints(M, f0, rings):
    """SR71_3 lesson: hint = outward perpendicular of the ring edge (rings run clockwise in (x, z))."""
    K = len(rings[0])
    for j in range(len(rings) - 1):
        for k in range(K):
            n = np.zeros(3)
            for r in (rings[j], rings[j + 1]):
                (x0, _, z0), (x1, _, z1) = r[k], r[(k + 1) % K]
                e = np.array([-(z1 - z0), 0.0, x1 - x0]); L = np.linalg.norm(e)
                if L > 1e-9: n += e / L
            n /= (np.linalg.norm(n) or 1)
            i = f0 + j * K + k
            M.F[i] = (M.F[i][0], M.F[i][1], M.F[i][2], tuple(n))


def fuselage(M):
    rings = [geo.ring_pts((S0 - s) * U, w * U, zt * U, zb * U, None, K_FUS, 2.3) for s, w, zt, zb in FUS]
    f0 = len(M.F)
    geo.loft(M, rings, BODY, True, P(0.0, 0.0, -0.05), 'cap')   # tip 0.25 ft ahead of a 1.1 ft ring = round
    edge_hints(M, f0, rings)
    M.F[-1] = (M.F[-1][0], NOZ, False, M.F[-1][3])             # exhaust
    # lighter exhaust ring just inside the end
    s = FUS[-1][0] + 0.05
    inner = geo.ring_pts((S0 - s) * U, 0.75 * U, 0.8 * U, -0.65 * U, None, 8, 2.0)
    M.F.append(([M.add(p) for p in inner], DUCT, False, (0, -1.0, 0)))


def canopy(M):
    """bubble canopy (upper half of a small loft on the fuselage top) like sr71.canopy."""
    def ring(s, w, zt, zb):
        r = geo.ring_pts((S0 - s) * U, w * U, zt * U, zb * U, zb * U, 12, 2.2)
        return [p for p in r[:4]] + [r[4]] + [r[8]] + [p for p in r[9:]]
    C = [(8.6, 0.50, 1.75, 1.45), (10.0, 1.00, 2.65, 1.55), (11.6, 1.18, 3.10, 1.70), (14.0, 1.20, 3.25, 1.90),
         (16.4, 0.95, 3.05, 2.10), (18.6, 0.35, 2.55, 2.30)]
    rs = [ring(*c) for c in C]
    def col(c, n):
        s = S0 - c[1] / U
        return GLASS if 9.0 < s < 16.8 else BODY
    geo.loft(M, rs, col, False, None, None)


def intakes(M):
    """half-round side intakes behind the cockpit: open half-ring loft (no faces inside the fuselage) + dark lip."""
    ST = [(18.6, 1.00), (20.5, 1.05), (23.0, 0.80), (25.8, 0.18)]
    zc, NA = 1.0, 6
    for sx in (1, -1):
        rings = []
        for s, r in ST:
            xc = fus_w(s) - 0.35
            ring = []
            for k in range(NA + 1):
                a = np.pi / 2 - np.pi * k / NA                     # top -> outside -> bottom
                ring.append(P(s, sx * (xc + r * np.cos(a)), zc + r * np.sin(a)))
            rings.append(ring)
        ids = [[M.add(p) for p in rg] for rg in rings]
        for j in range(len(ids) - 1):
            for k in range(NA):
                f = [ids[j][k], ids[j][k + 1], ids[j + 1][k + 1], ids[j + 1][k]]
                a = np.pi / 2 - np.pi * (k + 0.5) / NA
                M.F.append((f, BODY, True, (sx * np.cos(a), 0.0, np.sin(a))))
        M.F.append((list(ids[0]), DUCT, False, (0, 1.0, 0)))


# ------------------------------------------------------------------ wings, pods, tail
WT = dict(x=[2.5, 10.0, 19.0, 30.0, 42.0, 51.5], le=[24.5, 25.6, 27.0, 28.5, 30.0, 31.3],
          ch=[13.5, 12.0, 10.3, 8.2, 6.4, 4.6], t=[1.5, 1.25, 1.05, 0.85, 0.6, 0.4], h=[0.3, 0.45, 0.62, 0.85, 1.05, 1.2])
POD_X = 18.5
POGO_X = 30.0


def wing_at(x, key): return float(np.interp(x, WT['x'], WT[key]))


def surface(M, secs, col, **kw):
    """sr71.surface: geo.surface with normal hints from the section's chord line (SR71_3 culling fix)."""
    f0 = len(M.F)
    out = geo.surface(M, secs, col, **kw)
    where = {}
    for rings in out:
        for r in rings:
            for i in r: where[i] = r
    for fi in range(f0, len(M.F)):
        ids, c_, sm, h = M.F[fi]
        rs = []
        for i in ids:
            r = where.get(i)
            if r is not None and not any(r is q for q in rs): rs.append(r)
        if len(rs) != 2 or len(ids) != 4: continue
        n = np.zeros(3)
        for r in rs:
            m = np.mean([M.V[i] for i in ids if i in r], 0)
            le, te = np.array(M.V[r[0]]), np.array(M.V[r[4]]); d = te - le
            t = np.clip(np.dot(m - le, d) / np.dot(d, d), 0, 1); n += m - (le + t * d)
        L = np.linalg.norm(n)
        if L > 1e-9: M.F[fi] = (ids, c_, sm, tuple(n / L))
    return out


def wings(M):
    def W(x): return dict(s=x * U, le=(S0 - wing_at(x, 'le')) * U, chord=wing_at(x, 'ch') * U, h=wing_at(x, 'h') * U, t=wing_at(x, 't') * U)
    # split at the superpods: the open ends sit inside the pod (no faces hidden inside it)
    surface(M, [W(2.5), W(9.5), W(POD_X - 1.3)], BODY, smooth=False, tipcap=False)
    surface(M, [W(POD_X + 1.3), W(26.0), W(35.0), W(44.0), W(51.5)], BODY, smooth=False)
    for sx in (1, -1):        # tip skid (small two-sided plate under the tip)
        x = sx * 50.8; h = wing_at(50.8, 'h')
        geo.plate(M, [P(30.6, x, h - 0.15), P(33.6, x, h - 0.15), P(33.0, x, h - 0.85), P(31.4, x, h - 0.85)], (1, 0, 0), BODY)


POD = [(15.6, 0.62), (17.6, 1.12), (20.6, 1.45), (31.0, 1.50), (39.0, 1.38), (42.6, 0.95), (44.6, 0.42)]


def pods(M):
    for sx in (1, -1):
        x = sx * POD_X; zc = wing_at(POD_X, 'h')
        rings = [[(px + x * U, py, pz + zc * U) for px, py, pz in geo.ring_pts((S0 - s) * U, r * U, r * U, -r * U, 0.0, 8, 2.0)] for s, r in POD]
        f0 = len(M.F)
        geo.loft(M, rings, BODY, True, P(14.2, x, zc), P(45.4, x, zc))


def tail(M):
    def H(x, le, ch, t): return dict(s=x * U, le=(S0 - le) * U, chord=ch * U, h=0.45 * U, t=t * U)
    surface(M, [H(1.5, 52.4, 6.6, 0.55), H(8.0, 53.9, 4.9, 0.42), H(14.6, 55.6, 3.1, 0.3)], BODY, smooth=False)
    def F(z, le, ch, t): return dict(s=z * U, le=(S0 - le) * U, chord=ch * U, h=0.0, t=t * U)
    surface(M, [F(1.0, 45.5, 15.5, 0.75), F(5.0, 50.0, 11.2, 0.62), F(9.0, 54.3, 7.3, 0.45), F(11.7, 57.0, 4.8, 0.32)],
            BODY, mirror=False, vertical=True)


# ------------------------------------------------------------------ gear (parts; pivot at the part origin)
WHEELS_FT = {'M': (1.55, 0.42), 'T': (1.05, 0.3), 'P': (0.58, 0.22)}       # U2DR_4: bigger main/tail       # radius, half width


def tyre_band(M, cx, cy, cz, kind):
    """black octagonal tyre band (no caps: the spinning hub discs of the wheel sub-part close the sides)."""
    r, hw = [v * U for v in WHEELS_FT[kind]]
    R = r / np.cos(np.pi / core.NG)
    n0 = len(M.F)
    hwu = core.WHEELS[kind][1]
    geo.prism(M, geo.ngon(R, core.NG, cy, cz, np.pi / core.NG), 0, cx - hwu, cx + hwu, TYRE)
    del M.F[-2:]                                         # drop the two caps


def gear_part(L, xs, kind, brace_dir):
    """strut from the pivot down L ft to the axle, axle bar, wheels at x = xs (ft), drag brace."""
    M = Mesh(); Lu = L * U; r = WHEELS_FT[kind][0] * U
    geo.strut(M, (0, 0, 0), (0, 0, -Lu), 1.5, STRUT)        # radii in SH units: >= 1 or they round away
    xa = max(abs(x) for x in xs) * U
    geo.strut(M, (-xa, 0, -Lu), (xa, 0, -Lu), 1.0, STRUT, n=4)
    geo.strut(M, (0, brace_dir * 0.9 * U, -0.2 * U), (0, 0, -0.7 * Lu), 1.0, STRUT)
    wheels = []
    for x in xs:
        tyre_band(M, x * U, 0.0, -Lu, kind); wheels.append((x * U, 0.0, -Lu, kind))
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, wheels


def pogo_part(L):
    """U2DR_3 (Kuoyi + photo): thin curved leaf spring (one unit wide, two-sided strip; black above, orange below)
    bowing forward to the axle, two small wheels side by side with orange hubs."""
    M = Mesh(); Lu = L * U; B = POGO_BOW * U; N = 6
    pts = []
    for k in range(N + 1):
        t = k / N
        pts.append((B * (np.sin(np.pi * t) + 0.2 * t), -Lu * t))   # U2DR_5: bulge faces forward (photo), axle 0.2 B ahead
    for k in range(N):
        (y0, z0), (y1, z1) = pts[k], pts[k + 1]
        tg = np.array([0, y1 - y0, z1 - z0]); nrm = np.cross([1.0, 0, 0], tg); nrm /= np.linalg.norm(nrm)
        col = 159 if k < 4 else 182
        geo.plate(M, [(0, y0, z0), (1, y0, z0), (1, y1, z1), (0, y1, z1)], tuple(nrm), col)
    wheels = []
    for x in (-1.0, 2.0):                                    # SH units, either side of the strip (x 0..1)
        tyre_band(M, x, 0.2 * B, -Lu, 'P'); wheels.append((x, 0.2 * B, -Lu, 'P'))
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, wheels


# ------------------------------------------------------------------ PIC (hub texture only)
def write_pic(path, png=None, bg=BODY):
    from PIL import Image, ImageDraw
    W, H = 256, 64            # U2DR_2: FA PICs are always 256 wide (v1 64x64: hub texture not drawn)
    im = Image.new('P', (W, H), bg)
    for kind, (u0, v0, sz) in (('grey', HUBS['M']), ('orange', HUBS['P'])):
        rim, hub, face, edge = (151, 147, 152, 149) if kind == 'grey' else (180, 185, 182, 184)
        c = (sz - 1) / 2.0
        for y in range(sz):
            for x in range(sz):
                dx, dy = x - c, y - c; rr = np.hypot(dx, dy); a = np.arctan2(dy, dx)
                if rr > c + 0.3: col = 0xFF                                # transparent outside the tyre
                elif rr > 0.72 * c: col = 159 if rr < c - 1.2 else 157     # tyre side wall, lighter lip
                elif rr > 0.64 * c: col = rim
                elif rr < 0.16 * c: col = hub
                else:
                    k = (a / (2 * np.pi) * 5) % 1.0                        # 5 lightening holes
                    hole = abs(k - 0.5) < 0.17 and 0.30 * c < rr < 0.55 * c
                    col = 159 if hole else (edge if (k < 0.08 or k > 0.92) else face)
                im.putpixel((u0 + x, v0 + y), col)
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
        im.putpalette(list(b)); im.convert('RGB').resize((W * 4, H * 4), 0).save(png)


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


def hint_check(M):
    """SR71_3 check: faces whose normal hint is nearly in the face plane can get either winding (culled in FA)."""
    bad = []
    for fi, (ids, col, sm, h) in enumerate(M.F):
        P = np.array([M.V[i] for i in ids], float); n = np.zeros(3)
        for k in range(len(P)): n += np.cross(P[k], P[(k + 1) % len(P)])
        L = np.linalg.norm(n)
        if L < 1e-6 or h is None: continue
        c = abs(np.dot(n / L, h) / (np.linalg.norm(h) or 1))
        if c < 0.35: bad.append((fi, col, tuple(np.round(P.mean(0) / U, 1))))
    return bad


def build(outdir, name='U2DR'):
    os.makedirs(outdir, exist_ok=True)
    core.WHEELS.clear()
    for k, (r, hw) in WHEELS_FT.items(): core.WHEELS[k] = (r * U, max(1, int(round(hw * U))))
    core.HUB_UV = dict(HUBS)
    M = Mesh()
    fuselage(M); canopy(M); intakes(M); wings(M); pods(M); tail(M)
    M.V = [(x, y * LY, z) for x, y, z in M.V]
    dedupe(M); print('verts', len(M.V), 'faces', len(M.F))
    amb = hint_check(M)
    print('ambiguous normal hints (|cos| < 0.35):', len(amb), amb[:8])
    if os.environ.get('DRY'): return
    g = []
    # main: pivot inside the belly at s 21, twin wheels; retracts forward (stock F-14 nose gear: +pitch)
    rM = WHEELS_FT['M'][0]; pz = -1.2
    Mm, wm = gear_part(pz - (GZ - GEAR_DROP + rM), (-0.78, 0.78), 'M', -1)
    # U2DR_4 test switch: GEAR_STATIC=1 draws main/tail gear like the pogos (no retract animation, no patched C4 parent)
    st = os.environ.get('GEAR_STATIC') == '1'
    kw = dict(var='GEARDOWN', anim=False) if st else dict(field=0x0A, neg=False)
    G = core.Gear('M', Mm, PG(21.0, 0, pz), **kw); G.wheels = wm; g.append(G)
    rT = WHEELS_FT['T'][0]; pz = -1.2
    Mt, wt = gear_part(pz - (GZ - GEAR_DROP + rT), (-0.42, 0.42), 'T', -1)
    G = core.Gear('T', Mt, PG(49.5, 0, pz), **kw); G.wheels = wt; g.append(G)
    rP = WHEELS_FT['P'][0]
    for sx in (1, -1):
        hz = wing_at(POGO_X, 'h') - 0.62 * wing_at(POGO_X, 't') / 2 * 1.6 + 0.05     # wing underside
        Mp, wp = pogo_part(hz - (GZ + rP))
        G = core.Gear('P' + 'RL'[sx < 0], Mp, PG(31.6, sx * POGO_X, hz), var='POGO', anim=False); G.wheels = wp; g.append(G)
    out = os.path.join(outdir, name + '.SH')
    write_pic(os.path.join(outdir, PIC_NAME), os.path.join(outdir, 'pic_preview.png'))
    core.build(os.path.join(REPO, 'SH', 'U2DR.SH'), out, M, g, [], pic_name=PIC_NAME.lower().replace('.pic', '.PIC'),
               smooth_ok=lambda c: c not in (DUCT, NOZ, GLASS, TYRE), grow=0x5000,
               ground=int(round(GZ * U)) + SINK)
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
