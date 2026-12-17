# Arado Ar 234B-2 Blitz (Kuoyi's AR234_line = Ar 234B 6-view (top/bottom nose UP, front/rear, sides), AR234_color =
# Polish profile sheet "Ar 234B-2 z 9./KG 76, styczen 1945": RLM 81 / 82 upper, RLM 76 under, black-and-white
# crosses, yellow "N", F1 code).  Built NEW with ww2auto: slim fuselage with the fully glazed nose cockpit (single
# pilot inside, F51 glass), straight high wing, two Jumo 004 nacelles slung under the wing (nacelle() pods), tall fin,
# small tailplane, tricycle gear (nose leg aft, main legs into the fuselage).
# Measured on AR234_line.png (499 x 400): top view nose UP, centre x 126.7, nose y 8.3, 4.86 px/ft (span 227 px);
# side view nose RIGHT, nose (215, 345 = z 0) 4.86 px/ft.
# Real (B-2): length 12.64 m (41 ft 6 in), span 14.41 m (47 ft 3 in), height 4.29 m (14 ft 1 in), wing 26.4 m2.
NAME = BASE = 'AR234'
LENGTH = 41.5
S0 = 17.0
FUS = [(0.30, 0.60, 0.60, -0.60, 2.0, 2.0),      # glazed nose
       (1.50, 1.70, 1.60, -1.60, 2.0, 2.0),
       (2.00, 1.90, 1.90, -1.90, 5.0, 2.0),      # pilot inside the nose glazing
       (6.50, 2.40, 2.20, -2.30, 5.0, 2.2),
       (7.00, 2.40, 2.10, -2.40, 2.2, 2.2),
       (14.0, 2.40, 2.10, -2.40, 2.2, 2.2),
       (21.0, 2.20, 2.00, -2.20, 2.2, 2.2),
       (30.0, 1.40, 1.80, -1.20, 2.0, 2.0),
       (36.0, 1.00, 1.60, -0.40, 2.0, 2.0),
       (41.5, 0.30, 0.80, 0.20, 2.0, 2.0)]
K_FUS = 8

DH = np.tan(np.radians(1.0))
def _z(h): return 1.6 + max(0.0, h - 2.4) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.4, 14.1, 21.0, 1.60), (13.7, 15.4, 21.0, 1.20), (22.5, 16.5, 19.9, 0.75),
         (23.3, 17.0, 19.5, 0.50), (23.6, 17.8, 19.0, 0.35)]]
AIL_X = (14.5, 22.5)
FLAP = dict(x0=2.4, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=40.0,
             out=[(33.3, 2.0), (36.5, 5.6), (38.8, 8.6), (40.1, 8.6), (41.0, 5.0), (41.5, 1.0), (40.0, 0.9),
                  (36.0, 1.5)])]
TP = dict(z=1.4, hinge=38.4, x0=0.4, lens=False,
          out=[(36.4, 0.0), (36.4, 1.2), (36.7, 7.4), (37.5, 8.2), (38.9, 8.2), (39.4, 7.4), (39.4, 1.0), (39.4, 0.0)])

NAC_X, NAC_Z = 6.2, -0.4
FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (1.53, 0.55), 'T': (1.03, 0.36)}
GEAR = dict(main=[dict(pivot=(17.0, 1.5, -1.8), axle=(17.5, 1.8, -4.0), fold='in', door=True)],
            nose=dict(pivot=(5.5, 0.0, -1.8), axle=(4.0, 0.0, -4.5), fold='aft'))
GZ = -5.5
PROPS = []
CK = dict(kx=0.95, ky=0.8, kyg=0.8, kz=0.6, s0=1.5, z0=1.0, pilots=[0.0], ws=1.2, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/AR234/ref/AR234_line.png',
           side=dict(o=(215, 345), ppf=4.86, es=(-1, 0), ea=(0, -1), box=(0, 290, 250, 370)),
           top=dict(o=(126.7, 8.3), ppf=4.86, es=(0, 1), ea=(1, 0), box=(0, 0, 250, 220)))

NAC_PROF = [(10.6, 0.95, 0.95, 0.0), (11.6, 1.35, 1.40, 0.0), (17.0, 1.40, 1.45, 0.0), (21.5, 1.25, 1.25, 0.0),
            (23.3, 0.55, 0.55, 0.05)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=8)


# ------------------------------------------------------------------ paint
R81, R82, R76, BLK, YEL, NAC, GLS = 94, 105, 129, 159, 187, 155, 132


def _camo(s, a): return splinter(s, a, R81, R82, seed=7, cell=3.5)


def _glass(s, z):
    if s < 6.6 and z > -0.6:
        fr = any(on(s, p, 0.1) for p in (1.6, 3.2, 4.8)) or any(on(z, p, 0.1) for p in (0.6, 1.5))
        return 157 if fr else GLS
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    c = INS.balkenkreuz(s - 27.0, z + 0.1, 1.3, 'early')
    if c is not None: return c
    t = text_at('N', (s - 30.2) if left else (23.8 - s), z + 0.1, 1.8, edge=0)
    if t == 1: return YEL
    t = text_at('F1', (s - 23.6) if left else (30.4 - s), z + 0.1, 0.9, edge=0)
    if t == 1: return BLK
    upper = z > -0.6 or (s > 33.0 and z > 1.0)
    base = _camo(s, z * 1.6) if upper else R76
    k = 'F' if any(on(s, p, 0.06) for p in (7.0, 14.0, 21.0, 30.0)) else None
    if on(s, 40.0, 0.06) and z > 1.8: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 6.6 and ax < 2.0 and not bottom: return _glass(s, 1.0) or GLS
    if abs(ax - NAC_X) < 1.4 and 10.5 < s < 23.4 and bottom: return NAC if 11.0 < s < 22.6 else 157
    on_fus = ax < fus_w(s) + 0.12
    if on_fus: return R76 if bottom else _camo(s, ax)
    if s > 34.0:
        base = R76 if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 38.4, 0.06) and ax > 0.5 else None)
    c = INS.balkenkreuz(s - chord_s(18.0, 0.5), ax - 18.0, 1.5, 'early')
    if c is not None: return c
    base = R76 if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(NAC_X + 1.6, 14.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
