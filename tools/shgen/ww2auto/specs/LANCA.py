# Avro Lancaster B.I in French Aeronavale service (Kuoyi's LANCA_line = Lancaster 3-view, LANCA_color = Lancaster
# B.I of Flottille 24F/25F, 1953, maritime patrol: overall dark sea blue, Aeronavale roundels (blue / white / red,
# yellow outline, black anchor) on the fuselage and both wing surfaces, "24.F" in white, French rudder flash).
# Built NEW with ww2auto: long slab-sided fuselage with nose / dorsal / tail turret glazing painted, greenhouse cockpit
# (F51 glass scaled up, pilot + flight engineer side by side), four Merlin nacelles (nacelle() pods), 3-blade props,
# twin oval end-plate fins on the tailplane tips, main gear aft into the inner nacelles, fixed tail wheel.
# Measured on LANCA_line.jpg (the side view is cluttered by the nacelles, so the fuselage depth follows the real
# aircraft): top view nose LEFT, nose (10, 213), 4.02 px/ft (span 410 px = 102 ft); side view nose x 158, 4.05 px/ft,
# fuselage centre y 60; front view for dihedral.
# Real: length 69 ft 4 in (21.13 m), span 102 ft (31.09 m), height 20 ft 6 in.
NAME = BASE = 'LANCA'
LENGTH = 69.3
S0 = 23.0
FUS = [(0.20, 0.50, 0.50, -0.70, 2.0, 2.0),
       (1.50, 1.30, 1.50, -1.90, 2.0, 2.0),      # nose turret
       (7.00, 2.50, 3.30, -3.30, 2.2, 2.6),
       (16.0, 2.80, 3.90, -3.60, 2.3, 3.0),      # windshield base
       (16.5, 2.80, 3.90, -3.60, 5.0, 3.0),      # cockpit deck
       (23.0, 2.80, 3.90, -3.60, 5.0, 3.0),
       (40.0, 2.70, 4.00, -3.50, 2.4, 3.0),
       (50.0, 2.40, 3.80, -3.00, 2.3, 2.6),
       (65.0, 1.30, 2.80, -0.80, 2.0, 2.0),
       (69.3, 0.30, 1.60, 0.20, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(5.5))
def _z(h): return -0.30 + max(0.0, h - 12.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.6, 18.9, 35.3, 3.00), (11.9, 18.9, 34.8, 2.70), (24.4, 20.6, 33.6, 1.90),
         (34.3, 21.6, 32.6, 1.40), (49.3, 24.4, 31.1, 0.65),
         (50.0, 25.6, 29.6, 0.55), (50.3, 27.0, 28.4, 0.50)]]
AIL_X = (34.5, 48.5)

_FIN = [(58.4, 0.0), (58.3, 3.0), (58.8, 6.5), (59.8, 8.9), (61.0, 9.9), (62.3, 9.6), (63.4, 8.0), (64.4, 5.0),
        (64.7, 2.0), (64.3, -0.5), (63.3, -1.7), (61.8, -2.0), (60.0, -1.5), (58.9, -0.8)]
FINS = [dict(x=17.2, hinge=62.5, out=_FIN), dict(x=-17.2, hinge=62.5, out=_FIN)]
TP = dict(z=1.5, hinge=64.7, x0=0.4, lens=False,
          out=[(58.0, 0.0), (58.0, 15.0), (58.6, 16.6), (59.6, 17.2), (67.0, 17.2), (68.2, 16.5), (68.4, 15.0),
               (68.4, 0.0)])

NAC_I, NAC_O = 11.9, 24.4
ZI, ZO = _z(NAC_I) - 0.3, _z(NAC_O) - 0.3
FORCE_X = None
NACELLES = [dict(x=NAC_I, z=ZI - 0.6, r=2.6, s0=8.5, s1=37.0), dict(x=NAC_O, z=ZO - 0.6, r=2.6, s0=10.5, s1=35.5)]
WHEELS_FT = {'M': (2.80, 0.75), 'T': (0.90, 0.35)}
GEAR = dict(main=[dict(pivot=(22.0, NAC_I, -1.5), axle=(20.2, NAC_I, -6.8), fold='aft', door=False)],
            tail=dict(pivot=(61.0, -2.2), len=1.5, fixed=True))
GZ = -9.6
PROPS = [dict(s=9.6, x=NAC_I, z=ZI, R=6.5, n=3, col=159, tip=187), dict(s=9.6, x=-NAC_I, z=ZI, R=6.5, n=3, col=159, tip=187),
         dict(s=11.6, x=NAC_O, z=ZO, R=6.5, n=3, col=159, tip=187), dict(s=11.6, x=-NAC_O, z=ZO, R=6.5, n=3, col=159, tip=187)]
CK = dict(kx=1.4, ky=1.0, kyg=1.05, kz=1.1, s0=16.0, z0=3.9, pilots=[(0.0, -0.9), (0.5, 0.9)], ws=1.8, snap=0.9, pz=0.2)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/LANCA/ref/LANCA_line.jpg',
           side=dict(o=(158, 60), ppf=4.05, box=(150, 10, 450, 105)),
           top=dict(o=(10, 213), ppf=4.02, box=(0, 0, 300, 430)))

NAC_PROF_I = [(10.0, 1.30, 1.50, -0.20), (16.0, 1.75, 2.30, -0.60),
              (26.0, 1.60, 2.00, -0.50), (36.5, 0.50, 0.60, -0.20)]
NAC_PROF_O = [(s + 2.0 if k < 2 else s, w, h, dz) for k, (s, w, h, dz) in enumerate(NAC_PROF_I)]
NAC_PROF_O[-1] = (35.0, 0.5, 0.6, -0.2)


def EXTRA(M):
    for sx in (1, -1):
        nacelle(M, sx * NAC_I, ZI, NAC_PROF_I, K=5)
        nacelle(M, sx * NAC_O, ZO, NAC_PROF_O, K=5)


# ------------------------------------------------------------------ paint
BLU, BLUS, WHT, GLS = 142, 143, 144, 131


def aeronavale(a, b, r):
    """French navy roundel: blue centre, white, red, thin yellow outline, black anchor over the centre."""
    d = np.hypot(a, b) / r
    if d > 1.0: return None
    q = abs(a) / r; t = b / r
    if (q < 0.055 and -0.62 < t < 0.70) or (abs(t - 0.42) < 0.05 and q < 0.30) or \
       (0.50 < np.hypot(a / r, t + 0.05) < 0.60 and t < -0.25): return 159
    if d < 0.33: return 141
    if d < 0.62: return WHT
    if d < 0.90: return 177
    return 187


def _glass(s, z):
    if s < 3.0 or s > 67.3: return 157 if any(on(s, p, 0.15) for p in (1.2, 2.2, 68.3)) else GLS
    return None


def _side(s, z, left):
    if (s < 3.0 or s > 67.3) and abs(z) < 2.6:
        return _glass(s, z)
    if z > 3.0 and s > 62.5: return 141 if s < 63.2 else (WHT if s < 63.9 else 177)   # rudder flash
    c = aeronavale(s - 44.0, z - 0.3, 2.6)
    if c is not None: return c
    t = text_at('24.F', (s - 36.5) if left else (36.5 - s), z - 0.3, 1.8, edge=0)
    if t == 1: return WHT
    k = 'F' if any(on(s, p, 0.08) for p in (7.0, 16.0, 24.0, 40.0, 50.0, 58.0)) else None
    if on(s, 62.5, 0.08) and z > 3.0: k = 'L'
    return seam_col(BLU, k)


def _top(s, ax, bottom):
    if ax < fus_w(s) + 0.2 and (s < 3.0 or s > 67.3): return _glass(s, ax)
    if not bottom and ax < 1.4 and 43.0 < s < 46.0: return GLS                           # mid-upper turret
    if ax < fus_w(s) + 0.15: return BLU
    if s > 55.0: return seam_col(BLU, 'L' if on(s, 64.7, 0.08) and ax > 0.5 else None)
    c = aeronavale(s - chord_s(38.0, 0.45), ax - 38.0, 3.4)
    if c is not None: return c
    return seam_col(BLU, seam_wing_generic(s, ax, bottom, panels=(NAC_I + 2.5, NAC_O + 2.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
