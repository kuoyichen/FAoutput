# Kyushu J7W1 Shinden (Kuoyi's J7W1_line = Kyushu J7W1 3-view (side nose LEFT, top nose LEFT, front), J7W1_color =
# profile sheet: IJN dark green upper, light grey under, hinomaru on the fuselage and both wing surfaces, orange ID
# strips on the inner wing leading edges, red spinner).  Built NEW with ww2auto: canard pusher - slim nose with the
# canard foreplanes (TP placed at the nose), bubble-less framed canopy mid fuselage, swept wing at the rear with the
# two fins at mid span (upper + lower parts as one fin polygon), 6-blade pusher prop behind the fuselage, very tall
# tricycle gear (nose leg aft, main legs inward).
# Measured on J7W1_line.jpg (456 x 438): top view nose LEFT, nose (137.5, 215), 8.6 px/ft; side view nose LEFT,
# nose tip (31.7, 80) 8.69 px/ft (both = 31.7 ft).
# Real: length 9.66 m (31 ft 8 in), span 11.11 m (36 ft 5 in), height 3.92 m (12 ft 10 in).
NAME = BASE = 'J7W1'
LENGTH = 31.7
S0 = 18.0
FUS = [(0.30, 0.25, 0.25, -0.25, 2.0, 2.0),
       (2.00, 1.00, 0.90, -0.90, 2.0, 2.0),
       (5.00, 1.50, 1.60, -1.60, 2.0, 2.0),
       (9.00, 1.70, 2.00, -1.90, 2.0, 2.0),
       (11.9, 1.75, 2.20, -1.95, 2.2, 2.2),      # windshield base
       (12.3, 1.75, 2.30, -2.00, 5.0, 2.2),      # cockpit deck
       (17.0, 1.75, 2.90, -2.20, 5.0, 2.2),
       (20.0, 1.75, 2.90, -2.30, 2.2, 2.2),
       (25.0, 1.60, 2.50, -2.00, 2.2, 2.2),
       (28.5, 1.40, 1.80, -1.40, 2.0, 2.0),
       (29.5, 1.20, 1.30, -1.10, 2.0, 2.0),      # pusher prop hub
       (30.3, 0.90, 0.90, -0.90, 2.0, 2.0),
       (31.6, 0.15, 0.15, -0.15, 2.0, 2.0)]      # spinner
K_FUS = 8

DH = np.tan(np.radians(2.0))
def _z(h): return -1.6 + max(0.0, h - 2.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.0, 16.3, 24.0, 1.80), (9.5, 20.0, 26.0, 1.20), (17.3, 23.5, 27.3, 0.70),
         (18.0, 24.0, 27.1, 0.50), (18.3, 24.8, 26.8, 0.35)]]
AIL_X = (10.5, 17.3)
FLAP = dict(x0=2.0, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

_FIN = [(25.4, -1.5), (26.8, 1.9), (28.0, 1.9), (28.1, -4.4), (27.4, -4.8), (25.6, -2.5)]
FINS = [dict(x=7.8, hinge=27.4, out=_FIN), dict(x=-7.8, hinge=27.4, out=_FIN)]
TP = dict(z=-1.6, hinge=4.9, x0=0.3, lens=False,                      # canard foreplanes
          out=[(3.5, 0.0), (3.5, 1.0), (3.6, 5.6), (4.0, 6.1), (5.1, 6.1), (5.6, 5.6), (5.6, 1.0), (5.6, 0.0)])

FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (1.40, 0.45), 'T': (1.10, 0.40)}
GEAR = dict(main=[dict(pivot=(20.5, 4.5, -1.8), axle=(21.1, 4.5, -6.3), fold='in', door=True)],
            nose=dict(pivot=(11.5, 0.0, -1.8), axle=(11.1, 0.0, -7.7), fold='aft'))
GZ = -7.7
PROPS = [dict(s=29.6, x=0.0, z=0.0, R=5.6, n=6, col=158, tip=None)]       # 6-blade pusher, 3.4 m
CK = dict(kx=0.85, ky=0.8, kyg=0.8, kz=0.9, s0=11.9, z0=2.3, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/J7W1/ref/J7W1_line.jpg',
           side=dict(o=(31.7, 80), ppf=8.69, box=(20, 20, 320, 140)),
           top=dict(o=(137.5, 215), ppf=8.6, box=(120, 130, 456, 380)))


# ------------------------------------------------------------------ paint
DGN, GRY, ORG, RED, WHT, BLK = 110, 150, 184, 177, 144, 159


def _side(s, z, left):
    if s > 29.3: return RED                                           # red spinner
    c = INS.hinomaru(s - 20.0, z - 0.3, 1.3, edge=0.2, white=0.0)
    if c is not None: return c
    upper = z > -0.9
    base = DGN if upper else GRY
    k = 'F' if any(on(s, p, 0.05) for p in (5.0, 9.0, 20.0, 25.0)) else None
    if on(s, 27.4, 0.05) and abs(z) > 1.6: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s > 29.3: return RED
    on_fus = ax < fus_w(s) + 0.12
    if on_fus: return GRY if bottom else DGN
    if s < 7.0:                                                       # canards
        base = GRY if bottom else DGN
        return seam_col(base, 'L' if on(s, 4.9, 0.05) and ax > 0.4 else None)
    if ax < 9.0 and s < chord_s(ax, 0.0) + 0.6: return ORG               # orange ID strips, inner leading edges
    c = INS.hinomaru(s - chord_s(13.0, 0.5), ax - 13.0, 1.7, edge=0.2, white=0.0)
    if c is not None: return c
    base = GRY if bottom else DGN
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(6.0, 10.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
