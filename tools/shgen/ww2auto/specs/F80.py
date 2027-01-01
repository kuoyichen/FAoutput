# Lockheed F-80C Shooting Star (Korean War).  Built NEW with ww2auto like the F-86F (jet, side intakes, tip tanks).
# Kuoyi 2026-12-17: refs F80_line (3-view, side + top nose LEFT, front view right) + F80_color (postcard: polished
# metal, red fin / tailplane / outer wings, green buzz number "PN-568", tail serial "58568" in a white box).
# "依據 F86 的經驗 ... 若本來就有同名的就蓋掉" -> F80.PT overwritten (was a stand-in on bast.SH), shape f80.SH (new).
# Measured on F80_line.png (417 x 479): 8.14 px/ft (nose x 8 -> tail x 288 = 34.4 ft real length); side datum y 70
# (z 0), top centre y 295.  Drawing span to the tip-tank centres is 4 % over the real 38 ft 9 in -> SPAN_K 0.96.
# Real: length 10.49 m, span 11.81 m, height 3.43 m, wing 22.1 m2, straight wing ~3.5 deg dihedral, 165 gal tip tanks.
# Korean War jets use the MiG-17 canopy (Kuoyi 2026-12-16) -> CK donor='M17', floor_skin.
NAME = BASE = 'F80'
SIGNED_TB = True
LENGTH = 34.4
S0 = 17.0
PPF = 8.14
def _s(col): return (col - 8) / PPF
def _zy(y): return (70 - y) / PPF
FUS = [(0.00, 0.12, _zy(69.0), _zy(73.0), 2.0, 2.0),     # nose tip (dark radome / gun nose)
       (0.49, 0.49, _zy(64), _zy(78), 2.0, 2.0),
       (1.47, 0.80, _zy(60), _zy(81), 2.0, 2.0),
       (2.46, 0.98, _zy(57), _zy(83), 2.0, 2.0),
       (3.93, 1.35, _zy(55), _zy(85), 2.0, 2.0),
       (5.90, 1.72, _zy(52.5), _zy(87), 2.0, 2.0),
       (8.60, 2.06, _zy(52), _zy(88), 5.0, 2.0),          # windshield base
       (9.80, 2.30, _zy(52), _zy(88), 5.0, 2.0),          # intake lips (step = black intake faces)
       (10.30, 3.05, _zy(52), _zy(88), 5.0, 2.2),
       (14.9, 3.20, _zy(52), _zy(88), 5.0, 2.2),          # canopy rear
       (15.6, 3.15, _zy(52), _zy(88), 2.1, 2.2),
       (19.0, 2.95, _zy(52), _zy(88), 2.1, 2.1),
       (23.1, 2.46, _zy(52), _zy(88), 2.0, 2.0),
       (25.1, 2.09, _zy(52), _zy(87), 2.0, 2.0),
       (27.0, 1.80, _zy(52), _zy(86), 2.0, 2.0),
       (29.0, 1.55, _zy(55), _zy(84), 2.0, 2.0),
       (31.0, 1.42, _zy(59), _zy(82), 2.0, 2.0),
       (32.9, 1.20, _zy(61), _zy(79), 2.0, 2.0),
       (34.4, 0.95, _zy(63), _zy(77), 2.0, 2.0)]          # tail pipe (back cap = black exhaust)
K_FUS = 10

DH = np.tan(np.radians(3.5))
SPAN_K = 0.96
TIP = 19.4                                                 # tip-tank centre (= wing tip), real half span
def _d(x): return x / SPAN_K * PPF
def _le(x):
    d = _d(x)
    return _s(121 + (d - 70) * 10 / 85) if d >= 70 else _s(121 - (70 - d) * 0.25)
def _te(x): return _s(175 - (_d(x) - 70) * 13 / 85)
def _z(x): return -1.30 + (x - 3.0) * DH
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(3.0, 1.10), (6.0, 0.98), (10.0, 0.82), (14.0, 0.66), (17.5, 0.52), (TIP, 0.46)]]
AIL_X = (11.0, 17.5)
FLAP = dict(x0=3.0, deg=45)                 # Kuoyi 2026-12-17: split flaps fuselage -> aileron

# fin (side silhouette): LE root s 28.0 -> rounded top z 7.6 -> near-vertical TE s 34.2; rudder hinge s 32.4
FINS = [dict(x=0.0, hinge=32.4,
             out=[(28.0, _zy(51)), (29.0, 2.95), (30.0, 4.3), (31.0, 6.76), (31.45, 7.45), (31.95, 7.62),
                  (32.45, 7.62), (32.9, 7.37), (33.5, 4.9), (34.15, 1.3), (34.2, 0.9), (30.5, _zy(58))])]
# tailplane at z 1.1 (fuselage side), LE sweep, rounded tips at |x| 8.0, straight TE s 33.0, elevator hinge 32.0
TP = dict(z=1.1, hinge=32.0, x0=0.0, lens=False,
          out=[(29.4, 0.0), (29.4, 1.3), (31.0, 6.7), (31.5, 7.7), (32.1, 8.0), (32.7, 7.8), (33.0, 7.0),
               (33.05, 1.3), (33.05, 0.0)])

# 165 US gal tip tanks centred on the wing tips (top view x 111..195 -> s 12.7..23.0, 2.3 ft diameter)
NACELLES = [dict(x=TIP, z=_z(TIP), r=1.15, s0=12.7, s1=23.0)]
TANK_PROF = [(12.7, 0.12, 0.12, 0.0), (13.6, 0.75, 0.75, 0.0), (15.5, 1.12, 1.12, 0.0),
             (18.5, 1.12, 1.12, 0.0), (21.3, 0.70, 0.70, 0.0), (23.0, 0.12, 0.12, 0.0)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * TIP, _z(TIP), TANK_PROF)


WHEELS_FT = {'M': (1.12, 0.50), 'T': (0.85, 0.38)}
GEAR = dict(main=[dict(pivot=(17.0, 5.6, -1.5), axle=(17.4, 6.2, -2.9), fold='in', door=True)],
            nose=dict(pivot=(5.9, 0.0, -1.6), axle=(5.4, 0.0, -3.15), fold='aft'))
GZ = -4.0
PROPS = []
# MiG-17 canopy: windscreen base s 8.6 z 2.2, rear s 15.0, top z 3.3 (side view canopy y 43)
CK = dict(donor='M17', kx=1.12, ky=1.04, kz=0.86, s0=8.6, z0=2.2, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# 2 x 1,000 lb bombs (Mk-82 stand-in) on the wing pylons, 8 x 5 in HVAR on zero-length stubs outboard
STORES = [('R', 3, 2, ST_BOMB, (27, -7, 2)), ('L', 3, 1, ST_BOMB, (-27, -7, 2)),
          ('R2', 4, 2, ST_POD, (40, -6, 0)), ('L2', 4, 1, ST_POD, (-40, -6, 0))]
ROCKETS = None

OVL = dict(img='/mnt/project-files/korea/F80/ref/F80_line.png',
           side=dict(o=(8, 70), ppf=PPF, box=(0, 0, 300, 120)),
           top=dict(o=(8, 295), ppf=PPF, es=(1, 0), ea=(0, -1), box=(0, 120, 300, 470)))


# ------------------------------------------------------------------ paint (F80_color: polished metal, red tail)
SILVER, SILV2, BLK, DARK, RED, GRN, WHT, OD = 146, 147, 159, 157, 177, 166, 144, 157
POLISH_BASE = SILVER                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (5.9, 8.6, 15.6, 23.1, 27.0)
RED_W = 11.5                                              # red outer wing panels from |x|


def _side(s, z, left):
    if s < 0.55: return DARK                                       # dark nose cap
    if s > 34.2 and z < 0.9: return BLK                            # tail pipe
    if 9.8 <= s <= 10.32 and z < 0.6: return BLK                   # intake openings (the lip step)
    if 9.8 <= s <= 10.6 and z < 0.75: return SILV2                 # intake lip ring
    if s > 27.5 and z > _zy(53):                                   # red fin + rudder, serial in a white box
        if 30.0 < s < 33.0 and 2.9 < z < 3.9:
            return BLK if text_at('58568', (s - 31.5) if left else (31.5 - s), z - 3.4, 0.6, edge=0) == 1 else WHT
        return seam_col(RED, 'L' if on(s, 32.4, 0.05) else None)
    if 3.0 < s < 8.6 and z > 1.6: return OD                         # anti-glare panel ahead of the windscreen
    if on(s, 24.0, 0.07): return RED                                # thin red line at the fuselage break
    c = INS.us_star(s - 26.0, z + 0.4, 0.95, '1947')
    if c is not None: return c
    if text_at('PN-568', (s - 4.6) if left else (4.6 - s), z - 0.1, 1.1, edge=0) == 1: return GRN
    if 0.9 < s < 2.6 and -0.2 < z < 0.6 and int((s - 0.9) / 0.6) % 2 == 0 and int((z + 0.2) / 0.27) % 2 == 0: return DARK  # gun ports
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(SILVER, k)


def _tank(s, a):
    return seam_col(SILVER, 'L' if on(s, 17.8, 0.05) else None)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 0.55: return DARK
    if s > 34.2 and ax < 0.9: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if ax > TIP - 1.25 and 12.6 < s < 23.1: return _tank(s, ax)
    if on_fus:
        if not bottom and 3.0 < s < 8.6 and ax < 1.2: return OD
        if on(s, 24.0, 0.07): return RED
        return seam_col(SILVER, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 28.5 and ax < 8.2:                                       # red tailplane + elevator hinge
        return seam_col(RED, 'L' if on(s, 32.0, 0.06) else None)
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05: return SILVER
    up_left = (x < 0) != bottom                                     # star upper LEFT / lower RIGHT, USAF others
    if up_left:
        c = INS.us_star(ax - 14.8, chord_s(14.8, 0.45) - s, 1.4, '1947')
        if c is not None: return c
    elif ax < RED_W:
        t = text_at('USAF', (ax - 7.5) if (x > 0) != bottom else (7.5 - ax), chord_s(ax, 0.45) - s, 2.2, edge=0)
        if t == 1: return BLK
    if ax >= RED_W: return seam_col(RED, seam_wing_generic(s, ax, bottom, panels=(6.0, 11.0)))
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(6.0, 11.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL':
        return _side(s, a, left)
    return _top(s, a, kind == 'B')
