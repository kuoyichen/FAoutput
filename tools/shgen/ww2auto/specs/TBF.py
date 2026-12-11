# Grumman TBF-1C Avenger (Kuoyi's TBF_line = TBF 3-view, TBF_color = Avenger profiles; the middle one is used:
# 1943 US Navy blue-grey upper, light grey under, star with bars, white "47" on the fin).  Built NEW with ww2auto:
# deep fuselage with bomb bay, R-2600 cowl, long greenhouse (pilot + radio operator), dorsal ball turret (lathe
# body), mid-low wing with square-cut tips, outward-retracting main gear, tail wheel, 3-blade Hamilton prop.
# Measured on TBF_line.png (407 x 491): side nose LEFT, hub (9, 77) 6.19 px/ft (length 40.9 ft); top view nose
# LEFT, hub (9, 306) 6.19 px/ft (drawing span 57 ft -> scaled to the real 54.2 ft).
# Real: length 40 ft 11.5 in (12.48 m), span 54 ft 2 in (16.51 m), height 15 ft 5 in.
NAME = BASE = 'TBF'
LENGTH = 40.9
S0 = 15.0
FUS = [(0.40, 0.45, 0.45, -0.45, 2.0, 2.0),      # prop hub
       (1.20, 0.90, 0.90, -0.90, 2.0, 2.0),
       (2.10, 2.25, 2.70, -2.90, 2.0, 2.0),      # R-2600 cowl lip
       (3.80, 2.40, 3.10, -3.40, 2.0, 2.1),
       (6.60, 2.30, 3.90, -3.70, 2.1, 2.4),
       (9.50, 2.20, 4.00, -3.75, 2.2, 2.6),      # windshield base
       (10.0, 2.20, 4.00, -3.75, 5.0, 2.6),      # cockpit deck (long greenhouse)
       (19.5, 2.10, 4.05, -3.60, 5.0, 2.6),
       (20.0, 2.05, 4.05, -3.50, 2.2, 2.5),
       (22.8, 1.90, 4.00, -3.50, 2.2, 2.3),
       (28.4, 1.40, 3.55, -2.90, 2.1, 2.1),
       (34.1, 0.85, 3.50, -1.20, 2.0, 2.0),
       (40.8, 0.20, 3.55, 2.60, 2.0, 2.0)]
K_FUS = 10

SPAN_K = 27.1 / 28.3
DH = np.tan(np.radians(5.0))
def _z(h): return -1.8 + (h - 2.2) * DH
WING = [(h * SPAN_K if h > 2.3 else h, le, te, t, _z(h * SPAN_K if h > 2.3 else h)) for h, le, te, t in
        [(2.2, 9.90, 21.20, 1.75), (7.1, 9.90, 20.80, 1.55), (16.0, 10.80, 20.10, 1.10), (26.5, 12.00, 18.60, 0.65),
         (27.8, 12.50, 17.90, 0.55), (28.3, 13.20, 17.40, 0.50)]]
AIL_X = (16.5, 25.5)

FINS = [dict(x=0.0, hinge=38.1,
             out=[(34.1, 3.9), (35.0, 6.6), (36.0, 10.0), (36.5, 10.3), (39.7, 10.3), (40.3, 8.5), (40.9, 3.6),
                  (40.6, 1.5), (39.7, 0.8), (38.1, 1.2), (36.0, 3.6)])]
TP = dict(z=3.2, hinge=37.9, x0=0.4, lens=False,
          out=[(34.6, 0.0), (34.6, 1.8), (35.2, 4.0), (35.4, 9.3), (36.0, 10.1), (39.8, 10.1), (40.3, 9.3),
               (40.3, 0.0)])

WHEELS_FT = {'M': (1.40, 0.45), 'T': (0.50, 0.20)}
GEAR = dict(main=[dict(pivot=(12.0, 8.4, -2.0), axle=(11.0, 9.0, -6.8), fold='out', shift=2)],
            tail=dict(pivot=(33.5, -0.6), len=1.5, fixed=True))
GZ = -8.2
PROPS = [dict(s=1.2, x=0.0, z=0.0, R=6.5, n=3, col=159, tip=187)]       # Hamilton Standard 13 ft
CK = dict(kx=0.95, ky=0.95, kyg=1.95, kz=0.75, s0=9.5, z0=4.0, pilots=[0.0, 6.5], ws=1.0, snap=0.9, pz=0.2, frames=True, back=[1])
STORES = []                                       # torpedo / bombs in the internal bay

OVL = dict(img='/mnt/project-files/ww2auto/TBF/ref/TBF_line.png',
           side=dict(o=(9, 77), ppf=6.19, box=(0, 0, 280, 115)),
           top=dict(o=(9, 306), ppf=6.19, box=(0, 125, 280, 491)))

TUR_S, TUR_Z = 21.6, 4.3


def EXTRA(M):
    """dorsal ball turret (Grumman 150SE, one .50)"""
    lathe_body(M, [(20.4, 0.6, 0.6), (20.9, 1.15, 1.15), (21.6, 1.35, 1.35), (22.3, 1.15, 1.15), (22.8, 0.6, 0.6)],
               0.0, TUR_Z, K=8, nose=0.1, tail=0.1)


# ------------------------------------------------------------------ paint
SEA, INT, LGY, WHT, GLS, BLK = 142, 140, 147, 144, 131, 159
FRAMES = (2.1, 6.6, 9.5, 20.0, 22.8, 28.4)


def _side(s, z, left):
    if s < 1.2: return 157
    if abs(s - TUR_S) < 1.4 and z > TUR_Z - 0.4: return GLS if z > TUR_Z else INT
    c = INS.us_star(s - 26.0, z - 0.5, 1.6, '1943')
    if c is not None: return c
    if s > 35.0 and z > 3.6:
        t = text_at('47', (s - 37.4) if left else (37.4 - s), z - 7.6, 1.5, edge=0)
        if t == 1: return WHT
    base = LGY if z < -1.8 + 0.08 * s else INT
    k = 'F' if any(on(s, p, 0.06) for p in FRAMES) else None
    if on(s, 38.1, 0.06) and z > 3.6: k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.2: return 157
    if not bottom and ax < 1.4 and abs(s - TUR_S) < 1.4: return GLS
    base = LGY if bottom else SEA
    if ax < fus_w(s) + 0.15: return seam_col(base, 'F' if any(on(s, p, 0.06) for p in FRAMES) else None)
    if s > 34.0: return seam_col(base, 'L' if on(s, 37.9, 0.07) and ax > 0.5 else None)
    if (x < 0) != bottom:                                            # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 19.0, chord_s(19.0, 0.45) - s, 2.4, '1943')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(7.1, 16.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
SIGNED_TB = True

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=32.0)
