# Heinkel He 111 H-6 (Kuoyi's HE111_line = He 111 H 3-view (side nose LEFT, top nose LEFT, front),
# HE111_color = He 111 H sheet, KG 55 "Greif": RLM 70/71 splinter upper, RLM 65 under, black/white Balkenkreuz,
# "G1" + yellow letter, yellow spinners).  Built NEW with ww2auto: fully glazed asymmetric nose (pilot inside the
# glazing), long tapered fuselage with the dorsal gun cupola and the ventral Bola gondola, elliptical wing and
# tailplane, two Jumo 211 nacelles (nacelle() pods), 3-blade VDM props, main gear aft into the nacelles, tail wheel.
# Measured on HE111_line.jpg (393 x 508): top view nose LEFT, centre y 305, nose x 14, 5.14 px/ft (span 74.1 ft);
# side view nose LEFT, nose (15, 64) 5.07 px/ft (z 0 = nose centre / nacelle line).
# Real (H-6): length 16.4 m (53.8 ft), span 22.6 m (74.1 ft), height 4.0 m.
NAME = BASE = 'HE111'
LENGTH = 53.5
S0 = 20.0
FUS = [(0.30, 0.60, 0.80, -0.80, 2.0, 2.0),      # glazed nose tip
       (1.50, 1.40, 2.40, -1.90, 2.0, 2.0),
       (3.60, 1.80, 3.40, -2.60, 2.3, 2.0),
       (4.20, 1.90, 3.80, -2.80, 5.0, 2.0),      # pilot inside the nose glazing (F51 glass + pilot)
       (8.00, 2.10, 4.00, -3.00, 5.0, 2.0),
       (8.60, 2.15, 4.00, -3.00, 2.2, 2.0),
       (16.7, 2.20, 4.20, -3.10, 2.1, 2.0),
       (26.6, 1.70, 3.50, -2.60, 2.0, 2.0),
       (36.4, 1.10, 2.60, -1.50, 2.0, 2.0),
       (46.3, 0.60, 1.90, -0.60, 2.0, 2.0),
       (53.3, 0.12, 0.70, 0.10, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(5.0))
def _z(x): return -1.8 + max(0.0, x - 2.2) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(2.2, 7.0, 23.4, 2.60), (8.5, 7.5, 22.6, 2.30), (13.6, 8.3, 21.6, 1.95), (20.4, 9.9, 21.2, 1.55),
         (28.2, 11.9, 21.1, 1.10), (34.0, 13.3, 20.9, 0.75), (36.3, 15.0, 20.0, 0.55), (37.1, 17.0, 18.8, 0.40)]]
AIL_X = (22.0, 35.0)
FLAP = dict(x0=2.2, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=49.5,
             out=[(44.6, 1.8), (46.0, 5.0), (47.5, 8.0), (49.0, 9.6), (49.8, 9.9), (51.2, 8.5), (51.9, 6.0), (52.3, 2.3),
                  (51.6, -0.2), (49.5, -0.2)])]
TP = dict(z=0.45, hinge=48.8, x0=0.45, lens=False,
          out=[(43.5, 0.0), (43.5, 1.5), (44.2, 6.0), (45.6, 10.0), (47.5, 12.4), (49.0, 12.9), (50.5, 12.3),
               (51.8, 10.0), (52.7, 5.0), (52.8, 0.0)])

NAC_X, NAC_Z = 8.5, -0.3
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.0, s0=0.0, s1=19.6)]
WHEELS_FT = {'M': (2.00, 0.65), 'T': (0.70, 0.26)}
GEAR = dict(main=[dict(pivot=(12.5, NAC_X, -2.0), axle=(10.8, NAC_X, -7.2), fold='aft', door=False)],
            tail=dict(pivot=(47.7, -0.6), len=1.6))
GZ = -9.2
PROPS = [dict(s=0.4, x=NAC_X, z=NAC_Z, R=5.6, n=3, col=159, tip=159),
         dict(s=0.4, x=-NAC_X, z=NAC_Z, R=5.6, n=3, col=159, tip=159)]     # VDM 3-blade 3.5 m
CK = dict(kx=0.9, ky=1.0, kyg=1.0, kz=0.5, s0=4.0, z0=3.85, pilots=[0.0], ws=0.9, snap=0.9, pz=0.1)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/HE111/ref/HE111_line.jpg',
           side=dict(o=(15, 64), ppf=5.07, box=(0, 0, 290, 110)),
           top=dict(o=(14, 305), ppf=5.14, es=(1, 0), ea=(0, 1), box=(0, 110, 290, 508)))

NAC_PROF = [(0.0, 0.40, 0.40, 0.0), (1.4, 1.90, 1.90, 0.0), (5.0, 2.00, 2.10, -0.2),
            (13.0, 1.70, 2.00, -0.5), (19.6, 0.40, 0.50, -0.5)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)
    # dorsal gun cupola (glazed) and the ventral Bola gondola
    box_loft(M, [(15.8, -0.7, 0.7, 4.0, 4.3), (16.4, -0.9, 0.9, 4.0, 4.9), (18.6, -0.9, 0.9, 4.0, 4.9),
                 (19.2, -0.6, 0.6, 4.0, 4.3)])
    box_loft(M, [(18.7, -0.7, 0.7, -3.2, -2.8), (19.6, -1.0, 1.0, -4.0, -2.8), (26.4, -1.0, 1.0, -4.0, -2.6),
                 (27.3, -0.6, 0.6, -3.1, -2.5)])


# ------------------------------------------------------------------ paint
R70, R71, R65, BLK, WHT, GLS, YEL = 110, 108, 130, 159, 144, 132, 187


def _splinter(s, a): return splinter(s, a, R70, R71, seed=5, cell=3.6)


def _glass(s, z):
    """fully glazed nose, dorsal cupola, Bola rear glazing: light blue panes, dark frames"""
    if s < 8.3 and z > -1.2 + 0.25 * s:
        fr = any(on(s, p, 0.10) for p in (1.2, 2.6, 4.2, 6.0, 7.6)) or any(on(z, p, 0.10) for p in (-0.6, 0.6, 1.8, 3.0))
        return 157 if fr else GLS
    if 16.0 < s < 19.0 and z > 4.05: return GLS                     # dorsal cupola
    if 25.8 < s < 27.3 and z < -2.6: return GLS                     # Bola rear glazing
    return None


def _code(s, z, left):
    """G1 (cross) E P: black G1, yellow E, black P (KG 55)"""
    c = INS.balkenkreuz(s - 34.0, z - 0.5, 1.3, 'early')
    if c is not None: return c
    marks = [('G1', 30.0, BLK), ('E', 37.4, YEL), ('P', 39.0, BLK)] if left else \
            [('P', 29.0, BLK), ('E', 30.6, YEL), ('G1', 38.0, BLK)]
    for txt, sc, col in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.5, 1.7)
        if t == 1: return col
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    nac = abs(z - NAC_Z) < 2.1 and 0.0 < s < 19.7 and z < 1.5
    if nac and s < 1.4: return YEL                                   # yellow spinners
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > -1.2 or (s > 44.0 and z > 0.6)
    base = _splinter(s, z) if upper else R65
    k = 'F' if any(on(s, p, 0.06) for p in (8.6, 16.7, 26.6, 36.4)) else None
    if on(s, 49.5, 0.06) and z > 1.9: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 8.3 and ax < 2.2 and not bottom: return _glass(s, 3.5) or GLS
    if abs(ax - NAC_X) < 0.9 and s < 1.4: return YEL
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return R65 if bottom else _splinter(s, ax)
    if s > 42.0:
        base = R65 if bottom else _splinter(s, ax)
        return seam_col(base, 'L' if on(s, 48.8, 0.07) and ax > 0.45 else None)
    c = INS.balkenkreuz(s - chord_s(27.0, 0.42), ax - 27.0, 2.0, 'early')
    if c is not None: return c
    base = R65 if bottom else _splinter(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(13.6, 22.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
