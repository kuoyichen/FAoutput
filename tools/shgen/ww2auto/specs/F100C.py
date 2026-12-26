# North American F-100C Super Sabre (USAF 1955-, first supersonic fighter in service).  Built NEW with ww2auto from
# the F-86F spec (same family: oval nose intake, 45 deg thin swept wing, all-moving low tailplane, MiG-17 canopy rule).
# Kuoyi 2026-12-26: "製作 F-100C 戰鬥攻擊機 ... 可以直接覆蓋該機 (JKP F100D.PT, which used mig21.SH), 機身用 F104A 那種
# 鋁原色, 機頭有紅圈, 機尾紅白塗裝, 機身有美國國徽 (F-101 用的那種), 比照線圖, 機頭為凹洞進氣口, 機頭前有一根長空速管".
# Refs (project-files f100c/ref): F100_line.png = his 3-view with the side view turned 1.58 deg level (the drawing's
# side view leans nose up), F100_color1/2 = TF-100 red/white tail stripes + red intake ring, F-100C formation photo.
# Measured on the 3-view (960 x 671): 11.28 px/ft from the 36 ft 7 in F-100C span (top view 413 px) -> nose intake lip
# to fin TE 47.4 ft (real F-100C 47 ft 1 in); side nose x 408, datum y 579 (intake centre); top nose x 548, centre y 324.5.
NAME = BASE = 'F100C'
SIGNED_TB = True
LENGTH = 47.4
S0 = 24.0
FUS = [(0.00, 1.55, 1.42, -1.42, 2.0, 2.0),      # intake lip (front cap = black intake)
       (3.00, 1.86, 2.15, -1.56, 2.0, 2.0),
       (5.00, 2.08, 2.51, -1.63, 2.0, 2.0),
       (7.30, 2.30, 2.95, -1.66, 2.0, 2.0),
       (8.60, 2.40, 3.00, -1.68, 5.0, 2.0),      # windshield base
       (15.6, 2.95, 3.30, -1.80, 5.0, 2.1),      # canopy rear (cockpit sill: the canopy sits on it)
       (16.6, 3.00, 3.95, -1.82, 1.8, 2.1),      # spine rises behind the canopy
       (20.0, 3.05, 4.30, -1.84, 1.8, 2.1),
       (25.0, 3.10, 4.06, -1.88, 1.8, 2.1),
       (30.0, 3.05, 3.84, -1.92, 1.8, 2.1),
       (36.0, 2.80, 2.95, -1.98, 2.0, 2.0),
       (38.5, 2.62, 2.50, -2.03, 2.0, 2.0),
       (41.0, 2.30, 2.10, -2.00, 2.0, 2.0),
       (43.5, 1.85, 1.70, -1.70, 2.0, 2.0),
       (45.0, 1.55, 1.48, -1.48, 2.0, 2.0),
       (45.7, 1.45, 1.42, -1.42, 2.0, 2.0)]      # nozzle (back cap = black exhaust)
K_FUS = 10

# wing: 45 deg LE (x 4 -> s 17.6, x 18 -> s 33.6), TE kink at |x| 5.3, tip chord ~5 ft, NACA 64A007, no dihedral
WZ = -0.40
def _le(x): return 17.6 + (x - 4.0) * 1.143
def _te(x): return 33.8 + (x - 9.0) * 0.51 if x >= 5.3 else 31.6 + (x - 2.8) * 0.16
WING = [(x, _le(x) if x > 3.0 else 15.6, _te(x), t, WZ) for x, t in
        [(2.8, 1.10), (4.0, 1.00), (5.3, 0.92), (9.0, 0.70), (13.0, 0.54), (17.0, 0.40)]] + \
       [(17.8, _le(17.8) + 0.15, _te(17.8) - 0.10, 0.37, WZ), (18.3, _le(18.3) + 0.70, _te(18.3) - 0.45, 0.35, WZ)]
AIL_X = (9.0, 17.0)                          # F-100C: outboard ailerons, no flaps (the drawing's inboard flap is the D's)
ORDER_CONORMAL = 0.95

# fin (side view, levelled): dorsal fillet from s 31, LE kink s 38.2 z 5.65, tip 44.8..47.4 z 11.1, TE down to s 45.0
FINS = [dict(x=0.0, hinge=45.0, rz0=3.3, rz1=9.8,
             out=[(31.0, 3.6), (38.2, 5.65), (44.8, 11.16), (46.2, 11.2), (47.4, 11.05), (45.0, 2.2), (40.0, 2.2)])]
# all-moving low tailplane (slab) on the fuselage side, z -0.8, half span 8.9 ft, pivot s 41.0
TP = dict(z=-0.8, hinge=41.0, x0=1.0, lens=False, allmove=True,
          out=[(36.4, 0.0), (36.4, 1.0), (37.0, 2.2), (44.15, 8.65), (44.6, 8.9), (46.0, 8.9), (46.2, 8.6), (43.0, 2.0),
               (43.0, 1.0), (43.0, 0.0)])

WHEELS_FT = {'M': (1.06, 0.45), 'T': (0.72, 0.33)}
GEAR = dict(main=[dict(pivot=(25.5, 4.6, -0.7), axle=(26.3, 5.6, -3.45), fold='in', door=True)],
            nose=dict(pivot=(11.6, 0.0, -1.6), axle=(12.3, 0.0, -3.78), fold='aft'))
GZ = -4.5
PROPS = []
# MiG-17 canopy (M17 units): windscreen base front fwd 32 up 6 -> s 8.6 z 3.2; rear fwd 13 -> s 15.6; top up 10 -> z 5.05
CK = dict(donor='M17', kx=1.55, ky=1.12, kz=1.45, s0=8.6, z0=3.15, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# stores: mid F250.GAS (275 gal) tanks (hp 3), outboard AIM-9B pair (hp 4) (FA's SIDEM.SH like the F11F)
AAM = dict(sh='SIDEM.SH', L=29, drop=2.0, pylon=(8, -8))
STORES = [('R', 3, 2, ST_TANK, (26, -7, -9)), ('L', 3, 1, ST_TANK, (-26, -7, -9)),
          ('R2', 4, 2, ST_AAM, (37, -5, -21)), ('L2', 4, 1, ST_AAM, (-37, -5, -21))]   # MK-82 (hp 5) not drawn (CODE room)

# long pitot boom from under the intake lip (red / white bands, Kuoyi 2026-12-26 "機頭前有一根長空速管")
PITOT = dict(s0=-5.7, s1=0.2, z=-1.25, r=0.22, bands=4)
def EXTRA(M):
    n = PITOT['bands']; L = PITOT['s1'] - PITOT['s0']
    for k in range(n):
        a = PITOT['s0'] + L * k / n; b = PITOT['s0'] + L * (k + 1) / n
        lathe_body(M, [(a, PITOT['r'] * (0.6 if k == 0 else 1.0), PITOT['r']), (b, PITOT['r'], PITOT['r'])], 0.0,
                   PITOT['z'], K=3, nose=0.15 if k == 0 else False, tail=False, col=161 if k % 2 == 0 else 144)

OVL = dict(img='/mnt/project-files/f100c/ref/F100_line.png',
           side=dict(o=(408, 579), ppf=11.28, box=(330, 440, 960, 640)),
           top=dict(o=(548, 324.5), ppf=11.28, es=(-1, 0), ea=(0, 1), box=(0, 110, 620, 540)))


# ------------------------------------------------------------------ paint: F-104A natural metal, red nose, red/white tail
SILVER, SILV2, BLK, DARK, RED, WHT, OD = 146, 147, 159, 157, 161, 144, 157
FRAMES = (8.6, 15.6, 20.0, 25.0, 36.0, 41.0)
INTAKE = 0.35                             # black intake inside the lip
NOSE_RING = (0.0, 0.9)                    # red intake lip ring
FIN_LE = ((38.2, 5.65), (44.8, 11.16))
STRIPE = 0.75                             # red / white band width (ft, square to the fin LE)


def _fin(s, z):
    """red / white bands parallel to the fin leading edge on the upper fin, red tip cap"""
    if z > 10.55: return RED
    if z < 4.7: return None
    (s0, z0), (s1, z1) = FIN_LE
    ds, dz = s1 - s0, z1 - z0; L = (ds * ds + dz * dz) ** 0.5
    d = ((s - s0) * dz - (z - z0) * ds) / L            # distance aft of the LE line
    return RED if int(np.floor(d / STRIPE)) % 2 == 0 else WHT


def _side(s, z, left):
    if s < INTAKE: return BLK
    if s > 45.5 and abs(z) < 1.3: return DARK                        # tail pipe
    if NOSE_RING[0] <= s < NOSE_RING[1]: return RED                  # red intake ring
    if s > 30.5 and z > 3.6:
        c = _fin(s, z)
        if c is not None: return c
        return seam_col(SILVER, 'L' if on(s, 45.0, 0.05) else None)
    if 4.0 < s < 8.6 and z > 2.2 + (8.6 - s) * 0.08: return OD                          # anti-glare panel ahead of the windscreen
    c = INS.us_star(s - 26.0, z - 1.2, 1.15, '1947')                 # USAF 1947 star-and-bar (as on the F-101A)
    if c is not None: return c
    if 3.0 < s < 4.6 and -1.2 < z < -0.6 and int((s - 3.0) / 0.4) % 2 == 0: return DARK   # M39 gun ports
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(SILVER, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < INTAKE: return BLK
    if s > 45.5 and ax < 1.3: return DARK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if NOSE_RING[0] <= s < NOSE_RING[1]: return RED
        if not bottom and 4.0 < s < 8.6 and ax < 0.6 + (s - 4.0) * 0.13: return OD
        return seam_col(SILVER, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 35.5 and ax < 9.2:                                         # all-moving tailplane
        return SILVER
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05 or ax > 18.5: return SILVER
    up_left = (x < 0) != bottom                                       # upper LEFT / lower RIGHT: star; others: USAF
    if up_left:
        c = INS.us_star(ax - 11.0, chord_s(11.0, 0.45) - s, 1.6, '1947')
        if c is not None: return c
    else:
        t = text_at('USAF', (ax - 11.0) if (x > 0) != bottom else (11.0 - ax), chord_s(ax, 0.45) - s, 2.4, edge=0)
        if t == 1: return BLK
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(5.3, 9.0)))


POLISHED = True                           # F-104A (f10a.SH) polished aluminium, ww2auto polish()


def PAINT(kind, s, a, left):
    c = _side(s, a, left) if kind[0] in 'RL' else _top(s, a, kind == 'B')
    return polish(kind, s, a, c, SILVER) if POLISHED else c
