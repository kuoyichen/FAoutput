# Douglas SBD-3 Dauntless (Kuoyi's SBD_line = SBD 3-view (oblique top), SBD_color = Kolyadko profile of SBD-3 "B-1"
# BuNo 4687, Lt Richard H. Best, CO VB-6 (CV-6 Enterprise), Midway 1942: blue-grey upper, light grey under, stars
# upper LEFT / lower RIGHT wing and on the fuselage, black "B-1").  Built NEW with ww2auto: R-1820 cowl, long
# greenhouse (pilot + rear gunner), low wing with straight taper and round tips, inward-retracting main gear, tail
# wheel, 3-blade Hamilton prop, 1,000 lb centre bomb + 2 x 100 lb wing bombs.
# Measured on SBD_color.png (440 x 454): side nose LEFT, spinner tip (59, 76) 9.88 px/ft (length 33.1 ft); top view
# nose UP, spinner (220, 122) 9.9 px/ft lengthwise, span drawn 44 ft -> scaled to the real 41.5 ft.
# Real: length 33 ft 1.25 in (10.09 m), span 41 ft 6.25 in (12.66 m), height 13 ft 7 in.
NAME = BASE = 'SBD'
LENGTH = 33.1
S0 = 11.0
FUS = [(0.30, 0.40, 0.40, -0.40, 2.0, 2.0),      # spinner tip
       (1.00, 0.85, 0.85, -0.85, 2.0, 2.0),
       (1.10, 2.10, 2.30, -2.20, 2.0, 2.0),      # R-1820 cowl lip
       (4.10, 2.30, 2.90, -2.40, 2.0, 2.1),
       (6.20, 2.10, 3.10, -2.55, 2.2, 2.3),      # windshield base
       (6.70, 2.05, 3.10, -2.60, 5.0, 2.3),      # cockpit deck (long greenhouse)
       (16.8, 1.80, 2.90, -2.30, 5.0, 2.3),
       (17.3, 1.78, 2.90, -2.20, 2.2, 2.2),
       (21.9, 1.35, 2.60, -1.40, 2.1, 2.1),
       (26.4, 0.90, 2.40, -0.66, 2.0, 2.0),
       (33.0, 0.20, 1.20, 0.30, 2.0, 2.0)]
K_FUS = 10

SPAN_K = 20.75 / 22.2
DH = np.tan(np.radians(6.0))
def _z(h): return -1.9 + (h - 2.0) * DH
WING = [(h * SPAN_K if h > 2.1 else h, le, te, t, _z(h * SPAN_K if h > 2.1 else h)) for h, le, te, t in
        [(2.0, 6.90, 17.40, 1.70), (4.5, 6.90, 17.20, 1.55), (17.0, 8.60, 14.40, 0.80), (20.5, 9.40, 12.90, 0.55),
         (21.7, 10.00, 12.30, 0.45), (22.2, 10.60, 11.70, 0.40)]]
AIL_X = (11.5, 19.8)

FINS = [dict(x=0.0, hinge=31.0,
             out=[(26.2, 2.4), (27.3, 3.8), (28.4, 5.2), (30.0, 6.9), (30.7, 7.2), (32.0, 6.2), (32.8, 4.4),
                  (33.1, 2.6), (32.8, 0.6), (32.5, -0.4), (31.0, -0.2), (29.5, 1.5)])]
TP = dict(z=0.6, hinge=30.0, x0=0.4, lens=False,
          out=[(27.0, 0.0), (27.0, 1.3), (27.6, 4.0), (28.4, 7.5), (29.2, 8.6), (30.4, 8.9), (31.3, 8.2),
               (31.3, 0.0)])

WHEELS_FT = {'M': (1.20, 0.38), 'T': (0.45, 0.18)}
GEAR = dict(main=[dict(pivot=(8.5, 6.0, -2.3), axle=(8.0, 6.2, -5.8), fold='in', shift=2)],
            tail=dict(pivot=(31.0, -0.2), len=1.4, fixed=True))
GZ = -7.0
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=5.4, n=3, col=159, tip=187)]       # Hamilton Standard 10 ft 10 in
CK = dict(kx=0.9, ky=0.95, kyg=1.75, kz=0.65, s0=6.2, z0=3.1, pilots=[0.0, 7.0], ws=0.95, snap=0.9, pz=0.15, frames=True, back=[1])
STORES = [('C', 3, 1, ST_BOMB, (0, -9, 0)), ('R', 4, 2, ST_BOMB, (22, -7, 0)), ('L', 4, 1, ST_BOMB, (-22, -7, 0))]
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/SBD/ref/SBD_color.png',
           side=dict(o=(59, 76), ppf=9.88, box=(40, 0, 395, 115)),
           top=dict(o=(220, 122), ppf=9.9, ppa=10.6, es=(0, 1), ea=(1, 0), box=(0, 115, 440, 454)))


# ------------------------------------------------------------------ paint
BLUE, GREY, BLK, WHT = 140, 152, 159, 144  # Light Gray under (Kuoyi 2026-12-17; 147 read white)
FRAMES = (1.1, 4.1, 6.2, 17.3, 21.9)


def _side(s, z, left):
    if s < 1.1: return 157
    c = INS.us_star(s - 22.0, z - 0.6, 1.7, '1942')
    if c is not None: return c
    t = text_at('B-1', (s - 17.0) if left else (17.0 - s), z - 0.9, 1.3, edge=0)
    if t == 1: return BLK
    base = GREY if z < -1.8 + 0.06 * s else BLUE
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 31.0, 0.05) and z > 2.2: k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.1: return 157
    base = GREY if bottom else BLUE
    if ax < fus_w(s) + 0.15: return seam_col(base, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 26.5: return seam_col(base, 'L' if on(s, 30.0, 0.06) and ax > 0.5 else None)
    if (x < 0) != bottom:                                            # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 14.5, chord_s(14.5, 0.45) - s, 2.4, '1942')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.5, 11.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=29.5)
