# Grumman F9F-8 Cougar (swept-wing Panther, US Navy 1954-).  Built NEW with ww2auto like the F-86F (wing-root
# intakes, 35 deg wing that folds up beside the canopy when parked, tailplane on the fin).
# Kuoyi 2026-12-17: refs F9F8_line (BuAer "Descriptive arrangement F9F-8": side nose LEFT, top nose DOWN, front view
# with the wings FOLDED) + F9F8_color (glossy sea blue, yellow nose cap / nose flash / wing leading edges / fin tip).
# "依據 F86 的經驗 ... 若本來就有同名的就蓋掉": new F9F8.SH / _F9F8.PIC / F9F8.PT (old F9F6.PT on dem.SH untouched).
# Measured on F9F8_line.png (345 x 579): 5.58 px/ft from the 45 ft 8.4 in probe-to-rudder dimension (side x 36 -> 291);
# body (no probe) 40.8 ft; side datum y 498 (nose tip), top view centre x 177.5, nose y 255; span 34 ft 6 in.
# Wing fold hinge |x| 6.0 ft, folded ~80 deg (front view: folded span 15 ft 8 in).
# Korean War jets use the MiG-17 canopy (Kuoyi 2026-12-16) -> CK donor='M17', floor_skin.
NAME = BASE = 'F9F8'
SIGNED_TB = True
LENGTH = 40.8
S0 = 20.0
PPF = 5.58
FUS = [(0.00, 0.15, 0.30, -0.30, 2.0, 2.0),      # nose cap (yellow)
       (1.16, 0.85, 0.72, -0.90, 2.0, 2.0),
       (2.60, 1.40, 1.25, -1.43, 2.0, 2.0),
       (4.00, 1.75, 1.61, -1.79, 2.0, 2.0),
       (6.20, 2.15, 1.97, -2.06, 2.0, 2.0),
       (7.60, 2.24, 2.33, -2.15, 5.0, 2.0),      # windshield base
       (11.5, 2.55, 2.70, -2.33, 5.0, 2.1),
       (17.5, 2.69, 2.87, -2.33, 5.0, 2.1),      # canopy rear
       (18.3, 2.69, 2.87, -2.33, 2.1, 2.1),
       (24.2, 2.50, 2.87, -2.33, 2.1, 2.1),
       (27.8, 2.15, 3.00, -2.20, 2.0, 2.0),
       (30.6, 1.90, 3.10, -1.97, 2.0, 2.0),
       (33.0, 1.55, 2.60, -1.80, 2.0, 2.0),
       (36.0, 1.35, 1.20, -1.60, 2.0, 2.0)]      # tail pipe (back cap = black exhaust)
K_FUS = 8

HINGE = 6.0
TIP = 17.25
def _le(x): return 13.0 + (x - 2.7) * 2.2 / 2.9 if x < 5.6 else 15.2 + (x - 5.6) * 0.73
def _te(x): return 31.0 - (x - 2.7) * 4.3 / 2.9 if x < 5.6 else 26.7 + (x - 5.6) * 0.343
def _z(x): return -0.40
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(2.7, 1.30), (HINGE, 1.10), (11.5, 0.80), (TIP, 0.55)]]
AIL_X = (0.0, 0.0)                                        # F9F-8 rolls with spoilers: no ailerons
FLAP = dict(x0=2.7, deg=40)                 # Kuoyi 2026-12-17: inner-wing flaps up to the fold hinge
ORDER_CONORMAL = 0.95   # 2026-12-17: thin side faces inside a plane's EPS band are not 'coplanar' (MIG15 far tank drew over the tail)

# fin (side): LE root s 28.5 -> tip z 9.86 s 37.7..39.0 -> TE down to s 40.8 z 2.5; rudder hinge s 38.2
FINS = [dict(x=0.0, hinge=38.2,
             out=[(28.5, 3.05), (30.6, 4.3), (32.0, 5.38), (33.4, 6.45), (34.9, 7.71), (36.3, 9.0), (37.7, 9.86),
                  (39.0, 9.86), (39.4, 9.5), (40.8, 2.5), (36.4, 1.3), (33.0, 2.55)])]
# swept tailplane on the fin (z 5.0), half span 7.1 ft
TP = dict(z=5.0, hinge=37.4, x0=0.0, lens=False,
          out=[(34.5, 0.0), (34.5, 0.8), (39.2, 6.8), (39.6, 7.1), (41.2, 7.1), (41.2, 6.7), (38.1, 0.8), (38.1, 0.0)])
FOLD = dict(x=HINGE, roll=80.0)

WHEELS_FT = {'M': (1.00, 0.46), 'T': (0.75, 0.38)}
GEAR = dict(main=[dict(pivot=(20.3, 4.1, -1.2), axle=(20.8, 4.1, -3.4), fold='in', door=True)],
            nose=dict(pivot=(8.4, 0.0, -1.8), axle=(7.6, 0.0, -3.65), fold='aft'))
GZ = -4.4
HOOK = dict(s=35.0)
PROPS = []
# MiG-17 canopy: windscreen base s 7.6 z 2.33, rear s 17.5, top z 3.94
CK = dict(donor='M17', kx=1.30, ky=1.59, kz=1.22, s0=7.6, z0=2.33, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# 2 x 1,000 lb bombs (Mk-82 stand-in): real pylons are on the folding panels; drawn just inboard of the hinge
STORES = [('R', 3, 2, ST_BOMB, (15, -6, 2)), ('L', 3, 1, ST_BOMB, (-15, -6, 2))]

OVL = dict(img='/mnt/project-files/korea/F9F8/ref/F9F8_line.png',
           side=dict(o=(57.5, 498), ppf=PPF, box=(30, 420, 300, 525)),
           top=dict(o=(177.5, 255), ppf=PPF, es=(0, -1), ea=(1, 0), box=(75, 15, 285, 265)))


# ------------------------------------------------------------------ paint (F9F8_color: glossy sea blue + yellow)
GSB, GSB2, BLK, WHT, YEL = 143, 142, 159, 144, 187
FRAMES = (6.2, 7.6, 18.3, 27.8, 33.0)


def _side(s, z, left):
    if s < 1.1: return YEL                                          # yellow nose cap
    if 1.1 <= s < 8.6 and abs(z - (1.45 - 0.33 * (s - 1.1))) < 0.2: return YEL   # nose flash down to the intake
    if s > 35.8 and z < 1.0: return BLK                             # tail pipe
    if s > 28.0 and z > 3.2:
        if z > 9.2: return YEL                                      # yellow fin tip
        return seam_col(GSB, 'L' if on(s, 38.2, 0.05) else None)
    c = INS.us_star(s - 15.0, z + 0.2, 1.0, '1947')
    if c is not None: return c
    if text_at('NAVY', (s - 29.5) if left else (29.5 - s), z - 0.2, 0.9, edge=0) == 1: return WHT
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(GSB, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.1: return YEL
    if s > 35.8 and ax < 1.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return seam_col(GSB, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 34.0 and ax < 7.3:                                       # tailplane, yellow tips
        if ax > 6.3: return YEL
        return seam_col(GSB, 'L' if on(s, 37.4 + 0.3 * ax, 0.06) else None)
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05: return GSB
    if 2.8 < ax < 5.5 and s < _le(ax) + 0.45: return BLK            # wing-root intakes
    if ax > HINGE and (s < _le(ax) + 0.7 or ax > TIP - 0.45): return YEL   # yellow leading edges + tips
    if on(ax, HINGE, 0.06): return GSB2                              # fold line
    up_left = (x < 0) != bottom
    if up_left:
        c = INS.us_star(ax - 11.5, chord_s(11.5, 0.5) - s, 1.4, '1947')
        if c is not None: return c
    elif bottom:
        if text_at('NAVY', (ax - 11.0) if x < 0 else (11.0 - ax), chord_s(ax, 0.5) - s, 1.6, edge=0) == 1: return WHT
    return seam_col(GSB, seam_wing_generic(s, ax, bottom, panels=(HINGE, 11.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
