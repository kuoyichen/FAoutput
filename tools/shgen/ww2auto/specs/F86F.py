# North American F-86F Sabre (Korean War day fighter).  Built NEW with ww2auto (jet: nose intake, no prop).
# Kuoyi 2026-12-16: refs F86F_line (USAF dimensioned 3-view: 37.5 ft long, 37.1 ft span, 14.7 ft high, tail 12.8 ft,
# root chord 10.3 ft, tip 5.3 ft, 35 deg sweep, 3 deg wing / 10 deg tail dihedral, gear track 8.3 ft) and F86F_color
# (polished-metal F-86F "FU-986": black-edged yellow fuselage band behind the canopy and yellow wing tips, black /
# yellow checkerboard fin top).  "Korean War jets use the MiG-17 canopy, not the Mustang's" -> CK donor='M17'.
# Measured on F86F_line.jpg (359 x 557): side nose LEFT, nose (42.3, 81.5 = intake centre) 7.12 px/ft, ground y 117.7;
# top view nose DOWN, nose y 410, centre x 175.5, 7.2 px/ft; front view centre x 174.4, ground y 541.5, 7.18 px/ft.
# The real 10 deg tailplane dihedral is left flat (ww2auto tailplane = one flat plate, z at the root).
NAME = BASE = 'F86F'
SIGNED_TB = True
LENGTH = 37.5
S0 = 16.5
FUS = [(0.00, 1.40, 1.50, -1.30, 2.0, 2.0),      # intake lip (front cap = black intake)
       (0.70, 1.70, 1.62, -1.60, 2.0, 2.0),
       (1.40, 1.90, 1.75, -1.80, 2.0, 2.0),
       (3.00, 2.12, 2.20, -2.10, 2.0, 2.0),
       (4.00, 2.22, 2.45, -2.25, 2.0, 2.0),
       (4.60, 2.26, 2.60, -2.30, 5.0, 2.0),      # windshield base
       (9.40, 2.40, 2.70, -2.50, 5.0, 2.1),
       (14.2, 2.36, 2.85, -2.45, 5.0, 2.1),      # canopy rear
       (14.8, 2.35, 2.85, -2.45, 2.1, 2.1),
       (20.8, 2.18, 2.60, -2.40, 2.1, 2.1),
       (24.0, 2.08, 2.45, -1.90, 2.0, 2.0),
       (26.4, 1.92, 2.40, -1.40, 2.0, 2.0),
       (29.2, 1.55, 2.35, -0.80, 2.0, 2.0),
       (31.9, 1.15, 2.25, -0.30, 2.0, 2.0),
       (33.6, 1.00, 2.20, 0.00, 2.0, 2.0),
       (35.9, 0.95, 2.10, 0.15, 2.0, 2.0)]      # tail pipe (back cap = black exhaust)
K_FUS = 12

DH = np.tan(np.radians(3.0))
def _z(x): return -1.65 + (x - 2.4) * DH
def _le(x): return 10.0 + (x - 2.4) * (21.3 - 10.0) / 15.8
def _te(x): return 17.8 + (x - 2.4) * (26.7 - 17.8) / 15.8
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(2.4, 0.95), (5.0, 0.86), (9.0, 0.74), (13.0, 0.62), (17.0, 0.50)]] + \
       [(17.9, _le(17.9) + 0.10, _te(17.9) - 0.05, 0.47, _z(17.9)), (18.55, _le(18.55) + 0.45, _te(18.55) - 0.25, 0.44, _z(18.55))]
AIL_X = (9.0, 17.0)
FLAP = dict(x0=2.4, deg=38)                # Kuoyi 2026-12-17: single-slotted flaps wing root -> aileron, 38 deg
ORDER_CONORMAL = 0.95   # 2026-12-17: thin side faces inside a plane's EPS band are not 'coplanar' (MIG15 far tank drew over the tail)

FINS = [dict(x=0.0, hinge=35.6,
             out=[(26.0, 2.2), (28.0, 2.9), (29.2, 3.8), (34.9, 9.4), (35.6, 9.65), (36.7, 9.6), (35.5, 3.6),
                  (35.3, 2.2), (30.0, 2.0)])]
TP = dict(z=2.0, hinge=33.2, x0=1.0, lens=False, allmove=True, dih=7.0,   # Kuoyi 2026-12-16: all-moving tail, his tips +2 units
          out=[(31.8, 0.0), (31.8, 1.0), (36.2, 6.2), (36.5, 6.4), (37.5, 6.4), (37.6, 6.1), (35.6, 1.0), (35.6, 0.0)])

WHEELS_FT = {'M': (1.20, 0.50), 'T': (0.85, 0.36)}
GEAR = dict(main=[dict(pivot=(16.3, 3.0, -1.7), axle=(16.9, 4.15, -3.85), fold='in', door=True)],
            nose=dict(pivot=(3.0, 0.0, -1.8), axle=(2.2, 0.0, -4.2), fold='aft'))
GZ = -5.08
PROPS = []
# MiG-17 canopy (M17 units): windscreen base front fwd 32 up 6 -> s 4.6 z 2.6; rear fwd 13 -> s 14.2; top up 10 -> z 4.3
CK = dict(donor='M17', kx=1.37, ky=1.54, kz=1.32, s0=4.6, z0=2.6, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
STORES = [('R', 3, 2, ST_TANK, (24, -8, 0)), ('L', 3, 1, ST_TANK, (-24, -8, 0)),
          ('R2', 4, 2, ST_BOMB, (32, -7, -6)), ('L2', 4, 1, ST_BOMB, (-32, -7, -6))]

OVL = dict(img='/mnt/project-files/korea/F86F/ref/F86F_line.jpg',
           side=dict(o=(42.3, 81.5), ppf=7.12, box=(30, 0, 320, 120)),
           top=dict(o=(175.5, 410), ppf=7.2, es=(0, -1), ea=(1, 0), box=(30, 130, 330, 415)))


# ------------------------------------------------------------------ paint (F86F_color: polished metal "FU-986")
SILVER, SILV2, BLK, YEL, DARK, RED, OD = 146, 147, 159, 187, 157, 177, 157
FRAMES = (4.6, 14.8, 20.8, 24.0, 29.2, 33.6)
BAND_F = (15.3, 17.5)                     # fuselage ID band (s at z = 0) incl. black edges
BAND_K = -0.32                            # Kuoyi 2026-12-22: band leans from top-front to bottom-rear (~18 deg, as on the real F-86F)
INTAKE = 0.5                              # black intake from the nose ring back to here (ft)
TIP_W = 15.6                              # yellow wing tip from |x| (black inner edge)


def _band(t, t0, t1, edge=0.2):
    if not (t0 <= t <= t1): return None
    return BLK if (t - t0 < edge or t1 - t < edge) else YEL


def _fin(s, z, left=False):
    """black / yellow checkerboard on the fin top (0.9 ft squares), serial under it"""
    if z > 6.9:
        i, j = int((s - 28.0) / 0.9), int((z - 6.9) / 0.9)
        return BLK if (i + j) % 2 == 0 else YEL
    if 6.55 < z <= 6.9: return RED
    if text_at('24986', s - 33.6, z - 5.9, 0.55, edge=0) == 1: return BLK
    return None


def _side(s, z, left):
    if s < INTAKE: return BLK                                        # intake (Kuoyi 2026-12-16: bigger black opening)
    if s > 35.8 and z < 2.15: return DARK                            # tail pipe
    if s < 0.75: return SILV2                                        # thin intake lip ring
    if 1.5 < s < 1.8: return RED                                     # thin red nose ring
    if s > 26.0 and z > 2.5:
        c = _fin(s, z, left)
        return c if c is not None else seam_col(SILVER, 'L' if on(s, 35.6, 0.05) else None)
    if 1.0 < s < 4.6 and z > 2.0: return OD                          # anti-glare panel ahead of the windscreen
    c = _band(s - BAND_K * z, *BAND_F)
    if c is not None: return c
    c = INS.us_star(s - 21.4, z + 0.2, 0.95, '1947')
    if c is not None: return c
    if text_at('FU-986', (s - 28.0) if left else (28.0 - s), z - 0.1, 1.1, edge=0) == 1: return BLK
    if 1.9 < s < 3.6 and 0.0 < z < 1.0 and int((s - 1.9) / 0.6) % 2 == 0 and int((z - 0.0) / 0.34) % 2 == 0: return DARK   # gun ports
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(SILVER, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < INTAKE: return BLK
    if s > 35.8 and ax < 1.0: return DARK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and 1.0 < s < 4.6 and ax < 1.3: return OD
        if 1.5 < s < 1.8: return RED
        w = max(fus_w(s), 1e-3); zz = (fus_zb(s) if bottom else fus_zt(s)) * max(0.0, 1 - min(1.0, ax / w) ** 2) ** 0.5
        c = _band(s - BAND_K * zz, *BAND_F)   # belly too: joins the slanted side band (Kuoyi 2026-12-22)
        if c is not None: return c
        return seam_col(SILVER, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 30.5 and ax < 6.6:                                         # all-moving tailplane (no elevator hinge line)
        return SILVER
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05 or ax > 18.7: return SILVER
    if ax >= TIP_W: return BLK if ax < TIP_W + 0.22 else YEL
    up_left = (x < 0) != bottom                                       # upper LEFT / lower RIGHT: star; others: USAF
    if up_left:
        c = INS.us_star(ax - 10.0, chord_s(10.0, 0.45) - s, 1.5, '1947')
        if c is not None: return c
    else:
        # USAF reads from the leading edge, letters along the span
        t = text_at('USAF', (ax - 9.5) if (x > 0) != bottom else (9.5 - ax), chord_s(ax, 0.45) - s, 2.4, edge=0)
        if t == 1: return BLK
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(5.0, 9.0)))


POLISHED = True                           # Kuoyi 2026-12-17: f10a.SH-style polished aluminium (ww2auto polish())


def PAINT(kind, s, a, left):
    c = _side(s, a, left) if kind[0] in 'RL' else _top(s, a, kind == 'B')
    return polish(kind, s, a, c, SILVER) if POLISHED else c
