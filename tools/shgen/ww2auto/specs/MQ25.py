# Boeing MQ-25A Stingray (US Navy carrier-based unmanned tanker, first flight 2019).  Built NEW with ww2auto (FA has no
# such aircraft).  Kuoyi 2026-12-27: "依據這個經驗作 MQ-25 Stingray ... 可以自己建，左翼掛的就是KA6D 現在用的夾艙
# 右翼是派龍和油箱" -> left wing: the KA-6D buddy refueling pod drawn in the SH (tools/shgen/buddy_pod.py --always,
# KC-130 hose logic, added after this generator by tools/shgen/mq25/build.sh); right wing: pylon + drop tank.
# Refs (project-files mq25/ref): MQ25_3view.png = Navy "Primary Characteristics" sheet (top / side / front / folded
# front, 1498 x 1096), MQ25_render.png = grey/red 3D model (red radome + wing / V-tail tip leading edges, flush dorsal
# intake, buddy pod on the left wing).
# Measured on the 3-view: side view 8.9 px/ft (51.0 ft = 454 px, nose x 572, chine y 905, ground y 963); top view
# along s 8.86 px/ft (same 51 ft) but across 8.27 px/ft (75 ft span = 620 px: the top view is drawn squashed);
# front view 8.56 px/ft, folded front 8.65 px/ft (31.0 ft folded span, panels fold up and over, crossing above the
# fuselage at ~16 deg below the horizontal = roll ~164 deg).
# Real: length 51 ft (15.5 m), span 75 ft (22.9 m), folded span 31 ft, height 11.1 ft (V-tail tips), 15.7 ft folded.
# Coordinates: s ft aft of the nose tip, x right, z up from the wing / chine plane.
NAME = BASE = 'MQ25'
SIGNED_TB = True
LENGTH = 51.0
S0 = 26.0
K_FUS = 10
CRASH_FIX = False


def _chine(s): return float(np.interp(s, [0.0, 3.0, 8.0], [-0.55, -0.25, 0.0]))


FUS_ZC = lambda s, zt, zb: _chine(s)
# blended wedge body: rounded dome above the chine, sloped (near diamond) lower sides into a narrow flat bottom
#        s      w     zt     zb    n_up n_lo
FUS = [(0.3, 0.45, -0.20, -0.85, 1.4, 1.1),
       (2.5, 2.30, 0.30, -1.30, 1.4, 1.15),
       (8.1, 3.90, 1.35, -1.90, 1.5, 1.2),
       (13.8, 5.05, 2.40, -2.25, 1.6, 1.25),
       (19.4, 5.85, 3.15, -2.55, 1.6, 1.25),
       (25.0, 6.15, 3.85, -2.70, 1.6, 1.25),
       (30.7, 6.15, 4.25, -2.70, 1.6, 1.25),
       (36.3, 5.85, 3.95, -2.60, 1.6, 1.25),
       (42.0, 5.30, 3.20, -2.45, 1.6, 1.25),
       (47.6, 4.70, 2.60, -2.30, 1.7, 1.3),
       (50.8, 4.40, 2.30, -2.10, 1.7, 1.3)]       # flat tail end (back cap = dark exhaust)

# wing: mid wing on the chine, LE ~5.5 deg sweep, TE nearly straight, 2.2 deg dihedral, fold hinge at |x| 16
DH = np.tan(np.radians(2.2))
HINGE = 16.0
TIP = 37.5
def _le(x): return 25.6 + (x - 6.3) * 0.098 if x >= 6.3 else 25.6 - (6.3 - x) * 0.9      # root fillet forward
def _te(x): return 32.6 - (x - 6.3) * 0.016 if x >= 6.3 else 32.6 + (6.3 - x) * 0.3
def _z(x): return max(0.0, x - 6.3) * DH
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(3.5, 0.95), (6.3, 0.85), (11.0, 0.72), (HINGE, 0.62), (22.0, 0.52), (30.0, 0.42), (36.6, 0.34)]] + \
       [(37.2, _le(37.2) + 0.15, _te(37.2) - 0.10, 0.30, _z(37.2)), (TIP, _le(TIP) + 0.6, _te(TIP) - 0.35, 0.28, _z(TIP))]
AIL_X = (0.0, 0.0)                         # ailerons are on the folding panel: painted, not moving (ww2auto fold rule, as F9F)
AIL_P = (25.0, 35.5)
FLAP = dict(x0=6.3, deg=30)                # inner-wing flaps from the root station to the fold hinge
WING_BELLY = False
ORDER_CONORMAL = 0.95
FOLD = dict(x=HINGE, roll=150.0)           # 3-view folded front: up and over the fuselage (164 deg there; 150 keeps the
                                           # two folded panels from cutting through each other above the spine)

FINS = []
TP = None
# V tail (ruddervators): root on the rear fuselage side at the chine, 20 deg above horizontal, tips 11.1 ft above the
# ground, ~4.8 ft constant chord ending at the tail
VTAIL = dict(root=(4.4, 0.7), dih=20.0, hinge=47.5, pmax=20, rmax=15, lim=25,
             out=[(45.0, 0.0), (45.5, 10.5), (46.0, 11.0), (50.3, 11.0), (50.6, 0.0)])

# fixed wing pylons (both sides): right = drop tank (ww2auto store slot), left = the buddy pod (buddy_pod.py)
PYL_X, PYL_S, PYL_Z = 10.0, (26.4, 31.4), -1.62


def pylon(M, sx):
    x0 = sx * PYL_X; w = 0.22
    zt = _z(PYL_X) - 0.1
    q = lambda s, x, z: P(s, x, z)
    a, b = PYL_S
    pts_o = [q(a + 1.0, x0 + sx * w, zt), q(b, x0 + sx * w, zt), q(b - 0.6, x0 + sx * w, PYL_Z), q(a, x0 + sx * w, PYL_Z)]
    pts_i = [q(a + 1.0, x0 - sx * w, zt), q(b, x0 - sx * w, zt), q(b - 0.6, x0 - sx * w, PYL_Z), q(a, x0 - sx * w, PYL_Z)]
    def face(pts, n):
        Pp = np.array(pts, float); g = np.cross(Pp[1] - Pp[0], Pp[2] - Pp[0])
        f = list(pts) if np.dot(g, n) < 0 else list(pts)[::-1]       # FA winding: cross AGAINST the normal
        M.F.append(([M.add(tuple(p)) for p in f], 157, False, tuple(n)))
    face(pts_o, (sx * 1.0, 0.0, 0.0)); face(pts_i, (-sx * 1.0, 0.0, 0.0))
    face([pts_o[3], pts_o[2], pts_i[2], pts_i[3]], (0.0, 0.0, -1.0))                  # bottom
    face([pts_o[0], pts_o[3], pts_i[3], pts_i[0]], (0.0, 0.6, -0.8))                  # front
    face([pts_o[1], pts_o[2], pts_i[2], pts_i[1]], (0.0, -0.7, -0.7))                 # back


def EXTRA(M):
    for sx in (1, -1): pylon(M, sx)


WHEELS_FT = {'M': (1.12, 0.42), 'T': (0.85, 0.32)}
GEAR = dict(main=[dict(pivot=(30.8, 4.9, -2.4), axle=(31.7, 6.4, -5.4), fold='in', door=True)],
            nose=dict(pivot=(7.4, 0.0, -1.8), axle=(8.1, 0.0, -5.65), fold='aft'))
GZ = -6.5
HOOK = dict(s=45.5)
PROPS = []
ROOT_FLOW = True                            # flow root: tools/shgen/mq25/build.sh adds the buddy pod (buddy_pod.py --always)
CK = None                                   # unmanned: no canopy, no pilot (the cockpit rule is for manned aircraft)

TANK_COL = 153
STORES = [('R', 4, 1, ST_TANK, (int(round(PYL_X * U)), -5, int(round((S0 - 28.9) * U))))]   # right pylon drop tank

# FA's own national insignia faces (Kuoyi rule 2026-12-22: non-WWII aircraft use the factory insignia, E0 slots)
DECALS = [dict(kind='wing', slot=3, x=-12.9, s=29.3, h=1.4, top=True),
          dict(kind='wing', slot=4, x=12.9, s=29.3, h=1.4, top=False)]

OVL = dict(img='/mnt/project-files/mq25/ref/MQ25_3view.png',
           side=dict(o=(572, 905), ppf=8.9, es=(-1, 0), box=(100, 860, 600, 1000)),
           top=dict(o=(572, 452), ppf=8.86, es=(-1, 0), ea=(0, 1), box=(100, 130, 620, 780)))


# ------------------------------------------------------------------ paint: Navy light grey, red radome + tip edges
LT, BOT, RED, DK, BLK, LINE = 153, 152, 161, 157, 159, 155
RADOME = 3.4                                # red nose cap (irregular rear edge in the render)
INTAKE = (19.6, 25.4)                       # flush dorsal intake (s range), trapezoid on the spine


def _radome(s, z_or_x):
    return s < RADOME + 0.35 * np.sin(z_or_x * 1.7)


def _intake(s, ax):
    if not (INTAKE[0] < s < INTAKE[1]): return False
    t = (s - INTAKE[0]) / (INTAKE[1] - INTAKE[0])
    return ax < 0.9 + 1.4 * t


def _side(s, z, left):
    if s < RADOME + 0.4 and _radome(s, z): return RED
    if s > 50.55: return BLK                                         # exhaust (tail end)
    k = 'F' if any(on(s, p, 0.05) for p in (8.1, 19.4, 36.3, 47.6)) else None
    if 6.0 < s < 9.0 and -1.6 < z < -0.9 and (on(s, 6.05, 0.05) or on(s, 8.95, 0.05)): k = 'L'   # avionics bay door
    return seam_col(LT, k)


def _wing_red(s, ax):
    """red leading edge band on the outer wing (render: last ~quarter of the span, front ~45 % of the chord)"""
    return ax > 29.0 and s < chord_s(ax, 0.45)


def _top(s, x, bottom):
    ax = abs(x)
    if s < RADOME + 0.4 and _radome(s, x): return RED
    if s > 50.55 and ax < 4.6: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and _intake(s, ax): return BLK if s > INTAKE[0] + 0.4 else DK
        if not bottom and (on(s, INTAKE[0] - 0.3, 0.06) and ax < 1.3): return LINE
        if bottom and 28.6 < s < 33.6 and 2.6 < ax < 5.6 and (on(ax, 2.65, 0.06) or on(ax, 5.55, 0.06) or on(s, 28.65, 0.06)):
            return LINE                                               # main gear doors
        if bottom and 6.2 < s < 11.5 and ax < 0.9 and (on(ax, 0.85, 0.06) or on(s, 6.25, 0.06)): return LINE   # nose gear doors
        return seam_col(BOT if bottom else LT, 'F' if any(on(s, p, 0.05) for p in (8.1, 13.8, 36.3, 47.6)) else None)
    if s > 44.5 and ax < 15.5:                                        # V tails (top / bottom projection)
        return RED if (ax > 12.0 and s < 46.6) else LT
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05 or ax > TIP + 0.3: return LT
    if _wing_red(s, ax) and not bottom: return RED
    if bottom and _wing_red(s, ax) and s < chord_s(ax, 0.2): return RED
    k = seam_wing_generic(s, ax, bottom, panels=(HINGE, 25.0))
    if on(ax, HINGE, 0.07): k = 'L'                                   # fold line
    if AIL_P[0] - 0.07 < ax < AIL_P[1] + 0.07 and s > chord_s(ax, 0.72) - 0.05 and (on(ax, AIL_P[0], 0.07) or on(ax, AIL_P[1], 0.07) or on(s, chord_s(ax, 0.75), 0.06)): k = 'L'   # aileron outline
    return seam_col(BOT if bottom else LT, k)


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
