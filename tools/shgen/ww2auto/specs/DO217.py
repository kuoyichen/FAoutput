# Dornier Do 217 E-2 (Kuoyi's DO217_line = Do 217 E-2 3-view (top nose LEFT, front, perspective side),
# DO217_color = three Do 217 E profiles; chosen livery: top profile "U5+NT" (KG 2): RLM 70/71 greens upper,
# RLM 65 light blue under (high demarcation), black Balkenkreuz, yellow "NT").  Built NEW with ww2auto: deep bulbous
# glazed crew cabin, long slab bomb-bay fuselage, shoulder wing, two BMW 801 radial nacelles (nacelle() pods), twin
# end-plate fins, main gear aft into the nacelles, tail wheel, cabin with pilot + dorsal gunner facing aft.
# Measured on DO217_line.jpg (412 x 280): top view nose LEFT, centre y 140, nose x 4, 4.25 px/ft; the side view of the
# line sheet is a perspective sketch, so the side profile comes from DO217_color.jpg (top profile): nose (163, 60 =
# nacelle thrust line) 10.2 px/ft.
# Real (E-2): length 18.2 m (59.7 ft), span 19.0 m (62.3 ft), height 5.03 m.
NAME = BASE = 'DO217'
LENGTH = 59.7
S0 = 22.0
FUS = [(0.20, 0.60, 0.40, -1.60, 2.0, 2.0),      # glazed nose
       (1.60, 1.90, 2.30, -2.90, 2.0, 2.0),
       (3.60, 2.35, 2.90, -3.60, 2.3, 2.0),      # windshield base
       (4.00, 2.40, 3.00, -3.80, 5.0, 2.0),      # crew cabin deck
       (11.5, 2.60, 3.00, -3.50, 5.0, 2.0),
       (12.2, 2.55, 3.10, -3.40, 2.2, 2.0),
       (17.3, 2.10, 3.30, -3.30, 2.1, 2.0),
       (30.4, 2.00, 2.60, -3.30, 2.0, 2.0),
       (43.4, 1.60, 2.30, -2.30, 2.0, 2.0),
       (53.2, 0.90, 2.10, -1.30, 2.0, 2.0),
       (59.6, 0.15, 0.50, -0.50, 2.0, 2.0)]
K_FUS = 8

DH = np.tan(np.radians(3.0))
def _z(x): return 1.5 + max(0.0, x - 9.4) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(2.7, 17.4, 29.6, 2.30), (9.4, 17.6, 29.0, 2.10), (16.0, 18.0, 28.2, 1.70), (23.5, 18.6, 27.3, 1.25),
         (28.5, 19.0, 26.0, 0.90), (30.6, 19.5, 24.8, 0.60), (31.4, 20.6, 23.5, 0.45)]]
AIL_X = (20.0, 30.0)
FLAP = dict(x0=2.7, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FIN_X = 10.4
_FIN = [(51.8, 0.0), (52.0, 3.5), (52.6, 4.9), (56.5, 5.0), (57.4, 3.5), (57.4, -1.5), (56.5, -2.4), (53.5, -2.4),
        (52.0, -1.2)]
FINS = [dict(x=FIN_X, hinge=55.6, out=_FIN), dict(x=-FIN_X, hinge=55.6, out=_FIN)]
TP = dict(z=0.3, hinge=54.6, x0=0.4, lens=False,
          out=[(50.4, 0.0), (50.4, 1.0), (49.9, FIN_X), (56.0, FIN_X), (56.0, 0.0)])

NAC_X, NAC_Z = 9.4, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.3, s0=8.0, s1=29.0)]
WHEELS_FT = {'M': (2.00, 0.65), 'T': (0.80, 0.30)}
GEAR = dict(main=[dict(pivot=(22.5, NAC_X, -1.5), axle=(20.5, NAC_X, -7.5), fold='aft', door=False)],
            tail=dict(pivot=(52.5, -1.3), len=2.0))
GZ = -9.5
PROPS = [dict(s=8.2, x=NAC_X, z=NAC_Z, R=6.4, n=3, col=159, tip=159),
         dict(s=8.2, x=-NAC_X, z=NAC_Z, R=6.4, n=3, col=159, tip=159)]     # VDM 3-blade 3.9 m
CK = dict(kx=1.0, ky=1.0, kyg=1.0, kz=1.0, s0=3.8, z0=3.0, pilots=[0.0, 5.0], ws=1.1, snap=0.9, pz=0.1,
          frames=True, back=[1])
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/DO217/ref/DO217_line.jpg',
           top=dict(o=(4, 140), ppf=4.25, es=(1, 0), ea=(0, 1), box=(0, 0, 260, 280)))

NAC_PROF = [(8.0, 0.40, 0.40, 0.0), (10.8, 2.10, 2.10, 0.0), (14.0, 2.30, 2.30, -0.1),
            (22.0, 2.00, 2.20, -0.4), (29.0, 0.40, 0.50, -0.4)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)


# ------------------------------------------------------------------ paint
R70, R71, R65, BLK, YEL, GLS = 110, 108, 130, 159, 187, 132


def _splinter(s, a): return splinter(s, a, R70, R71, seed=9, cell=4.0)


def _glass(s, z):
    """glazed nose + cabin front: light blue panes, dark frames"""
    if s < 3.6 and z > -2.6:
        fr = any(on(s, p, 0.12) for p in (0.8, 1.8, 2.8)) or any(on(z, p, 0.12) for p in (-1.6, -0.4, 0.9, 2.0))
        return 157 if fr else GLS
    return None


def _code(s, z, left):
    """U5 (cross) NT: small black U5, yellow NT"""
    c = INS.balkenkreuz(s - 39.0, z - 0.2, 1.6, 'early')
    if c is not None: return c
    marks = [('U5', 34.6, BLK), ('NT', 43.4, YEL)] if left else [('NT', 34.6, YEL), ('U5', 43.4, BLK)]
    for txt, sc, col in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.2, 2.2)
        if t == 1: return col
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    nac = abs(z - NAC_Z) < 2.5 and 8.0 < s < 29.1 and z < 1.3
    if nac and s < 9.0: return BLK                                   # spinners
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > -1.5 or (s > 50.0 and z > -0.5)
    base = _splinter(s, z) if upper else R65
    k = 'F' if any(on(s, p, 0.07) for p in (12.2, 17.3, 30.4, 43.4)) else None
    if on(s, 55.6, 0.07) and s > 51.0: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 3.6 and ax < 2.0: return _glass(s, 0.3 if not bottom else -2.0) or GLS
    if abs(ax - NAC_X) < 1.0 and 8.0 <= s < 9.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return R65 if bottom else _splinter(s, ax)
    if s > 49.0:
        base = R65 if bottom else _splinter(s, ax)
        return seam_col(base, 'L' if on(s, 54.6, 0.08) and ax > 0.45 else None)
    c = INS.balkenkreuz(s - chord_s(24.0, 0.45), ax - 24.0, 2.0, 'early')
    if c is not None: return c
    base = R65 if bottom else _splinter(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(12.0, 20.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
