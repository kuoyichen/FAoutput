# de Havilland Mosquito FB.VI (Kuoyi's MOSQ_line = Mosquito FB.VI 3-view, MOSQ_color = RAF day fighter-bomber
# "GB-A" (105 Sqn codes): Dark Green / Ocean Grey upper, Medium Sea Grey under, Sky codes, type B upper wing roundels,
# C1 fuselage roundels, 1942 fin flash).  Built NEW with ww2auto: twin Merlin nacelles (nacelle() pods around the
# wing), two 3-blade props, side-by-side 2-seat canopy (pilot left, navigator right and a little aft), gear aft into
# the nacelles, retractable tail wheel.
# Measured on MOSQ_line.jpg: side nose LEFT, nose (14, 65.5) 6.35 px/ft; top view nose LEFT, centre y 302, 6.35 px/ft
# (span 344 px = 54.2 ft); front view (up = +x) for dihedral.
# Real: length 41 ft 6 in (12.65 m), span 54 ft 2 in (16.52 m), height 15 ft 3 in.
NAME = BASE = 'MOSQ'
LENGTH = 41.5
S0 = 11.5
FUS = [(0.10, 0.45, 0.45, -0.40, 2.0, 2.0),
       (0.94, 0.95, 0.94, -1.02, 2.0, 2.0),
       (2.50, 1.30, 1.42, -1.81, 2.1, 2.2),
       (4.10, 1.50, 1.73, -2.28, 2.2, 2.3),
       (5.35, 1.58, 1.97, -2.60, 2.3, 2.4),      # windshield base
       (5.90, 1.62, 2.00, -2.70, 5.0, 2.5),      # side-by-side canopy deck
       (11.8, 1.78, 2.10, -2.91, 5.0, 2.6),
       (12.6, 1.80, 2.36, -2.91, 2.1, 2.6),
       (17.5, 1.81, 2.36, -2.52, 2.1, 2.4),
       (21.4, 1.75, 2.36, -1.81, 2.0, 2.2),
       (25.4, 1.57, 2.28, -1.10, 2.0, 2.1),
       (29.3, 1.26, 2.28, -0.39, 2.0, 2.0),
       (33.2, 0.79, 2.28, 0.31, 2.0, 2.0),
       (37.2, 0.47, 2.05, 0.87, 2.0, 2.0),
       (40.3, 0.20, 1.81, 1.26, 2.0, 2.0),
       (41.5, 0.06, 1.55, 1.40, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(2.5))
def _z(x): return -0.40 + (x - 1.9) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(1.9, 7.8, 21.1, 1.90), (6.3, 8.2, 20.2, 1.75), (7.7, 8.45, 19.8, 1.68), (9.0, 8.7, 19.4, 1.60),
         (16.1, 9.0, 16.7, 1.10), (20.0, 9.2, 15.1, 0.85), (23.9, 9.45, 13.5, 0.62), (25.5, 9.6, 12.9, 0.50),
         (26.3, 9.9, 12.5, 0.45), (26.8, 10.3, 12.0, 0.42), (27.1, 10.9, 11.6, 0.40)]]
AIL_X = (17.0, 25.3)

FINS = [dict(x=0.0, hinge=36.9,
             out=[(33.4, 1.9), (33.7, 2.3), (34.3, 4.0), (35.3, 6.4), (36.1, 8.1), (36.9, 8.74), (37.7, 8.45),
                  (38.3, 7.2), (38.6, 4.8), (38.8, 2.9), (38.7, 1.9), (37.0, 1.7)])]
TP = dict(z=1.5, hinge=38.9, x0=0.45, lens=False,
          out=[(33.4, 0.0), (33.5, 1.5), (34.2, 3.5), (35.0, 5.0), (36.4, 8.2), (37.3, 9.4), (38.3, 10.1),
               (39.3, 10.2), (40.3, 9.8), (40.6, 8.0), (40.7, 0.0)])

NAC_X, NAC_Z = 7.7, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.5, r=2.3, s0=0.0, s1=20.5)]
WHEELS_FT = {'M': (1.73, 0.55), 'T': (0.50, 0.20)}
GEAR = dict(main=[dict(pivot=(10.3, NAC_X, -0.8), axle=(9.3, NAC_X, -6.67), fold='aft', door=False)],
            tail=dict(pivot=(38.6, 1.3), len=2.5))
GZ = -8.4
PROPS = [dict(s=1.5, x=NAC_X, z=NAC_Z, R=6.08, n=3, col=159, tip=187),
         dict(s=1.5, x=-NAC_X, z=NAC_Z, R=6.08, n=3, col=159, tip=187)]   # DH Hydromatic, 12 ft 2 in
CK = dict(kx=0.95, ky=0.95, kyg=0.95, kz=1.05, s0=5.4, z0=2.0, pilots=[(0.0, -0.75), (0.8, 0.75)], ws=1.1, snap=0.9,
          pz=0.1)
STORES = [('R', 4, 2, ST_BOMB, (42, -3, 0)), ('L', 4, 1, ST_BOMB, (-42, -3, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/MOSQ/ref/MOSQ_line.jpg',
           side=dict(o=(14, 65.5), ppf=6.35, box=(0, 0, 290, 125)),
           top=dict(o=(14, 302), ppf=6.35, box=(0, 125, 290, 480)))

NAC_PROF = [(0.2, 0.35, 0.35, 0.0), (1.8, 1.05, 1.05, 0.0), (2.1, 1.40, 1.50, -0.10),
            (5.0, 1.95, 2.05, -0.30), (12.0, 1.75, 1.90, -0.50), (20.3, 0.35, 0.45, -0.20)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF)


# ------------------------------------------------------------------ paint
DGN, OGY, MSG, SKY, BLK = 107, 155, 151, 98, 159


def _camo(s, a): return DGN if mottle(s * 0.55, a * 0.55, 5, 1.6, 0.5) else OGY


def _code(s, z, left):
    """GB (roundel) A, read left to right on both sides: port GB forward, starboard GB aft"""
    c = INS.raf_roundel(s - 26.0, z - 0.7, 1.55, 'C1')
    if c is not None: return c
    marks = [('GB', 21.5), ('A', 29.6)] if left else [('A', 22.4), ('GB', 30.5)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.7, 2.0, edge=0)
        if t == 1: return SKY
    return None


def _side(s, z, left):
    nac = abs(z - NAC_Z) < 2.4 and s < 20.5 and z < 1.6
    if nac and s < 1.8: return OGY                                   # spinners
    c = INS.raf_fin_flash(s - 34.6, z - 2.6, 2.0, 2.6)
    if c is not None and s > 34.0 and z > 2.3: return c
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > 0.9 or (s > 33.0 and z > 1.6)
    base = _camo(s, z * 1.6) if upper else MSG
    k = 'F' if any(on(s, p, 0.06) for p in (5.35, 12.6, 21.4, 33.2)) else None
    if on(s, 36.9, 0.06) and z > 1.9: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if abs(ax - NAC_X) < 1.1 and s < 1.8: return OGY
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return MSG if bottom else _camo(s, ax)
    if s > 33.0:
        base = MSG if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 38.9, 0.07) and ax > 0.5 else None)
    c = INS.raf_roundel(s - chord_s(19.5, 0.45), ax - 19.5, 2.6 if not bottom else 1.9, 'B' if not bottom else 'C')
    if c is not None: return c
    base = MSG if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(9.0, 16.1)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
