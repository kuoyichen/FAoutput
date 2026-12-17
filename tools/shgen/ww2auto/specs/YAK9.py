# Yakovlev Yak-9 (Kuoyi's YAK9_line = Yak-9 3-view (side nose LEFT, top nose LEFT, front), YAK9_color = Yak-3 of
# the Normandie-Niemen regiment (R. Challe / L. Ougloff, East Prussia, March 1945): AMT-11 blue-grey / AMT-12 dark
# grey camouflage, AMT-7 light blue under, blue-white-red spinner, red stars with white outline, white fuselage
# flashes).  Shape from the Yak-9 drawing, livery from the Yak-3 profile (same family).
# Built NEW with ww2auto: slim VK-105 nose, ventral radiator under the wing TE, low canopy, tapered wing with
# dihedral, inward-retracting main gear, retractable tail wheel, 3-blade VISh-105SV prop.
# Measured on YAK9_line.jpg (422 x 473): side view nose LEFT, spinner tip (10, 53) 10.2 px/ft; top view nose LEFT,
# spinner tip (10, 290), 10.2 px/ft along the fuselage, 10.9 px/ft across (span 31.96 ft = 348 px; the drawing is
# stretched across).  Real Yak-9D: length 8.55 m (28 ft), span 9.74 m (31 ft 11.5 in), height 3.0 m.
NAME = BASE = 'YAK9'
LENGTH = 28.3
S0 = 10.0
FUS = [(0.30, 0.25, 0.25, -0.25, 2.0, 2.0),      # spinner tip
       (1.50, 0.70, 0.90, -1.00, 2.0, 2.0),      # spinner back
       (3.90, 1.10, 1.13, -1.37, 2.1, 2.3),
       (6.40, 1.30, 1.27, -1.86, 2.2, 2.4),
       (8.80, 1.40, 1.27, -2.35, 2.2, 2.4),
       (10.8, 1.38, 1.27, -2.60, 2.3, 2.4),      # windshield base
       (11.3, 1.36, 1.28, -2.65, 5.0, 2.4),      # cockpit deck (F51 glass + pilot)
       (17.0, 0.95, 1.45, -2.30, 5.0, 2.3),
       (17.6, 0.90, 1.47, -2.20, 2.2, 2.2),      # spine behind the hood
       (21.1, 0.70, 1.32, -1.57, 2.0, 2.0),
       (24.5, 0.48, 1.15, -0.85, 2.0, 2.0),
       (28.0, 0.10, 0.60, -0.20, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(5.0))
def _z(h): return -2.0 + max(0.0, h - 1.8) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.8, 6.40, 15.20, 1.20), (3.7, 6.50, 14.90, 1.12), (6.0, 7.10, 14.40, 1.00), (10.6, 8.30, 13.40, 0.78),
         (12.8, 8.90, 13.00, 0.66), (14.7, 9.50, 12.50, 0.55), (15.6, 9.90, 12.10, 0.48), (16.0, 10.50, 11.30, 0.45)]]
AIL_X = (9.0, 15.2)
FLAP = dict(x0=1.8, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.5                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=26.3,
             out=[(23.4, 1.27), (24.0, 2.55), (24.5, 3.70), (25.0, 4.36), (25.5, 4.50), (25.95, 4.40), (26.8, 3.70),
                  (27.5, 2.25), (28.3, 0.80), (28.2, -0.20), (27.5, -1.10), (26.5, -1.30), (25.0, -1.1)])]
TP = dict(z=0.69, hinge=25.3, x0=0.3, lens=False,
          out=[(22.6, 0.0), (22.6, 0.9), (23.6, 3.0), (24.6, 4.8), (25.3, 5.55), (26.0, 5.4), (26.9, 4.5), (27.5, 2.5),
               (27.6, 0.8), (27.6, 0.0)])

WHEELS_FT = {'M': (1.07, 0.33), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(8.0, 4.5, -2.1), axle=(7.2, 4.5, -5.6), fold='in', door=True)],
            tail=dict(pivot=(25.0, -0.6), len=0.9))
GZ = -5.9
PROPS = [dict(s=0.8, x=0.0, z=0.0, R=4.9, n=3, col=159, tip=187)]       # VISh-105SV 3-blade, 3.0 m
CK = dict(kx=0.70, ky=1.0, kyg=1.0, kz=0.50, s0=10.8, z0=1.27, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 3, 1, ST_BOMB, (18, -6, 0)), ('L', 3, 1, ST_BOMB, (-18, -6, 0))]


def EXTRA(M):
    # ventral radiator bath under the wing trailing edge
    box_loft(M, [(13.4, -0.75, 0.75, -2.75, -2.55), (14.2, -0.85, 0.85, -3.40, -2.55), (17.6, -0.80, 0.80, -3.35, -2.30),
                 (18.8, -0.60, 0.60, -2.45, -2.05)])


OVL = dict(img='/mnt/project-files/ww2auto/YAK9/ref/YAK9_line.jpg',
           side=dict(o=(10, 53), ppf=10.2, box=(0, 0, 305, 110)),
           top=dict(o=(10, 290), ppf=10.2, box=(0, 110, 300, 473)))


# ------------------------------------------------------------------ paint
BGY, DGY, LBL, RED, WHT, BLU = 75, 72, 132, 177, 144, 141
FRAMES = (1.5, 3.9, 8.8, 10.8, 17.6, 21.1)


def _camo(s, a):
    return DGY if np.sin(s * 0.45 + a * 0.6 + 0.8 * np.sin(a * 0.7 - s * 0.25)) > 0.15 else BGY


def _star(a, b, r):
    c = INS.red_star(a, b, r)
    if c is not None: return c
    return WHT if INS.red_star(a, b, r * 1.22) is not None else None


def _side(s, z, left):
    if s < 1.5:                                                     # tricolour spinner (blue tip, white, red)
        return BLU if s < 0.6 else WHT if s < 1.0 else RED
    if 1.5 <= s < 1.85: return RED                                  # red cowl ring
    if s > 24.0 and z > 1.6:
        c = _star(s - 25.6, z - 3.0, 0.95)
        if c is not None: return c
    c = _star(s - 18.4, z - 0.1, 1.05)
    if c is not None: return c
    if 11.0 < s < 23.0 and -0.25 < z < 0.05 and not (16.9 < s < 19.9): return WHT   # white fuselage flash
    if 2.4 < s < 5.6 and -0.05 < z < 0.35:                          # 6 exhaust stubs
        k = (s - 2.4) / (3.2 / 6) % 1.0
        return 157 if 0.2 < k < 0.75 else DGY
    upper = z > -0.8 + 0.02 * s
    base = _camo(s, z * 1.5) if upper else LBL
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 26.3, 0.05) and z > 0.9: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.5: return BLU if s < 0.6 else WHT if s < 1.0 else RED
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        return LBL if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 22.4:
        base = LBL if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 25.3, 0.06) and ax > 0.45 else None)
    if bottom:
        c = INS.red_star(s - chord_s(11.5, 0.45), ax - 11.5, 2.0)
        if c is not None: return c
    base = LBL if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(3.7, 10.6)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
