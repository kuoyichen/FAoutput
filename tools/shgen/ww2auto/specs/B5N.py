# Nakajima B5N "Kate" (Kuoyi's B5N_line = B5N1 Model 11 3-view, B5N_color = B5N2 Model 12 "BI-323" (Soryu)
# profile: light grey-green overall, black cowl and anti-glare, hinomaru, dark blue fuselage band, red tail code).
# Built NEW with ww2auto: long 3-seat greenhouse (pilot, observer, gunner), inward-retracting main gear.
# Measured on B5N_line.jpg: side spinner tip (88.6, 57.9) 7.65 px/ft; top view nose UP (centre x 203, spinner y 213,
# 7.57 px/ft); front centre x 202.5 / thrust line y 152.5 (5.3 deg dihedral from the root).
# Real B5N2: length 10.30 m (33.8 ft), span 15.52 m (50.9 ft).  Bottom "23" left out (mirrored bottom texture).
NAME = BASE = 'B5N'
LENGTH = 33.8
S0 = 10.0
FUS = [(0.10, 0.20, 0.20, -0.20, 2.0, 2.0),
       (0.60, 0.45, 0.45, -0.45, 2.0, 2.0),
       (1.00, 0.60, 0.60, -0.60, 2.0, 2.0),
       (1.15, 1.80, 1.80, -1.85, 2.0, 2.0),      # Sakae cowl lip
       (1.67, 2.07, 2.25, -2.24, 2.0, 2.0),
       (4.85, 2.07, 2.38, -2.60, 2.0, 2.2),
       (6.00, 1.95, 2.40, -2.80, 2.1, 2.4),
       (6.70, 1.90, 2.43, -2.90, 2.2, 2.5),      # windshield base
       (7.20, 1.88, 2.05, -2.95, 5.0, 2.6),      # 3-seat greenhouse deck
       (13.8, 1.62, 2.00, -2.60, 5.0, 2.5),
       (18.8, 1.42, 2.00, -1.80, 5.0, 2.3),
       (19.3, 1.40, 2.30, -1.67, 2.1, 2.2),
       (21.3, 1.32, 1.87, -1.40, 2.0, 2.1),
       (23.2, 1.15, 1.60, -1.10, 2.0, 2.0),
       (26.0, 0.86, 1.40, -0.85, 2.0, 2.0),
       (27.6, 0.75, 1.31, -0.74, 2.0, 2.0),
       (30.0, 0.53, 0.95, -0.50, 2.0, 2.0),
       (32.4, 0.25, 0.56, -0.37, 2.0, 2.0),
       (33.8, 0.05, 0.10, -0.10, 2.0, 2.0)]
K_FUS = 12


def _z(h): return -1.35 + 0.093 * (h - 2.0)


WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.0, 6.87, 21.0, 1.60), (7.0, 6.40, 18.1, 1.40), (13.6, 6.74, 15.8, 1.10), (20.1, 7.40, 13.5, 0.75),
         (23.4, 7.86, 11.8, 0.55), (24.7, 8.50, 10.9, 0.46), (25.4, 9.50, 10.2, 0.44)]]
AIL_X = (15.5, 23.0)

FINS = [dict(x=0.0, hinge=30.7,
             out=[(26.0, 1.40), (27.6, 1.35), (28.3, 2.50), (29.1, 3.90), (29.9, 5.23), (30.7, 5.53), (31.5, 5.50),
                  (32.1, 5.20), (32.5, 4.60), (32.7, 3.80), (32.75, 0.80), (32.9, -0.06), (31.8, -0.10), (30.7, 0.0)])]
TP = dict(z=1.1, hinge=31.4, x0=0.3, lens=False,
          out=[(28.4, 0.0), (28.6, 2.0), (29.0, 5.0), (29.5, 6.8), (30.1, 7.6), (30.7, 7.9), (31.4, 7.7),
               (32.1, 7.0), (32.6, 5.0), (32.9, 2.0), (33.0, 0.0)])

WHEELS_FT = {'M': (1.05, 0.30), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(8.6, 5.4, -1.85), axle=(8.1, 5.9, -5.85), fold='in', shift=2)],
            tail=dict(pivot=(32.0, -0.6), len=0.9))
GZ = -6.9
PROPS = [dict(s=0.93, x=0.0, z=0.0, R=5.25, n=3, col=151, tip=177)]
CK = dict(kx=0.73, ky=0.85, kyg=1.73, kz=0.635, s0=6.7, z0=2.0, pilots=[0.0, 4.0, 7.6], ws=0.9, snap=0.9, pz=0.15, frames=True, back=[2])
STORES = [('C', 3, 1, ST_BOMB, (0, -9, 0)), ('R', 4, 2, ST_BOMB, (25, -5, 0)), ('L', 4, 1, ST_BOMB, (-25, -5, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/B5N/ref/B5N_line.jpg',
           side=dict(o=(88.6, 57.9), ppf=7.65, box=(80, 5, 360, 105)),
           top=dict(o=(203, 213), ppf=7.57, es=(0, 1), ea=(1, 0), box=(0, 200, 411, 486)))

# ------------------------------------------------------------------ paint
SKIN, BLK, RED, WHT, BLUE = 145, 159, 177, 144, 141


def _side(s, z, left):
    if s < 1.15: return 151
    if s < 6.0: return BLK
    if s < 6.8 and z > 2.0: return BLK
    c = INS.hinomaru(s - 21.8, z + 0.05, 1.25, white=0.15)
    if c is not None: return c
    if 25.5 <= s < 26.1: return BLUE                                # carrier band
    t = text_at('BI-323', (s - 30.4) if left else (30.4 - s), z - 3.2, 0.75)
    if t == 1: return RED
    k = None
    if any(on(s, p, 0.06) for p in (6.0, 19.3, 23.2, 27.6)): k = 'F'
    elif on(s, 30.7, 0.06) and z > 0.2: k = 'L'
    elif 7 < s < 27 and on(z, -0.4, 0.05): k = 'F'
    return seam_col(SKIN, k)


def _top(s, ax, bottom):
    if s < 1.15: return 151
    if s < 6.0 and ax < 2.2: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and s < 6.8: return BLK                       # anti-glare in front of the windshield
        if 25.5 <= s < 26.1: return BLUE
        return seam_col(SKIN, 'F' if any(on(s, p, 0.06) for p in (19.3, 23.2, 27.6)) else None)
    if s > 28.0:
        return seam_col(SKIN, 'L' if on(s, 31.4, 0.07) and ax > 0.35 else None)
    c = INS.hinomaru(s - chord_s(19.5, 0.45), ax - 19.5, 1.9)
    if c is not None: return c
    if not bottom and 2.6 < ax < 3.1: return BLK                    # wing-root walkway stripes
    return seam_col(SKIN, seam_wing_generic(s, ax, bottom, panels=(7.0, 13.6)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=30.3)
