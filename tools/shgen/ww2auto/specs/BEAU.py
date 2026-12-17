# Bristol Beaufighter Mk IF (Kuoyi's BEAU_line = Beaufighter 3-view (side nose LEFT drawn level, top nose UP, front),
# BEAU_color = model photo "ZK-H" (25 Sqn): RAF Dark Earth / Dark Green upper, Sky under, A1 fuselage roundel, Sky
# codes, fin flash, B upper wing roundels, black spinners).  Built NEW with ww2auto: twin Hercules nacelles (nacelle()
# pods around the wing) well ahead of the short nose, two 3-blade props, pilot canopy + observer dome (aft-facing),
# main gear aft into the nacelles, retractable tail wheel.
# Measured on BEAU_line.jpg (619 x 323): side view nose LEFT, spinner tip (19.3, 51) 6.6 px/ft (z 0 = nacelle thrust
# line); top view nose UP, centre x 424, spinner tips y 40, 6.7 px/ft (span 57.8 ft = 390 px).
# Real: length 41 ft 4 in (12.6 m; spinners ~1.5 ft ahead of the nose), span 57 ft 10 in (17.63 m), height 15 ft 10 in.
NAME = BASE = 'BEAU'
LENGTH = 42.0
S0 = 15.0
FUS = [(1.50, 0.50, 2.00, -0.60, 2.0, 2.0),      # short solid nose
       (2.50, 1.30, 2.90, -1.60, 2.0, 2.0),
       (4.50, 1.75, 3.60, -2.10, 2.1, 2.2),
       (7.00, 2.10, 3.90, -2.35, 2.3, 2.3),      # windshield base
       (7.40, 2.15, 4.00, -2.40, 5.0, 2.4),      # pilot canopy deck
       (10.8, 2.40, 4.10, -2.45, 5.0, 2.5),
       (11.4, 2.42, 4.15, -2.45, 2.2, 2.5),
       (15.3, 2.40, 4.20, -2.40, 2.2, 2.4),
       (20.9, 2.05, 4.10, -2.05, 2.1, 2.3),
       (28.4, 1.35, 3.90, -1.10, 2.0, 2.1),
       (34.3, 0.93, 3.90, -0.50, 2.0, 2.0),
       (40.3, 0.45, 3.00, 0.30, 2.0, 2.0),
       (41.8, 0.10, 2.00, 0.80, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(x): return -0.3 + max(0.0, x - 8.8) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(2.4, 7.1, 17.2, 1.60), (8.8, 6.9, 16.7, 1.45), (13.0, 7.2, 15.1, 1.25), (19.3, 8.0, 13.7, 0.95),
         (26.7, 9.0, 12.1, 0.70), (28.4, 9.4, 11.6, 0.55), (28.9, 10.0, 11.0, 0.45)]]
AIL_X = (17.5, 27.5)
FLAP = dict(x0=2.4, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=37.5,
             out=[(33.0, 3.9), (34.4, 4.6), (36.5, 6.3), (38.5, 7.3), (39.5, 7.5), (41.0, 7.0), (42.0, 4.7), (42.0, 1.5),
                  (41.3, 0.3), (37.5, 0.2)])]
TP = dict(z=2.5, hinge=37.4, x0=0.45, lens=False,
          out=[(33.6, 0.0), (33.6, 1.0), (34.3, 9.5), (35.0, 10.5), (36.1, 10.7), (38.3, 10.5), (39.2, 9.5),
               (39.3, 1.0), (39.3, 0.0)])

NAC_X, NAC_Z = 8.8, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.3, s0=0.0, s1=15.7)]
WHEELS_FT = {'M': (1.75, 0.55), 'T': (0.55, 0.20)}
GEAR = dict(main=[dict(pivot=(9.5, NAC_X, -1.0), axle=(7.4, NAC_X, -6.0), fold='aft', door=False)],
            tail=dict(pivot=(35.1, -0.5), len=2.0))
GZ = -7.8
PROPS = [dict(s=0.8, x=NAC_X, z=NAC_Z, R=6.4, n=3, col=159, tip=187),
         dict(s=0.8, x=-NAC_X, z=NAC_Z, R=6.4, n=3, col=159, tip=187)]    # Rotol 3-blade 12 ft 9 in
CK = dict(kx=0.85, ky=1.0, kyg=1.0, kz=0.75, s0=7.2, z0=4.0, pilots=[0.0], ws=1.0, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/BEAU/ref/BEAU_line.jpg',
           side=dict(o=(19.3, 51), ppf=6.6, box=(0, 0, 300, 110)),
           top=dict(o=(424, 40), ppf=6.7, es=(0, 1), ea=(1, 0), box=(220, 30, 619, 323)))

NAC_PROF = [(0.2, 0.35, 0.35, 0.0), (1.6, 1.00, 1.00, 0.0), (2.2, 2.10, 2.10, 0.0),
            (5.0, 2.25, 2.30, -0.2), (10.0, 2.00, 2.10, -0.4), (15.7, 0.40, 0.50, -0.3)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF)
    # observer's dome (aft-facing rear gunner position), painted as glazing
    box_loft(M, [(19.4, -0.9, 0.9, 3.9, 4.15), (20.0, -1.1, 1.1, 3.9, 4.55), (21.6, -1.1, 1.1, 3.9, 4.55),
                 (22.2, -0.8, 0.8, 3.9, 4.15)])


# ------------------------------------------------------------------ paint
DE, DGN, SKY, BLK, GLS = 93, 108, 98, 159, 132


def _camo(s, a): return DGN if mottle(s * 0.5, a * 0.5, 2, 1.8, 0.5) else DE


def _code(s, z, left):
    """ZK (A1 roundel) H, read left to right on both sides"""
    c = INS.raf_roundel(s - 27.0, z - 1.6, 1.5, 'A1')
    if c is not None: return c
    marks = [('ZK', 23.0), ('H', 30.4)] if left else [('H', 23.6), ('ZK', 31.0)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 1.6, 1.9, edge=0)
        if t == 1: return SKY
    return None


def _side(s, z, left):
    nac = abs(z - NAC_Z) < 2.4 and s < 15.8 and z < 2.6
    if nac and s < 1.6: return BLK                                   # black spinners
    if 19.3 < s < 22.3 and z > 3.95: return GLS                      # observer's dome
    c = INS.raf_fin_flash(s - 35.3, z - 4.6, 1.9, 2.4)
    if c is not None and s > 35.0 and z > 4.4: return c
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > 0.3 + 0.02 * s or (s > 33.0 and z > 2.8) or (5.0 < s < 19.0 and z > -0.65)
    base = _camo(s, z * 1.6) if upper else SKY
    k = 'F' if any(on(s, p, 0.06) for p in (7.0, 11.4, 20.9, 28.4)) else None
    if on(s, 37.5, 0.06) and z > 3.9: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if abs(ax - NAC_X) < 1.1 and s < 1.6: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and 19.3 < s < 22.3 and ax < 1.0: return GLS
        return SKY if bottom else _camo(s, ax)
    if s > 33.0:
        base = SKY if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 37.4, 0.07) and ax > 0.5 else None)
    if not bottom:
        c = INS.raf_roundel(s - chord_s(20.5, 0.45), ax - 20.5, 2.5, 'B')
        if c is not None: return c
    base = SKY if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(11.0, 17.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
