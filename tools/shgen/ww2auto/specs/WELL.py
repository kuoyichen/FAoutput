# Vickers Wellington Mk IC (Kuoyi's WELL_line = Wellington Mk IC 3-view (side nose RIGHT, front, top nose UP),
# WELL_color = Wellington profiles, chosen: No. 300 (Polish) Sqn "BH-V": Dark Earth / Dark Green upper, night black
# sides and under (high demarcation), dull red codes, A1 fuselage roundel, fin flash, Polish checkerboard).  Built NEW
# with ww2auto: deep geodetic fuselage with FN5 nose and FN10 tail turrets (glazed), long high-aspect wing, two
# Pegasus nacelles (nacelle() pods), 3-blade props, main gear aft into the nacelles, tail wheel, pilot cockpit.
# Measured on WELL_line.jpg (392 x 510): top view nose UP, centre x 193, nose y 227.5, 4.45 px/ft (span 86.2 ft);
# side view nose RIGHT, nose (330, 66.7 = nacelle line) 4.2 px/ft.
# Real (Mk IC): length 64 ft 7 in (19.69 m), span 86 ft 2 in (26.26 m), height 17 ft 5 in.
NAME = BASE = 'WELL'
LENGTH = 64.6
S0 = 25.0
FUS = [(0.30, 0.80, 1.00, -1.00, 2.0, 2.0),      # FN5 nose turret
       (2.60, 1.60, 3.20, -2.60, 2.0, 2.0),
       (6.80, 2.40, 4.20, -4.00, 2.3, 2.0),      # windshield base
       (7.40, 2.45, 4.25, -4.20, 5.0, 2.0),      # pilot cockpit
       (11.0, 2.55, 4.30, -4.40, 5.0, 2.0),
       (11.6, 2.60, 4.30, -4.50, 2.2, 2.0),
       (20.8, 2.75, 4.20, -4.80, 2.1, 2.0),
       (37.6, 2.50, 4.00, -4.60, 2.0, 2.0),
       (48.9, 2.10, 4.00, -3.20, 2.0, 2.0),
       (59.0, 1.30, 3.00, -1.40, 2.0, 2.0),
       (64.4, 0.50, 1.50, -0.50, 2.0, 2.0)]      # FN10 tail turret
K_FUS = 6

DH = np.tan(np.radians(6.0))
def _z(x): return -1.0 + max(0.0, x - 2.7) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(2.7, 16.3, 32.0, 2.80), (10.1, 16.6, 28.0, 2.40), (15.3, 16.9, 27.0, 2.10), (26.5, 17.85, 24.7, 1.50),
         (36.0, 18.6, 23.4, 1.00), (40.5, 19.1, 22.4, 0.70), (42.0, 19.8, 21.6, 0.50)]]
AIL_X = (27.0, 40.0)
FLAP = dict(x0=2.7, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=57.5,
             out=[(52.8, 4.0), (54.6, 8.5), (56.4, 13.5), (57.5, 13.9), (58.7, 13.8), (60.6, 11.5), (61.1, 8.0),
                  (61.2, 4.0), (61.0, 1.6), (57.5, 1.8)])]
TP = dict(z=0.4, hinge=54.5, x0=0.5, lens=False,
          out=[(51.1, 0.0), (51.1, 2.0), (53.9, 13.8), (54.4, 14.6), (55.2, 14.8), (56.4, 14.4), (56.9, 12.0),
               (57.3, 2.0), (57.3, 0.0)])

NAC_X, NAC_Z = 10.1, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.35, s0=7.9, s1=27.5)]
WHEELS_FT = {'M': (2.20, 0.70), 'T': (0.75, 0.28)}
GEAR = dict(main=[dict(pivot=(22.0, NAC_X, -2.0), axle=(19.4, NAC_X, -7.1), fold='aft', door=False)],
            tail=dict(pivot=(54.8, -2.6), len=1.4))
GZ = -9.4
PROPS = [dict(s=8.4, x=NAC_X, z=NAC_Z, R=6.2, n=3, col=159, tip=187),
         dict(s=8.4, x=-NAC_X, z=NAC_Z, R=6.2, n=3, col=159, tip=187)]     # DH 3-blade 12 ft 6 in
CK = dict(kx=0.85, ky=1.0, kyg=1.0, kz=0.6, s0=7.2, z0=4.25, pilots=[0.0], ws=1.0, snap=0.9, pz=0.1)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/WELL/ref/WELL_line.jpg',
           side=dict(o=(330, 66.7), ppf=4.2, es=(-1, 0), box=(40, 0, 340, 110)),
           top=dict(o=(193, 227.5), ppf=4.45, es=(0, 1), ea=(1, 0), box=(0, 220, 392, 510)))

NAC_PROF = [(7.9, 0.40, 0.40, 0.0), (10.0, 2.30, 2.30, 0.0), (14.0, 2.35, 2.40, -0.2),
            (21.0, 2.00, 2.30, -0.5), (27.5, 0.40, 0.50, -0.5)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)


# ------------------------------------------------------------------ paint
DE, DGN, NBK, RED, WHT, GLS, BLK = 93, 108, 159, 178, 144, 132, 159


def _camo(s, a): return DGN if mottle(s * 0.45, a * 0.45, 4, 1.9, 0.5) else DE


def _glass(s, z):
    """FN5 nose and FN10 tail turrets: light blue panes, dark frames"""
    if s < 2.6 or s > 62.4:
        fr = any(on(s, p, 0.12) for p in (1.0, 1.9, 63.3)) or any(on(z, p, 0.12) for p in (-0.5, 0.6))
        return 157 if fr else GLS
    return None


def _code(s, z, left):
    """BH (A1 roundel) V in dull red; Polish checkerboard under the cockpit"""
    c = INS.raf_roundel(s - 36.0, z - 0.8, 1.9, 'A1')
    if c is not None: return c
    marks = [('BH', 30.4), ('V', 41.2)] if left else [('V', 30.8), ('BH', 41.6)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.8, 2.6, edge=0)
        if t == 1: return RED
    if 12.6 < s < 14.6 and 0.2 < z < 2.2:                           # Polish checkerboard
        return RED if (int((s - 12.6) / 0.5) + int((z - 0.2) / 0.5)) % 2 == 0 else WHT
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    nac = abs(z - NAC_Z) < 2.5 and 7.9 < s < 27.6 and z < 1.6
    if nac and s < 9.0: return BLK                                   # spinners
    c = INS.raf_fin_flash(s - 55.4, z - 5.0, 2.6, 3.2)
    if c is not None and s > 55.0 and z > 4.8: return c
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > 3.2 or (s > 52.0 and z > 4.2)
    base = _camo(s, z * 1.5) if upper else NBK
    k = 'F' if any(on(s, p, 0.08) for p in (11.6, 20.8, 37.6, 48.9)) else None
    if on(s, 57.5, 0.08) and z > 4.2: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if (s < 2.6 or s > 62.4) and ax < 1.7 and not bottom: return _glass(s, 0.0)
    if abs(ax - NAC_X) < 1.0 and 7.9 <= s < 9.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return NBK if bottom else _camo(s, ax)
    if s > 50.0:
        base = NBK if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 54.5, 0.09) and ax > 0.5 else None)
    if not bottom:
        c = INS.raf_roundel(s - chord_s(32.0, 0.45), ax - 32.0, 2.6, 'B')
        if c is not None: return c
    base = NBK if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(15.3, 26.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
