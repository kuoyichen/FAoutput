# Handley Page Halifax B.II Series I (Kuoyi's HALI_line = Halifax 3-view (top nose LEFT, side nose LEFT, front),
# HALI_color = model of Halifax B.II W7676 "TL-P" of No. 35 Sqn: Dark Earth / Dark Green upper, night black sides and
# under (high demarcation), grey codes, red serial, A1 fuselage roundel, B upper wing roundels, fin flash on the
# black end-plate fins).  Built NEW with ww2auto: slab-sided deep fuselage with glazed nose turret, raised cockpit,
# dorsal turret dome (painted), tail turret, long straight-trailing-edge wing, four Merlin nacelles (nacelle() pods),
# 3-blade props, twin D-shaped end-plate fins, main gear aft into the inner nacelles, fixed tail wheel.
# Measured on HALI_line.png (433 x 461): top view nose LEFT, nose (11, 198.5), 3.62 px/ft (span 377 px = 104 ft);
# side view nose LEFT, nose (157.3, 46.7 = nacelle line) 3.62 px/ft.
# Real (B.II): length 71 ft 7 in (21.82 m), span 98 ft 10 in - 104 ft 2 in (drawing = rounded 104 ft tips),
# height 21 ft 7 in.
NAME = BASE = 'HALI'
LENGTH = 72.0
S0 = 27.0
FUS = [(0.30, 0.60, 0.80, -0.40, 2.0, 2.0),      # glazed nose turret
       (2.50, 2.10, 2.80, -3.20, 2.0, 2.0),
       (7.00, 2.50, 4.40, -4.40, 2.2, 2.6),
       (10.9, 2.60, 4.70, -4.60, 2.3, 2.8),      # windshield base
       (11.4, 2.60, 4.70, -4.60, 5.0, 2.8),      # cockpit deck
       (16.5, 2.60, 4.80, -4.60, 5.0, 2.8),
       (40.0, 2.60, 5.30, -4.00, 2.4, 2.8),
       (52.0, 2.40, 5.80, -2.60, 2.3, 2.5),
       (64.0, 1.70, 6.10, -0.60, 2.0, 2.0),
       (69.0, 1.20, 5.50, 1.60, 2.0, 2.0),       # tail turret
       (72.0, 0.40, 4.40, 2.80, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(4.0))
def _z(h): return -1.0 + max(0.0, h - 14.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.7, 23.2, 38.6, 3.60), (13.7, 23.6, 38.4, 3.20), (33.0, 25.3, 37.7, 2.00),
         (49.0, 27.6, 36.3, 0.90), (51.5, 29.5, 34.8, 0.60), (52.1, 31.0, 33.5, 0.45)]]
AIL_X = (35.0, 50.0)
FLAP = dict(x0=2.7, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

_FIN = [(60.6, -1.8), (60.4, 6.0), (60.8, 9.6), (61.8, 10.3), (66.0, 10.3), (67.0, 9.6), (67.2, -1.0),
        (66.5, -2.4), (61.5, -2.5)]
FINS = [dict(x=14.8, hinge=63.8, out=_FIN), dict(x=-14.8, hinge=63.8, out=_FIN)]
TP = dict(z=3.0, hinge=66.0, x0=0.4, lens=False,
          out=[(61.0, 0.0), (61.0, 13.6), (61.5, 14.8), (68.5, 14.8), (68.8, 13.6), (68.8, 0.0)])

NAC_I, NAC_O = 13.7, 25.8
ZI, ZO = _z(NAC_I) + 0.6, _z(NAC_O) + 0.6
FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (2.75, 0.80), 'T': (1.00, 0.40)}
GEAR = dict(main=[dict(pivot=(27.0, NAC_I, -1.5), axle=(24.2, NAC_I, -8.3), fold='aft', door=False)],
            tail=dict(pivot=(65.5, -1.6), len=1.5, fixed=True))
GZ = -11.0
PROPS = [dict(s=15.6, x=NAC_I, z=ZI, R=6.4, n=3, col=159, tip=187), dict(s=15.6, x=-NAC_I, z=ZI, R=6.4, n=3, col=159, tip=187),
         dict(s=19.0, x=NAC_O, z=ZO, R=6.4, n=3, col=159, tip=187), dict(s=19.0, x=-NAC_O, z=ZO, R=6.4, n=3, col=159, tip=187)]
CK = dict(kx=1.4, ky=1.0, kyg=1.05, kz=1.1, s0=10.9, z0=4.6, pilots=[(0.0, -0.9), (0.6, 0.9)], ws=1.8, snap=0.9, pz=0.2)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/HALI/ref/HALI_line.jpg',
           side=dict(o=(157.3, 46.7), ppf=3.62, box=(150, 5, 433, 75)),
           top=dict(o=(11, 198.5), ppf=3.62, box=(0, 0, 290, 400)))

NAC_PROF_I = [(15.8, 1.20, 1.40, -0.20), (19.5, 1.80, 2.40, -0.60),
              (30.0, 1.60, 2.00, -0.60), (41.0, 0.50, 0.60, -0.30)]
NAC_PROF_O = [(19.2, 1.20, 1.40, -0.20), (22.9, 1.80, 2.40, -0.60),
              (30.0, 1.60, 2.00, -0.60), (39.0, 0.50, 0.60, -0.30)]


def EXTRA(M):
    for sx in (1, -1):
        nacelle(M, sx * NAC_I, ZI, NAC_PROF_I, K=4)
        nacelle(M, sx * NAC_O, ZO, NAC_PROF_O, K=4)


# ------------------------------------------------------------------ paint
DE, DGN, NBK, GRY, RED, GLS, BLK = 93, 108, 159, 151, 177, 132, 159


def _camo(s, a): return DGN if mottle(s * 0.4, a * 0.4, 6, 1.9, 0.5) else DE


def _glass(s, z):
    """nose and tail turrets: light blue panes, dark frames"""
    if s < 2.6 or s > 69.4:
        fr = any(on(s, p, 0.12) for p in (1.0, 1.9, 70.5)) or any(on(z, p, 0.12) for p in (-0.5, 0.6, 3.6))
        return 157 if fr else GLS
    return None


def _code(s, z, left):
    """TL (A1 roundel) P in grey, red serial W7676 on the rear fuselage"""
    c = INS.raf_roundel(s - 44.5, z - 0.6, 2.2, 'A1')
    if c is not None: return c
    marks = [('TL', 37.8), ('P', 50.8)] if left else [('P', 38.4), ('TL', 51.2)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.6, 3.0, edge=0)
        if t == 1: return GRY
    t = text_at('W7676', (s - 56.5) if left else (56.5 - s), z - 3.4, 0.8, edge=0)
    if t == 1: return RED
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    for sp, x in ((15.6, NAC_I), (19.0, NAC_O)):
        if sp - 0.2 < s < sp + 1.0 and abs(z - _z(x) - 0.6) < 1.5: return BLK      # spinners
    if s > 60.3 and z > 6.3:                                                     # black end-plate fins
        c = INS.raf_fin_flash(s - 61.0, z - 6.6, 2.6, 3.0)
        if c is not None: return c
        return seam_col(NBK, 'L' if on(s, 63.8, 0.08) else None)
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > (3.9 if s < 52.0 else 4.9)
    base = _camo(s, z * 1.5) if upper else NBK
    k = 'F' if any(on(s, p, 0.08) for p in (7.0, 16.5, 29.0, 40.0, 52.0)) else None
    return seam_col(base, k)


def _top(s, ax, bottom):
    if (s < 2.6 or s > 69.4) and ax < 1.5 and not bottom: return _glass(s, 0.0)
    for sp, x in ((15.6, NAC_I), (19.0, NAC_O)):
        if abs(ax - x) < 1.0 and sp - 0.2 <= s < sp + 1.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and ax < 1.3 and abs(s - 39.7) < 1.3: return GLS if np.hypot(ax, s - 39.7) < 1.3 else _camo(s, ax)
        return NBK if bottom else _camo(s, ax)
    if s > 58.0:
        base = NBK if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 66.0, 0.09) and ax > 0.5 else None)
    if not bottom:
        c = INS.raf_roundel(s - chord_s(38.0, 0.45), ax - 38.0, 3.4, 'B')
        if c is not None: return c
    base = NBK if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(NAC_I + 2.6, NAC_O + 2.6)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
