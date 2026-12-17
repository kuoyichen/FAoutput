# Ilyushin Il-2M3 Shturmovik (Kuoyi's IL2_line = Il-2 two-seater 3-view (side nose LEFT, top nose LEFT, front),
# IL2_color = Il-2M3 profile "Суворов" (Suvorov): green / grey-brown / dark grey camouflage, light blue under,
# orange spinner and fin tip, red stars with white outline).  Built NEW with ww2auto: armoured AM-38F nose, two-seat
# canopy (pilot + rear gunner facing aft, frames between), straight centre section with swept outer panels, main
# gear retracting aft into under-wing pods (wheels half out), retractable tail wheel, 3-blade AV-5L prop.
# Measured on IL2_line.png (416 x 480): side view nose LEFT, spinner tip (7, 55) 7.72 px/ft; top view nose LEFT,
# spinner tip (5, 291) 7.72 px/ft (span 47.9 ft = 370 px).
# Real: length 11.6 m (38 ft 1 in), span 14.6 m (47 ft 11 in), height 4.2 m.
NAME = BASE = 'IL2'
LENGTH = 37.9
S0 = 13.0
FUS = [(0.30, 0.30, 0.30, -0.30, 2.0, 2.0),      # spinner tip
       (1.70, 0.78, 0.78, -0.78, 2.0, 2.0),      # spinner back
       (5.80, 1.68, 1.42, -1.40, 2.2, 2.2),      # armoured engine box
       (9.10, 1.80, 1.68, -2.10, 2.3, 2.3),
       (11.4, 1.80, 2.20, -2.45, 2.3, 2.3),      # windshield base
       (11.9, 1.80, 2.22, -2.50, 5.0, 2.3),      # pilot + gunner deck (F51 glass + crew)
       (18.6, 1.55, 2.05, -2.20, 5.0, 2.2),
       (19.8, 1.25, 1.94, -2.05, 2.2, 2.1),
       (25.3, 0.90, 1.68, -1.55, 2.0, 2.0),
       (32.5, 0.60, 1.20, -0.85, 2.0, 2.0),
       (37.6, 0.10, 0.45, -0.05, 2.0, 2.0)]
K_FUS = 8

DH = np.tan(np.radians(6.0))
def _z(h): return -1.6 + max(0.0, h - 7.8) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.9, 8.40, 20.70, 1.75), (7.8, 8.40, 19.80, 1.55), (10.0, 9.50, 19.00, 1.30), (16.0, 11.00, 18.00, 0.95),
         (23.4, 13.30, 15.70, 0.56), (23.9, 14.40, 14.90, 0.52)]]
AIL_X = (15.5, 23.0)
FLAP = dict(x0=1.9, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=34.1,
             out=[(29.3, 1.55), (30.8, 3.24), (32.1, 5.20), (33.2, 6.10), (34.3, 6.35), (35.6, 5.20), (36.7, 2.60),
                  (37.7, 0.65), (37.3, -0.15), (36.0, -0.40), (34.0, -0.6)])]
TP = dict(z=0.4, hinge=34.5, x0=0.3, lens=False,
          out=[(30.0, 0.0), (30.0, 1.0), (31.4, 3.5), (32.6, 5.5), (33.8, 6.6), (35.0, 6.9), (36.3, 6.4), (37.2, 4.5),
               (37.6, 2.0), (37.6, 0.0)])

POD_X, POD_Z = 4.6, -2.6
NACELLES = [dict(x=POD_X, z=POD_Z, r=1.2, s0=6.6, s1=21.6)]
WHEELS_FT = {'M': (1.30, 0.45), 'T': (0.45, 0.17)}
GEAR = dict(main=[dict(pivot=(10.0, POD_X, -2.6), axle=(9.1, POD_X, -5.9), fold='aft', door=False)],
            tail=dict(pivot=(33.5, -0.6), len=1.3))
GZ = -7.2
PROPS = [dict(s=0.9, x=0.0, z=0.0, R=5.9, n=3, col=159, tip=184)]       # AV-5L-158 3-blade, 3.6 m
CK = dict(kx=0.75, ky=1.3, kyg=1.45, kz=0.62, s0=11.4, z0=2.2, pilots=[0.0, 5.0], ws=0.9, snap=0.9, pz=0.1,
          frames=True, back=[1])
STORES = [('R', 4, 1, ST_BOMB, (36, -6, 0)), ('L', 4, 1, ST_BOMB, (-36, -6, 0))]


def EXTRA(M):
    for sx in (1, -1):        # main gear pods under the centre section (wheels retract aft, half out)
        nacelle(M, sx * POD_X, POD_Z, [(6.6, 0.15, 0.2, 0.3), (7.6, 0.75, 0.85, 0.1), (10.0, 0.85, 0.95, 0.0),
                                       (16.0, 0.80, 0.90, 0.1), (20.0, 0.45, 0.55, 0.4), (21.6, 0.10, 0.15, 0.6)], K=6)


OVL = dict(img='/mnt/project-files/ww2auto/IL2/ref/IL2_line.png',
           side=dict(o=(7, 55), ppf=7.72, box=(0, 0, 310, 100)),
           top=dict(o=(5, 291), ppf=7.72, box=(0, 90, 310, 480)))


# ------------------------------------------------------------------ paint
GRN, KHA, DGY, LBL, RED, WHT, ORG, BLK = 107, 101, 75, 132, 177, 144, 184, 159
FRAMES = (1.7, 5.8, 9.1, 11.4, 19.8, 25.3, 32.5)


def _camo(s, a):
    m = np.sin(s * 0.33 + a * 0.5 + 0.8 * np.sin(a * 0.6 - s * 0.2))
    return DGY if m > 0.55 else GRN if m > -0.2 else KHA


def _star(a, b, r):
    c = INS.red_star(a, b, r)
    if c is not None: return c
    return WHT if INS.red_star(a, b, r * 1.22) is not None else None


def _side(s, z, left):
    if s < 1.7: return ORG                                          # orange spinner
    if s > 32.0 and z > 4.6: return ORG                             # orange fin tip
    if s > 30.5 and z > 1.6:
        c = _star(s - 33.3, z - 3.4, 1.25)
        if c is not None: return c
    c = _star(s - 28.0, z - 0.15, 1.05)
    if c is not None: return c
    t = text_at('Суворов', (s - 22.8) if left else (22.8 - s), z - 0.4, 0.9, edge=0)
    if t == 1: return WHT
    if 2.6 < s < 6.4 and 0.55 < z < 0.95:                          # exhaust stubs
        k = (s - 2.6) / (3.8 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    upper = z > -0.9 + 0.02 * s
    base = _camo(s, z * 1.4) if upper else LBL
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 34.1, 0.05) and z > 1.0: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.7: return ORG
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        return LBL if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 29.8:
        base = LBL if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 34.5, 0.06) and ax > 0.45 else None)
    if bottom:
        c = INS.red_star(s - chord_s(17.0, 0.45), ax - 17.0, 2.4)
        if c is not None: return c
    base = LBL if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(7.8, 16.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
