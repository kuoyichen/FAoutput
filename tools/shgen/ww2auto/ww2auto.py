#!/usr/bin/env python3
"""ww2auto: spec-driven WWII aircraft generator (thread "Build WWII aircraft from reference pairs", 2026-12-11).

Generalised from tools/shgen/bf109/bf109.py (final Bf 109F-4 pipeline, Kuoyi's WWII rules in
skill/FA_WW2_aircraft.MD).  One spec file per aircraft (specs/<NAME>.py) sets the shape tables, gear, propellers,
cockpit mapping, paint and stores; this module builds the SH (container SH/F51.SH, like the Bf 109), the planar PIC
and an overlay/preview.

Coordinates in the spec: feet, s = aft from the nose (spinner tip), x right, z up (thrust line / datum z 0).
Usage: ww2auto.py SPEC.py OUTDIR [NAME]   ->  OUTDIR/NAME.SH, OUTDIR/_<BASE>.PIC, OUTDIR/pic_preview.png, OUTDIR/mesh.json

What every build gets (Kuoyi's WWII rules): smooth wing tips closed by a flat end plane (rule 1), two-sided zero
thickness fins / tailplanes or thin lenses (rule 2), ring tables measured on his line drawing (rule 3), planar skin
texture + seam lines + period markings painted from world position (rules 5, 7), ailerons / elevators / rudders as C4
parts with the static-at-rest post-process (stable_part, rule 6), real blades that stop when unpowered (rotor rule),
F51's transparent canopy + pilot (cockpit rule), 3D gear with spinning wheels, PIC <= 1024 rows, SH < 64 KB."""
import os, sys, struct, json, copy
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
SH_DIR = os.path.join(HERE, '..')
for p in ('shuttle', 'u2', 'b17', 'ww2', 'glb2sh', ''): sys.path.insert(0, os.path.join(SH_DIR, p))
import numpy as np
import u2_core as core, geo, bsp
bsp.EPS = float(os.environ.get("WW2_EPS", "1.0"))   # painter-order tolerance (units)
core.STRICT_PROGRESS = True   # 2026-12-14 P38: box-touching planes no longer count as progress (358-face cycle)
from mesh import Mesh
import ww2_geom as G, ww2_insignia as INS

# =============================================================================== defaults (spec overrides)
NAME = 'WW2'
BASE = 'WW2'                    # official name (PIC _BASE.PIC)
U = 3.048                      # SH units per foot (10 units per metre, F-14 scale)
S0 = 10.0                      # model origin (ft aft of the nose)
DONOR = 'F51.SH'               # container (imports _PLgearDown / _PLgearPos / flaps / rudder)
FUS = []                       # (s, w, zt, zb, n_up, n_lo): half width, top, bottom (ft), superellipse exponents
K_FUS = 14
FUS_ZC = None                  # fn(s, zt, zb) -> ring centre z (default (zt+zb)/2)
WING = []                      # (x, le, te, t, z): half span station, LE / TE s, thickness, chord-line z (ft)
WING_X0 = None                 # first ring (root, inside the fuselage); default WING[0][0]
AIL_X = (0.0, 0.0)             # aileron span (ft)
AIL_F = 0.75                   # hinge at this chord fraction
FLAP = None                    # Kuoyi 2026-12-17 (F86F): dict(x0=inner |x| ft, x1=outer |x| ft (default AIL_X[0]), deg=down
                               # angle): trailing-edge flap (wing aft of the AIL_F hinge) as a C4 part per side, pitched
                               # down while _PLleftFlap / _PLrightFlap != 0; up = static-at-rest (stable_part)
FINS = []                      # dict(x=, out=[(s, z)], hinge=s, top=z cap height for the rudder) zero-thickness plates
TP = None                      # dict(out=[(s, |x|)], z=, hinge=, x0=, lens=True, xr=root |x|)
GEAR = {}                      # see make_gears()
GEAR_SHORT = 0.12               # Kuoyi 2026-12-12: gear shorter than the drawing (see shorten_gear)
RUDDER_INSET = 0.0             # rudder top flush with the fin (was 1 unit)
HOOK_COL = 161                 # red tail hook (F35C style, Kuoyi 2026-12-12)
WHEELS_FT = {'M': (1.0, 0.3), 'T': (0.4, 0.15)}
PROPS = []                     # dict(s, x, z, R, n, ccw, chord=[(r_frac, chord_ft)], col, tip)
CK = dict(kx=0.83, ky=0.68, kz=0.62, s0=9.5, z0=1.63, pilots=[0.0], ws=0.75, snap=0.9, kyg=None)
CTL_MAX = 20.0
STORES = []                    # (name, hp, rank, default kind, (x, up, fwd) units)
TANK_COL = 158
TANK_SIDES = 8                 # drop-tank lathe sides (F-82: 6, CODE room)
TANK_PROF = None               # drop-tank lathe profile [(fwd, r)...] (F-82: fewer rings, CODE room)
PAINT = None                   # fn(kind, s, a, left) -> palette index (kind R0 R1 L0 L1 T B; a = z or |x|)
PIC_ROWS = dict(side=64, top=96)
KS = None                      # px per ft along s (default 250 / length)
KX = None                      # px per ft across (top / bottom)
ZTOP = None; ZBOT = None
VTAIL = None                   # Kuoyi 2026-12-21 (YF-23 "注意可動翼面"): canted all-moving tails (ruddervators):
                               # dict(root=(x, z) ft of the root hinge point, dih=deg above horizontal, hinge=s of the
                               # spanwise pivot, out=[(s, r)] outline (r = ft along the canted span), pmax / rmax = deg
                               # for full pitch / rudder, lim=deg clamp).  One C4 part per side; x86 mixes stick (G for
                               # the AI) and _PLrudder and looks the (hdg, pitch, roll) of roll(dih) x pitch(d) up in a
                               # 1-deg table (FA's C4 applies roll, then pitch, then heading).  Rest = static (stable_part).
BAY = None                     # Kuoyi 2026-12-21 (YF-23 "彈艙"): belly weapon bay: dict(s0, s1, k=(k0, k1, k2) FUS ring
                               # point indices of the two door strips (outer, centre, outer), depth=ft): the belly strips
                               # between FUS stations s0..s1 become two doors hinged at their outer edges that open with
                               # FA's _PLbayOpen / _PLbayDoorPos (roll 90 deg open); closed = drawn static on the body
                               # vertices (no C4), an inside cavity (dark) is drawn only while the bay is open.
DECALS = []                    # Kuoyi 2026-12-22 (YF-23: "美軍軍徽拿掉，把傳統的FA國徽放回尾翼和主翼上下"): faces drawn
                               # with FA's own insignia textures (SH op E0 00 slot 00 before the face, E2 back to the
                               # plane PIC after it), as stock F22.SH: slot 3 = left wing top, 4 = right wing bottom,
                               # 0 / 1 = tail (forward to the viewer's left / right).  Entries:
                               # dict(kind='wing', slot, x=centre |x| ft (sign = side), s=centre, h=half size, top=bool)
                               # dict(kind='vtail', s, d=centre along the canted span, h, sides=('out', 'in'))
TV = False                     # Kuoyi 2026-12-22 (YF-23: "須有f22的可動噴嘴能力，不用有可動元件，不用噴焰"): F22_37 auto
                               # pitch thrust vectoring for the player (stick pull / push drives FA's TV angle obj+0x2AF,
                               # PT PLANE flag 0x80 needed); no nozzle parts.  An F0 before the tree (u2_core.PRE_EMIT).
TV_DZ = 0                      # Kuoyi 2026-12-23: stick dead zone for TV (0..255 of 256); TV ramps 0 -> full past it
SMOKE = None                   # Kuoyi 2026-12-22 (YF-23: "加上F22的高速動作氣流煙霧"): F-22 high-G smoke (f22_vapor
                               # add_smoke 'clear5' = F22 default): an F0 before the tree spawns FA smoke puffs at both
                               # wing-root leading edges while pulling G.  dict(s, x, z) ft of the right root point.
FOLD = None                    # Kuoyi 2026-12-17 (F9F): dict(x=hinge |x| ft, roll=deg up, extra=fn(M, sx) for tip tanks
                               # on the panel): outer wing panels fold up about a fore-aft hinge when parked (C4 roll)
NACELLES = []                  # dict(x, z, s0, s1): faces inside these boxes use side projections (L/R by own centre)
EXTRA = None                   # fn(M): more body geometry (radiators, nacelles, spats ...)
ROOT_FLOW = False              # Kuoyi 2026-12-27 (MQ-25): flow root for buddy_pod.py (u2_core.ROOT_FLOW)
GZ = -5.0                      # main wheel bottoms (ft)
SINK = 1
LENGTH = 30.0                  # ft (nose to tail)
GROW = 0x9000
FORCE_X = None                 # twins: wing station + forced BSP planes at |x| = FORCE_X ft
PARTS_FIRST_MAX = 7            # parts the C4-range rerun may move in front of the tree (F-82: more parts, 14)
FUS_X = 0.0                    # Kuoyi 2026-12-18 (F-82 Twin Mustang): two fuselages centred at |x| = FUS_X ft (FUS table
                               # per fuselage, the wing runs through both, one cockpit object per fuselage, CK / tail
                               # wheel copied to each side); 0 = one fuselage on the centre line
CRASH_FIX = False              # Kuoyi rule 2026-11-30: never unless he asks
PICK_TIP = 'loft'
SIGNED_TB = False              # True: T / B blocks cover x -span..+span (left / right wings painted apart, PAINT gets
                               # signed x, x < 0 = left wing): US 1943 stars upper-left / lower-right only


def P(s, x=0.0, z=0.0): return (x * U, (S0 - s) * U, z * U)
def fdx(x):
    """|x| from the nearest fuselage centre line (twin fuselages: FUS_X)"""
    return abs(abs(x) - FUS_X) if FUS_X else abs(x)


def fus_w(s): return float(np.interp(s, [f[0] for f in FUS], [f[1] for f in FUS], left=0, right=0))
def fus_zt(s): return float(np.interp(s, [f[0] for f in FUS], [f[2] for f in FUS]))
def fus_zb(s): return float(np.interp(s, [f[0] for f in FUS], [f[3] for f in FUS]))


def ring_c(s, zt, zb): return FUS_ZC(s, zt, zb) if FUS_ZC else (zt + zb) / 2


def fuselage(M):
    rings = []
    for s, w, zt, zb, nu, nl in FUS:
        rings.append(geo.ring_pts((S0 - s) * U, w * U, zt * U, zb * U, ring_c(s, zt, zb) * U, K_FUS, nu, nl))
    s_a, s_b = FUS[0][0], FUS[-1][0]
    for xo in ((FUS_X, -FUS_X) if FUS_X else (0.0,)):
        rr = [[(p[0] + xo * U, p[1], p[2]) for p in r] for r in rings]
        ids = geo.loft(M, rr, 'BODY', False, P(s_a - 0.25, xo, ring_c(s_a, FUS[0][2], FUS[0][3])),
                       P(s_b + 0.15, xo, ring_c(s_b, FUS[-1][2], FUS[-1][3])))
        if BAY and not xo: bay_cut(M, rr, ids)


def lathe_body(M, prof, x, z, K=10, nose=None, tail=None, n=2.0, col='BODY', zoff=None):
    """round / oval body of revolution at (x, z): prof [(s, w, h)] (half width, half height); nose / tail fans."""
    rings = []
    for row in prof:
        s, w, h = row[:3]; dz = row[3] if len(row) > 3 else 0.0
        rings.append(geo.ring_pts((S0 - s) * U, w * U, (z + dz + h) * U, (z + dz - h) * U, (z + dz) * U, K, n, n))
    rings = [[(p[0] + x * U, p[1], p[2]) for p in r] for r in rings]
    a = prof[0]; b = prof[-1]
    return geo.loft(M, rings, col, False,
                    None if nose is False else P(a[0] - (nose or 0.2), x, z + (a[3] if len(a) > 3 else 0)),
                    None if tail is False else P(b[0] + (tail or 0.2), x, z + (b[3] if len(b) > 3 else 0)))


# =============================================================================== wings
AF6 = [(0.0, 0.0, 0.0), (0.06, 0.62, -0.42), (0.25, 1.0, -0.62), (0.55, 0.78, -0.45), (0.75, 0.47, -0.27), (1.0, 0.06, -0.04)]


def wing_sec(x):
    W = WING; ax = abs(x)
    return tuple(float(np.interp(ax, [w[0] for w in W], [w[k] for w in W])) for k in (1, 2, 3, 4))


def wing_h(x): return wing_sec(x)[3]


def wing_ring(x):
    le, te, t, z = wing_sec(x)
    af = [list(a) for a in AF6]; af[4][0] = AIL_F
    tt = max(t * U, 1.2)
    r = geo.airfoil((S0 - le) * U, (te - le) * U, tt, z * U, [tuple(a) for a in af])
    if tt < THIN_SLAB:            # rule 1: a thin outer section rounds to a ridged top at 1-unit steps -> flat slab
        r = [(y, z * U + (0.5 * tt if 1 <= k <= 4 else -0.4 * tt if k >= 6 else 0.0)) for k, (y, h) in enumerate(r)]
    return [(x * U, y, h) for y, h in r]


THIN_SLAB = 2.0                   # units: wing sections thinner than this are drawn as flat slabs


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


AIL_POS = {}
FLAP_POS = {}


def tip_cap(M, ring, sx):
    """flat tip end plane: only the convex-hull corners of the rounded (fwd, up) outline (a thin tip rounds to a
    zig-zag outline = concave polygon, FA filler crash rule); outline order kept."""
    ids = list(ring)
    changed = True
    while changed and len(ids) > 3:
        changed = False
        Q = [np.array(tuple(int(round(c)) for c in M.V[i])[1:], float) for i in ids]
        n = len(ids); area = sum(Q[k][0] * Q[(k + 1) % n][1] - Q[(k + 1) % n][0] * Q[k][1] for k in range(n))
        for k in range(n):
            a, b, c = Q[k - 1], Q[k], Q[(k + 1) % n]
            cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if cr * area <= 0 or np.allclose(a, b):
                del ids[k]; changed = True; break
    return ids


def wings(M):
    xs = [w[0] for w in WING]
    has_ail = AIL_X[1] > AIL_X[0]
    roots = {}
    for sx in (1, -1):
        mir = lambda r: [(sx * p[0], p[1], p[2]) for p in r]
        if not has_ail:
            xw = [x for x in xs if x < FOLD['x'] - 0.05] + [FOLD['x']] if FOLD else xs
            if FLAP:                   # F9F / F9F-8: flap on the inner wing, no aileron
                roots[sx], last = flap_span(M, sx, mir, xw, xw[-1])
                ids = [last]
            else:
                ids = _loft(M, [mir(wing_ring(x)) for x in xw])
                roots[sx] = ids[0]
            M.F.append((tip_cap(M, ids[-1], sx) if FOLD else list(ids[-1]), 'BODY', False, (sx, 0, 0)))
            continue
        xs_in = [x for x in xs if x < AIL_X[0]] + [AIL_X[0]]
        xs_bay = [AIL_X[0]] + [x for x in xs if AIL_X[0] < x < AIL_X[1]] + [AIL_X[1]]
        xs_tip = [AIL_X[1]] + [x for x in xs if x > AIL_X[1]]
        if FOLD:                   # F11F: ailerons inboard of the tip-fold hinge; the body wing ends at the hinge
            assert AIL_X[1] < FOLD['x'] - 0.05, 'FOLD hinge must be outboard of the ailerons'
            xs_tip = [AIL_X[1]] + [x for x in xs if AIL_X[1] < x < FOLD['x'] - 0.05] + [FOLD['x']]
        if FLAP:
            roots[sx] = flap_span(M, sx, mir, xs, AIL_X[0])[0]
        else:
            roots[sx] = _loft(M, [mir(wing_ring(x)) for x in xs_in])[0]
        bay = [mir([p for k, p in enumerate(wing_ring(x)) if k != 5]) for x in xs_bay]
        _loft(M, bay)
        rp = lambda p: tuple(int(round(c)) for c in p)
        walls = {rp(p) for x in AIL_X for p in mir([wing_ring(x)[k] for k in (4, 5, 6)])}
        AIL_POS[sx] = ({rp(p) for r in bay for p in r}, walls)
        tip = _loft(M, [mir(wing_ring(x)) for x in xs_tip])
        M.F.append((tip_cap(M, tip[-1], sx), 'BODY', False, (sx, 0, 0)))  # rule 1: tip closed by a flat plane
        for x, d in ((AIL_X[0], 1), (AIL_X[1], -1)):
            r = mir(wing_ring(x))
            M.F.append(([M.add(r[4]), M.add(r[5]), M.add(r[6])], 'BODY', False, (sx * d, 0, 0)))
    if ROOT_COLLAR:
        for sx in (1, -1): root_collar(M, roots[sx], sx)
    if WING_BELLY:
        a, b = roots[1], roots[-1]; lo = [5, 6, 7, 8, 9, 0]
        for i, j in zip(lo, lo[1:]):
            f = [a[i], a[j], b[j], b[i]]
            P_ = np.array([M.V[k] for k in f]); n = np.cross(P_[1] - P_[0], P_[3] - P_[0]); n /= (np.linalg.norm(n) or 1)
            if n[2] > 0: f, n = f[::-1], -n
            M.F.append((f, 'BODY', False, tuple(n)))


def flap_bays(E):
    """FLAP spans [(x0, x1)]: FLAP x0 / x1, or FLAP bays=[(x0, x1 or None = E), ...] (Kuoyi 2026-12-18 F-82: centre-section
    flap between the fuselages from x 0 + outer-panel flap, the wing stays whole inside the fuselages)"""
    if FLAP.get('bays'): return [(a, E if b is None else b) for a, b in FLAP['bays']]
    return [(FLAP['x0'], FLAP.get('x1', E))]


def flap_span(M, sx, mir, xs, E):
    """inner wing from the root to station E (aileron root, or the wing / fold end) with the FLAP bays cut out
    (rings without the trailing-edge point 5).  Kuoyi 2026-12-17 (F86F_9 wing bent + cracked): the model at rest must
    stay exactly the wing without flaps -> bay ends are existing stations (a ring at a new x rounds off the old surface
    and port_edits misses it), the flap ends on them with no inset, the gap walls stay, and the flap's TE points are
    unused body vertices so stable_part snaps the static flap onto them.  Returns (root ring ids, last FULL ring ids)."""
    bays = flap_bays(E); eps = 1e-6
    st = [x for x in xs if x < E - eps] + [E]
    for a, b in bays:
        assert xs[0] - eps <= a < b <= E + eps, 'FLAP must lie between the wing root and %.2f' % E
        assert any(abs(a - x) < eps for x in st) and any(abs(b - x) < eps for x in st), \
            'FLAP bay ends must be WING stations (or the aileron root)'
    rp = lambda p: tuple(int(round(c)) for c in p)
    between = lambda a, b: [a] + [x for x in st if a + eps < x < b - eps] + [b]
    root = last = None; pos = st[0]; FLAP_POS[sx] = []
    for k, (a, b) in enumerate(bays):
        if a > pos + eps:
            ids = _loft(M, [mir(wing_ring(x)) for x in between(pos, a)])
            root = root if root is not None else ids[0]; last = ids[-1]
        elif root is None: root = [M.add(p) for p in mir(wing_ring(st[0]))]
        xs_fb = between(a, b)
        fb = [mir([p for q, p in enumerate(wing_ring(x)) if q != 5]) for x in xs_fb]
        _loft(M, fb)
        for x in xs_fb: M.add(mir(wing_ring(x))[5])
        nxt = bays[k + 1][0] if k + 1 < len(bays) else E
        walls = ([(a, 1)] if a > eps else []) + ([(b, -1)] if nxt > b + eps else [])
        FLAP_POS[sx].append(({rp(p) for r in fb for p in r}, {rp(p) for x, d in walls for p in mir([wing_ring(x)[q] for q in (4, 5, 6)])}))
        for x, d in walls:
            r = mir(wing_ring(x))
            M.F.append(([M.add(r[4]), M.add(r[5]), M.add(r[6])], 'BODY', False, (sx * d, 0, 0)))
        pos = b
    if pos < E - eps:
        last = _loft(M, [mir(wing_ring(x)) for x in between(pos, E)])[-1]
    else: last = [M.add(p) for p in mir(wing_ring(E))]
    return root, last


WING_BELLY = True              # close the underside between the root rings (low wing under the fuselage)
ROOT_COLLAR = True             # Kuoyi 2026-12-11 (B-24 wing floated over the fuselage, others had slits at the root):
                               # every root-ring point outside the fuselage gets a horizontal collar face in to the
                               # fuselage skin (or to the centre plane above the top / below the belly)


def fus_x(s, z):
    """fuselage half width (ft) at station s, height z (the FUS superellipse ring as drawn)"""
    S = [f[0] for f in FUS]
    if s <= S[0] or s >= S[-1]: return 0.0
    w, zt, zb, nu, nl = (float(np.interp(s, S, [f[k] for f in FUS])) for k in (1, 2, 3, 4, 5))
    zc = ring_c(s, zt, zb)
    t, n = ((z - zc) / max(zt - zc, 1e-6), nu) if z >= zc else ((zc - z) / max(zc - zb, 1e-6), nl)
    if t >= 1: return 0.0
    # the K_FUS polygon is inside the curve: use the chord-reduced width (cos(pi / K))
    return w * (1 - t ** n) ** (1 / n) * np.cos(np.pi / max(K_FUS, 4))


def root_collar(M, ids, sx, inset=0.12):
    V = [np.array(M.V[i], float) for i in ids]
    Q = []
    for k, p in enumerate(V):
        s_, z_, x_ = S0 - p[1] / U, p[2] / U, abs(p[0]) / U
        fx = max(0.0, fus_x(s_, z_) - inset)
        if x_ - fx < 0.06: Q.append(None); continue
        w = fus_w(s_)
        if k in (0, 5, 6, 7, 8, 9) and x_ < w * 0.98:
            zs = fus_surface(s_, x_ / w)[0]
            if z_ > zs:                                   # above the skin: vertical skirt down to it (high wing)
                Q.append((p[0], p[1], (zs - inset) * U)); continue
        Q.append((sx * fx * U, p[1], p[2]))                # horizontal in to the skin / the centre plane
    c = np.mean(V, axis=0)
    n_ = len(ids); skip = set()
    if WING_BELLY: skip = {(5, 6), (6, 7), (7, 8), (8, 9), (9, 0)}
    for i in range(n_):
        j = (i + 1) % n_
        if (i, j) in skip or (Q[i] is None and Q[j] is None): continue
        f = [ids[i], ids[j]]
        f += [M.add(Q[j])] if Q[j] is not None else []
        f += [M.add(Q[i])] if Q[i] is not None else []
        if len(set(f)) < 3: continue
        P_ = np.array([M.V[k] for k in f], float)
        nrm = np.cross(P_[1] - P_[0], P_[-1] - P_[0]); L = np.linalg.norm(nrm)
        if L < 1e-6: continue
        nrm /= L; m = P_.mean(axis=0)
        if nrm[1] * (m[1] - c[1]) + nrm[2] * (m[2] - c[2]) < 0: f, nrm = f[::-1], -nrm
        M.F.append((f, 'BODY', False, tuple(nrm)))


def ail_group(sx, name, h0, h1):
    bay, walls = AIL_POS[sx]
    e = np.array(h1, float) - np.array(h0, float); e[2] = 0
    n = np.cross(e, (0.0, 0.0, 1.0)); n /= np.linalg.norm(n)
    if n[1] < 0: n = -n
    core.GROUPS.append(('AIL' + name, bay, name, tuple(n), float(np.dot(n, h0))))
    core.GROUP_PRE['AIL' + name] = walls


def aileron_mesh(sx):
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
    M.F.append((list(ids[-1]), 'BODY', False, (sx, 0, 0)))
    h0 = (np.array(rings[0][0]) + np.array(rings[0][2])) / 2; h1 = (np.array(rings[-1][0]) + np.array(rings[-1][2])) / 2
    d = (h1 - h0) * sx
    hdg = np.arctan2(-d[1], d[0])
    ail_group(sx, 'AILR' if sx > 0 else 'AILL', h0, h1)
    return M, (h0 + h1) / 2, hdg


def flap_mesh(sx, kb=0):
    """trailing-edge flap: the AIL_F..TE wedge between FLAP x0 and x1 (0.07 ft end gaps), hinge = lower hinge point"""
    E = AIL_X[0] if AIL_X[1] > AIL_X[0] else ([x for x in [w[0] for w in WING] if not FOLD or x < FOLD['x'] - 0.05] + ([FOLD['x']] if FOLD else []))[-1]
    M = Mesh(); fx0, fx1 = flap_bays(E)[kb]
    # Kuoyi 2026-12-17 (F86F_9 bent + cracked): the flap ends ON the stations x0 / x1, no inset, so its rest pose is
    # exactly the wing it was cut from; the wing's aileron-root wall triangle at AIL_X[0] stays (it closed that gap)
    xs = [fx0] + [w[0] for w in WING if fx0 < w[0] < fx1] + [fx1]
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
    M.F.append((list(ids[-1]), 'BODY', False, (sx, 0, 0)))
    h0, h1 = np.array(rings[0][2]), np.array(rings[-1][2])           # lower surface hinge line
    d = (h1 - h0) * sx
    hdg = np.arctan2(-d[1], d[0])
    nm = ('FLPR' if sx > 0 else 'FLPL') + ('%d' % kb if kb else '')
    bay, walls = FLAP_POS[sx][kb]
    e = h1 - h0; e[2] = 0
    n = np.cross(e, (0.0, 0.0, 1.0)); n /= np.linalg.norm(n)
    if n[1] < 0: n = -n
    core.GROUPS.append(('FLP' + nm, bay, nm, tuple(n), float(np.dot(n, (h0 + h1) / 2))))
    core.GROUP_PRE['FLP' + nm] = walls
    return M, (h0 + h1) / 2, hdg


def make_flap_emit(name, sx, piv, hdg):
    """C4 pitch = FLAP deg while the drawn aircraft's flap var (_PLrightFlap / _PLleftFlap) != 0, else 0"""
    deg = int(round(FLAP.get('deg', 40) * 65536 / 360))
    rot = (int(round(hdg * 65536 / (2 * np.pi))), 0, 0)
    var = 'RFLAP' if sx > 0 else 'LFLAP'
    def emit(a):
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            c4_at = P0 + 2 + nb + 11
            body = bytes(KSA.asm(f"""
                pushfd
                pushad
                call nxt
            nxt:
                pop ebx
                xor eax, eax
                cmp word ptr [{PH2:#x}], 0
                je w
                mov eax, {deg}
            w:
                mov word ptr [ebx + {c4_at + 0x0A - nxt_at}], ax
                popad
                popfd
            """, 0)[0])
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('flap x86 size did not settle')
        ph = struct.pack('<I', PH2); assert body.count(ph) == 1
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        a.abs.append((st + body.find(ph), var, 0))
        L = a.new('FL'); a.f0_resume(L, 'RESUME'); a.label(L)
        assert a.here() == c4_at
        a.c4((piv[0], piv[2], piv[1]), rot, 'part_' + name)
    return emit


# =============================================================================== tail (rule 2)
def clip2(poly, k, val, keep_le):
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


def root_mid(poly2, xr):
    r = [p for p in poly2 if abs(p[1] - xr) < 1e-6]
    if not r: return centroid(poly2)
    return (float(np.mean([p[0] for p in r])), xr)


def fin_parts(fn):
    fx = clip2(fn['out'], 0, fn['hinge'], True)
    rd = clip2(fn['out'], 0, fn['hinge'], False)
    if fn.get('rz0') is not None: rd = clip2(rd, 1, fn['rz0'], False)
    if fn.get('rz1') is not None: rd = clip2(rd, 1, fn['rz1'], True)
    # cap rule (M33_6): rudder top 1 unit under the fin outline -> RUDDER_INSET (Kuoyi 2026-12-12: 0, flush; the
    # static-at-rest draw has no C4 jitter, and his 25 tuned planes all raised the rudder top back up)
    ztop = max(z for s_, z in rd)
    rd = [(s_, z - RUDDER_INSET / U if z > ztop - 0.6 else z) for s_, z in rd]
    return fx, rd


FIN_SINK = 0.5                 # Kuoyi 2026-12-14 (DC3 gap): a centre-line fin's front tip goes this many ft UNDER the
                               # fuselage skin (FA rounds vertices to whole units -> a tip on the skin shows a slit)


def top_z(M, x, f):
    """highest mesh surface z (SH units) over plan point (x, f) (SH units), None if no face covers it."""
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
    return max(zs) if zs else None


def fin_sink(M):
    """pull the front tip of every centre-line fin (x 0) FIN_SINK ft below the fuselage skin under it (twin end-plate
    fins pass through the tailplane and are left alone)."""
    if not FIN_SINK: return
    for k, fn in enumerate(FINS):
        if fdx(fn.get('x', 0.0)) > 0.01: continue          # twin fuselages: the fin on each fuselage (F-82)
        xf = fn.get('x', 0.0) * U + 0.05 * U
        out = list(fn['out']); i = min(range(len(out)), key=lambda j: out[j][0]); s, z = out[i]
        t = top_z(M, xf, (S0 - s) * U)
        if t is None: continue
        zt = t / U - FIN_SINK
        if z > zt:
            out[i] = (s, round(zt, 2)); fn['out'] = out
            print('fin %d front tip s %.1f z %.2f -> %.2f (skin %.2f)' % (k, s, z, zt, t / U))
        # the root edge (tip -> lower neighbour) must stay under the skin too: add a sunk point where it comes out
        for _ in range(3):
            out = list(fn['out']); n = len(out); i = min(range(n), key=lambda j: out[j][0])
            j = min((i - 1, i + 1), key=lambda q: out[q % n][1]); a, b = out[i], out[j % n]
            best = None
            for q in range(1, 20):
                u = q / 20; s_ = a[0] + u * (b[0] - a[0]); z_ = a[1] + u * (b[1] - a[1])
                if s_ >= fn['hinge'] - 0.2: break
                t = top_z(M, xf, (S0 - s_) * U)
                if t is None: continue
                g = z_ - t / U
                if g > -0.25 and (best is None or g > best[0]): best = (g, s_, t / U)
            if best is None: break
            ins = (round(best[1], 2), round(best[2] - FIN_SINK, 2))
            if j == i + 1: out.insert(i + 1, ins)
            elif j == i - 1 and i > 0: out.insert(i, ins)
            else: out.append(ins)             # tip is out[0], root edge closes from out[-1]
            fn['out'] = out
            print('fin %d root edge out of the skin by %.2f at s %.1f -> point %s' % (k, best[0], best[1], ins))


def tp_z(x):
    """tailplane height at half span |x| (TP dih = dihedral deg from x0 outward, Kuoyi 2026-12-16 F86F)"""
    d = TP.get('dih', 0.0)
    return TP['z'] + (max(0.0, abs(x) - TP.get('x0', 0.3)) * np.tan(np.radians(d)) if d else 0.0)


def tail(M):
    for fn in FINS:
        fx, rd = fin_parts(fn)
        c = centroid(fx); x = fn.get('x', 0.0)
        G.fan_plate(M, [P(s_, x, z) for s_, z in fx], P(c[0], x, c[1]), (1, 0, 0))
        if fn.get('fixed_rest'):                     # parts of the outline outside the rudder span (above / below)
            for part in fn['fixed_rest']:
                c = centroid(part); G.fan_plate(M, [P(s_, x, z) for s_, z in part], P(c[0], x, c[1]), (1, 0, 0))
    if TP:
        xr = TP.get('xr', 0.0)
        for sx in (1, -1):
            if TP.get('allmove'):                    # all-moving tailplane (F-86E/F, Kuoyi 2026-12-16): only the stub
                stub = clip2(TP['out'], 1, TP.get('x0', 0.3), True)     # inside |x| < x0 stays on the body
                if len(stub) >= 3:
                    cc = centroid(stub); G.fan_plate(M, [P(s_, sx * x, tp_z(x)) for s_, x in stub], P(cc[0], sx * cc[1], tp_z(cc[1])), (0, 0, 1))
                continue
            tp = clip2(TP['out'], 0, TP['hinge'], True); c = root_mid(tp, xr)
            if TP.get('lens', True):
                G.fan_lens(M, [P(s_, sx * x, TP['z']) for s_, x in tp], P(c[0], sx * c[1], TP['z']), (0, 0, 1), t=1.0,
                           root_x=sx * xr * U if xr else 0.0)
            else:
                cc = centroid(tp); G.fan_plate(M, [P(s_, sx * x, tp_z(x)) for s_, x in tp], P(cc[0], sx * cc[1], tp_z(cc[1])), (0, 0, 1))


def box_loft(M, sec, cap_front=True, cap_back=True, col='BODY'):
    rings = [[P(s, x0, z1), P(s, x1, z1), P(s, x1, z0), P(s, x0, z0)] for s, x0, x1, z0, z1 in sec]
    ids = [[M.add(p) for p in r] for r in rings]
    for a, b in zip(ids, ids[1:]):
        for k in range(4):
            f = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            n = [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)][k]
            M.F.append((f, col, False, n))
    if cap_front: M.F.append((ids[0][::-1], col, False, (0, 1, 0)))
    if cap_back: M.F.append((ids[-1], col, False, (0, -1, 0)))


def mast(M, s0, s1, z0, z1, lean=0.3, col=159):
    geo.plate(M, [P(s0, 0, z0), P(s1, 0, z0), P(s1 + lean, 0, z1), P(s0 + lean + 0.2, 0, z1)], (1, 0, 0), col, col)


# =============================================================================== gear
TYRE, STRUT = 159, 151
HUBS = {'M': (192, 0, 32), 'T': (224, 0, 32)}


def tyre_band(M, cx, cy, cz, kind):
    r = WHEELS_FT[kind][0] * U
    R = r / np.cos(np.pi / core.NG)
    hwu = core.WHEELS[kind][1]
    geo.prism(M, geo.ngon(R, core.NG, cy, cz, np.pi / core.NG), 0, cx - hwu, cx + hwu, TYRE)
    del M.F[-2:]


def leg_mesh(pivot, axle, sx, door=True, stub=0.0, r_up=1.0, r_lo=0.75, kind='M', band=True):
    """leg in the hinge frame from the pivot (s, x, z) to the axle (s, x, z); wheel at the axle (+ stub outboard)."""
    M = Mesh()
    ps, px, pz = pivot; as_, ax, az = axle
    d = np.array([sx * (ax - px), (ps - as_), az - pz]) * U
    geo.strut(M, (0, 0, 0), tuple(d * 0.55), r_up, STRUT)
    geo.strut(M, tuple(d * 0.5), tuple(d), r_lo, 150)
    wc = d + np.array([sx * stub * U, 0, 0])
    if stub: geo.strut(M, tuple(d), tuple(wc), 0.5, 150, n=4)
    if door:
        o = np.array([sx * 0.55, 0, 0]) * U
        n = np.cross(d, [0, 1.0, 0]); n /= (np.linalg.norm(n) or 1)
        hw = WHEELS_FT[kind][0] * 0.55 * U
        q = [o + d * 0.05 + [0, hw, 0], o + d * 0.05 - [0, hw, 0], o + d * 0.62 - [0, hw, 0], o + d * 0.62 + [0, hw, 0]]
        geo.plate(M, [tuple(p) for p in q], tuple(n * sx), DOOR_COL, DOOR_COL)
    if band: tyre_band(M, wc[0], wc[1], wc[2], kind)
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    return M, [(wc[0], wc[1], wc[2], kind)]


DOOR_COL = 151


HOOK = None                    # carrier arrestor hook: dict(s=hinge ft, z=hinge z ft or None = fuselage bottom,
                               # len=ft, deg=down angle) -> part drawn only while the hook is lowered (H key)


def hook_cond(a, then_fn):
    """if the drawn aircraft's hook is down (obj+0x16F word bit 0x400 = FA player flags 0x50CFEF hook bit, the same
    word as gear 0x40 / brake 0x80 / flaps 0x100): then_fn bytecode.  F51 container has no _PLhook import."""
    L_then, L_else, L_end = a.new(), a.new(), a.new()
    a.emit(b'\xF0\x00')
    a.emit(core._x86("""
        push ecx
        movzx ecx, word ptr [0x580bec]
        mov ecx, dword ptr [ecx*4 + 0x553848]
        test word ptr [ecx + 0x16F], 0x400
        pop ecx
    """))
    a.emit(b'\x0F\x84'); a.rel32_to(L_else)                       # je else (pop keeps the flags)
    a.f0_resume(L_then, 'RESUME')
    a.label(L_then); then_fn()
    a.emit(b'\xF0\x00'); a.label(L_else); a.f0_resume(L_end, 'RESUME')
    a.label(L_end)


def hook_gear(hk):
    """Kuoyi 2026-12-11 (carrier types): lowered tail hook = shank + hook tip, hinged under the rear fuselage."""
    s_ = hk['s']; L = hk.get('len', 0.13 * LENGTH) * U; a_ = np.radians(hk.get('deg', 30))
    z_ = hk.get('z')
    if z_ is None: z_ = np.interp(s_, [f[0] for f in FUS], [f[3] for f in FUS]) + 0.1
    M = Mesh()
    tip = np.array([0.0, -L * np.cos(a_), -L * np.sin(a_)])          # aft and down (y = fwd)
    # Kuoyi 2026-12-12: thin red F35C-style hook (f35/f35_hook.py), not the 2-unit grey box.  Kuoyi 2026-12-13
    # (A5M4 in game: "the hook became two lines"): the crossed open plates drew only edges, so the hook is now a
    # closed solid blade prism, 1 unit wide (x 0..1): side shape 1 deep at the hinge, hook point 2 fwd / 2 down of
    # the tip; every face outward, solid red 161
    t = np.round(tip)
    A = [(0, 0), (t[1], t[2]), (t[1] + 2, t[2] - 2), (0, -1)]
    V = [(0.0, float(f), float(u)) for f, u in A] + [(1.0, float(f), float(u)) for f, u in A]
    ids = [M.add(v) for v in V]; cen = np.mean(np.array(V), 0)
    for q in [[0, 1, 2, 3], [4, 5, 6, 7]] + [[k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4] for k in range(4)]:
        P_ = [np.array(V[i]) for i in q]; n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
        if np.dot(n, np.mean(P_, 0) - cen) < 0: q = q[::-1]; n = -n
        M.F.append(([ids[i] for i in q], HOOK_COL, False, tuple(n / np.linalg.norm(n))))
    g = core.Gear('HK', M, P(s_, 0, z_), var='GEARDOWN', anim=False)
    g.wheels = []
    pos = g.pos
    g.emit_fn = lambda a, pos=pos: hook_cond(a, lambda: a.c4((pos[0], pos[2], pos[1]), (0, 0, 0), 'part_HK'))
    # Kuoyi 2026-12-14 (B5N: far wing / fuselage drawn over the canopy since the hook went in, v8): the hook's box in
    # the main tree made cycles with the fuselage faces and the split fallback misordered the cockpit.  Draw it outside
    # the tree like the tail wheel: before the model seen from above, after it seen from below.
    g.first_if_up = 1
    return g


def skid_gear(sk):
    """skid=dict(pivot=(s, z), line=[(s, z)...] skid bottom from nose curl aft, hw=ft half width, t=ft thickness,
    struts=[(s_body, x, z_body, s_skid)], shift=3, col).  One centre gear part pivoting at `pivot`: it swings its
    aft end up into the belly (pitch, like fold='aft'), shift 3 = 22.5 deg of travel, then is hidden while up."""
    M = Mesh(); ps, pz = sk['pivot']; hw = sk.get('hw', 0.35) * U; t = sk.get('t', 0.12) * U
    col = sk.get('col', 151)
    Q = lambda s_, z_: np.array([0.0, (ps - s_) * U, (z_ - pz) * U])
    line = [Q(*p) for p in sk['line']]
    for a, b in zip(line, line[1:]):                     # each straight piece = a box (convex faces)
        d = b - a; n = np.array([0.0, -d[2], d[1]]); n /= np.linalg.norm(n)
        if n[2] < 0: n = -n
        prof = [(a[1], a[2]), (b[1], b[2]), (b[1] + n[1] * t, b[2] + n[2] * t), (a[1] + n[1] * t, a[2] + n[2] * t)]
        geo.prism(M, prof, 0, -hw, hw, col)
        for sx in (-1, 1):                               # side lips of the tray
            geo.plate(M, [(sx * hw, a[1], a[2] + t), (sx * hw, b[1], b[2] + t), (sx * hw, b[1], b[2] + t + 0.5),
                          (sx * hw, a[1], a[2] + t + 0.5)], (sx, 0, 0), col, 150)
    for sb, x, zb, ss in sk['struts']:
        zs = np.interp(ss, [p[0] for p in sk['line']], [p[1] for p in sk['line']])
        for sx in ((1, -1) if x else (1,)):
            geo.strut(M, tuple(Q(sb, zb) + [sx * x * U, 0, 0]), tuple(Q(ss, zs) + [sx * x * U, 0, t]), 0.6, STRUT)
    M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
    g = core.Gear('SK', M, P(ps, 0, pz), field=0x0A, neg=True, shift=sk.get('shift', 3))
    g.wheels = []
    return g


FIXED = []                        # (mesh, pos) merged into the body (fixed gear)


def merge_fixed(M):
    for G_, pos in FIXED:
        ids = [M.add(tuple(np.array(v, float) + np.array(pos, float))) for v in G_.V]
        for f in G_.F:
            M.F.append(([ids[i] for i in f[0]],) + tuple(f[1:]))
    FIXED.clear()


def make_gears():
    """GEAR = dict(main=[dict(pivot=(s,x,z), axle=(s,x,z), fold='in'|'out'|'aft'|'fwd', shift=2, stub=0)] (right side;
    mirrored unless 'centre'), tail=dict(pivot=(s,z), len=ft, fixed=bool) or nose=dict(pivot, axle, fold='aft'),
    fixed=True: no main gear parts (spats in EXTRA, wheels drawn there)."""
    out = []
    for k, mg in enumerate(GEAR.get('main', [])):
        sides = (1,) if mg.get('centre') else (1, -1)
        for sx in sides:
            piv = (mg['pivot'][0], sx * mg['pivot'][1], mg['pivot'][2])
            axl = (mg['axle'][0], sx * mg['axle'][1], mg['axle'][2])
            M, wh = leg_mesh(mg['pivot'], mg['axle'], sx, door=mg.get('door', True), stub=mg.get('stub', 0.0),
                             kind=mg.get('kind', 'M'), band=True)
            fold = mg.get('fold', 'in')
            if fold in ('in', 'out'):
                field = 0x0C; neg = (sx < 0) if fold == 'out' else (sx > 0)
            else:
                field = 0x0A; neg = fold == 'aft'
            g = core.Gear('M%d%s' % (k, 'R' if sx > 0 else 'L'), M, P(*piv[:1], piv[1], piv[2]), field=field, neg=neg,
                          shift=mg.get('shift', 2 if field == 0x0C else 1))
            g.wheels = wh; out.append(g)
    tg = GEAR.get('tail')
    if tg:
        M = Mesh(); L = tg['len'] * U; r = WHEELS_FT['T'][0]
        geo.strut(M, (0, 0.3 * U, 0), (0, 0, -L), 0.7, STRUT)
        if tg.get('fixed'):
            hwu = core.WHEELS['T'][1]
            geo.prism(M, geo.ngon(r / np.cos(np.pi / core.NG), core.NG, 0, -L, np.pi / core.NG), 0, -hwu, hwu, TYRE)
        else: tyre_band(M, 0, 0, -L, 'T')
        M.F = [(f[0], f[1], False, *f[3:]) for f in M.F]
        for ti, xo in enumerate((FUS_X, -FUS_X) if FUS_X else (0.0,)):   # twin fuselages: one per fuselage
            if tg.get('fixed'):                      # fixed tail wheel (Ju 87, Val, Kate): part of the body, always drawn
                FIXED.append((M if ti == 0 else copy.deepcopy(M), P(tg['pivot'][0], xo, tg['pivot'][1])))
            else:
                g = core.Gear('T' if ti == 0 else 'T%d' % ti, M if ti == 0 else copy.deepcopy(M), P(tg['pivot'][0], xo, tg['pivot'][1]), var='GEARDOWN', anim=False)
                g.wheels = [(0, 0, -L, 'T')]; g.first_if_up = 1
                out.append(g)
    if HOOK: out.append(hook_gear(HOOK))
    sk = GEAR.get('skid')
    if sk:                                       # Me 163 retractable landing skid (Kuoyi 2026-12-11): no wheels
        out.append(skid_gear(sk))
    ng = GEAR.get('nose')
    if ng:
        M, wh = leg_mesh(ng['pivot'], ng['axle'], 1, door=False, kind='T')
        fold = ng.get('fold', 'aft')
        g = core.Gear('N', M, P(ng['pivot'][0], 0, ng['pivot'][2]), field=0x0A, neg=(fold == 'aft'), shift=1)
        g.wheels = wh; out.append(g)
    return out


# =============================================================================== cockpit (F51 donor, Kuoyi rule)
F51_ROWS = [(16, 81), (150, 226)]          # source rows copied under our texture (dst rows set in layout())
PILOT_KEEP, PILOT_DROP = (0x1650, 0x17B4), (0x18A9, 0x18CA)
# Kuoyi 2026-12-16 (F-86): Korean War jets use the MiG-17 canopy (stock M17.SH), not the Mustang's.  CK donor='M17':
# m17_cockpit.json = M17.SH lod-0 colour-0 textured faces in the canopy box (glass/frames u >= 160, pilot + panel
# u < 136), M17 units (x, fwd, up); its windscreen base front (fwd 32, up 6) -> CK s0 / z0 (ft), scales kx ky kz
# (mesh units per M17 unit).  _M17.PIC rectangles (u0, v0, u1, v1) are packed into 122 rows (dst du, dv).
M17_BLOCKS = [((0, 33, 135, 97), (0, 0)), ((0, 122, 72, 149), (0, 66)), ((169, 134, 214, 246), (140, 0)),
              ((194, 261, 232, 382), (190, 0))]
M17_ROWS = 122
# Kuoyi 2026-12-21 (YF-23 rebuild, "座艙拿 F22的座艙來用"): CK donor='F22' = the F-22's own canopy (SH/F22.SH lod-0
# colour-0 textured faces in its canopy box, flags 0x36c glass / 0x34c pilot billboard / 0x344 tub; f22_cockpit.json,
# F22 units (x, fwd, up), windscreen base front fwd 82 up 6) + _F22.PIC rows 46..119 (frames, pilot, tub).
BLOCK_DONORS = {
    'M17': dict(json='m17_cockpit.json', pic='_M17.PIC', blocks=M17_BLOCKS, rows=M17_ROWS, ref=(32, 6), sill=6,
                glass=lambda f: min(u for u, v in f['uv']) >= 160, recolour=True),
    'F22': dict(json='f22_cockpit.json', pic='_F22.PIC', blocks=[((0, 46, 255, 119), (0, 0))], rows=74, ref=(82, 6),
                sill=8, glass=lambda f: f['glass'], recolour=False),
}


def donor():
    return (CK or {}).get('donor', 'F51')


def bdonor(): return BLOCK_DONORS.get(donor())


def donor_rows():
    return bdonor()['rows'] if bdonor() else sum(b - a + 1 for a, b in F51_ROWS)


def m17_cockpit_faces(M):
    D = bdonor()
    F = json.load(open(os.path.join(HERE, D['json'])))
    ref_y, ref_z = D['ref']
    key, recs = {}, []
    rk = CK.get('rail_k')                       # Kuoyi 2026-12-16 F86F: side glass under the M17 frame rail (up 6..8)
    def mp(p, glass=False):                     # showed the dark cockpit as a slit above the sill -> squeeze it by rk
        x, y, z = p
        dz = (z - ref_z) * CK['kz']
        if glass and rk is not None:
            ru = CK.get('rail_up', 8)               # glass below M17 up ru squeezed by rk, the rest keeps the top at up 10
            dz = (z - 6) * CK['kz'] * rk if z <= ru else (ru - 6) * CK['kz'] * rk + (z - ru) * CK['kz'] * (4 - (ru - 6) * rk) / (10 - ru)
        return (x * CK['kx'], (S0 - CK['s0']) * U + (y - ref_y) * CK['ky'], CK['z0'] * U + dz)
    for f in F:
        glass = D['glass'](f)
        ids = []
        for p in f['pts']:
            q = mp(p, glass)
            if glass and p[2] <= D['sill']:        # sill / windscreen base -> on the fuselage skin
                s_ = S0 - q[1] / U
                fz, w = fus_surface(s_, 0.0)
                ax = min(abs(q[0]) / U, CK['snap'] * w)
                z, _ = fus_surface(s_, ax / max(w, 0.1))
                q = (np.sign(p[0]) * ax * U if p[0] else 0.0, q[1], z * U - 0.3)
            elif not glass:
                q = (q[0], q[1], q[2] + CK.get('pz', 0.0) * U)
                if CK.get('floor_skin'):            # Kuoyi 2026-12-16 F86F: the cockpit (drawn after the body) showed
                    s_ = S0 - q[1] / U               # through the fuselage side as a dark slit under the canopy:
                    fz, w = fus_surface(s_, 0.0)     # interior points no lower than the skin under them
                    z, _ = fus_surface(s_, min(0.95, abs(q[0]) / U / max(w, 0.1)))
                    q = (q[0], q[1], max(q[2], z * U))
            q = tuple(int(round(c)) for c in q)
            k = (glass,) + q
            if k not in key: key[k] = M.add(q)
            ids.append(key[k])
        uv = [m17_uv(u, v) for u, v in f['uv']]
        keep = [k for k in range(len(ids)) if ids[k] != ids[k - 1]]
        ids, uv = [ids[k] for k in keep], [uv[k] for k in keep]
        if len(set(ids)) < 3: continue
        recs.append(dict(ids=ids, uv=uv, fl=f['fl'], col=f['col'], glass=glass, pilot=not glass))
    return recs


def m17_uv(u, v):
    for (u0, v0, u1, v1), (du, dv) in bdonor()['blocks']:
        if u0 <= u <= u1 and v0 <= v <= v1: return (u - u0 + du, v - v0 + dv + LAY['ck'])
    raise ValueError(('donor uv outside the copied blocks', u, v))


def m17_pic(img):
    """copy the MiG-17 cockpit rectangles; canopy frame texels (green / brown camouflage) -> body colour ramp"""
    D = bdonor()
    m17 = readpic(os.path.join(REPO, 'PIC', D['pic']))
    col = frame_colour() if D['recolour'] else None
    pal = np.frombuffer(open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768], np.uint8).reshape(256, 3).astype(float)
    if pal.max() < 64: pal *= 4
    for (u0, v0, u1, v1), (du, dv) in D['blocks']:
        blk = m17[v0:v1 + 1, u0:u1 + 1].copy()
        if u0 >= 160 and col is not None:          # glass blocks: frames to the body colour, glass / glints stay
            for c in np.unique(blk):
                if c == 255: continue
                r, g, b = pal[c]
                if b < max(r, g) - 8:                # greens / browns = frame paint (blue-white glass glints kept)
                    lum = (r + g + b) / 3
                    blk[blk == c] = col if lum > 90 else darker(col, 1) if lum > 50 else darker(col, 2)
        img[LAY['ck'] + dv:LAY['ck'] + dv + blk.shape[0], du:du + blk.shape[1]] = blk


def ck_map(p, ky=None):
    """F51 cockpit units -> mesh units: scale kx / ky / kz (mesh units per F51 unit), F51 fwd 14 -> s0 (ft),
    F51 up 1 (its deck) -> z0 (ft)"""
    x, y, z = p
    return (x * CK['kx'], (S0 - CK['s0']) * U + (y - 14) * (ky or CK['ky']), CK['z0'] * U + (z - 1) * CK['kz'])


def fus_surface(s, frac):
    S = [f[0] for f in FUS]
    w, zt, zb, nu = (float(np.interp(s, S, [f[k] for f in FUS])) for k in (1, 2, 3, 4))
    zc = ring_c(s, zt, zb)
    return zc + (zt - zc) * max(0.0, 1 - frac ** nu) ** (1 / nu), w


def cockpit_faces(M):
    """CK canopy + pilots; twin fuselages (FUS_X, F-82): built once on the centre line and copied to each fuselage
    (rec['side'] = +1 / -1 -> one cockpit object per fuselage in CockpitOrder)"""
    if not FUS_X or not CK: return _cockpit_faces_one(M)
    Mt = Mesh(); recs = _cockpit_faces_one(Mt)
    if recs is None: return None
    out = []
    for sd in (1, -1):
        xo = sd * FUS_X * U; mp = {}
        for r in recs:
            q = dict(r); ids = []
            for i in r['ids']:
                if i not in mp:
                    v = Mt.V[i]; mp[i] = M.add((int(round(v[0] + xo)), v[1], v[2]))
                ids.append(mp[i])
            q['ids'] = ids; q['side'] = sd; out.append(q)
    return out


def _cockpit_faces_one(M):
    # CK = None: no transparent canopy / pilots (Kuoyi 2026-12-15 DC-3: big airliners and bombers show the cockpit as
    # painted windows in the nose skin, like his B-17; a bolted-on canopy looks wrong there)
    if not CK: return None
    if bdonor(): return m17_cockpit_faces(M)
    F = json.load(open(os.path.join(HERE, 'f51_cockpit.json')))
    key, recs = {}, []
    ky_g = CK.get('kyg') or CK['ky']
    pil = [f for f in F if f['o'] in PILOT_KEEP]
    # F51 is a two-seater: its top frame rails (glass z >= 6, x +-3) read as a wide canopy; single seaters pull them
    # toward the centre line (Kuoyi 2026-12-11), side-by-side crews keep them
    solo = all(not isinstance(d, (tuple, list)) or d[1] == 0 for d in CK['pilots'])
    rail = CK.get('rail', 0.55 if solo else 1.0)
    for f in F:
        if f['o'] in PILOT_DROP or f['o'] in PILOT_KEEP: continue
        glass = f['col'] == 0
        # open cockpit (M.33 / R3C method, Kuoyi 2026-12-11 A5M4): no hood, only the windscreen (F51 glass fwd >= 8)
        if glass and CK.get('open') and min(p[1] for p in f['pts']) < 8: continue
        ids = []
        for p in f['pts']:
            if glass and p[2] >= 6: p = (p[0] * rail, p[1], p[2])
            # Kuoyi 2026-12-22 (EX300 hand edit): the F51 glass shoulder points (up 5, |x| 4-5) read as a boxy bubble
            # on small single seaters; CK shoulder=k pulls them toward the centre line like the up-6 rails
            if glass and p[2] == 5 and abs(p[0]) >= 4 and CK.get('shoulder'): p = (p[0] * CK['shoulder'], p[1], p[2])
            q = ck_map(p, ky_g if glass else CK['ky'])
            if p[1] >= 13 and p[0] == 0 and p[2] >= 3 and CK.get('ws_tip', True):   # glass AND the coaming faces
                # Kuoyi STANDING RULE 2026-12-22 (EX300 "座艙罩最前端總是有拉高"): F51's windscreen apex (0, 14, 4) sits
                # 3 F51 units above its side corners (P-51 nose deck rises there).  Mapped as is it stands above our
                # fuselage top -> a forward-pointing triangle at the canopy front.  It goes ON the fuselage top centre
                # (no -0.3 sink): the higher of its own station and 0.5 ft ahead, i.e. flush with the nose top line.
                s_ = S0 - q[1] / U
                q = (0.0, q[1], max(fus_surface(s_, 0.0)[0], fus_surface(s_ - 0.5, 0.0)[0]) * U)
            elif glass and p[2] <= 1:
                s_ = S0 - q[1] / U
                z, w = fus_surface(s_, CK['snap'])
                q = (np.sign(p[0]) * CK['snap'] * w * U if p[0] else 0.0, q[1], z * U - 0.3)
            elif glass and CK.get('rear', -4) is not None and p[1] <= CK.get('rear', -4):
                # canopy rear: F51's glass ends in mid air above its raised spine; most WWII bodies have no such lip,
                # so the rear verts sit on the fuselage surface (closed, sloping rear glass; Kuoyi 2026-12-11)
                s_ = S0 - q[1] / U
                fz, w = fus_surface(s_, 0.0)
                ax = min(abs(q[0]) / U, CK['snap'] * w) if p[2] > 2 else CK['snap'] * w
                z, _ = fus_surface(s_, ax / max(w, 0.1))
                q = (np.sign(p[0]) * ax * U if p[0] else 0.0, q[1], z * U - 0.3)
            elif glass and p[1] >= 13 and p[2] <= 2:
                s_ = S0 - q[1] / U
                x = np.sign(p[0]) * CK['ws'] * U
                z, w = fus_surface(s_, min(0.95, CK['ws'] / max(fus_w(s_), 0.1)))
                q = (x, q[1], z * U - 0.3)
            q = tuple(int(round(c)) for c in q)
            k = (glass,) + q
            if k not in key: key[k] = M.add(q)
            ids.append(key[k])
        uv = [ck_uv(u, v) for u, v in f['uv']]
        keep = [k for k in range(len(ids)) if ids[k] != ids[k - 1]]
        ids, uv = [ids[k] for k in keep], [uv[k] for k in keep]
        if len(set(ids)) < 3: continue
        recs.append(dict(ids=ids, uv=uv, fl=f['fl'], col=f['col'], glass=glass, pilot=False))
    back = set(CK.get('back', ()))             # crew indices facing aft (rear gunners, Kuoyi 2026-12-11)
    yc = ck_map((0, 2, 0), CK['ky'])[1]         # F51 pilot sprite centre (fwd 2)
    for ci, ds in enumerate(CK['pilots']):      # one pilot per crew seat (ft aft of the first seat, or (aft, x) side by side)
        ds, dx = ds if isinstance(ds, (tuple, list)) else (ds, 0.0)
        for f in pil:
            ids = []
            for p in f['pts']:
                q = ck_map(p, CK['ky'])
                if ci in back: q = (q[0], 2 * yc - q[1], q[2])
                q = (dx * U, q[1] - ds * U, q[2] + CK.get('pz', 0.0) * U)
                q = tuple(int(round(c)) for c in q)
                k = ('p', ds, dx) + q
                if k not in key: key[k] = M.add(q)
                ids.append(key[k])
            uv = [ck_uv(u, v) for u, v in f['uv']]
            if len(set(ids)) < 3: continue
            recs.append(dict(ids=ids, uv=uv, fl=f['fl'], col=f['col'], glass=False, pilot=True))
    recs += canopy_frames(M, recs)
    return recs


def canopy_frames(M, recs):
    """WWII canopies are framed (Kuoyi 2026-12-11): one opaque hoop over the glass between each pair of tandem crew
    seats (CK frames = True for every multi-crew tandem cockpit, or a list of extra hoop positions in ft aft of seat 0).
    The hoop = glass cross-section sliced at that station, 1 unit wide, two-sided, drawn after the glass."""
    fr = CK.get('frames')
    if not fr: return []
    seats = sorted({(d[0] if isinstance(d, (tuple, list)) else d) for d in CK['pilots']})
    pos = [(a + b) / 2 for a, b in zip(seats, seats[1:])] + (list(fr) if isinstance(fr, (list, tuple)) else [])
    y0 = ck_map((0, 2, 0), CK['ky'])[1]
    V = M.V
    polys = [[np.array(V[i], float) for i in r['ids']] for r in recs if r['glass']]
    out = []
    for d in pos:
        yh = y0 - d * U
        pts = []
        for P in polys:
            for a, b in zip(P, P[1:] + P[:1]):
                if (a[1] - yh) * (b[1] - yh) < 0 or a[1] == yh:
                    t = 0.0 if a[1] == yh else (yh - a[1]) / (b[1] - a[1])
                    pts.append(a + (b - a) * t)
        if len(pts) < 3: print('canopy frame at', d, 'ft: no glass there'); continue
        pts = np.array(pts); zb = pts[:, 2].min()
        ang = np.arctan2(pts[:, 2] - zb + 0.01, pts[:, 0])
        ring = []
        for k in np.argsort(ang):
            q = (int(round(pts[k][0] * 1.04)), int(round(pts[k][2] + (pts[k][2] - zb) * 0.04 + 0.3)))
            if not ring or q != ring[-1]: ring.append(q)
        yi = int(round(yh)); hw = CK.get('fw', 2)              # hoop width in units (2 = 20 cm, readable in game)
        for (x0, z0), (x1, z1) in zip(ring, ring[1:]):
            a, b = M.add((x0, yi, z0)), M.add((x1, yi, z1))
            c, e = M.add((x1, yi + hw, z1)), M.add((x0, yi + hw, z0))
            # Kuoyi 2026-12-11: the hoop uses the F51 windscreen frame texture itself (light-blue frame texels at
            # F51 PIC u 130..134, v 57..61), not a painted black strip
            uv = [ck_uv(130, 57), ck_uv(134, 57), ck_uv(134, 61), ck_uv(130, 61)]
            for ids, w in (([a, b, c, e], uv), ([e, c, b, a], uv[::-1])):
                out.append(dict(ids=ids, uv=w, col=0, frame=True, glass=False, pilot=False))
        print('canopy frame at', d, 'ft: ring', len(ring), 'pts')
    return out


def ck_uv(u, v):
    for (a, b), d in zip(F51_ROWS, LAY['f51']):
        if a <= v <= b: return (u, v - a + d)
    raise ValueError(('F51 uv outside the copied rows', u, v))


def cockpit_bytes(recs, V):
    cen = np.mean([V[i] for r in recs for i in r['ids']], 0)
    def enc(r):
        Pp = np.array([V[i] for i in r['ids']], float)
        if r.get('frame'):
            n = np.cross(Pp[1] - Pp[0], Pp[2] - Pp[0]); n = n / max(np.linalg.norm(n), 1e-9)
            return core.tex_face(r['ids'], V, n, r['uv']), None
        f = bsp.Face(r['ids'], Pp, 0); n = f.n
        if not np.all(np.isfinite(n)): return None, None      # face collapsed to a line on a small canopy (F80)
        fl = (r['fl'] | 0x400) & ~0x300
        c = Pp.mean(0); pt = [int(round(c[0])), int(round(c[2])), int(round(c[1]))]
        nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
        b = struct.pack('<BHH', 0xFC, fl, r['col']) + struct.pack('<3h', *nn) + struct.pack('<3h', *pt)
        b += bytes([len(r['ids'])]) + b''.join(struct.pack('<H', i) for i in r['ids'])
        b += b''.join(struct.pack('<HH', u, v) for u, v in r['uv'])
        out = np.dot(n, c - cen) > 0
        return b, out
    groups = [[], [], [], [], []]
    for r in recs:
        b, out = enc(r)
        if b is None: continue
        if r.get('frame'): groups[4].append(b)
        elif r['glass']: groups[3 if out else 0].append(b)
        elif r['pilot']: groups[2].append(b)
        else: groups[1].append(b)
    return b''.join(b for g in groups for b in g)


class CockpitOrder(core.DeepOrder):
    pending = None

    def build(s, faces, objs, depth=0):
        # the body tree is the one whose vertex list holds the cockpit vertices (were added last to the body mesh);
        # was len(V) > 300, which skipped the whole cockpit on the small J7W1 (exactly 300 verts, Kuoyi 2026-12-14)
        if depth == 0 and CockpitOrder.pending is not None and \
                len(s.V) > max(i for r in CockpitOrder.pending for i in r['ids']):
            allrecs = CockpitOrder.pending; CockpitOrder.pending = None
            V = s.V; objs = list(objs)
            sides = {}
            for r in allrecs: sides.setdefault(r.get('side', 0), []).append(r)   # twin fuselages: one object each
            for sd, recs in sorted(sides.items()):
                P_ = np.array([s.V[i] for r in recs for i in r['ids']], float)
                lo, hi = P_.min(0) - 0.6, P_.max(0) + 0.6
                deck = [f for f in faces if isinstance(f.col[0], tuple) and isinstance(f.col[0][1], str) and f.n[2] > 0.3 and
                        all(lo[0] - 0.5 <= V[i][0] <= hi[0] + 0.5 and lo[1] - 0.5 <= V[i][1] <= hi[1] + 0.5
                            and V[i][2] >= lo[2] - 1.5 for i in f.ids)]
                ds = set(map(id, deck)); faces = [f for f in faces if id(f) not in ds]
                def emit_ck(a, deck=deck, recs=recs, V=V):
                    for f in deck:
                        a.emit(core.tex_face(f.ids, V, f.n, [uv_of(f.col[0][1], V[i]) for i in f.ids]))
                    a.emit(cockpit_bytes(recs, V))
                print('cockpit object%s: deck faces' % (' %+d' % sd if sd else ''), len(deck))
                objs.append(bsp.Obj('cockpit' if not sd else 'cockpit%s' % ('R' if sd > 0 else 'L'), lo, hi, emit_ck))
        return super().build(faces, objs, depth)


core.DeepOrder = CockpitOrder


# =============================================================================== texture layout + projection
LAY = {}


def layout():
    """planar blocks: R0 R1 L0 L1 (side, upper / lower facing) T B (top / bottom), then prop frames, hubs, F51 rows."""
    global KS, KX, ZTOP, ZBOT
    zt = max(max(f[2] for f in FUS), max((max(z for s, z in fn['out']) for fn in FINS), default=0)) + 0.3
    if VTAIL: zt = max(zt, VTAIL['root'][1] + max(r for s, r in VTAIL['out']) * np.sin(np.radians(VTAIL['dih'])) + 0.3)
    zb = min(min(f[3] for f in FUS), min((w[4] - w[3] for w in WING), default=0)) - 0.3
    for nc in NACELLES: zt = max(zt, nc['z'] + nc['r'] + 0.3); zb = min(zb, nc['z'] - nc['r'] - 0.3)
    ZTOP, ZBOT = zt, zb
    span = max(w[0] for w in WING)
    if TP: span = max(span, max(x for s, x in TP['out']))
    KS = KS or 254.0 / (LENGTH + 0.5)
    side_rows = int(np.ceil((zt - zb) * KS)) + 1
    sp2 = span * (2 if SIGNED_TB else 1)
    top_rows = PIC_ROWS.get('top_rows') or int(np.ceil(sp2 * (KX or KS))) + 1
    fixed = 64 + 32 + donor_rows()
    while 4 * side_rows + 2 * top_rows + fixed > 1024:
        KS *= 0.95; side_rows = int(np.ceil((zt - zb) * KS)) + 1; top_rows = int(np.ceil(sp2 * (KX or KS))) + 1
    kx = (top_rows - 1) / sp2
    v = 0; R = {}
    for k in ('R0', 'R1', 'L0', 'L1'): R[k] = v; v += side_rows
    for k in ('T', 'B'): R[k] = v; v += top_rows
    LAY.update(SPAN=span if SIGNED_TB else 0.0, REG=R, side_rows=side_rows, top_rows=top_rows, KX=kx, prop=v, hub=v + 64)
    v += 96; f51 = []
    if bdonor(): LAY['ck'] = v; v += bdonor()['rows']
    else:
        for a, b in F51_ROWS: f51.append(v); v += b - a + 1
    LAY['f51'] = f51; LAY['H'] = v
    HUBS['M'] = (192, LAY['hub'], 32); HUBS['T'] = (224, LAY['hub'], 32)
    LAY['pod'] = (176, LAY['hub'] + 16, 16)
    print('PIC layout: KS %.2f px/ft, KX %.2f, side %d rows, top %d rows, height %d' % (KS, kx, side_rows, top_rows, v))
    assert v <= 1024


def uv_of(kind, v):
    x, s, z = v[0] / U, S0 - v[1] / U, v[2] / U
    R = LAY['REG']
    u = s * KS
    if kind[0] in 'RL':
        vv = R[kind] + (ZTOP - z) * KS; hi = R[kind] + LAY['side_rows'] - 1
    else:
        vv = R[kind] + ((x + LAY['SPAN']) if SIGNED_TB else abs(x)) * LAY['KX']; hi = R[kind] + LAY['top_rows'] - 1
    return (int(round(min(max(u, 0), 255))), int(round(min(max(vv, R[kind]), hi))))


def in_nacelle(x, s, z):
    for nc in NACELLES:
        if abs(abs(x) - nc['x']) <= nc['r'] + 0.25 and nc['s0'] - 0.2 <= s <= nc['s1'] + 0.2 and abs(z - nc['z']) <= nc['r'] + 0.25:
            return nc
    return None


def classify(M):
    out = []
    for ids, col, sm, n in M.F:
        if col != 'BODY': out.append((ids, col, sm, n)); continue
        Pm = np.array([M.V[i] for i in ids]).mean(0)
        x, s, z = Pm[0] / U, S0 - Pm[1] / U, Pm[2] / U
        n = np.array(n, float); n /= (np.linalg.norm(n) or 1)
        nx, nz = n[0], n[2]
        nc = in_nacelle(x, s, z)
        wingish = fdx(x) > fus_w(s) + 0.2 and abs(nx) < 0.9 and nc is None
        if wingish: k = 'T' if nz >= 0 else 'B'
        elif nz > 0.82: k = 'T'
        elif nz < -0.82: k = 'B'
        else:
            if nc is not None or FUS_X: right = nx > 0
            else: right = nx > 0.03 or (abs(nx) <= 0.03 and x >= 0)
            k = ('R' if right else 'L') + ('1' if nz < -0.3 else '0')
        out.append((ids, ('proj', k), False, tuple(n)))
    M.F = out


PARTS = {}


def to_world(name, v):
    (px, pf, pu), h = PARTS[name][:2]
    x, f, z = v
    if len(PARTS[name]) > 2:          # VTAIL (Kuoyi 2026-12-21 YF-23): part frame rolled by r (C4 roll, x right / up)
        r = PARTS[name][2]
        x, z = x * np.cos(r) - z * np.sin(r), x * np.sin(r) + z * np.cos(r)
    return (px + x * np.cos(h) + f * np.sin(h), pf - x * np.sin(h) + f * np.cos(h), pu + z)


class TexTree(core.Tree):
    def face(s, a, f):
        col, flat = f.col
        if isinstance(col, tuple) and col[0] == 'pod':
            u0, v0, sz = LAY['pod']; c = (sz - 1) / 2.0
            a.emit(core.tex_face(f.ids, s.V, f.n, [(int(round(u0 + c + s.V[i][0] * 2.5)), int(round(v0 + c - (s.V[i][2] + 3.0) * 2.5)))
                                                    for i in f.ids]))
            return
        if isinstance(col, tuple) and col[0] == 'ins':          # FA insignia decal (DECALS)
            _, slot, o, au, av, u0, v0 = col
            uv = [(int(min(127, max(0, round(u0 + float(np.dot(np.subtract(s.V[i], o), au)))))),
                   int(min(127, max(0, round(v0 + float(np.dot(np.subtract(s.V[i], o), av))))))) for i in f.ids]
            a.emit(bytes([0xE0, 0, slot, 0])); a.emit(_tex_face(f.ids, s.V, f.n, uv))
            a.emit(b'\xE2\x00' + ('_' + BASE + '.PIC').encode().ljust(14, b'\0'))
            return
        if isinstance(col, tuple) and col[0] == 'proj':
            W = (lambda i: s.V[i]) if len(col) == 2 else (lambda i: to_world(col[2], s.V[i]))
            a.emit(core.tex_face(f.ids, s.V, f.n, [uv_of(col[1], W(i)) for i in f.ids]))
        else: super().face(a, f)


core.Tree = TexTree
_tex_face = core.tex_face


def tex_face_t(ids, V, nrm, uv):
    b = _tex_face(ids, V, nrm, uv)
    if LAY and all(LAY['prop'] <= v < LAY['prop'] + 64 and u < 192 for u, v in uv):
        b = bytearray(b); struct.pack_into('<H', b, 1, struct.unpack_from('<H', b, 1)[0] | 0x10); b = bytes(b)
    return b


core.tex_face = tex_face_t

# =============================================================================== propellers (rotor rule, F6F_5)
import keystone
KSA = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
REV = lambda r: int(round(r * 65536))
WMAX = REV(10.0); ACC = round(WMAX / (8 * 256)); DEC = round(WMAX / (15 * 256)); SHOW = REV(2.5)
TBL0 = 32 * 8
TBL_N = 32
ROLL_N = 128                   # AI aileron state entries (object handle & (ROLL_N-1)); Kuoyi 2026-12-14: specs short of
                               # room may set 32 (-768 B; >32 aircraft of one type share AI aileron states, looks only)
PH, PH2 = 0x12345678, 0x23456780
PH3 = 0x3456789A
POWER_THR = 20


def tbl_offsets():
    """per prop k: state table at TBL0 + k * TBL_N * 16, mode byte after all tables; roll table, stores after."""
    n = max(1, len(PROPS))
    mode0 = TBL0 + n * TBL_N * 16
    roll = mode0 + 16
    st = roll + ROLL_N * 8
    return mode0, roll, st


def blades_mesh(pr):
    M = Mesh(); R = pr['R']; n = pr['n']
    ch = pr.get('chord') or [(0.18, 0.11), (0.33, 0.16), (0.57, 0.165), (0.82, 0.13), (1.0, 0.08)]
    st = [(f * R, c * R) for f, c in ch]
    col = pr.get('col', 159); tipc = pr.get('tip')
    sg = -1 if pr.get('ccw') else 1
    for b in range(n):
        t = np.radians(360.0 / n * b); d = np.array([np.sin(t), 0, np.cos(t)]); w = np.array([np.cos(t), 0, -np.sin(t)])
        for j, ((r0, c0), (r1, c1)) in enumerate(zip(st, st[1:])):
            tw0, tw1 = sg * (0.55 - 0.3 * r0 / R), sg * (0.55 - 0.3 * r1 / R)
            q = [r0 * d - c0 / 2 * w + [0, -c0 / 2 * tw0, 0], r0 * d + c0 / 2 * w + [0, c0 / 2 * tw0, 0],
                 r1 * d + c1 / 2 * w + [0, c1 / 2 * tw1, 0], r1 * d - c1 / 2 * w + [0, -c1 / 2 * tw1, 0]]
            c_ = tipc if (tipc is not None and j == len(st) - 2) else col
            geo.plate(M, [tuple(np.array(p) * U) for p in q], (0, 1, 0), c_, c_)
    return M


def prop_x86(c4_disp, agl, k):
    T0 = TBL0 + k * TBL_N * 16
    MODE = tbl_offsets()[0] + k
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        call nxt
    nxt:
        pop ebx
        mov edi, {PH}
        mov byte ptr [edi + {MODE}], 0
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
        cmp word ptr [edi + {T0}], cx
        jne pinit
        mov ebp, eax
        sub ebp, dword ptr [edi + {T0 + 4}]
        cmp ebp, 256
        ja pinit
        mov dword ptr [edi + {T0 + 4}], eax
        mov eax, dword ptr [edi + {T0 + 12}]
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
        mov dword ptr [edi + {T0 + 12}], eax
        imul eax, ebp
        sar eax, 8
        add dword ptr [edi + {T0 + 8}], eax
        jmp pout
    pinit:
        mov word ptr [edi + {T0}], cx
        mov dword ptr [edi + {T0 + 4}], eax
        mov dword ptr [edi + {T0 + 8}], {(k * 9000) & 0xffff}
        neg edx
        and edx, {WMAX}
        mov dword ptr [edi + {T0 + 12}], edx
    pout:
        mov eax, dword ptr [edi + {T0 + 8}]
        {'neg eax' if PROPS[k].get('ccw') else ''}
        mov word ptr [ebx + {c4_disp}], ax
        cmp dword ptr [edi + {T0 + 12}], {SHOW}
        jge fin
        mov edi, {PH}
        mov byte ptr [edi + {MODE}], 1
    fin:
        popad
        popfd
    """, 0)[0])


def make_prop_emit(k, hub, disc_ids, V_of, agl, frames):
    TAIL = 7 + 2 + 11 + 11
    def emit(a):
        V = V_of()
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            c4_at = P0 + 2 + nb + TAIL
            body = prop_x86(c4_at + 0x0C - nxt_at, agl, k)
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('prop x86 size did not settle')
        ph = struct.pack('<I', PH); assert body.count(ph) == 2
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        j = -1
        for _ in range(2):
            j = body.find(ph, j + 1); a.abs.append((st + j, 'SPIN_TBL', 0))
        L_bl, L_disc, L_end = a.new('PB'), a.new('PD'), a.new('PE')
        a.emit(b'\xF6\x05'); a.abs32('SPIN_TBL', tbl_offsets()[0] + k); a.emit(b'\x01')
        a.emit(b'\x74\x0B')
        a.f0_resume(L_bl, 'RESUME'); a.f0_resume(L_disc, 'RESUME')
        a.label(L_bl); assert a.here() == c4_at
        a.c4((hub[0], hub[2], hub[1]), (0, 0, 0), 'part_BLADES%d' % PROPS[k].get('blades_of', k)); a.jmp(L_end)   # F-82: twin props share one blade part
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


# =============================================================================== control surfaces (M.33 / b17_ctl)
def part_from_world(name, Mw, pivot, hdg=0.0):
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
        calc = 'calc:\n' + calc_src(kind, PH2, ROLL_N - 1)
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
    coef = sign * int(round(CTL_MAX * 65536 / 360))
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
        elif kind == 'roll': a.abs.append((st + body.find(ph), 'SPIN_TBL', tbl_offsets()[1]))
        L = a.new('CS'); a.f0_resume(L, 'RESUME'); a.label(L)
        assert a.here() == c4_at
        a.c4((piv[0], piv[2], piv[1]), rot, 'part_' + name)
    return emit


FOLD_THR = 20


def fold_tbl(): return tbl_offsets()[2] + 16          # 16 entries x 8 bytes (id, progress 0..1024, time)


def fold_x86(disp, sx, fagl):
    FT = fold_tbl()
    roll = int(round(FOLD['roll'] * 65536 / 360))
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        call nxt
    nxt:
        pop ebx
        mov edi, {PH}
        xor edx, edx
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz zero
        cmp cx, word ptr [0x553838]
        jae zero
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz zero
        cmp word ptr [{PH3}], 1
        jne ftgt
        mov eax, dword ptr [esi + 0x34]
        add eax, 0xff
        cmp eax, 0x1fe
        ja ftgt
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {fagl}
        jg ftgt
        cmp dword ptr [esi + 0x1ee], {FOLD_THR << 8}
        jge ftgt
        mov edx, 1024
    ftgt:
        mov eax, ecx
        and eax, 15
        lea edi, [edi + eax*8 + {FT}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne fsnap
        mov esi, eax
        sub esi, dword ptr [edi + 4]
        cmp esi, 256
        ja fsnap
        mov dword ptr [edi + 4], eax
        movzx eax, word ptr [edi + 2]
        cmp eax, edx
        jl fup
        imul esi, esi, 341
        shr esi, 8
        sub eax, esi
        cmp eax, edx
        jge fstore
        mov eax, edx
        jmp fstore
    fup:
        add eax, esi
        cmp eax, edx
        jle fstore
        mov eax, edx
        jmp fstore
    fsnap:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov eax, edx
    fstore:
        mov word ptr [edi + 2], ax
        imul eax, eax, {roll}
        sar eax, 10
        {'neg eax' if sx < 0 else ''}
        mov word ptr [ebx + {disp}], ax
        jmp fin
    zero:
        mov word ptr [ebx + {disp}], 0
    fin:
        popad
        popfd
    """, 0)[0])


def make_fold_emit(name, sx, piv):
    fagl = int(round(-GZ * U + 3)) << 8
    def emit(a):
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            c4_at = P0 + 2 + nb + 11
            body = fold_x86(c4_at + 0x0C - nxt_at, sx, fagl)
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('fold x86 size did not settle')
        ph, ph3 = struct.pack('<I', PH), struct.pack('<I', PH3)
        assert body.count(ph) == 1 and body.count(ph3) == 1
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        a.abs.append((st + body.find(ph), 'SPIN_TBL', 0))
        a.abs.append((st + body.find(ph3), 'GEARDOWN', 0))
        L = a.new('FD'); a.f0_resume(L, 'RESUME'); a.label(L)
        assert a.here() == c4_at
        a.c4((piv[0], piv[2], piv[1]), (0, 0, 0), 'part_' + name)
    return emit


def fold_gears():
    """outer wing panels (hinge |x| -> tip, + tip tanks via FOLD['extra']) as C4 parts rolled up when parked"""
    out = []
    hx = FOLD['x']
    xs = [hx] + [w[0] for w in WING if w[0] > hx + 0.05]
    for sx, nm in ((1, 'FLDR'), (-1, 'FLDL')):
        Mw = Mesh()
        mir = lambda r: [(sx * p[0], p[1], p[2]) for p in r]
        ids = _loft(Mw, [mir(wing_ring(x)) for x in xs])
        Mw.F.append((tip_cap(Mw, ids[0], -sx), 'BODY', False, (-sx, 0, 0)))
        Mw.F.append((tip_cap(Mw, ids[-1], sx), 'BODY', False, (sx, 0, 0)))
        if FOLD.get('extra'): FOLD['extra'](Mw, sx)
        dedupe(Mw); G.triangulate_nonplanar(Mw, 0.25); G.drop_flat(Mw)
        le, te, t_, z = wing_sec(hx)
        Ml, piv = part_from_world(nm, Mw, P((le + te) / 2, sx * hx, z + t_ / 2))
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_fold_emit(nm, sx, piv)
        out.append(g)
    return out


# =============================================================================== VTAIL (YF-23 ruddervators)
def _rot_deg(v, hdg, pitch, roll):
    """FA C4 rotation (same convention as stable_part / sh_flow): v = (x, up, fwd); roll, then pitch, then heading"""
    x, y, z = v
    r, p, hh = np.radians(roll), -np.radians(pitch), np.radians(hdg)
    x, y = x * np.cos(r) - y * np.sin(r), x * np.sin(r) + y * np.cos(r)
    y, z = y * np.cos(p) - z * np.sin(p), y * np.sin(p) + z * np.cos(p)
    return (x * np.cos(hh) + z * np.sin(hh), y, -x * np.sin(hh) + z * np.cos(hh))


def _rmat(h, p, r): return np.array([_rot_deg(e, h, p, r) for e in np.eye(3)]).T


def vtail_angles(cant, d):
    """(hdg, pitch, roll) deg with H P R == roll(cant) . pitch(d) (deflection about the canted span axis)"""
    T = _rmat(0, 0, cant) @ _rmat(0, d, 0)
    a = np.array([0.0, d, cant])
    for _ in range(60):
        F = (_rmat(*a) - T).ravel()
        if np.abs(F).max() < 1e-10: break
        J = np.array([((_rmat(*(a + e * 1e-6)) - _rmat(*a)) / 1e-6).ravel() for e in np.eye(3)]).T
        a = a - np.linalg.lstsq(J, F, rcond=None)[0]
    assert np.abs(_rmat(*a) - T).max() < 1e-6, ('vtail angles', cant, d)
    return a


def vtail_x86(side, disp, tbl, nlim):
    """eax = -pull * pmax + side * rudder * rmax (deg << 8) -> clamp -> table row -> C4 hdg / pitch / roll"""
    from b17_ctl import calc_src
    kp, kr = int(VTAIL.get('pmax', 20)), int(VTAIL.get('rmax', 15))
    neg = 'neg edx' if side < 0 else ''
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        call nxt
    nxt:
        pop ebx
        call calc
        imul eax, eax, {-kp}
        mov ecx, eax
        movsx eax, word ptr [{PH2:#x}]
        cmp eax, 1
        jle vr1
        mov eax, 1
    vr1:
        cmp eax, -1
        jge vr2
        mov eax, -1
    vr2:
        imul eax, eax, {256 * kr * side}
        add eax, ecx
        sar eax, 8
        cmp eax, {-nlim}
        jge vc1
        mov eax, {-nlim}
    vc1:
        cmp eax, {nlim}
        jle vc2
        mov eax, {nlim}
    vc2:
        add eax, {nlim}
        imul eax, eax, 6
        lea esi, [ebx + eax + {tbl}]
        movsx edx, word ptr [esi]
        {neg}
        mov word ptr [ebx + {disp + 8}], dx
        movsx edx, word ptr [esi + 2]
        mov word ptr [ebx + {disp + 10}], dx
        movsx edx, word ptr [esi + 4]
        {neg}
        mov word ptr [ebx + {disp + 12}], dx
        jmp fin
    calc:
    """ + calc_src('pitch', PH2, ROLL_N - 1) + """
    fin:
        popad
        popfd
    """, 0)[0])


def make_vtail_emit(name, side, piv):
    nlim = int(VTAIL.get('lim', 25)); cant = VTAIL['dih']
    rows = [vtail_angles(cant, d) for d in range(-nlim, nlim + 1)]
    table = b''.join(struct.pack('<3h', *[int(round(a * 65536 / 360)) for a in r]) for r in rows)
    rest = tuple(int(round(a * 65536 / 360)) for a in rows[nlim])
    rest = (side * rest[0], rest[1], side * rest[2])
    def emit(a):
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            tbl_at = P0 + 2 + nb + 11
            c4_at = tbl_at + len(table)
            body = vtail_x86(side, c4_at - nxt_at, tbl_at - nxt_at, nlim)
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('vtail x86 size did not settle')
        ph = struct.pack('<I', PH2); assert body.count(ph) == 1
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        a.abs.append((st + body.find(ph), 'RUDDER', 0))
        L = a.new('VT'); a.f0_resume(L, 'RESUME'); a.emit(table); a.label(L)
        assert a.here() == c4_at
        a.c4((piv[0], piv[2], piv[1]), rest, 'part_' + name)
    return emit


def vtail_gears():
    if not VTAIL: return []
    out = []
    cant = np.radians(VTAIL['dih']); rx, rz = VTAIL['root']; hs = VTAIL['hinge']
    for sx, nm in ((1, 'VTR'), (-1, 'VTL')):
        r = sx * cant
        piv = tuple(int(round(c)) for c in P(hs, sx * rx, rz))
        # world (rest) mesh of the canted plate: point (s, d) -> root + d * (sx cos, 0, sin)
        Mw = Mesh()
        wpt = lambda s_, d: P(s_, sx * (rx + d * np.cos(cant)), rz + d * np.sin(cant))
        out2 = VTAIL['out']; c = centroid(out2)
        G.fan_plate(Mw, [wpt(s_, d) for s_, d in out2], wpt(*c), (-sx * np.sin(cant), 0.0, np.cos(cant)))
        classify(Mw)
        PARTS[nm] = (piv, 0.0, r)
        Ml = Mesh(); cr, sr = np.cos(r), np.sin(r)
        vtail_decals(Mw, wpt, (-sx * np.sin(cant), 0.0, np.cos(cant)), (np.cos(cant) * sx, 0.0, np.sin(cant)),
                     lambda q: np.array([q[0] * cr + q[2] * sr, q[1], -q[0] * sr + q[2] * cr]), piv)
        for v in Mw.V:
            X, F_, Z = v[0] - piv[0], v[1] - piv[1], v[2] - piv[2]
            Ml.add((X * cr + Z * sr, F_, -X * sr + Z * cr))
        Ml.F = [(ids, (col[0], col[1], nm) if isinstance(col, tuple) and col[0] == 'proj' else
                 _ins_local(col, piv, cr, sr) if isinstance(col, tuple) and col[0] == 'ins' else col, sm,
                 (n[0] * cr + n[2] * sr, n[1], -n[0] * sr + n[2] * cr)) for ids, col, sm, n in Mw.F]
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_vtail_emit(nm, sx, piv)
        W = np.array(Mw.V, float); g.obox = (W.min(0), W.max(0))
        out.append(g)
    return out


# =============================================================================== DECALS (FA insignia, YF-23)
DECAL_OFF = 0.45               # ft off the skin (> bsp EPS after rounding to whole units)


def _surf_z(M, x, s, top):
    """skin height (units) at plan point (x, s) ft: vertical ray against the body faces; top = highest, else lowest"""
    X, F = x * U, (S0 - s) * U; hits = []
    for ids, col, sm, n in M.F:
        if not (isinstance(col, tuple) and col[0] == 'proj'): continue
        Pp = np.array([M.V[i] for i in ids], float)
        nn = sum(np.cross(Pp[i], Pp[(i + 1) % len(Pp)]) for i in range(len(Pp)))    # Newell normal of the polygon
        nn = nn / (np.linalg.norm(nn) or 1)
        if abs(nn[2]) < 0.2: continue
        if not (Pp[:, 0].min() <= X <= Pp[:, 0].max() and Pp[:, 1].min() <= F <= Pp[:, 1].max()): continue
        inside = False; k = len(Pp)
        for i in range(k):
            a_, b_ = Pp[i], Pp[(i + 1) % k]
            if (a_[1] > F) != (b_[1] > F) and X < a_[0] + (F - a_[1]) * (b_[0] - a_[0]) / (b_[1] - a_[1]): inside = not inside
        if not inside: continue
        hits.append(Pp[0][2] - (nn[0] * (X - Pp[0][0]) + nn[1] * (F - Pp[0][1])) / nn[2])
    assert hits, 'decal: no skin at x %.2f s %.2f' % (x, s)
    return max(hits) if top else min(hits)


def wing_decals(M):
    """DECALS kind 'wing': a flat square just off the wing skin (plane fitted to the skin under it, raised so the
    whole skin stays below), UV as stock F22.SH (u 3..124 along +x, v 0..127 along +fwd)"""
    for dc in DECALS:
        if dc['kind'] != 'wing': continue
        x0, s0, h, top = dc['x'], dc['s'], dc['h'], dc['top']
        g = np.linspace(-h, h, 7)
        S = np.array([(x0 + a_, s0 + b_, _surf_z(M, x0 + a_, s0 + b_, top)) for a_ in g for b_ in g])
        A = np.c_[np.ones(len(S)), S[:, 0], S[:, 1]]; cf = np.linalg.lstsq(A, S[:, 2], rcond=None)[0]
        pz = A @ cf; sg = 1 if top else -1
        off = max(sg * (S[:, 2] - pz)) + DECAL_OFF * U
        cs = [(x0 - h, s0 - h), (x0 + h, s0 - h), (x0 + h, s0 + h), (x0 - h, s0 + h)]
        pts = [(cx * U, (S0 - cs_) * U, cf[0] + cf[1] * cx + cf[2] * cs_ + sg * off) for cx, cs_ in cs]
        ids = [M.add(p) for p in pts]
        nrm = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[3], pts[0])); nrm = nrm / np.linalg.norm(nrm)
        if nrm[2] * sg < 0: nrm = -nrm
        o = ((x0 - h) * U, (S0 - (s0 + h)) * U, 0.0)
        M.F.append((ids, ('ins', dc['slot'], o, (121 / (2 * h * U), 0, 0), (0, 127 / (2 * h * U), 0), 3, 0),
                    False, tuple(nrm)))
        print('decal wing slot %d x %.1f s %.1f h %.1f %s, %.2f ft off the skin' % (dc['slot'], x0, s0, h, 'top' if top else 'bottom', off / U))


def vtail_decals(Mw, wpt, nu, ev, rot, piv):
    """DECALS kind 'vtail' on one canted tail plate (world mesh Mw, wpt(s, d) -> units, nu = upper / inner normal,
    ev = unit span direction): a square in (s, d) on each requested side, u along the viewer's right (F22 fins)"""
    for dc in DECALS:
        if dc['kind'] != 'vtail': continue
        sc, dd, h = dc['s'], dc['d'], dc['h']
        for side in dc.get('sides', ('out',)):
            n = np.array(nu, float) * (1 if side == 'in' else -1)
            off = n * DECAL_OFF * U
            pts = [tuple(np.array(wpt(s_, d_)) + off) for s_, d_ in ((sc + h, dd - h), (sc - h, dd - h), (sc - h, dd + h), (sc + h, dd + h))]
            ids = [Mw.add(p) for p in pts]
            right = np.cross(-n, np.array(ev, float))          # viewer's right (x, fwd, up right-handed)
            slot = 1 if right[1] > 0 else 0
            o = np.array(wpt(sc, dd)) + off
            k = 127 / (2 * h * U)
            Mw.F.append((ids, ('ins', slot, tuple(o), tuple(right / np.linalg.norm(right) * k), tuple(np.array(ev) * k), 63.5, 63.5),
                         False, tuple(n)))
            print('decal vtail %s side slot %d s %.1f d %.1f h %.1f' % (side, slot, sc, dd, h))


def _ins_local(col, piv, cr, sr):
    """an 'ins' UV map from world to the rolled part frame (vtail_gears: local = R (world - piv))"""
    _, slot, o, au, av, u0, v0 = col
    R = lambda q: (q[0] * cr + q[2] * sr, q[1], -q[0] * sr + q[2] * cr)
    return ('ins', slot, R(np.subtract(o, piv)), R(au), R(av), u0, v0)


# =============================================================================== TV (F-22 auto pitch thrust vectoring)
def make_tv_emit():
    sys.path.insert(0, os.path.join(SH_DIR, 'f22'))
    import f22_stabmove
    from f22_ab import ks_asm
    PHS, PHR, PHT = 0x7F7F0005, 0x7F7F0006, 0x7F7F0007
    src = f"""
        pushfd
        pushad
        cmp dword ptr [0x51ce26], 0
        jle out
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        je out
        cmp cx, word ptr [0x553838]
        ja out
        mov edx, dword ptr [ecx*4 + 0x553848]
        test edx, edx
        je out
        cmp byte ptr [edx], 4
        jne out
        cmp cx, word ptr [0x520a1c]
        jne out
{f22_stabmove.tv_asm(f'mov edi, {PHS:#x}', TV_DZ)}
    out:
        popad
        popfd
        push {PHR:#x}
        push {PHT:#x}
        ret
    """
    body = ks_asm(src, 0x1000)
    print('tv: x86', len(body), 'bytes')
    def emit(a):
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        for ph, tgt in ((PHS, 'TV_DATA'), (PHR, 'TV_RET'), (PHT, 'RESUME')):
            q = body.find(struct.pack('<I', ph)); assert q > 0 and body.find(struct.pack('<I', ph), q + 1) < 0, hex(ph)
            a.abs.append((st + q, tgt, 0))
        a.label('TV_DATA'); a.emit(bytes(8))            # +0 active, +2 eased stick position, +4 last clock
        a.label('TV_RET')
    return emit


# =============================================================================== SMOKE (F-22 high-G smoke puffs)
def make_smoke_emit():
    sys.path.insert(0, os.path.join(SH_DIR, 'f22'))
    import f22_vapor
    from f22_ab import ks_asm
    px, pf, pz = P(SMOKE['s'], SMOKE['x'], SMOKE['z'])
    root = (int(round(px)), int(round(pz)), int(round(pf)))
    PHC, PHD, PHR, PHT = 0x7F7F0001, 0x7F7F0002, 0x7F7F0003, 0x7F7F0004
    src = f22_vapor.smoke_src(f'push {PHR:#x}\npush {PHT:#x}\nret', PHC, PHD, root=root,
                              **f22_vapor.MAIN_ONLY_KW, **f22_vapor.SIDEWINDER_KW)
    body = ks_asm(src, 0x1000)
    print('smoke: root (x, up, fwd) units', root, 'x86', len(body), 'bytes')
    def emit(a):
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        for ph, tgt, want in ((PHC, 2, 1), (PHD, 'SMOKE_DATA', 3), (PHR, 'SMOKE_RET', 1), (PHT, 'RESUME', 1)):
            q = -1; k = 0
            while True:
                q = body.find(struct.pack('<I', ph), q + 1)
                if q < 0: break
                a.abs.append((st + q, tgt, 0)); k += 1
            assert k == want, (hex(ph), k)
        a.label('SMOKE_DATA'); a.emit(bytes(4))         # largest projection scale seen (main view test)
        a.label('SMOKE_RET')
    return emit


# =============================================================================== BAY (YF-23 weapon bay doors)
BODY_M = None
BAY_STRIPS = {}                # side -> (quad ids in the body mesh, hinge pos, door width units)
BAY_CAV = []                   # cavity faces (positions -> body ids after dedupe), drawn by the bay object


def bay_cut(M, rings, ring_ids):
    """called from fuselage(): drop the two belly strips of BAY (body faces); the cavity (dark, inside) is kept apart
    in BAY_CAV and drawn by the bay object only while the doors are open (closed = doors static on the body)"""
    s_ = [f[0] for f in FUS]
    i0, i1 = s_.index(BAY['s0']), s_.index(BAY['s1'])
    assert i1 == i0 + 1, 'BAY s0 / s1 must be two neighbouring FUS stations'
    k0, k1, k2 = BAY['k']
    a, b = ring_ids[i0], ring_ids[i1]
    drop = {frozenset((a[k0], a[k1], b[k1], b[k0])), frozenset((a[k1], a[k2], b[k2], b[k1]))}
    n0 = len(M.F)
    M.F = [f for f in M.F if frozenset(f[0]) not in drop]
    assert n0 - len(M.F) == 2, ('bay strips not found', n0 - len(M.F))
    for sd, (ko, kc) in ((1, (k0, k1)), (-1, (k2, k1))):
        q = [a[ko], a[kc], b[kc], b[ko]]
        Pq = np.array([M.V[i] for i in q], float)
        BAY_STRIPS[sd] = ([tuple(p) for p in Pq], (Pq[0] + Pq[3]) / 2, abs(Pq[0][0] - Pq[1][0]))
    dz = BAY.get('depth', 1.5) * U
    A = [np.array(M.V[i], float) for i in (a[k0], a[k1], a[k2])]
    B_ = [np.array(M.V[i], float) for i in (b[k0], b[k1], b[k2])]
    top = lambda p: (p[0], p[1], max(A[0][2], A[2][2]) + dz)
    fa, fb = [tuple(p) for p in (A[0], A[2])], [tuple(p) for p in (B_[0], B_[2])]
    ra, rb = [top(p) for p in fa], [top(p) for p in fb]
    BAY_CAV.clear()
    for pts, n in (([ra[0], ra[1], rb[1], rb[0]], (0, 0, -1)),                       # floor
                   ([fa[0], ra[0], rb[0], fb[0]], (-1, 0, 0)), ([fa[1], fb[1], rb[1], ra[1]], (1, 0, 0)),   # walls
                   ([fa[0], fa[1], ra[1], ra[0]], (0, -1, 0)), ([fb[0], rb[0], rb[1], fb[1]], (0, 1, 0))):  # ends
        for p in pts: M.add(p)
        BAY_CAV.append((pts, n))


def bay_x86(disp_r, disp_l):
    """C4 roll = 0 unless _PLbayOpen == 1: 16383 - _PLbayDoorPos / 2 (0x7FFF closed .. 0 = 90 deg open), < 1 deg -> 0;
    right door +roll (inner edge down), left door -roll"""
    return bytes(KSA.asm(f"""
        pushfd
        pushad
        call nxt
    nxt:
        pop ebx
        xor eax, eax
        cmp word ptr [{PH2:#x}], 1
        jne w
        movzx eax, word ptr [{PH3:#x}]
        shr eax, 1
        mov edx, 16383
        sub edx, eax
        mov eax, edx
        cmp eax, 182
        jge w
        xor eax, eax
    w:
        mov word ptr [ebx + {disp_r}], ax
        neg eax
        mov word ptr [ebx + {disp_l}], ax
        popad
        popfd
    """, 0)[0])


def _fa_wind(ids, V, n):
    """FA face winding: the cross product in (x, fwd, up) points against the outward normal"""
    P_ = np.array([V[i] for i in ids], float)
    return list(ids) if np.dot(np.cross(P_[1] - P_[0], P_[2] - P_[0]), n) < 0 else list(ids)[::-1]


def make_bay_emit(pivs, nrms):
    """one object for the whole bay: F0 x86 sets both door rolls; closed -> the two doors drawn static on the body
    vertices; open -> cavity, then the doors far side first (x = 0 node)"""
    def emit(a):
        V = [tuple(int(round(c)) for c in v) for v in BODY_M.V]
        key = {v: i for i, v in enumerate(V)}
        cav = b''
        for pts, n in BAY_CAV:                                             # open: cavity first
            ids = _fa_wind([key[tuple(int(round(c)) for c in p)] for p in pts], V, n)
            cav += core.fbytes(ids, V, BAY.get('col', 157), n, True)
        P0 = a.here(); nb = 0
        for _ in range(6):
            nxt_at = P0 + 2 + 7
            lcl = P0 + 2 + nb + 8 + 2 + 11 + 11 + len(cav) + 18 + 3      # cmp je resume resume cavity node jmp
            lcr = lcl + 16 + 2
            body = bay_x86(lcr + 0x0C - nxt_at, lcl + 0x0C - nxt_at)
            if len(body) == nb: break
            nb = len(body)
        else: raise SystemExit('bay x86 size did not settle')
        Lo, Ls, Le, LR, LL = a.new('BO'), a.new('BS'), a.new('BE'), a.new('BR'), a.new('BL')
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        a.abs.append((st + body.find(struct.pack('<I', PH2)), 'BAYOPEN', 0))
        a.abs.append((st + body.find(struct.pack('<I', PH3)), 'BAYPOS', 0))
        a.emit(b'\x66\x83\x3D'); a.abs32(LR, 0x0C); a.emit(b'\x00')    # cmp word [right C4 roll], 0
        a.emit(b'\x74\x0B')                                               # je static
        a.f0_resume(Lo, 'RESUME')
        a.f0_resume(Ls, 'RESUME')
        a.label(Lo); a.emit(cav)
        a.node3((0x4000, 0, 0), (0, 0, 0), LL, LR)                       # eye x >= 0: left (far) then right
        a.jmp(Le)
        a.label(LL); assert a.here() == lcl
        a.c4((pivs[-1][0], pivs[-1][2], pivs[-1][1]), (0, 0, 0), 'part_BAYL'); a.ret()
        a.label(LR); assert a.here() == lcr
        a.c4((pivs[1][0], pivs[1][2], pivs[1][1]), (0, 0, 0), 'part_BAYR'); a.ret()
        a.label(Ls)                                                        # closed: the doors on the body vertices
        for sd in (1, -1):
            q = _fa_wind(BAY_STRIPS[sd][0], V, nrms[sd])
            a.emit(core.tex_face(q, V, nrms[sd], [uv_of('B', V[i]) for i in q]))
        a.label(Le)
    return emit


def bay_gears():
    if not BAY: return []
    out, pivs, nrms = [], {}, {}
    for sd, nm in ((1, 'BAYR'), (-1, 'BAYL')):
        q, hinge, w = BAY_STRIPS[sd]
        Pq = np.array([BODY_M.V[i] for i in q], float)
        n = np.cross(Pq[1] - Pq[0], Pq[3] - Pq[0]); n /= np.linalg.norm(n)
        if n[2] > 0: n = -n
        piv = tuple(int(round(c)) for c in hinge)
        Ml = Mesh()
        ids = [Ml.add(tuple(p - np.array(piv, float))) for p in Pq]
        lid = _fa_wind(ids, Ml.V, n)
        Ml.F.append((lid, ('proj', 'B', nm), False, tuple(n)))
        Ml.F.append((lid[::-1], BAY.get('inner', 152), False, tuple(-n)))
        PARTS[nm] = (piv, 0.0)
        g = core.Gear(nm, Ml, piv, anim=False)
        pivs[sd], nrms[sd] = piv, n
        out.append(g)
    lo = np.min([np.array([BODY_M.V[i] for i in BAY_STRIPS[sd][0]], float).min(0) for sd in (1, -1)], 0)
    hi = np.max([np.array([BODY_M.V[i] for i in BAY_STRIPS[sd][0]], float).max(0) for sd in (1, -1)], 0)
    lo = lo.copy(); lo[2] -= max(BAY_STRIPS[1][2], BAY_STRIPS[-1][2]); hi = hi.copy(); hi[2] += BAY.get('depth', 1.5) * U
    out[0].emit_fn = make_bay_emit(pivs, nrms); out[0].obox = (lo, hi)
    out[1].emit_fn = lambda a: None; out[1].obox = (lo, hi)
    return out


def ctl_gears():
    out = []
    if AIL_X[1] > AIL_X[0]:
        for sx, nm in ((1, 'AILR'), (-1, 'AILL')):
            Mw, pivot, hdg = aileron_mesh(sx)
            Ml, piv = part_from_world(nm, Mw, pivot, hdg)
            g = core.Gear(nm, Ml, piv, anim=False)
            g.emit_fn = make_ctl_emit(nm, 'roll', -sx, 0x0A, piv, hdg)
            out.append(g)
    if FLAP:
        for kb in range(len(FLAP_POS[1])):
            for sx, nm in ((1, 'FLPR'), (-1, 'FLPL')):
                nm += '%d' % kb if kb else ''
                Mw, pivot, hdg = flap_mesh(sx, kb)
                Ml, piv = part_from_world(nm, Mw, pivot, hdg)
                g = core.Gear(nm, Ml, piv, anim=False)
                g.emit_fn = make_flap_emit(nm, sx, piv, hdg)
                out.append(g)
    if TP:
        for sx, nm in ((1, 'ELR'), (-1, 'ELL')):
            am = TP.get('allmove')
            Mw = Mesh(); el = clip2(TP['out'] if am else clip2(TP['out'], 0, TP['hinge'], False), 1, TP.get('x0', 0.3), False)
            if TP.get('lens', True):
                c = root_mid(el, TP.get('x0', 0.3))
                G.fan_lens(Mw, [P(s_, sx * x, TP['z']) for s_, x in el], P(c[0], sx * c[1], TP['z']), (0, 0, 1))
            else:
                c = centroid(el); G.fan_plate(Mw, [P(s_, sx * x, tp_z(x)) for s_, x in el], P(c[0], sx * c[1], tp_z(c[1])), (0, 0, 1))
            # all-moving: pivot = TP hinge (the spindle, ~1/3 root chord), at the root
            Ml, piv = part_from_world(nm, Mw, P(TP['hinge'], sx * max(1.5, TP.get('x0', 0.3) + 1.0), TP['z']))
            g = core.Gear(nm, Ml, piv, anim=False)
            g.emit_fn = make_ctl_emit(nm, 'pitch', -1, 0x0A, piv, 0.0)
            out.append(g)
    for k, fn in enumerate(FINS):
        if not fn.get('rudder', True): continue
        Mw = Mesh(); fx, rd = fin_parts(fn); c = centroid(rd); x = fn.get('x', 0.0)
        G.fan_plate(Mw, [P(s_, x, z) for s_, z in rd], P(c[0], x, c[1]), (1, 0, 0))
        nm = 'RUD%d' % k
        Ml, piv = part_from_world(nm, Mw, P(fn['hinge'], x, c[1]))
        g = core.Gear(nm, Ml, piv, anim=False)
        g.emit_fn = make_ctl_emit(nm, 'rudder', -1, 0x08, piv, 0.0)
        out.append(g)
    return out


# =============================================================================== external stores (BF109F4_18 method)
ST_TANK, ST_BOMB, ST_POD, ST_TORP = 1, 2, 3, 4
ST_RAIL = 5                           # part only: WWII rail rockets drawn for a rocket JT on an 'R2'/'L2' slot
STORE_KINDS = None                    # Kuoyi 2026-12-15 (HE219): only these kinds get a real mesh (others = 1 hidden face) to fit CODE
ROCKETS = None                        # Kuoyi 2026-12-14: dict(n, dx, L, r, col) = n rockets side by side (dx units
                                      # apart, centred on the slot) for the plane's rocket hardpoint (2nd loc-4 one):
                                      # HVAR / RP-3 / RS-82 / R4M one by one instead of a modern LAU / UB pod
AAM = None                            # Kuoyi 2026-12-17 (F11F): dict(sh='SIDEM.SH', L=29) = draw an AIM-x JT on its
ST_AAM = 6                            # slot as FA's own F14/F18 Sidewinder shape (fa_weapons), hung under a short pylon
TORP_L, TORP_R = 5.3, 0.23            # aerial torpedo (Type 91 / Mk 13 class): length, radius in m
BOMB_ROLL = 45
BOMB_LATHE = None                     # (length, radius) units: light lathe bomb instead of FA's MK82.SH
ST_F = (-13, 11)


def under_z(M, x, f):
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
    out = []
    for nm, hp, rank, dflt, (x, up, f) in STORES:
        zs = [under_z(M, x + dx, f + df) for dx in (-1.5, 0, 1.5) for df in range(ST_F[0], ST_F[1] + 1)]
        zs = [z for z in zs if z is not None]
        top = int(np.floor(min(zs) + 0.3)) if zs else up
        print('store slot', nm, 'hp', hp, 'PT up', up, '-> top', top)
        out.append((nm, hp, rank, dflt, (x, top, f)))
    STORES[:] = out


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
        if len(R_) > 1: M.F.append(([M.add(v) for v in R_], col, False, (0, nf, 0)))


def store_mesh(kind):
    M = Mesh()
    if kind == ST_TANK:
        _lathe(M, TANK_PROF or [(11, 0), (8, 2.2), (4, 3.0), (-6, 2.8), (-12, 1.2), (-13, 0)], TANK_SIDES, TANK_COL, -3.0)
    elif kind == ST_BOMB and BOMB_LATHE:          # F-82 (CODE room): light 6-sided bomb + cruciform fins instead of MK82.SH
        L, r = BOMB_LATHE; zc = -r - 0.4; h = L / 2
        _lathe(M, [(h + 0.3, 0), (h - 2.5, r), (-h + 4.5, r), (-h, r * 0.3)], 6, 159, zc)
        for q4 in range(4):
            ca, sa = np.cos(np.pi / 4 + q4 * np.pi / 2), np.sin(np.pi / 4 + q4 * np.pi / 2)
            q = [(ca * r * 0.35, -h + 3.5, zc + sa * r * 0.35), (ca * r * 1.25, -h + 2.0, zc + sa * r * 1.25),
                 (ca * r * 1.25, -h, zc + sa * r * 1.25), (ca * r * 0.35, -h + 0.5, zc + sa * r * 0.35)]
            geo.plate(M, q, (-sa, 0, ca), 159, 159)
    elif kind == ST_BOMB:
        import fa_weapons
        V, FF = fa_weapons.load('MK82.SH')
        c, s_ = np.cos(np.radians(BOMB_ROLL)), np.sin(np.radians(BOMB_ROLL)); zc = -3.0
        V = [(v[0] * c - (v[2] - zc) * s_, v[1], v[0] * s_ + (v[2] - zc) * c + zc) for v in V]
        for fl, col, q in FF:
            P_ = np.array([V[i] for i in q], float)
            n = np.cross(P_[1] - P_[0], P_[2] - P_[0]); n = n / (np.linalg.norm(n) or 1)
            M.F.append(([M.add(V[i]) for i in q], col, False, tuple(n)))
    elif kind == ST_TORP:
        # aerial torpedo drawn when the slot holds a JT named Mk-13 / Mk-46 (Kuoyi 2026-12-11: B5N torpedo must show)
        L, r = TORP_L * 10, TORP_R * 10; zc = -r - 0.2; h = L / 2
        _lathe(M, [(h + 0.6, 0), (h, r * 0.55), (h - 2.5, r), (-h + 9, r), (-h + 2.5, r * 0.45), (-h, 0)], 8, 151, zc)
        for a in range(4):                                  # cruciform tail fins + box ring, flat two-sided plates
            ca, sa = np.cos(np.pi / 4 + a * np.pi / 2), np.sin(np.pi / 4 + a * np.pi / 2)
            q = [(ca * r * 0.4, -h + 1, zc + sa * r * 0.4), (ca * r * 1.7, -h + 0.5, zc + sa * r * 1.7),
                 (ca * r * 1.7, -h + 4.5, zc + sa * r * 1.7), (ca * r * 0.6, -h + 6.5, zc + sa * r * 0.6)]
            n = (-sa, 0.0, ca)
            M.F.append(([M.add(v) for v in q], 159, False, n))
            M.F.append(([M.add(v) for v in q[::-1]], 159, False, (sa, 0.0, -ca)))
    elif kind == ST_RAIL:
        R = ROCKETS; n, dx, L, r, col = R['n'], R['dx'], R['L'], R['r'], R.get('col', 151)
        h = L / 2.0; zc = -r - R.get('drop', 1.0)
        for i in range(n):
            x0 = (i - (n - 1) / 2.0) * dx
            q0 = len(M.V)
            _lathe(M, [(h + 2.0, 0), (h, r), (-h, r)], R.get('sides', 4), col, zc)   # body + pointed head, closed base
            for k in range(q0, len(M.V)): M.V[k] = (M.V[k][0] + x0, M.V[k][1], M.V[k][2])
            if not R.get('post', True): continue
            # launcher post (zero-length stub) up to the wing: one thin two-sided plate
            q = [(x0, h - 3, zc + r), (x0, h - 6, zc + r), (x0, h - 6, 0.0), (x0, h - 3, 0.0)]
            M.F.append(([M.add(v) for v in q], 159, False, (1, 0, 0)))
            M.F.append(([M.add(v) for v in q[::-1]], 159, False, (-1, 0, 0)))
    elif kind == ST_AAM:
        import fa_weapons
        V, FF = fa_weapons.load(AAM.get('sh', 'SIDEM.SH'), AAM.get('L', 29))
        zc = -AAM.get('drop', 2.0)
        V = [(v[0], v[1], v[2] + zc) for v in V]
        for fl, col, q in FF:
            P_ = np.array([V[i] for i in q], float)
            n = np.cross(P_[1] - P_[0], P_[2] - P_[0]); n = n / (np.linalg.norm(n) or 1)
            M.F.append(([M.add(V[i]) for i in q], col, False, tuple(n)))
        pl = AAM.get('pylon', (8, -8))                      # launcher pylon: thin two-sided plate up to the wing
        q = [(0, pl[0], zc), (0, pl[1], zc), (0, pl[1] + 2, 0.0), (0, pl[0], 0.0)]
        M.F.append(([M.add(v) for v in q], 157, False, (1, 0, 0)))
        M.F.append(([M.add(v) for v in q[::-1]], 157, False, (-1, 0, 0)))
    else:
        _lathe(M, [(10, 3.0), (-12, 3.0)], 8, 151, -3.0)
        M.F = [(ids, ('pod',) if n[1] > 0.9 else 159 if n[1] < -0.9 else col, sm, n) for ids, col, sm, n in M.F]
    return M


# Kuoyi 2026-12-14 (I16 FAB-250, JU87/ME110 FAB-500 drawn as rocket pods): a JT store is a BOMB unless its short name
# is a rocket pod ('LAU-' = LAU-10/61, 'S-' = B8/B13/B32 S-8/S-5) or a torpedo ('Mk-1x' = MK13).  Was: only 'MK-8' =
# bomb, everything else a pod.  Same length as the old block (store_kind_fix.py patches built SHs in place).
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
        mov byte ptr [edi], {ST_BOMB}
        mov eax, dword ptr [edx + 5]
        test eax, eax
        jz fin
        cmp dword ptr [eax], 0x2d55414c
        je jp{{AAM_ASM}}
        cmp word ptr [eax], 0x2d53
        je jp
        cmp dword ptr [eax], 0x312d6b4d
        jne fin
        mov byte ptr [edi], {ST_TORP}
        jmp fin
    jp:
        mov byte ptr [edi], {ST_POD}
        nop
    fin:
        popad
        popfd
    """.replace('{AAM_ASM}', '' if not AAM else f'''
        cmp dword ptr [eax], 0x2d4d4941
        jne nam
        mov byte ptr [edi], {ST_AAM}
        jmp fin
    nam:'''), 0)[0])


def make_store_emit(si, hp, rank, dflt, pos, rail=False):
    def emit(a):
        body = store_x86(hp, rank, dflt); ph = struct.pack('<I', PH); assert body.count(ph) == 1
        a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
        a.abs.append((st + body.find(ph), 'SPIN_TBL', tbl_offsets()[2] + si))
        L_end = a.new('SE'); labs = []
        for k in (ST_TANK, ST_BOMB, ST_POD, ST_TORP) + ((ST_AAM,) if AAM else ()):
            L = a.new('SK'); labs.append((ST_RAIL if rail and k == ST_POD else k, L))
            a.emit(b'\x80\x3D'); a.abs32('SPIN_TBL', tbl_offsets()[2] + si); a.emit(bytes([k]))
            a.emit(b'\x75\x0B')
            a.f0_resume(L, 'RESUME')
        a.f0_resume(L_end, 'RESUME')
        for k, L in labs:
            a.label(L); a.c4((pos[0], pos[1], pos[2]), (0, 0, 0), 'part_ST%d' % k); a.jmp(L_end)
        a.label(L_end)
    return emit


def tiny_mesh():
    Md = Mesh(); Md.F.append(([Md.add((0, 0, 0)), Md.add((0, 1, 0)), Md.add((0, 0, 1))], 159, False, (1, 0, 0)))
    return Md


def store_gears():
    """parts ST1 (tank) ST2 (bomb) ST3 (pod) ST4 (torpedo) [ST5 rail rockets] always exist; slot i draws through the
    gear i's object (max 4 slots, 5 with ROCKETS)."""
    out = []
    kinds = (ST_TANK, ST_BOMB, ST_POD, ST_TORP) + ((ST_RAIL,) if ROCKETS else ()) + ((ST_AAM,) if AAM else ())
    assert len(STORES) <= 6, 'too many store slots'
    for i in range(len(kinds), len(STORES)):        # Kuoyi 2026-12-14: R2/L2 rocket pods on the rocket hardpoint ->
        nm, hp, rank, dflt, pos = STORES[i]          # extra draw objects; their own part is one tiny never-drawn face
        Md = Mesh(); Md.F.append(([Md.add((0, 0, 0)), Md.add((0, 1, 0)), Md.add((0, 0, 1))], 159, False, (1, 0, 0)))
        g = core.Gear('STX%d' % i, Md, (pos[0], pos[2], pos[1]), anim=False)
        g.emit_fn = make_store_emit(i, hp, rank, dflt, pos, rail=bool(ROCKETS) and nm in ('R2', 'L2'))
        out.append(g)
    for i, k in enumerate(kinds):
        if i < len(STORES):
            nm, hp, rank, dflt, pos = STORES[i]
            g = core.Gear('ST%d' % k, store_mesh(k) if not STORE_KINDS or k in STORE_KINDS else tiny_mesh(), (pos[0], pos[2], pos[1]), anim=False)
            g.emit_fn = make_store_emit(i, hp, rank, dflt, pos, rail=bool(ROCKETS) and nm in ('R2', 'L2'))
        else:
            g = core.Gear('ST%d' % k, store_mesh(k) if not STORE_KINDS or k in STORE_KINDS else tiny_mesh(), (0, 0, 0), anim=False)
            g.emit_fn = lambda a: None
        out.append(g)
    return out


# =============================================================================== paint
def darker(c, k=1):
    if 80 <= c < 160: e = (c // 16) * 16 + 15; return min(e, c + k)
    if 176 <= c < 192: return max(176, c - k)
    return c


def paint(path, png=None):
    from PIL import Image
    H = LAY['H']; R = LAY['REG']
    img = np.full((H, 256), 0xFF, np.uint8)
    for kind, v0 in R.items():
        rows = LAY['side_rows'] if kind[0] in 'RL' else LAY['top_rows']
        for r in range(rows):
            for u in range(256):
                s = (u + 0.5) / KS
                if kind[0] in 'RL':
                    a = ZTOP - (r + 0.5) / KS
                else:
                    a = (r + 0.5) / LAY['KX'] - LAY['SPAN']
                c = PAINT(kind, s, a, kind[0] == 'L')
                if POLISH_BASE: c = polish(kind, s, a, c, POLISH_BASE)
                if kind[0] in 'RL' and kind[1] == '1': c = darker(c, 1)
                img[v0 + r, u] = c
    pv = LAY['prop']
    tipc = PROPS[0].get('tip') if PROPS else None
    nb = PROPS[0]['n'] if PROPS else 3
    for k in range(3):
        u0 = 64 * k; c = 31.5
        for y in range(64):
            for x in range(64):
                dx, dy = x - c, y - c; rr = np.hypot(dx, dy)
                if rr > 31.5: continue
                a = np.degrees(np.arctan2(dy, dx)) + k * 40
                ph = a % (360.0 / nb)
                blade = ph < 14 and rr > 4
                tip = rr > 28.5 and ph < 14
                if tip and tipc is not None: img[pv + y, u0 + x] = tipc
                elif blade: img[pv + y, u0 + x] = 158 if (x + y) % 2 == 0 or ph < 8 else 0xFF
                elif (x * 7 + y * 3 + k) % 5 == 0 and rr > 6: img[pv + y, u0 + x] = 157
    for kind, (u0, v0, sz) in HUBS.items():
        cc = (sz - 1) / 2.0
        for y in range(sz):
            for x in range(sz):
                dx, dy = x - cc, y - cc; rr = np.hypot(dx, dy); a = np.arctan2(dy, dx)
                if rr > cc + 0.3: col = 0xFF
                elif rr > 0.70 * cc: col = 159 if rr < cc - 1.2 else 157
                elif rr > 0.62 * cc: col = HUB_COL + 2
                elif rr < 0.16 * cc: col = HUB_COL + 3
                else:
                    kk = (a / (2 * np.pi) * 5) % 1.0
                    hole = abs(kk - 0.5) < 0.17 and 0.30 * cc < rr < 0.55 * cc
                    col = 159 if hole else HUB_COL
                img[v0 + y, u0 + x] = col
    u0, v0, sz = LAY['pod']; cc = (sz - 1) / 2.0
    holes = [(0, 0)] + [(3.2 * np.cos(a), 3.2 * np.sin(a)) for a in np.arange(6) * np.pi / 3] + \
            [(5.8 * np.cos(a), 5.8 * np.sin(a)) for a in np.arange(12) * np.pi / 6 + 0.26]
    for y in range(sz):
        for x in range(sz):
            rr = np.hypot(x - cc, y - cc)
            col = 155 if rr > 6.6 else 153
            if any(np.hypot(x - cc - hx, y - cc - hy) <= 0.95 for hx, hy in holes): col = 159
            img[v0 + y, u0 + x] = col
    if bdonor(): m17_pic(img)
    else:
        f51 = readpic(os.path.join(REPO, 'PIC', '_F51.PIC'))
        for (a, b), d in zip(F51_ROWS, LAY['f51']): img[d:d + b - a + 1, :] = f51[a:b + 1, :256]
        frame_recolour(img, LAY['f51'][0])
        glint_shift(img, LAY['f51'][0])
    write_pic(path, img)
    if png:
        b = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
        if max(b) < 64: b = bytes(min(255, x * 4) for x in b)
        im = Image.fromarray(img, 'P'); im.putpalette(list(b)); im.convert('RGB').resize((256 * 3, H * 3), 0).save(png)


def frame_colour():
    """canopy frame colour = the body top colour at the cockpit (Kuoyi 2026-12-11: dark schemes like the D3A want
    green frames, the F51 blue-grey only suits some, e.g. P-47).  CK fcol: palette index, or None = keep F51 blue."""
    if not CK: return None
    if 'fcol' in CK: return CK['fcol']
    try: c = PAINT('T', CK['s0'] + 1.0, 0.0, False)
    except Exception: return None
    return c if isinstance(c, int) and 0 < c < 255 else None


def frame_recolour(img, d16, col=None):
    """recolour the F51 canopy frame texels (78/79 dark, 129/131 light) inside the glass texture block
    (F51 u 130..211, v 57..81; F51 row 16 sits at PIC row d16); glass (255) and glints stay."""
    col = frame_colour() if col is None else col
    if col is None: return
    blk = img[d16 + 57 - 16:d16 + 82 - 16, 130:212]
    m = {78: darker(col, 2), 79: darker(col, 1), 131: col, 129: col}
    out = blk.copy()
    for k, v in m.items(): out[blk == k] = v
    img[d16 + 57 - 16:d16 + 82 - 16, 130:212] = out
    print('canopy frame colour', col)


def glint_shift(img, d16, dv=None):
    """move the white canopy glints (texels 47/48/145..149) dv rows down the F51 glass block: on the hood the glass
    v grows from the sill up over the top to the centre line, so +dv pulls the two top glints toward the centre
    (Kuoyi 2026-12-11 ME163: the glints on the canopy corners made the hood look too wide).  CK glint=dv."""
    if dv is None and not CK: return
    dv = CK.get('glint') if dv is None else dv
    if not dv: return
    r0, r1 = d16 + 57 - 16, d16 + 82 - 16
    blk = img[r0:r1, 130:212].copy()
    m = np.isin(blk, (47, 48, 145, 146, 147, 148, 149))
    out = blk.copy(); out[m] = 255
    ys, xs = np.where(m)
    for y, x in zip(ys, xs):
        if y + dv < blk.shape[0] and out[y + dv, x] == 255: out[y + dv, x] = blk[y, x]
    img[r0:r1, 130:212] = out
    print('canopy glints moved', dv, 'rows')


HUB_COL = 133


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


# ---- paint helpers for specs
def on(a, b, h): return abs(a - b) < h


def chord_s(x, f):
    le, te, t, z = wing_sec(x); return le + f * (te - le)


def seam_wing_generic(s, ax, bottom, hs=0.07, hx=0.11, panels=(), flap=True):
    """generic WWII wing seams: aileron + flap hinge line at AIL_F chord, aileron ends, spar at 40 %, chordwise panels."""
    le, te, t, z = wing_sec(ax)
    if not (le - 0.01 <= s <= te + 0.01) or fdx(ax) < fus_w(s) + 0.1: return None
    f = (s - le) / max(te - le, 0.1)
    if AIL_X[0] - 0.05 < ax < AIL_X[1] + 0.05 and on(s, chord_s(ax, AIL_F), hs): return 'L'
    if flap and ax < AIL_X[0] and on(s, chord_s(ax, AIL_F), hs) and fdx(ax) > fus_w(s) + 0.3: return 'L'
    if f > AIL_F and any(on(ax, p, hx) for p in AIL_X): return 'L'
    if on(s, chord_s(ax, 0.40), hs) and ax < WING[-1][0] - 0.6: return 'F'
    if f < AIL_F and any(on(ax, p, hx) for p in panels): return 'F'
    return None


# Kuoyi 2026-12-17 (F86F "鋁原色"): FA draws texels unlit, so a plain light-grey skin (146/147) reads WHITE in game.
# The best polished metal in FA is f10a.SH's rear fuselage: every facet ring gets its own shade from the bright
# grey (47/48) and sky-blue (128-133) / blue-grey (78/79) ramps, i.e. a baked chrome reflection.  polish() turns a
# plain SILVER texel into that look: round fuselage = shade by facet angle from the top (0) to the bottom (180 deg),
# flat parts (wings, tail, fin) = silver-grey with a soft sky streak.  Seam texels (darker SILVER) stay seams.
POLISH_BASE = None                    # spec: the plain natural-metal index (e.g. SILVER) -> polish() applied to every texel
POLISH_BANDS = [(18, 78), (34, 130), (50, 48), (64, 129), (82, 131), (98, 151), (118, 154), (140, 79), (160, 149), (181, 48)]


def _chrome(th, d=0):
    for i, (lim, c) in enumerate(POLISH_BANDS):
        if th < lim:
            if d and i + 1 < len(POLISH_BANDS) and lim - th < 2.5: return POLISH_BANDS[i + 1][1]   # 1-texel dither
            return c
    return POLISH_BANDS[-1][1]


def polish(kind, s, a, c, base, flat=150, flat_lo=152, streak=147):
    """c = the spec's texel; base = its plain silver index.  Returns the polished texel."""
    seam = c != base and c in (darker(base, 1), darker(base, 2))
    if c != base and not seam: return c
    S = [f[0] for f in FUS]
    d = (int(s * 8) + int(a * 8)) & 1
    if kind[0] in 'RL':
        on_fus = S[0] <= s <= S[-1] and fus_zb(s) - 0.05 <= a <= fus_zt(s) + 0.05
        if on_fus:
            zt, zb = fus_zt(s), fus_zb(s); zc = ring_c(s, zt, zb)
            h = (a - zc) / max(zt - zc, 1e-6) if a >= zc else -(zc - a) / max(zc - zb, 1e-6)
            th = 90 - np.degrees(np.arcsin(np.clip(h, -1, 1)))
            out = _chrome(th, d)
        else:
            out = flat if d or (s * 2) % 7 > 1 else flat - 1      # fin / flat sides: silver-grey, faint grain
    else:
        bottom = kind[0] == 'B'; ax = abs(a); w = fus_w(s); af = fdx(a)
        if w > 0.05 and af < w + 0.15:
            th = np.degrees(np.arcsin(np.clip(af / w, 0, 1)))
            out = _chrome(180 - th if bottom else th * 0.9, d)
        elif bottom: out = flat_lo
        else:                                               # wing / tail top: chordwise LE-bright -> TE-grey
            try:
                le, te, t, z = wing_sec(ax); f = (s - le) / max(te - le, 0.1)
            except Exception: f = 0.5
            out = (flat - 2 if f < 0.18 else flat - 1 if f < 0.4 else flat if f < 0.75 else flat + 1)
            if streak and abs((s - le if 0 <= f <= 1 else 99) - 0.45 * (te - le) - (ax - 9.0) * 0.35) < 0.35: out = streak
    if seam: return 155 if out < 80 or out >= 128 and out < 140 else darker(out, 2)
    return out


def seam_col(base, k, light=None):
    if not k: return base
    return darker(base, 2 if k == 'L' else 1)


_GLYPHS = {}


def text_at(txt, ds, dz, H, edge=0.06, font='DejaVuSans-Bold.ttf'):
    """white-on-edge text test: (ds, dz) ft from the text centre, H = glyph height (ft).  1 fill, 3 edge, 0 none."""
    key = (txt, H, font)
    if key not in _GLYPHS:
        from PIL import Image, ImageDraw, ImageFont
        px = 40
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + font, int(H * px * 1.35))
        im = Image.new('L', (int(H * px * 1.2 * max(1, len(txt)) + 20), int(H * px * 1.8)), 0)
        ImageDraw.Draw(im).text((0, 0), txt, fill=255, font=f)
        m = np.array(im) > 127; ys, xs = np.nonzero(m)
        _GLYPHS[key] = (m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], px)
    m, px = _GLYPHS[key]; h, w = m.shape; k = h / H
    def at(a, b):
        i, j = int((H / 2 - b) * k), int((a + w / k / 2) * k)
        return 0 <= i < h and 0 <= j < w and m[i, j]
    if at(ds, dz): return 1
    if edge and any(at(ds + p_, dz + q) for p_, q in ((edge, 0), (-edge, 0), (0, edge), (0, -edge))): return 3
    return 0


def mottle(s, a, seed=0, scale=0.9, frac=0.35):
    """soft blotch pattern (0/1) from a few sine waves (camouflage mottle / splinter without randomness)"""
    v = (np.sin(s / scale * 1.7 + seed) * np.sin(a / scale * 2.3 + 1.3 * seed) + 0.6 * np.sin((s + a) / scale * 1.1 + 2 * seed)
         + 0.4 * np.sin((s - 1.7 * a) / scale * 2.9 + seed * 0.7))
    return v > (1.0 - 2.4 * frac)


def wing_skin(x, s):
    """upper / lower wing skin z (ft) at span x, station s (AF6 section as wing_ring draws it)"""
    le, te, t, z = wing_sec(x); f = (s - le) / (te - le); tt = max(t * U, 1.2) / U
    fr = [a[0] for a in AF6]
    return z + np.interp(f, fr, [a[1] for a in AF6]) * tt * 0.8, z + np.interp(f, fr, [a[2] for a in AF6]) * tt * 0.8


def nacelle(M, x, z, prof, K=8):
    """engine nacelle that does not pass through the wing: inside the chord its ring is split into a pod above the
    upper skin and a pod below the lower skin (no BSP splits against the wing, Bf 110 / twins)"""
    le, te, t, zw = wing_sec(abs(x))
    rings = []
    for s, w, h, dz in prof:
        r = geo.ring_pts((S0 - s) * U, w * U, (z + dz + h) * U, (z + dz - h) * U, (z + dz) * U, K, 2.0, 2.0)
        if le + 0.15 < s < te - 0.15:
            top, bot = wing_skin(abs(x), s)
            q = []
            for k, (px, py, pz) in enumerate(r):
                c = np.cos(2 * np.pi * k / K)
                pz = max(pz, (top + 0.04) * U) if c >= -1e-9 else min(pz, (bot - 0.04) * U)
                q.append((px, py, pz))
            r = q
        rings.append([(p[0] + x * U, p[1], p[2]) for p in r])
    a, b = prof[0], prof[-1]
    geo.loft(M, rings, 'BODY', False, P(a[0] - 0.1, x, z + a[3]), P(b[0] + 0.2, x, z + b[3]))


def _h01(i, j, k):
    v = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


def splinter(s, a, c1, c2, seed=0, cell=3.0):
    """Luftwaffe splinter camouflage: straight-edged irregular patches (Voronoi cells of a jittered grid in the
    (s, a) plane, a = z on the sides / |x| on top), coloured c1 / c2 per cell"""
    i0, j0 = int(np.floor(s / cell)), int(np.floor(a / cell))
    best, col = 1e9, c1
    for i in range(i0 - 1, i0 + 2):
        for j in range(j0 - 1, j0 + 2):
            px = (i + 0.15 + 0.7 * _h01(i, j, seed)) * cell; py = (j + 0.15 + 0.7 * _h01(i, j, seed + 7)) * cell
            d = (s - px) ** 2 + (a - py) ** 2
            if d < best: best, col = d, (c1 if _h01(i, j, seed + 13) < 0.5 else c2)
    return col


def wing_cross_at(s, ax, xc, H, fn):
    sc = chord_s(xc, 0.45)
    return fn(s - sc, ax - xc, H)


# =============================================================================== build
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


THIN_TRI = 2.0                 # Kuoyi 2026-12-11 (LANCA / P51D / P40 crashed in the external view): split every 4+ corner
                               # body face with a corner < THIN_TRI units off its neighbours' line (FA's eye-space rounding
                               # makes it concave -> flat filler 0x4C6ECC crash) into triangles here, so the emulator
                               # crash fix afterwards has few faces left; 0 = off (old bytes)


def thin_tri(M, T):
    from sh_crashfix import metric, triangulate
    out, n = [], 0
    for ids, col, sm, nh in M.F:
        if len(ids) > 3:
            V = np.round(np.array([M.V[i] for i in ids], float))
            if metric(V) < T:
                for a, b, c in triangulate(V): out.append(([ids[a], ids[b], ids[c]], col, sm, nh))
                n += 1; continue
        out.append((ids, col, sm, nh))
    M.F = out
    print('thin faces triangulated (crash fix):', n)


def body_mesh():
    M = Mesh()
    fuselage(M); wings(M); fin_sink(M); tail(M)
    if EXTRA: EXTRA(M)
    classify(M)
    dedupe(M)
    G.triangulate_nonplanar(M, 0.25)
    G.drop_flat(M)
    wing_decals(M)
    CockpitOrder.pending = cockpit_faces(M)
    global BODY_M
    BODY_M = M
    if BAY:                        # door quads -> ids after dedupe (positions are unchanged)
        key = {tuple(int(round(c)) for c in v): i for i, v in enumerate(M.V)}
        for sd, (q, h, w) in list(BAY_STRIPS.items()):
            if isinstance(q[0], tuple): q = [key[tuple(int(round(c)) for c in p)] for p in q]
            BAY_STRIPS[sd] = (q, h, w)
    return M


def dump_mesh(path, M, gears):
    """world-space polygons for the overlay / preview (main mesh + parts at rest)"""
    polys = [[list(M.V[i]) for i in f[0]] for f in M.F if not (isinstance(f[1], int) and f[1] == 0)]
    for g in gears:
        if g.name.startswith('ST') or g.name.startswith('BLADES'): continue
        px, py, pz = g.pos; h = PARTS.get(g.name, (None, 0.0))[1]
        c, s_ = np.cos(h), np.sin(h)
        for f in g.M.F:
            pl = []
            for i in f[0]:
                x, y, z = g.M.V[i]
                if g.name in PARTS and len(PARTS[g.name]) > 2: pl.append(list(to_world(g.name, (x, y, z)))); continue
                pl.append([px + x * c + y * s_, py - x * s_ + y * c, pz + z])
            polys.append(pl)
    json.dump(dict(U=U, S0=S0, polys=polys), open(path, 'w'))


def build(outdir, name=None):
    name = name or NAME
    os.makedirs(outdir, exist_ok=True)
    layout()
    core.WHEELS.clear(); core.CAMBER.clear(); core.GROUPS.clear(); core.GROUP_PRE.clear(); core.GROUP_ZMIN.clear()
    core.FORCE.clear(); PARTS.clear(); core.CAMBER_BAND = 0; BAY_STRIPS.clear()
    core.ROOT_FLOW = bool(ROOT_FLOW)
    core.PRE_EMIT[:] = ([make_smoke_emit()] if SMOKE else []) + ([make_tv_emit()] if TV else [])
    if FORCE_X:                    # twins: root planes |x| = FORCE_X split off each engine side (nacelle BSP blow-up)
        core.FORCE[:] = [((1.0, 0.0, 0.0), FORCE_X * U), ((-1.0, 0.0, 0.0), FORCE_X * U)]
    core.SPIN_TBL_SIZE = tbl_offsets()[2] + 16 + (128 if FOLD else 0)
    for k, (r, hw) in WHEELS_FT.items(): core.WHEELS[k] = (r * U, max(1, int(round(hw * U))))
    core.HUB_UV = dict(HUBS)
    M = body_mesh()
    discs = []
    for pr in PROPS:
        hub = tuple(int(round(c)) for c in P(pr['s'], pr['x'], pr['z']))
        R = pr['R'] * U
        discs.append((hub, [M.add((hub[0] + dx, hub[1], hub[2] + dz)) for dx, dz in ((-R, R), (R, R), (R, -R), (-R, -R))]))
    print('verts', len(M.V), 'faces', len(M.F))
    gears = make_gears(); merge_fixed(M)
    Vr = [tuple(int(round(x)) for x in p) for p in M.V]
    agl = int(round(-GZ * U + 8)) << 8
    pv = LAY['prop']
    for k, (pr, (hub, ids)) in enumerate(zip(PROPS, discs)):
        Gb = core.Gear('BLADES%d' % k, blades_mesh(pr) if pr.get('blades_of') is None else tiny_mesh(), hub, anim=False)
        Gb.emit_fn = make_prop_emit(k, hub, ids, lambda: Vr, agl, [(0, pv, 64), (64, pv, 64), (128, pv, 64)])
        gears.append(Gb)
    if FOLD: gears = fold_gears() + gears
    gears = ctl_gears() + vtail_gears() + bay_gears() + gears    # control surfaces right after the tree (C4 rel16 range; stable_part wrappers)
    if STORES: snug_slots(M); gears += store_gears()
    out = os.path.join(outdir, name + '.SH')
    paint(os.path.join(outdir, '_' + BASE + '.PIC'), os.path.join(outdir, 'pic_preview.png'))
    dump_mesh(os.path.join(outdir, 'mesh.json'), M, gears)
    core.PARTS_FIRST = set(x for x in os.environ.get('WW2_PARTS_FIRST', '').split(',') if x)
    core.TRAMP = os.environ.get('WW2_TRAMP') == '1'
    core.THIN_T = float(os.environ.get("WW2_THIN", THIN_TRI))
    donor_sh = os.path.join(REPO, 'SH', DONOR)
    if BAY:                        # Kuoyi 2026-12-21 (YF-23 bay): the container needs FA's bay variables as imports
        sys.path.insert(0, os.path.join(SH_DIR, 'f35'))
        from f35_imports import add_imports
        d_, _ = add_imports(open(donor_sh, 'rb').read(), ['_PLbayOpen', '_PLbayDoorPos'])
        donor_sh = os.path.join('/tmp', 'ww2auto_%s_bay.SH' % os.path.splitext(DONOR)[0]); open(donor_sh, 'wb').write(d_)
    try:
        core.build(donor_sh, out, M, gears, [], pic_name='_' + BASE + '.PIC',
                   smooth_ok=lambda c: False, grow=GROW, ground=int(round(GZ * U)) + SINK)
    except AssertionError as e:    # a part the tree reaches beyond the C4 rel16 range: rerun with it in front of the tree
        a = e.args[0] if e.args else None
        if isinstance(a, tuple) and str(a[0])[:1] in 'ET' and str(a[0])[1:].isdigit() and not core.TRAMP:
            print('tree jump out of rel16 range %r: rerun with node trampolines' % (a,)); sys.stdout.flush()
            os.environ['WW2_TRAMP'] = '1'; os.execv(sys.executable, [sys.executable] + sys.argv)
        if not (isinstance(a, tuple) and str(a[0]).startswith(('part_', 'wheel_'))) or len(core.PARTS_FIRST) > PARTS_FIRST_MAX: raise
        if str(a[0]).startswith(('part_AIL', 'part_EL', 'part_RUD')): raise SystemExit('C4 range: control part %s too far from the tree (stable_part needs it after the tree): cut faces %r' % (a[0], a))
        nm = a[0][5:] if a[0].startswith('part_') else a[0]
        add = {nm}
        if nm in core.PARTS_FIRST:                 # a shared wheel now too far from the parts behind the tree: move
            add = {g.name for g in gears if g.name[:1] in 'MNT' and not g.name.startswith('BLADES')}   # all gear legs too
            if add <= core.PARTS_FIRST: raise SystemExit('C4 range: %s still out of range in front of the tree: %r' % (nm, a))
        pf = sorted(core.PARTS_FIRST | add); print('C4 range: rerun with parts %s in front of the tree' % pf)
        sys.stdout.flush(); os.environ['WW2_PARTS_FIRST'] = ','.join(pf)
        os.execv(sys.executable, [sys.executable] + sys.argv)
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
    print('header: radius', R, 'trailer', R << 8)


def load_spec(path):
    g = globals()
    # Kuoyi 2026-12-12 preferences (his hand-tuned 25 planes): defaults a spec can override
    g['GEAR_SHORT'] = 0.12      # gear legs this fraction shorter than the drawing (>= 1 unit; tail wheel >= 2 units)
    g['RUDDER_INSET'] = 0.0     # rudder top flush with the fin outline (static-at-rest draw; was 1 unit = visible notch)
    if os.environ.get('WW2_LEGACY'):   # rebuild the pre-2026-12-12 geometry (to port Kuoyi's hand edits onto a new tree)
        g['GEAR_SHORT'] = 0.0; g['RUDDER_INSET'] = 1.0
    exec(compile(open(path).read(), path, 'exec'), g)
    co = os.environ.get('WW2_CONORMAL') or g.get('ORDER_CONORMAL')   # 2026-12-17 MIG15 tank over the tail: a thin side face
    if co: bsp.CO_NORMAL = float(co); print('order CO_NORMAL', bsp.CO_NORMAL)  # inside the EPS band of a plane is not 'coplanar'
    if g.get('ORDER_EPS') and not os.environ.get('WW2_EPS'):   # spec painter-order tolerance (P38: 2.5 to fit)
        bsp.EPS = float(g['ORDER_EPS']); print('order EPS', bsp.EPS)
    shorten_gear(g)
    if os.environ.get('WW2_NOFLAP'): g['FLAP'] = None   # reference build for editcheck/rest_same.py (make.sh)
    if os.environ.get('WW2_KFUS'):     # lighter fuselage when the crash-fix triangles don't fit (rebuild_fix.sh)
        g['K_FUS'] = max(6, g['K_FUS'] - int(os.environ['WW2_KFUS'])); print('K_FUS lowered to', g['K_FUS'])
    map_store_hps(os.path.join(os.path.dirname(os.path.abspath(path)), '..', 'pt', g['NAME'] + '.json'))


def shorten_gear(g):
    """Kuoyi 2026-12-12: true-to-drawing gear looks too long in game; he raised the wheels 1-5 units (main) and
    2-3 units (tail wheel) on 23 of 25 planes.  Raise main / nose axles by GEAR_SHORT x leg length (whole units,
    at least 1) and the ground line GZ with them; shorten a tail-wheel leg by 15 % (at least 2 units)."""
    gs = g.get('GEAR_SHORT') or 0
    G_ = g.get('GEAR') or {}
    if not gs or not G_: return
    U_ = g['U']; dmain = None
    for key in ('main', 'nose'):
        legs = G_.get(key, [])
        for mg in (legs if isinstance(legs, list) else [legs]):
            pv, ax = np.array(mg['pivot'], float), np.array(mg['axle'], float)
            d = max(1, int(round(gs * np.linalg.norm(pv - ax) * U_))) / U_
            mg['axle'] = (ax[0], ax[1], ax[2] + d)
            if key == 'main': dmain = d if dmain is None else min(dmain, d)
    tg = G_.get('tail')
    if tg and tg.get('len'):
        tg['len'] = tg['len'] - max(2, int(round(0.15 * tg['len'] * U_))) / U_
    if dmain: g['GZ'] = g['GZ'] + dmain; print('gear shortened %.2f ft (GEAR_SHORT %.2f), ground %.2f ft' % (dmain, gs, g['GZ']))


def map_store_hps(ptjson):
    """Kuoyi 2026-12-11 (two different WWII planes in one mission crashed in store_x86): the slot's hp MUST be the
    PT hardpoint index (store_x86 reads obj + [obj+0x114] + hp * 0x11).  An index past the PT's last hardpoint reads
    another object's memory -> garbage typedef pointer -> c0000005.  Centre slots ('C') take the first loc-0 store
    hardpoint, wing pairs ('R'/'L') the first loc-4 one; a slot with no such hardpoint is dropped."""
    if not STORES or not os.path.exists(ptjson): return
    hps = json.load(open(ptjson))['hardpoints']
    def find(loc, nth=0):
        for i, h in enumerate(hps):
            if h['loc'] == loc and h['flags'] not in ('8', 'c') and not h['type'].upper().endswith('.SEE'):
                if nth == 0: return i
                nth -= 1
        return None
    out = []
    for nm, hp, rank, dflt, pos in STORES:
        i = find(0 if nm == 'C' else 4, 1 if nm in ('R2', 'L2') else 0)   # R2/L2: the rocket hardpoint
        if i is None: print('store slot', nm, 'dropped: no PT hardpoint for it'); continue
        if i != hp: print('store slot', nm, 'hp', hp, '->', i, '(PT index)')
        out.append((nm, i, rank, dflt, pos))
    STORES[:] = out


if __name__ == '__main__':
    load_spec(sys.argv[1])
    build(sys.argv[2], *(sys.argv[3:4]))
