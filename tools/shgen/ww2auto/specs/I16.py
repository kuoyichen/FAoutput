# Polikarpov I-16 type 29 (Kuoyi's I16_line = I-16 3-view, I16_color = ICM 1/32 marking guide: type 29 of the 7th
# Fighter Regiment, autumn 1941: green upper with black-green stripes, light blue under, red stars on the fin and
# wings, white "75").  Built NEW with ww2auto: big M-63 drum cowl, stubby barrel fuselage, straight wing with round
# tips, inward-retracting main gear, tail skid, 2-blade prop; F51 glass + pilot (rule).
# Measured on I16_line.png (250 x 321, small): side nose LEFT, hub (2.5, 42) 7.74 px/ft (length 20.1 ft); top view
# nose LEFT, hub (8, 203) 7.74 px/ft (drawing span 30.1 ft, scaled to the real 29.5 ft).
# Real: length 6.13 m (20.1 ft), span 9.0 m (29.5 ft), height 3.25 m.
NAME = BASE = 'I16'
LENGTH = 20.1
S0 = 6.0
FUS = [(0.20, 0.35, 0.35, -0.35, 2.0, 2.0),      # prop hub
       (0.80, 0.75, 0.75, -0.75, 2.0, 2.0),
       (1.25, 2.05, 2.10, -2.20, 2.0, 2.0),      # M-63 cowl lip
       (2.30, 2.25, 2.25, -2.30, 2.0, 2.0),
       (4.80, 2.05, 2.30, -1.95, 2.0, 2.1),
       (7.40, 1.75, 2.45, -1.40, 2.2, 2.2),      # windshield base
       (7.90, 1.70, 2.45, -1.35, 5.0, 2.2),      # cockpit deck
       (10.9, 1.45, 2.45, -1.15, 5.0, 2.1),
       (11.4, 1.40, 2.55, -1.10, 2.2, 2.1),      # headrest
       (15.2, 0.85, 1.80, -0.40, 2.1, 2.0),
       (17.8, 0.45, 1.05, 0.00, 2.0, 2.0),
       (20.0, 0.10, 0.50, 0.30, 2.0, 2.0)]
K_FUS = 12

SPAN_K = 14.75 / 15.05                            # drawing span -> real
DH = np.tan(np.radians(3.0))
def _z(h): return -1.3 + (h - 1.8) * DH
WING = [(h * SPAN_K if h > 2 else h, le, te, t, _z(h * SPAN_K if h > 2 else h)) for h, le, te, t in
        [(1.8, 3.20, 9.40, 1.05), (3.9, 3.20, 9.30, 1.00), (9.0, 3.20, 8.50, 0.80), (12.9, 3.40, 7.80, 0.65),
         (14.2, 3.80, 7.40, 0.55), (14.8, 4.30, 6.80, 0.48), (15.05, 5.00, 6.20, 0.42)]]
AIL_X = (6.5, 13.6)

FINS = [dict(x=0.0, hinge=17.8,
             out=[(15.0, 1.9), (16.0, 2.9), (17.0, 4.0), (17.8, 4.9), (18.6, 5.2), (19.3, 4.8), (19.8, 3.8),
                  (20.1, 2.0), (20.0, 0.4), (19.4, 0.1), (18.0, 0.9)])]
TP = dict(z=0.3, hinge=18.2, x0=0.3, lens=False,
          out=[(15.1, 0.0), (15.1, 1.5), (16.3, 3.9), (17.8, 5.5), (18.6, 5.8), (19.4, 4.9), (19.7, 3.0),
               (19.8, 0.0)])

WHEELS_FT = {'M': (1.15, 0.33), 'T': (0.30, 0.10)}
GEAR = dict(main=[dict(pivot=(4.2, 3.4, -1.6), axle=(3.6, 4.4, -4.5), fold='in', door=False)],
            tail=dict(pivot=(19.0, -0.1), len=0.8, fixed=True))
GZ = -5.65
PROPS = [dict(s=0.6, x=0.0, z=0.0, R=4.5, n=2, col=158)]            # 2-blade AV-1, 2.8 m
CK = dict(kx=0.75, ky=0.62, kyg=0.62, kz=0.52, s0=7.4, z0=2.45, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 4, 2, ST_BOMB, (12, -5, 0)), ('L', 4, 1, ST_BOMB, (-12, -5, 0)), ('R2', 4, 2, ST_POD, (18, -4, 0)), ('L2', 4, 1, ST_POD, (-18, -4, 0))]
ROCKETS = dict(n=3, dx=3, L=6, r=1.0, col=151)   # Kuoyi 2026-12-14: RS-82 rockets on rails (6 total), one by one (other planes: rocket pods)
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/I16/ref/I16_line.png',
           side=dict(o=(2.5, 42), ppf=7.74, box=(0, 0, 175, 75)),
           top=dict(o=(8, 203), ppf=7.74, box=(0, 75, 175, 321)))


# ------------------------------------------------------------------ paint
GRN, DGN, LBL, RED, WHT = 104, 109, 130, 177, 144
FRAMES = (2.3, 4.8, 7.4, 11.4, 15.2)


def _camo(s, a):
    """Soviet type 29 field camo: green with soft wavy black-green bands running diagonally"""
    t = 0.42 * s + 0.55 * a + 0.9 * np.sin(0.45 * s + 0.3 * a)
    return DGN if np.sin(t) > 0.35 else GRN


def _side(s, z, left):
    if s < 1.25: return 151
    if z < -0.9 + 0.06 * s: return seam_col(LBL, None)          # light blue under
    if s > 17.3 - 0.25 * z and z > 1.2:                         # fin star
        c = INS.red_star(s - 18.7, z - 3.3, 1.0, white=0.08)
        if c is not None: return c
    t = text_at('75', (s - 12.6) if left else (12.6 - s), z - 0.4, 1.4, edge=0)
    if t == 1: return WHT
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 17.8, 0.05) and z > 1.3: k = 'L'
    return seam_col(_camo(s, z), k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.25: return 151
    if ax > fus_w(s) + 0.15 and 2.5 < s < 10.5:                 # wing stars, both sides, top and bottom
        c = INS.red_star(s - chord_s(10.5, 0.45), ax - 10.5, 1.7, white=0.06 if not bottom else 0.0)
        if c is not None: return c
    base = LBL if bottom else _camo(s, x)
    if ax < fus_w(s) + 0.15: return seam_col(base, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 14.8: return seam_col(base, 'L' if on(s, 18.2, 0.05) and ax > 0.4 else None)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(3.9, 9.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
