# Curtiss P-40E Warhawk (Kuoyi's P40_line = P-40E 3-view (3 guns per wing), P40_color = model of an AVG / ROC
# "Flying Tigers" P-40: tan / dark green camouflage, light grey under, ROC blue-sky-white-sun on the wings, shark
# mouth, white "77", red fuselage band, "P-8173" on the fin).  Built NEW with ww2auto: Allison nose with the deep chin
# radiator, low canopy + raised turtle deck, 3-blade Curtiss Electric prop, main legs fold aft, retractable tail wheel,
# centre drop tank / 500 lb bomb.
# Measured on P40_line.png: side view nose LEFT, spinner tip (98.3, 397.2) 6.75 px/ft; top view nose LEFT, spinner
# tip (99, 233) 6.75 px/ft; front view (centre x 207, hub y 46) for the wing dihedral (root chord z -1.9, tip ~0).
# Real: length 31 ft 8.5 in (9.66 m), span 37 ft 4 in (11.38 m), height 12 ft 4 in.
NAME = BASE = 'P40'
LENGTH = 31.7
S0 = 11.0
FUS = [(0.15, 0.25, 0.25, -0.25, 2.0, 2.0),      # spinner tip
       (0.90, 0.85, 0.85, -0.85, 2.0, 2.0),
       (2.45, 1.32, 1.32, -1.35, 2.0, 2.0),      # spinner back
       (3.10, 1.45, 1.50, -3.30, 2.1, 2.8),      # chin radiator intake
       (6.10, 1.55, 1.64, -3.60, 2.2, 2.8),
       (9.40, 1.55, 1.70, -3.30, 2.2, 2.6),
       (11.4, 1.50, 1.72, -2.95, 2.3, 2.5),      # windshield base
       (11.9, 1.48, 1.60, -2.80, 5.0, 2.5),      # cockpit deck (F51 glass + pilot)
       (14.5, 1.40, 1.60, -2.40, 5.0, 2.3),
       (18.6, 1.15, 1.60, -2.05, 5.0, 2.3),
       (19.2, 1.10, 2.50, -1.98, 2.2, 2.2),      # turtle deck behind the canopy
       (21.5, 0.95, 2.35, -1.70, 2.1, 2.1),
       (24.2, 0.75, 2.13, -1.45, 2.0, 2.0),
       (26.8, 0.58, 1.67, -1.15, 2.0, 2.0),
       (29.5, 0.42, 1.10, -0.65, 2.0, 2.0),
       (31.7, 0.10, 0.47, 0.00, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(6.3))
def _z(h): return -1.9 + (h - 1.5) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.5, 9.40, 18.40, 1.30), (4.0, 9.50, 17.60, 1.15), (7.0, 9.55, 16.40, 1.00), (11.4, 9.60, 15.00, 0.80),
         (15.9, 9.80, 13.50, 0.62), (17.6, 10.20, 12.40, 0.52), (18.4, 10.80, 11.90, 0.46), (18.6, 11.10, 11.65, 0.44)]]
AIL_X = (12.9, 17.8)

FINS = [dict(x=0.0, hinge=29.8,
             out=[(26.0, 1.70), (27.5, 2.40), (29.1, 3.95), (29.6, 4.55), (30.1, 4.87), (30.8, 4.85), (31.3, 4.60),
                  (31.8, 3.80), (32.1, 2.63), (32.25, 1.20), (32.2, 0.33), (31.8, -1.15), (30.9, -1.0), (29.8, -0.4),
                  (29.0, 0.6)])]
TP = dict(z=0.6, hinge=29.4, x0=0.4, lens=False,
          out=[(26.2, 0.0), (26.2, 0.8), (27.1, 3.7), (28.0, 5.6), (28.6, 6.3), (29.8, 6.85), (31.0, 6.4), (31.7, 5.3),
               (32.0, 3.5), (32.1, 1.0), (32.1, 0.0)])

WHEELS_FT = {'M': (1.33, 0.40), 'T': (0.45, 0.18)}
GEAR = dict(main=[dict(pivot=(10.4, 5.6, -2.2), axle=(10.2, 5.6, -5.9), fold='aft', door=True)],
            tail=dict(pivot=(27.9, -1.0), len=1.4))
GZ = -7.23
PROPS = [dict(s=2.0, x=0.0, z=0.0, R=5.5, n=3, col=159, tip=187)]       # Curtiss Electric 11 ft
CK = dict(kx=0.73, ky=1.05, kyg=1.05, kz=0.55, s0=11.4, z0=1.6, pilots=[0.0], ws=0.7, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_TANK, (0, -9, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/P40/ref/P40_line.png',
           side=dict(o=(98.3, 397.2), ppf=6.75, box=(85, 355, 330, 445)),
           top=dict(o=(99, 233), ppf=6.75, box=(85, 100, 330, 365)))


# ------------------------------------------------------------------ paint
TAN, GRN, GREY, WHT, BLK, RED, BLUE = 86, 105, 145, 144, 159, 177, 141
FRAMES = (2.45, 9.4, 19.2, 24.2, 26.8)


def roc_sun(a, b, r):
    """ROC blue sky, white sun: blue disc, white 12-ray sun, blue ring round the white centre disc"""
    d = np.hypot(a, b)
    if d > r: return None
    if d < 0.36 * r: return WHT
    if d < 0.42 * r: return BLUE
    if d < 0.75 * r:
        th = (np.degrees(np.arctan2(a, b)) + 360.0) % 30.0
        if abs(th - 15.0) > 15.0 - 15.0 * (d - 0.42 * r) / (0.33 * r): return WHT
    return BLUE


def camo(s, a):
    return GRN if mottle(s, a, seed=3, scale=2.4, frac=0.45) else TAN


def _shark(s, z):
    """shark mouth on the chin (red mouth, white teeth, black lips) + eye"""
    if 2.7 < s < 6.4:
        t = (s - 2.7) / 3.5
        zu = -0.85 - 0.75 * t; zl = -3.25 + 1.65 * t
        if zl - 0.09 < z < zu + 0.09:
            if z > zu or z < zl: return BLK
            tooth = 0.32 * (1 - abs((s * 3.2) % 2 - 1)) * (1 - 0.4 * t)
            if z > zu - tooth or z < zl + tooth: return WHT
            return RED
    d = np.hypot(s - 6.0, z + 0.55)
    if d < 0.16: return BLK
    if d < 0.33: return WHT
    if d < 0.40: return BLK
    return None


def _side(s, z, left):
    if s < 2.45: return 157
    c = _shark(s, z)
    if c is not None: return c
    if 23.0 < s < 23.5: return RED                                  # fuselage band
    t = text_at('77', (s - 21.0) if left else (21.0 - s), z + 0.1, 1.6)
    if t == 1: return WHT
    if s > 27.5:
        t = text_at('P-8173', (s - 30.4) if left else (30.4 - s), z - 3.45, 0.45)
        if t == 1: return WHT
    if 2.8 < s < 7.2 and 0.25 < z < 0.6:                            # 6 exhaust stacks each side
        k = (s - 2.8) / (4.4 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    base = GREY if z < fus_zb(s) * 0.55 else camo(s, z)
    k = None
    if any(on(s, p, 0.05) for p in FRAMES): k = 'F'
    elif on(s, 29.8, 0.05) and z > 1.5: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.45: return 157
    base = GREY if bottom else camo(s, ax)
    if ax < fus_w(s) + 0.15:
        return seam_col(base, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 25.5: return seam_col(base, 'L' if on(s, 29.4, 0.06) and ax > 0.45 else None)
    c = roc_sun(ax - 13.5, chord_s(13.5, 0.45) - s, 2.0)
    if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.0, 7.0, 11.4)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
