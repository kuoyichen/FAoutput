# Junkers Ju 88 A-4 (Kuoyi's JU88_line = Ju 88 P-1 3-view (top nose UP, front, side views of the P-series),
# JU88_color = Ju 88 A-1 "4D+DC" Stab II./KG 30, summer 1940: RLM 70/71 splinter upper, RLM 65 under, black/white
# Balkenkreuz, black "4D" + green "DC").  The P-1 tank-buster is a 40-off variant with a solid nose and a 75 mm gun
# gondola; built here as the standard A-series bomber the colour sheet shows: planform, nacelles and tail from the
# line drawing (long-span A-4 wing), glazed "beetle eye" nose, cabin and Bola gondola from the colour side profile.
# Twin Jumo 211 nacelles (annular radiators, nacelle() pods), 3-blade VDM props, main gear aft into the nacelles,
# tail wheel, crew cabin: pilot + rear gunner facing aft (frame between).
# Measured on JU88_line.jpg (529 x 378): top view nose UP, centre x 180, nose y 107.5, 5.24 px/ft (span 65.9 ft);
# P-1 side (nacelle spinner (268, 123) 5.31 px/ft) for gear; JU88_color.jpg side profile nose (30, 447) 7.26 px/ft
# for the nose, cabin, gondola and fin (z 0 = nacelle thrust line).
# Real (A-4): length 14.36 m (47.1 ft), span 20.08 m (65.9 ft), height 4.85 m.
NAME = BASE = 'JU88'
LENGTH = 47.1
S0 = 15.0
FUS = [(0.20, 0.50, 0.60, -0.20, 2.0, 2.0),      # glazed nose tip
       (2.20, 1.85, 1.60, -1.80, 2.0, 2.0),
       (3.20, 2.00, 1.80, -1.95, 2.3, 2.0),      # windshield base (cabin glass from the nose glazing)
       (3.60, 2.05, 1.90, -2.00, 5.0, 2.0),      # cabin deck
       (9.60, 2.40, 1.90, -2.00, 5.0, 2.0),
       (10.2, 2.40, 1.80, -2.00, 2.2, 2.0),
       (29.1, 1.80, 1.30, -1.30, 2.0, 2.0),
       (36.7, 1.43, 1.20, -0.90, 2.0, 2.0),
       (43.4, 0.76, 1.00, -0.40, 2.0, 2.0),
       (46.8, 0.15, 0.60, 0.00, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(6.0))
def _z(x): return -0.8 + max(0.0, x - 2.4) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(2.4, 10.0, 21.5, 2.00), (9.2, 10.3, 21.0, 1.80), (17.6, 10.9, 19.6, 1.40),
         (30.0, 13.0, 17.0, 0.75), (32.7, 14.4, 15.7, 0.45)]]
AIL_X = (19.0, 31.5)
FLAP = dict(x0=2.4, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=43.6,
             out=[(39.3, 1.40), (40.7, 4.50), (42.1, 7.70), (44.1, 7.90), (46.3, 6.30), (46.8, 1.90), (45.7, 0.80),
                  (43.6, 0.70)])]
TP = dict(z=1.2, hinge=42.3, x0=0.45, lens=False,
          out=[(36.7, 0.0), (36.7, 1.5), (39.6, 11.5), (41.0, 12.4), (43.2, 11.8), (43.4, 1.0),
               (43.4, 0.0)])

NAC_X, NAC_Z = 9.2, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.1, s0=2.2, s1=20.5)]
WHEELS_FT = {'M': (1.87, 0.60), 'T': (0.75, 0.28)}
GEAR = dict(main=[dict(pivot=(14.5, NAC_X, -1.2), axle=(13.2, NAC_X, -6.9), fold='aft', door=False)],
            tail=dict(pivot=(41.1, -0.4), len=2.3))
GZ = -8.8
PROPS = [dict(s=2.4, x=NAC_X, z=NAC_Z, R=5.6, n=3, col=159, tip=159),
         dict(s=2.4, x=-NAC_X, z=NAC_Z, R=5.6, n=3, col=159, tip=159)]     # VDM 3-blade 3.5 m
CK = dict(kx=0.95, ky=1.0, kyg=1.0, kz=1.4, s0=3.4, z0=1.9, pilots=[0.0, 3.0], ws=1.0, snap=0.9, pz=0.1,
          frames=True, back=[1])
STORES = [('R', 3, 2, ST_BOMB, (25, -6, 0)), ('L', 3, 2, ST_BOMB, (-25, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/JU88/ref/JU88_color.jpg',
           side=dict(o=(30, 447), ppf=7.26, box=(20, 385, 396, 505)))

NAC_PROF = [(2.2, 0.40, 0.40, 0.0), (3.6, 1.90, 1.90, 0.0), (7.0, 2.10, 2.20, -0.2),
            (14.0, 1.70, 2.00, -0.5), (20.5, 0.40, 0.50, -0.5)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)
    # Bola ventral gondola (rear-facing lower gun position)
    box_loft(M, [(2.6, -0.6, 0.6, -2.20, -1.80), (3.6, -1.0, 1.0, -3.20, -1.90), (14.5, -1.0, 1.0, -3.20, -1.95),
                 (16.8, -0.7, 0.7, -2.40, -1.95)])


# ------------------------------------------------------------------ paint
R70, R71, R65, BLK, WHT, GLS, GRN = 110, 108, 130, 159, 144, 132, 107


def _splinter(s, a): return splinter(s, a, R70, R71, seed=5, cell=3.6)


def _glass(s, z):
    """glazed beetle-eye nose + Bola rear glazing: light blue panes, dark frames"""
    if s < 3.4 and z > -1.6:
        fr = any(on(s, p, 0.10) for p in (0.9, 1.9, 2.8)) or any(on(z, p, 0.10) for p in (-0.8, 0.2, 1.0))
        return 157 if fr else GLS
    if 14.6 < s < 16.8 and z < -2.0: return GLS                      # Bola rear glazing
    return None


def _code(s, z, left):
    """4D (cross) DC: black 4D, green-outlined D, C (Stab)"""
    c = INS.balkenkreuz(s - 25.5, z - 0.0, 1.35, 'early')
    if c is not None: return c
    marks = [('4D', 21.4, BLK), ('DC', 29.6, GRN)] if left else [('DC', 21.4, GRN), ('4D', 29.6, BLK)]
    for txt, sc, col in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.0, 1.8)
        if t == 1: return col
        if t == 3 and col == GRN: return WHT                         # white-edged green Stab letters
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    nac = abs(z - NAC_Z) < 2.3 and 2.2 < s < 20.6 and z < 1.0
    if nac and s < 3.1: return BLK                                   # spinners
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > -0.5 or (s > 38.0 and z > 1.2)
    base = _splinter(s, z) if upper else R65
    k = 'F' if any(on(s, p, 0.06) for p in (10.2, 18.5, 29.1, 36.7)) else None
    if on(s, 43.6, 0.06) and z > 1.3: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 3.4 and ax < 1.9: return _glass(s, 0.5 if not bottom else -1.0) or GLS
    if abs(ax - NAC_X) < 0.9 and 2.2 <= s < 3.1: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return R65 if bottom else _splinter(s, ax)
    if s > 36.0:
        base = R65 if bottom else _splinter(s, ax)
        return seam_col(base, 'L' if on(s, 42.3, 0.07) and ax > 0.45 else None)
    c = INS.balkenkreuz(s - chord_s(24.0, 0.42), ax - 24.0, 1.8, 'early')
    if c is not None: return c
    base = R65 if bottom else _splinter(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(11.0, 19.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
