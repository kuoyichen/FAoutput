# Grumman A-6 Intruder shared geometry (A6A.py / A6E.py exec this file, then add their own livery).
# Kuoyi 2026-12-22: "同時修改 A6 A8 開始修改，依據線圖，可以增補點與面 ... 要有五個掛點和派龍（一個是中央掛點）拿之前 F18
# 的掛載物來用（不用鳳凰飛彈）要能折翼，要有可動翼面，國徽用原廠的 ... 保留原來的兩架飛機，名字用不一樣的 A6A 和 A6E".
# The stock A6.SH / A8.SH are kept untouched; A6A / A6E are built NEW with ww2auto from Kuoyi's line drawing (like the
# F9F / F11F / YF-23) so the fold, moving surfaces and the five store stations are generated with the static-at-rest
# rule; the canopy + both crew are the stock A6.SH's own (CK donor 'A6', a6_cockpit.json).
# Refs (/mnt/project-files/a6/ref): A6_line.png (442 x 694 3-view: side nose RIGHT, top nose RIGHT, sections A-E),
# A6E_color.png (A-6E tactical grey), A6A_top.png / A6A_34.png (gull grey / white, yellow nose), A6_fold_photo.png,
# A6E_fold3d.png (outer panels fold up and inward, ~120 deg).
# Measured on A6_line.png: side nose tip x 427.5 y 128, tail end x 14.2 -> 413.3 px = 54.75 ft (A-6E 16.69 m) ->
# 7.55 px/ft, z 0 = y 120; top view nose x 425, centre line y 421, 7.49 px/ft, half span 195.6 px = 26.1 ft (real
# 26.5) -> SPAN_K 1.016.  Fold hinge |x| 12.3 ft (chord line on the top view; folded span 25 ft 4 in).
# Real: length 54 ft 9 in, span 53 ft, height 16 ft 2 in, wing 529 ft2, 2 x J52-P-8B 9,300 lbf.
SIGNED_TB = True
LENGTH = 54.75
S0 = 27.0
PPF = 7.55
TPF = 7.49
def _zy(y): return (120 - y) / PPF


#        s      w     zt          zb        n_up n_lo
FUS = [(0.00, 0.12, -0.95, -1.15, 2.0, 2.0),            # radome tip
       (0.33, 0.95, _zy(122.5), _zy(134.0), 2.0, 2.0),
       (1.00, 1.55, _zy(118.3), _zy(141.7), 2.0, 2.0),
       (3.25, 2.50, _zy(111.7), _zy(146.7), 2.0, 2.2),
       (5.40, 3.20, _zy(108.0), _zy(149.7), 2.2, 2.4),    # windscreen base
       (7.00, 3.25, 1.55, _zy(150.0), 3.0, 2.6),
       (7.30, 4.10, 1.55, -3.80, 3.0, 2.6),         # intake lips (width step = black intake faces)
       (10.5, 4.10, 1.50, -3.55, 3.0, 2.8),
       (13.45, 4.25, 1.45, -3.35, 3.0, 2.8),        # canopy rear
       (13.75, 4.25, 4.55, -3.35, 2.2, 2.8),        # spine behind the canopy
       (16.9, 3.60, _zy(85.5), -3.30, 2.2, 2.8),
       (20.9, 3.30, _zy(91.0), -3.30, 2.2, 2.8),
       (24.2, 3.10, _zy(97.0), -3.25, 2.2, 2.6),
       (28.2, 3.05, _zy(98.0), -2.85, 2.2, 2.4),
       (30.0, 3.00, _zy(98.5), _zy(139.5), 2.2, 2.3),    # J52 exhausts (width step = black nozzle faces)
       (30.5, 2.40, _zy(98.7), _zy(138.5), 2.1, 2.2),
       (32.8, 2.30, _zy(99.0), _zy(137.0), 2.0, 2.1),
       (36.1, 2.00, _zy(100.0), _zy(136.0), 2.0, 2.0),
       (40.1, 1.60, _zy(100.5), _zy(132.0), 2.0, 2.0),
       (43.4, 1.30, _zy(101.0), _zy(129.0), 2.0, 2.0),
       (46.0, 1.00, _zy(101.5), _zy(126.0), 2.0, 2.0),
       (48.7, 0.80, _zy(102.0), _zy(123.0), 2.0, 2.0),
       (51.2, 0.55, _zy(101.5), _zy(120.5), 2.0, 2.0),
       (53.6, 0.35, _zy(101.0), _zy(115.5), 2.0, 2.0),
       (54.75, 0.10, _zy(103.0), _zy(110.0), 2.0, 2.0)]  # tail cone
K_FUS = 7

# ------------------------------------------------------------------ wing (drawing ft, x scaled by SPAN_K)
SPAN_K = 1.016
HINGE = 12.4                     # fold hinge |x| (ft, after SPAN_K)
def _le(x):
    xd = x / SPAN_K
    if xd >= 5.6: return 17.22 + 0.5108 * (xd - 8.95)
    return 15.51 - (5.6 - xd) * 1.0                          # root fillet into the intake cheek
def _te(x): return 28.34 + 0.130 * (x / SPAN_K - 3.7)
WZ = -1.0
def _z(x): return WZ
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(3.0, 1.40), (5.7, 1.25), (HINGE, 0.85), (26.5, 0.40)]]      # (8.6 / 19.0 dropped: linear, CODE room)
AIL_X = (0.0, 0.0)               # A-6: roll by spoilers (flaperons), no ailerons
FLAP = dict(x0=3.0, deg=35)      # single-slotted flaps, root -> fold hinge
ORDER_CONORMAL = 0.95

# ------------------------------------------------------------------ tail
# fin (side view): LE root s 43.4 -> rounded top s 48.3..53.4 z ~10 -> rudder TE down to the tail cone; hinge s 51.5
FINS = [dict(x=0.0, hinge=51.5,
             out=[(43.4, 2.45), (47.35, 8.38), (48.28, 9.27), (50.0, 9.93), (53.44, 10.07), (53.7, 8.2),
                  (54.53, 2.65), (54.3, 2.15), (49.0, 2.35)])]
# all-moving stabilator (top view: LE root s 43.1, tip s 48.6..51.4 at |x| 10.3, TE root s 49.9), low on the tail
TP = dict(z=0.9, hinge=47.6, x0=1.2, lens=False, allmove=True,
          out=[(43.1, 0.0), (43.1, 1.3), (48.6, 10.3), (49.3, 10.45), (51.4, 10.3), (50.0, 1.3), (50.0, 0.0)])

# ------------------------------------------------------------------ fold (outer panels up and over, ~120 deg)
FOLD = dict(x=HINGE, roll=120.0)

# ------------------------------------------------------------------ engine keels (J52 nacelles under the cheeks)
KEEL_X, KEEL_Z = 2.35, -3.15
KEEL = [(7.6, 0.45, 0.40, 0.75), (9.5, 1.10, 1.00, 0.15), (12.5, 1.25, 1.20, 0.0), (26.0, 1.25, 1.20, 0.0),
        (29.0, 1.05, 0.95, 0.25), (30.3, 0.85, 0.75, 0.45)]
NOZ_COL = 159

# ------------------------------------------------------------------ gear / hook / probe
WHEELS_FT = {'M': (1.50, 0.46), 'T': (0.85, 0.30)}
GZ = -7.0                        # +3 % on the real height: the centre tank needs deck clearance
GEAR = dict(main=[dict(pivot=(22.0, 5.45, -1.55), axle=(22.6, 5.45, GZ + 1.5), fold='in', door=True)],
            nose=dict(pivot=(4.6, 0.0, -3.7), axle=(4.0, 0.0, GZ + 0.85), fold='aft'))
HOOK = dict(s=46.5)
PROPS = []
# stock A-6E canopy (A6 units): windscreen base front fwd 44 up 9 -> s 5.4 z 1.59; rear glass fwd 17 -> s 13.6;
# top up 21 -> z 4.75 (side view y 84)
CK = dict(donor='A6', kx=1.38, ky=0.93, kz=0.81, s0=5.4, z0=1.59, pilots=[0.0], snap=0.95, pz=0.0, floor_skin=True)

OVL = dict(img='/mnt/project-files/a6/ref/A6_line.png',
           side=dict(o=(427.5, 120), ppf=PPF, es=(-1, 0), box=(0, 30, 442, 170)),
           top=dict(o=(425, 421), ppf=TPF, es=(-1, 0), ea=(0, -1), box=(0, 215, 442, 694)))


# ------------------------------------------------------------------ extra body geometry
def _box(M, pts8, col='BODY'):
    """closed box from 8 points (4 top ring, 4 bottom ring), outward normals"""
    c = np.mean(pts8, 0)
    quads = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    for q in quads:
        Pp = np.array([pts8[i] for i in q], float)
        n = np.cross(Pp[1] - Pp[0], Pp[2] - Pp[0]); n /= (np.linalg.norm(n) or 1)
        f = list(q)
        if np.dot(n, Pp.mean(0) - c) < 0: n = -n; f = f[::-1]
        M.F.append(([M.add(tuple(pts8[i])) for i in f], col, False, tuple(n)))


PYLONS = []                       # (x ft, s front, s rear, depth ft below the skin) filled below


def pylon(M, x, s0, s1, depth, half=0.22):
    """Aero 7 style wing / centre pylon: thin box from inside the skin down to depth below it"""
    if abs(x) < 0.1:
        ztop = -1.6; zb = fus_zb((s0 + s1) / 2) + 0.0
        top = zb + 1.0; bot = zb - depth
    else:
        tp, bt = wing_skin(abs(x), (s0 + s1) / 2)
        top = bt + 0.3; bot = bt - depth
    pts = []
    for z in (top, bot):
        for s, w in ((s0 + (0.6 if z == bot else 0.0), half), (s1 - (0.4 if z == bot else 0.0), half),
                     (s1 - (0.4 if z == bot else 0.0), -half), (s0 + (0.6 if z == bot else 0.0), -half)):
            pts.append(P(s, x + w, z))
    # sides + bottom + front only (top is inside the skin, rear end 0.44 ft wide): CODE room
    for q in ((0, 1, 5, 4), (3, 7, 6, 2), (4, 5, 6, 7), (0, 4, 7, 3)):
        Pp = np.array([pts[i] for i in q], float); c = np.mean(pts, 0)
        n = np.cross(Pp[1] - Pp[0], Pp[2] - Pp[0]); n /= (np.linalg.norm(n) or 1); f = list(q)
        if np.dot(n, Pp.mean(0) - c) < 0: n = -n; f = f[::-1]
        M.F.append(([M.add(tuple(pts[i])) for i in f], 'BODY', False, tuple(n)))


def probe(M):
    """in-flight refuelling probe in front of the windscreen (side view: base s 6.3 z 2.1 -> up to s 3.3 z 4.4 ->
    forward to s 1.0 z 4.5): two-sided thin strips (stock A6 draws it the same way)"""
    pts = [(6.6, 1.9), (3.4, 4.35), (1.0, 4.5)]
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        for dz in (0.0,):
            q = [P(sa, 0, za - 0.2), P(sb, 0, zb - 0.2), P(sb, 0, zb + 0.2), P(sa, 0, za + 0.2)]
            M.F.append(([M.add(v) for v in q], 157, False, (1, 0, 0)))
            M.F.append(([M.add(v) for v in q[::-1]], 157, False, (-1, 0, 0)))


def keel(M, sx):
    rings = []
    for s, w, h, dz in KEEL:
        r = geo.ring_pts((S0 - s) * U, w * U, (KEEL_Z + dz + h) * U, (KEEL_Z + dz - h) * U, (KEEL_Z + dz) * U, 6, 2.0, 2.2)
        rings.append([(p[0] + sx * KEEL_X * U, p[1], p[2]) for p in r])
    a, b = KEEL[0], KEEL[-1]
    n0 = len(M.F)
    geo.loft(M, rings, 'BODY', False, P(a[0] - 0.3, sx * KEEL_X, KEEL_Z + a[3]), P(b[0] + 0.05, sx * KEEL_X, KEEL_Z + b[3]))
    # rear cap = J52 nozzle (black)
    for i in range(n0, len(M.F)):
        ids, col, sm, n = M.F[i]
        if n[1] < -0.95: M.F[i] = (ids, NOZ_COL, sm, n)


def EXTRA(M):
    for sx in (1, -1): keel(M, sx)
    probe(M)
    for x, s0, s1, d in PYLONS:
        for sx in ((1, -1) if x else (1,)): pylon(M, sx * x, s0, s1, d)


# ------------------------------------------------------------------ stores (F/A-18 set) + 5 pylons
MODERN = True
STORE_HP_EXACT = True
TANK_COL = 147
TANK_SIDES = 8
# Aero 1D 300 US gal tank: 17 ft, 2.0 ft diameter (units: fwd, r)
TANK_PROF = [(26, 0), (18, 2.4), (9, 3.1), (-12, 3.1), (-22, 1.8), (-26, 0)]
X_IN, X_OUT = 25 / U, 35 / U                 # wing pylons |x| 8.2 / 11.5 ft (x 25 / 35 units, PT hardpoints)
PYLONS = [(X_IN, 18.3, 25.8, 1.0), (X_OUT, 19.8, 27.0, 1.0), (0.0, 18.0, 26.0, 0.55)]
def _fwd(s): return int(round((S0 - s) * U))
# (name, PT hp, rank, default kind, (x, up, fwd) units): hp 3 centre, 4 / 5 inner L / R, 6 / 7 outer L / R
STORES = [('C', 3, 1, ST_TANK, (0, -12, _fwd(22.0))), ('L', 4, 1, ST_BOMB, (-25, -9, _fwd(22.0))),
          ('R', 5, 1, ST_BOMB, (25, -9, _fwd(22.0))), ('L2', 6, 1, ST_BOMB, (-35, -9, _fwd(23.4))),
          ('R2', 7, 1, ST_BOMB, (35, -9, _fwd(23.4)))]


# ------------------------------------------------------------------ factory national insignia (Kuoyi 2026-12-22 rule)
def ins_col(slot, c, du, dv, W, H):
    """E0 face colour: uv = (dot(p - o, eu), dot(p - o, ev)): u 0..127 across W ft along du, v 16..111 over H ft
    along dv (FA ROUND##.PIC star-and-bars band, like the stock F-14 / F-18 faces)"""
    du, dv, c = np.array(du, float), np.array(dv, float), np.array(c, float)
    eu = du * 127.0 / (W * U); ev = dv * 95.0 / (H * U)
    o = c - du * W * U / 2 - dv * H * U / 2 - dv * 16.0 * H * U / 95.0
    return ('ins', slot, tuple(o), tuple(eu), tuple(ev))


def fus_x(s, z):
    S = [f[0] for f in FUS]
    w, zt, zb, nu, nl = (float(np.interp(s, S, [f[k] for f in FUS])) for k in (1, 2, 3, 4, 5))
    zc = ring_c(s, zt, zb)
    h, n = (zt - zc, nu) if z >= zc else (zc - zb, nl)
    r = min(1.0, abs(z - zc) / max(h, 1e-6))
    return w * max(0.0, 1 - r ** n) ** (1 / n)


def _strips(M, pts_rows, col, nrm):
    for ra, rb in zip(pts_rows, pts_rows[1:]):
        q = [ra[0], ra[1], rb[1], rb[0]]
        Pp = np.array(q, float); g = np.cross(Pp[1] - Pp[0], Pp[2] - Pp[0])
        if np.dot(g, nrm) < 0: q = q[::-1]
        M.F.append(([M.add(tuple(v)) for v in q], col, False, tuple(nrm)))


def fus_star(M, s, z, W, H, side):
    """fuselage side insignia: 3 horizontal strips just outside the skin (x = max over the decal's s range + 0.12 ft)"""
    s0, s1 = s - W / 2, s + W / 2
    rows = []
    for zz in np.linspace(z - H / 2, z + H / 2, 4):
        x = max(fus_x(ss, zz) for ss in np.linspace(s0, s1, 5)) + 0.12
        rows.append([P(s0, side * x, zz), P(s1, side * x, zz)])
    slot = 3 if side < 0 else 4
    du = (0, -1, 0) if side < 0 else (0, 1, 0)
    col = ins_col(slot, P(s, side * (fus_x(s, z) + 0.12), z), du, (0, 0, 1), W, H)
    _strips(M, rows, col, (side, 0, 0))


def wing_star(M, xc, W, H, sx, top):
    """wing insignia (top-left = slot 3, bottom-right = slot 4, F-18 layout): chordwise strips 0.1 ft off the skin"""
    sc = chord_s(xc, 0.45)
    x0, x1 = xc - W / 2, xc + W / 2
    rows = []
    for ss in np.linspace(sc + H / 2, sc - H / 2, 4):
        zs = [wing_skin(xx, ss)[0 if top else 1] for xx in np.linspace(x0, x1, 5)]
        z = max(zs) + 0.1 if top else min(zs) - 0.1
        rows.append([P(ss, sx * x0, z), P(ss, sx * x1, z)])
    slot = 3 if top else 4
    dv = (0, 1, 0) if top else (0, -1, 0)
    zc = wing_skin(xc, sc)[0 if top else 1] + (0.1 if top else -0.1)
    col = ins_col(slot, P(sc, sx * xc, zc), (1, 0, 0), dv, W, H)
    _strips(M, rows, col, (0, 0, 1 if top else -1))


STAR_WING = (19.5, 4.9, 3.6)          # |x|, width (span), height (chord) ft: outer panel, A6A_top.png
STAR_FUS = (35.5, 0.45, 2.8, 2.05)    # s, z, width, height ft: aft fuselage (A6A_34.png)


def fold_extra(M, sx):
    """insignia on the folding outer panels: top of the LEFT wing, bottom of the RIGHT wing (US practice)"""
    xc, W, H = STAR_WING
    if sx < 0: wing_star(M, xc, W, H, sx, True)
    else: wing_star(M, xc, W, H, sx, False)


_extra_body = EXTRA


def EXTRA(M):
    _extra_body(M)
    s, z, W, H = STAR_FUS
    for side in (1, -1): fus_star(M, s, z, W, H, side)
PARTS_FIRST_MAX = 14

# light stores (CODE room), decimetres: (L, r, nose, sides, col, fins [(y_from_tail, root, span, tip)])
BOMB_LATHE = (22, 1.4)
LATHE_SHARE = True
STORE_STUBS_OUT = 'ST1'
MODERN_ALIAS = {ST_AAM: ST_AIM9, ST_AIM7: ST_AIM9, ST_JDAM: ST_LGB}       # the A-6 never carried AIM-7/AIM-120: drawn as AIM-9                                     # Mk-82
MODERN_LIGHT = {
    ST_AIM9: (29, 0.64, 3.0, 6, 144, [(0, 2.6, 1.6, 1.6), (23.5, 1.5, 1.1, 1.0)]),
    ST_AAM:  (37, 0.9, 3.5, 6, 144, [(0, 2.0, 1.3, 1.6), (17, 3.0, 1.0, 2.6)]),
    ST_AIM7: (37, 1.0, 4.0, 6, 144, [(0, 2.6, 2.0, 2.0), (17, 4.0, 2.3, 2.6)]),
    ST_ARM:  (42, 1.27, 5.0, 6, 144, [(0, 3.0, 1.8, 2.6), (21, 5.0, 2.0, 3.6)]),
    ST_LGB:  (37, 1.8, 9.0, 8, 155, [(0, 6.0, 2.4, 4.5), (31, 2.0, 1.1, 1.6)]),
    ST_JDAM: (38, 2.3, 8.0, 8, 155, [(0, 5.0, 2.2, 4.0)]),
}
GROW = 0x9C00
TANK_SIDES = 6
# C4 rel16 layout (tree ~27 KB): gear legs in front of the tree, control surfaces then stores right after it
import os as _os
_os.environ.setdefault('WW2_PARTS_FIRST', 'HK,M0L,M0R,N,wheel_T,wheel_M')
_os.environ.setdefault('WW2_PARTS_BEHIND', 'FLPR,FLPL,ELR,ELL,RUD0,ST1,ST2,ST3,ST7,ST9,ST10')
core.CONCAVE_TRI = True            # BSP split pieces left concave after rounding -> triangles
