# Dornier Do 335A-1 Pfeil (Kuoyi's DO335_line = small Do 335 3-view (side + top views cut off at the edges, so the
# shape follows the real dimensions and the visible parts), DO335_color = model of Do 335A "VG+PH" / white 102:
# RLM 81 / 82 splinter upper, RLM 76 under, white-outline crosses, white codes).  Built NEW with ww2auto: push-pull
# fighter with a tractor prop in the nose (annular radiator cowl) and a pusher prop behind the cruciform tail
# (upper + lower fin, both drawn as one fin polygon through the fuselage), straight tapered low wing, ventral rear
# radiator scoop (box_loft), long-legged tricycle gear (nose leg aft, main legs inward), single pilot.
# Measured on DO335_line.jpg (214 x 300): top view nose UP, centre x 107, nose y 130, 4.41 px/ft (span 200 px).
# Real (A-1): length 13.85 m (45 ft 5 in), span 13.80 m (45 ft 3 in), height 5.00 m (16 ft 5 in), wing 38.5 m2.
NAME = BASE = 'DO335'
LENGTH = 45.4
S0 = 20.0
FUS = [(1.00, 1.30, 1.40, -1.40, 2.0, 2.0),      # annular radiator cowl
       (3.00, 1.90, 2.00, -2.00, 2.0, 2.0),
       (8.00, 2.00, 2.20, -2.20, 2.0, 2.0),
       (13.0, 2.00, 2.40, -2.40, 2.2, 2.2),      # windshield base
       (13.5, 2.00, 2.40, -2.40, 5.0, 2.2),      # cockpit deck
       (18.5, 2.00, 2.40, -2.50, 5.0, 2.2),
       (22.0, 2.00, 2.30, -2.60, 2.2, 2.2),
       (30.0, 1.80, 2.00, -2.40, 2.2, 2.2),
       (38.0, 1.20, 1.50, -1.50, 2.0, 2.0),
       (43.0, 0.70, 0.80, -0.80, 2.0, 2.0),
       (44.6, 0.40, 0.40, -0.40, 2.0, 2.0)]      # rear prop hub
K_FUS = 8

DH = np.tan(np.radians(4.0))
def _z(h): return -1.2 + max(0.0, h - 2.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.0, 13.8, 26.1, 1.90), (12.0, 16.0, 25.6, 1.30), (20.5, 17.9, 25.1, 0.80),
         (22.2, 18.8, 24.6, 0.55), (22.6, 20.0, 23.8, 0.35)]]
AIL_X = (13.5, 21.5)
FLAP = dict(x0=2.0, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=42.0,
             out=[(36.5, 1.5), (40.3, 6.0), (41.8, 6.6), (43.4, 6.3), (43.8, 1.0), (43.8, -1.0), (43.4, -4.6),
                  (42.0, -5.2), (40.6, -4.8), (37.0, -1.8)])]
TP = dict(z=0.0, hinge=41.8, x0=0.4, lens=False,
          out=[(37.0, 0.0), (37.0, 1.5), (39.0, 8.0), (40.2, 8.8), (43.0, 8.8), (43.6, 7.6), (43.6, 0.0)])

FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (1.66, 0.60), 'T': (1.12, 0.40)}
GEAR = dict(main=[dict(pivot=(19.5, 8.0, -1.8), axle=(19.7, 8.0, -8.1), fold='in', door=True)],
            nose=dict(pivot=(8.5, 0.0, -2.0), axle=(6.0, 0.0, -8.7), fold='aft'))
GZ = -9.8
PROPS = [dict(s=0.6, x=0.0, z=0.0, R=5.7, n=3, col=158, tip=None),          # VDM 3.5 m tractor
         dict(s=45.0, x=0.0, z=0.0, R=5.4, n=3, col=158, tip=None)]         # VDM 3.3 m pusher
CK = dict(kx=0.95, ky=0.75, kyg=0.75, kz=0.7, s0=13.5, z0=2.4, pilots=[0.0], ws=0.9, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/DO335/ref/DO335_line.jpg',
           top=dict(o=(107, 130), ppf=4.41, es=(0, 1), ea=(1, 0), box=(0, 120, 214, 300)))


def EXTRA(M):
    box_loft(M, [(22.0, -0.6, 0.6, -2.7, -2.4), (24.0, -1.1, 1.1, -3.7, -2.4), (30.0, -1.0, 1.0, -3.6, -2.2),
                 (31.5, -0.6, 0.6, -2.6, -2.1)])                      # rear engine radiator scoop


# ------------------------------------------------------------------ paint
R81, R82, R76, WHT, BLK, GLS = 94, 105, 79, 144, 159, 132


def _camo(s, a): return splinter(s, a, R81, R82, seed=3, cell=3.0)


def _side(s, z, left):
    if s < 1.1: return 158                                           # spinner / cowl ring
    if 2.0 < s < 8.0 and abs(z) < 0.35:                              # exhaust stubs
        return BLK if ((s - 2.0) / 1.0) % 1.0 < 0.6 else 157
    c = INS.balkenkreuz(s - 27.5, z + 0.1, 1.2, 'late')
    if c is not None: return c
    marks = [('VG', 24.0), ('PH', 31.2)] if left else [('PH', 24.0), ('VG', 31.2)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z + 0.1, 1.5, edge=0)
        if t == 1: return WHT
    if s > 40.0 and z > 2.6:
        t = text_at('102', (s - 41.8) if left else (41.8 - s), z - 4.2, 1.2, edge=0)
        if t == 1: return WHT
    upper = z > -0.8 or (s > 36.0 and z > 0.0)
    base = _camo(s, z * 1.6) if upper else R76
    k = 'F' if any(on(s, p, 0.06) for p in (3.0, 8.0, 19.0, 30.0, 38.0)) else None
    if on(s, 42.0, 0.06) and abs(z) > 1.5: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.1: return 158
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return R76 if bottom else _camo(s, ax)
    if s > 36.0:
        base = R76 if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 41.8, 0.07) and ax > 0.5 else None)
    c = INS.balkenkreuz(s - chord_s(16.5, 0.45), ax - 16.5, 1.6, 'late')
    if c is not None: return c
    base = R76 if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(8.0, 13.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
