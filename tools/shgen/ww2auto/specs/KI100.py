# Kawasaki Ki-100-I Otsu (Kuoyi's KI100_line = Ki-100-I Otsu 3-view (front, top nose UP, side nose LEFT, cut-down
# rear deck + bubble canopy), KI100_color = Ki-100 profile/top: dark green upper, grey under, reddish-brown spinner,
# yellow rear-fuselage band, hinomaru, red fin flash with white stars, yellow IFF leading edges).  Shape follows the
# line drawing (Otsu bubble canopy); paint from the colour sheet.  Built NEW with ww2auto: Ki-61 airframe with the
# wide Ha-112-II radial cowl, inward-retracting main gear, retractable tail wheel, 3-blade prop.
# Measured on KI100_line.png (395 x 506): side view nose LEFT, spinner tip (56, 441) 9.3 px/ft; top view nose UP,
# spinner tip (198, 116) 9.6 px/ft (span 39.4 ft); front view 9.26 px/ft (main wheels +-8.7 ft).
# Real: length 8.82 m (28.9 ft), span 12.0 m (39.4 ft), height 3.75 m.
NAME = BASE = 'KI100'
LENGTH = 28.9
S0 = 9.5
FUS = [(0.20, 0.20, 0.20, -0.20, 2.0, 2.0),      # spinner tip
       (1.00, 0.65, 0.65, -0.65, 2.0, 2.0),
       (1.60, 0.90, 0.95, -0.90, 2.0, 2.0),      # spinner back
       (2.20, 1.90, 1.95, -1.95, 2.0, 2.0),      # cowl lip (Ha-112 radial)
       (3.00, 2.05, 2.15, -2.10, 2.0, 2.0),
       (5.60, 2.00, 2.25, -2.20, 2.0, 2.0),
       (7.70, 1.67, 2.35, -2.35, 2.1, 2.1),
       (9.60, 1.50, 2.55, -2.30, 2.3, 2.2),      # windshield base
       (10.0, 1.48, 2.60, -2.20, 5.0, 2.2),      # cockpit deck (F51 glass + pilot)
       (14.8, 1.25, 2.30, -1.75, 5.0, 2.2),
       (15.4, 1.20, 2.10, -1.70, 2.2, 2.2),      # cut-down rear deck (Otsu)
       (20.2, 0.94, 1.75, -1.10, 2.0, 2.0),
       (23.5, 0.68, 1.55, -0.65, 2.0, 2.0),
       (28.7, 0.10, 0.80, 0.10, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -1.35 + max(0.0, h - 1.6) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.6, 6.90, 14.10, 1.10), (4.0, 7.05, 13.60, 1.00), (8.1, 7.30, 12.70, 0.82), (11.5, 7.50, 12.05, 0.66),
         (14.4, 7.70, 11.50, 0.55), (18.1, 8.00, 10.80, 0.42), (18.8, 9.00, 10.20, 0.36)]]
AIL_X = (11.0, 17.6)
FLAP = dict(x0=1.6, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=26.4,
             out=[(23.5, 1.50), (25.0, 3.20), (26.4, 4.76), (27.5, 4.90), (28.6, 4.40), (28.9, 2.60), (28.75, 0.60),
                  (28.1, 0.20), (26.4, 0.10)])]
TP = dict(z=0.8, hinge=26.4, x0=0.3, lens=False,
          out=[(23.2, 0.0), (23.2, 1.0), (25.5, 6.0), (26.1, 6.4), (26.8, 6.2), (27.2, 5.3), (27.1, 0.0)])

WHEELS_FT = {'M': (0.95, 0.30), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(8.0, 7.3, -1.1), axle=(8.0, 7.8, -5.6), fold='in', door=True)],
            tail=dict(pivot=(25.5, -0.5), len=1.3))
GZ = -6.55
PROPS = [dict(s=0.6, x=0.0, z=0.0, R=4.9, n=3, col=124, tip=187)]       # 3-blade 3.0 m, reddish-brown
CK = dict(kx=0.72, ky=1.0, kyg=1.0, kz=0.55, s0=9.8, z0=2.58, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 2, 1, ST_TANK, (31, -2, 0)), ('L', 2, 1, ST_TANK, (-31, -2, 0))]   # Kuoyi 2026-12-15: tanks out of the gear (was x 25)

OVL = dict(img='/mnt/project-files/ww2auto/KI100/ref/KI100_line.png',
           side=dict(o=(56, 441), ppf=9.3, box=(30, 380, 340, 506)),
           top=dict(o=(198, 116), ppf=9.6, es=(0, 1), ea=(1, 0), box=(0, 105, 395, 395)))


# ------------------------------------------------------------------ paint
DGN, GRY, RED, WHT, YEL, BLK, SPN = 110, 155, 177, 144, 187, 159, 124
FRAMES = (2.2, 5.6, 9.6, 15.4, 20.2, 23.5)


def _fin(s, z):
    """red diagonal flash across the fin with two small white stars."""
    if INS._star(s - 26.0, z - 3.7, 0.38) or INS._star(s - 27.3, z - 3.0, 0.38): return WHT
    d = (z - 1.6) - 0.55 * (s - 24.0)                               # band rising aft
    if 0.9 < d < 2.4 and z > 2.0: return RED
    return None


def _side(s, z, left):
    if s < 1.6: return SPN                                          # reddish-brown spinner
    if s > 23.4 and z > 1.6:
        c = _fin(s, z)
        if c is not None: return c
        return seam_col(DGN, 'L' if on(s, 26.4, 0.05) else None)
    c = INS.hinomaru(s - 17.6, z - 0.3, 0.95, edge=0.1)
    if c is not None: return c
    if 21.0 < s < 21.8: return YEL                                  # yellow rear-fuselage band
    upper = z > -0.6 + 0.02 * s
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(DGN if upper else GRY, k)


def _top(s, ax, bottom):
    if s < 1.6: return SPN
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and 21.0 < s < 21.8: return YEL
        return seam_col(GRY if bottom else DGN, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 22.8:
        return seam_col(GRY if bottom else DGN, 'L' if on(s, 26.4, 0.06) and ax > 0.45 else None)
    if not bottom and 2.5 < ax < 9.5 and s < chord_s(ax, 0.0) + 0.40: return YEL   # IFF strip
    c = INS.hinomaru(s - chord_s(13.0, 0.45), ax - 13.0, 1.45, edge=0.1)
    if c is not None: return c
    return seam_col(GRY if bottom else DGN, seam_wing_generic(s, ax, bottom, panels=(4.0, 11.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
