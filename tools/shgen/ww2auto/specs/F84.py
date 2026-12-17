# Republic F-84E Thunderjet (Korean War fighter-bomber).  Built NEW with ww2auto like the F-86F (nose intake, tip tanks).
# Kuoyi 2026-12-17: refs F84_line (3-view, side + top nose LEFT, front view right) + F84_color (Italeri profile:
# F-84E 42nd FW Itazuke 1951, aluminium, red intake lip, black "FS-427", yellow fin tip with red band, "92427").
# "依據 F86 的經驗 ... 若本來就有同名的就蓋掉" -> F84E.PT overwritten; shape f84.SH / _F84.PIC (the old F84.SH /
# _F84.PIC are replaced; base name F84 so F84_A..D / F84_S stay DOS 8.3).
# Measured on F84_line.png (447 x 447): 7.58 px/ft (intake lip x 20 -> tail pipe x 312 = 38.5 ft real length);
# side datum y 73 (intake centre), top centre y 280.5.  Drawing span to the tank centres is 6 % over the real
# 36 ft 5 in -> SPAN_K 0.94.  Real: length 11.73 m, span 11.10 m, height 3.84 m, wing 24.2 m2, straight wing.
# Korean War jets use the MiG-17 canopy (Kuoyi 2026-12-16) -> CK donor='M17', floor_skin.
NAME = BASE = 'F84'
SIGNED_TB = True
LENGTH = 38.5
S0 = 18.0
PPF = 7.58
def _s(col): return (col - 20) / PPF
def _zy(y): return (73 - y) / PPF
FUS = [(0.00, 1.06, 1.45, -1.25, 2.0, 2.0),      # intake lip (front cap = black intake)
       (1.06, 1.45, 1.62, -1.25, 2.0, 2.0),
       (2.11, 1.72, 1.85, -1.58, 2.0, 2.0),
       (4.22, 1.98, 2.24, -1.98, 2.0, 2.0),
       (6.33, 2.11, 2.51, -2.24, 2.0, 2.0),
       (7.65, 2.18, 2.64, -2.40, 5.0, 2.0),      # windshield base
       (11.6, 2.31, 2.74, -2.62, 5.0, 2.1),
       (17.9, 2.40, 2.74, -2.64, 5.0, 2.1),      # canopy rear
       (18.7, 2.40, 2.64, -2.64, 2.1, 2.1),
       (21.6, 2.31, 2.51, -2.50, 2.1, 2.1),
       (23.2, 1.98, 2.37, -2.24, 2.0, 2.0),
       (25.3, 1.78, 2.24, -1.98, 2.0, 2.0),
       (27.4, 1.65, 2.20, -1.72, 2.0, 2.0),
       (29.6, 1.45, 2.11, -1.58, 2.0, 2.0),
       (31.7, 1.25, 2.05, -1.45, 2.0, 2.0),
       (34.3, 1.18, 1.85, -1.55, 2.0, 2.0),
       (36.9, 1.12, 1.45, -1.45, 2.0, 2.0),
       (38.5, 1.00, 1.19, -0.92, 2.0, 2.0)]      # tail pipe (back cap = black exhaust)
K_FUS = 10

DH = np.tan(np.radians(3.5))
SPAN_K = 0.94
TIP = 18.2                                                # tip-tank centre (= wing tip), real half span
def _d(x): return x / SPAN_K * PPF
def _le(x): return _s(123 + (_d(x) - 21) * 11 / 112.5)
def _te(x): return _s(190 - (_d(x) - 18) * 13 / 115.5)
def _z(x): return -1.60 + (x - 2.6) * DH
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(2.6, 1.05), (6.0, 0.95), (10.0, 0.82), (14.0, 0.70), (TIP, 0.60)]]
AIL_X = (10.5, 16.8)
FLAP = dict(x0=2.6, deg=40)                 # Kuoyi 2026-12-17: split flaps fuselage -> aileron
ORDER_CONORMAL = 0.99   # 2026-12-17: thin side faces are not 'coplanar' (0.95 does not fit F84's CODE)
ORDER_EPS = 1.5

# fin: LE root s 31.1 -> rounded top z 8.7 -> TE s 38.2; rudder hinge s 36.8
FINS = [dict(x=0.0, hinge=36.8,
             out=[(31.1, 2.15), (32.2, 3.03), (33.2, 5.15), (34.3, 7.26), (35.4, 8.6), (35.9, 8.71), (36.4, 8.6),
                  (36.9, 8.31), (37.5, 7.39), (38.0, 4.35), (38.3, 1.3), (34.0, 1.85)])]
# tailplane on the fin root fairing (z 2.5), half span 7.3 ft, elevator hinge s 35.0
TP = dict(z=2.5, hinge=35.0, x0=0.0, lens=False,
          out=[(32.7, 0.0), (32.7, 1.0), (33.6, 6.9), (34.0, 7.3), (35.6, 7.3), (36.0, 6.9), (36.3, 1.0), (36.3, 0.0)])

# 230 US gal tip tanks centred on the wing tips (top view x 102..213 -> s 10.8..25.4, 2.6 ft diameter)
NACELLES = [dict(x=TIP, z=_z(TIP), r=1.3, s0=10.8, s1=25.4)]
TANK_PROF = [(10.8, 0.12, 0.12, 0.0), (11.9, 0.85, 0.85, 0.0), (14.0, 1.28, 1.28, 0.0),
             (19.0, 1.28, 1.28, 0.0), (23.3, 0.75, 0.75, 0.0), (25.4, 0.10, 0.10, 0.0)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * TIP, _z(TIP), TANK_PROF)


WHEELS_FT = {'M': (1.25, 0.52), 'T': (0.75, 0.34)}
GEAR = dict(main=[dict(pivot=(18.2, 6.2, -1.7), axle=(18.7, 6.6, -2.85), fold='in', door=True)],
            nose=dict(pivot=(1.9, 0.0, -1.3), axle=(1.0, 0.0, -3.35), fold='aft'))
GZ = -4.1
PROPS = []
# MiG-17 canopy: windscreen base s 7.65 z 2.64, rear s 17.9, top z 4.35 (side view canopy y 40)
CK = dict(donor='M17', kx=1.30, ky=1.60, kz=1.24, s0=7.65, z0=2.64, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# 2 x 1,000 lb bombs inboard (Mk-82 stand-in), 8 x 5 in HVAR outboard (NMUSAF: 8 rockets or 2,000 lb bombs)
STORES = [('R', 3, 2, ST_BOMB, (28, -8, 3)), ('L', 3, 1, ST_BOMB, (-28, -8, 3)),   # Kuoyi 2026-12-17: 20 hit the main gear
          ('R2', 4, 2, ST_POD, (36, -6, 2)), ('L2', 4, 1, ST_POD, (-36, -6, 2))]

OVL = dict(img='/mnt/project-files/korea/F84/ref/F84_line.png',
           side=dict(o=(20, 73), ppf=PPF, box=(0, 0, 330, 112)),
           top=dict(o=(20, 280.5), ppf=PPF, es=(1, 0), ea=(0, -1), box=(0, 115, 330, 447)))


# ------------------------------------------------------------------ paint (F84_color: aluminium "FS-427")
SILVER, SILV2, BLK, DARK, RED, YEL, OD = 146, 147, 159, 157, 177, 187, 157
POLISH_BASE = SILVER                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (4.2, 7.65, 18.7, 23.2, 29.6, 34.3)
INTAKE = 0.45


def _fin(s, z, left):
    if z > 7.75: return YEL                                         # yellow fin tip
    if 7.25 < z <= 7.75: return RED                                 # red band under it
    if text_at('92427', (s - 35.7) if left else (35.7 - s), z - 5.0, 0.75, edge=0) == 1: return BLK
    if text_at('U.S.AIR FORCE', (s - 35.6) if left else (35.6 - s), z - 6.0, 0.32, edge=0) == 1: return BLK
    return None


def _side(s, z, left):
    if s < INTAKE: return BLK
    if s < 0.85: return RED                                         # red intake lip
    if s > 38.2 and z < 1.1: return BLK                             # tail pipe
    if s > 30.6 and z > 2.15:
        c = _fin(s, z, left)
        return c if c is not None else seam_col(SILVER, 'L' if on(s, 36.8, 0.05) else None)
    if s > 34.5: return seam_col(DARK, None)                        # gun-metal tail section
    if 3.0 < s < 7.65 and z > 2.0: return OD                         # olive-drab anti-glare panel
    c = INS.us_star(s - 30.5, z + 0.1, 1.0, '1947')
    if c is not None: return c
    if text_at('FS-427', (s - 9.2) if left else (9.2 - s), z - 0.95, 1.0, edge=0) == 1: return BLK
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(SILVER, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < INTAKE: return BLK
    if s < 0.85 and ax < 1.5: return RED
    if s > 38.2 and ax < 1.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if ax > TIP - 1.4 and 10.7 < s < 25.5: return seam_col(SILVER, 'L' if on(s, 17.0, 0.05) else None)   # tip tanks
    if on_fus:
        if s > 34.5: return DARK
        if not bottom and 3.0 < s < 7.65 and ax < 1.3: return OD
        if not bottom and 1.0 < s < 2.6 and 0.3 < ax < 1.2 and int((ax - 0.3) / 0.3) % 2 == 0: return DARK   # nose gun troughs
        return seam_col(SILVER, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 32.3 and ax < 7.4:                                       # tailplane + elevator hinge
        return seam_col(SILVER, 'L' if on(s, 35.0, 0.06) else None)
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05: return SILVER
    up_left = (x < 0) != bottom
    if up_left:
        c = INS.us_star(ax - 11.0, chord_s(11.0, 0.45) - s, 1.5, '1947')
        if c is not None: return c
    else:
        t = text_at('USAF', (ax - 10.5) if (x > 0) != bottom else (10.5 - ax), chord_s(ax, 0.45) - s, 2.4, edge=0)
        if t == 1: return BLK
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(6.0, 10.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
