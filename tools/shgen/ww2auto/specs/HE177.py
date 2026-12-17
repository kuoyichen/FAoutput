# Heinkel He 177A-5 Greif (Kuoyi's HE177_line = He 177 3-view (side nose LEFT, top nose LEFT, front), HE177_color =
# He 177A-5/R5 profile: RLM 76 upper with dark green patchwork and red-brown mottle, black under the fuselage and
# nacelles, light grey wing undersides, white-outline crosses, "CA" codes).  Built NEW with ww2auto: long slim
# fuselage with fully glazed round nose (pilots inside, F51 glass + 2 pilots), ventral "Bola" gondola under the nose,
# FDL 131 / HD 151 dorsal turrets painted, mid wing with ONE big nacelle per side (DB 610 coupled engines, nacelle()
# pods), 4-blade VDM props, single fin, main gear into the nacelles, retractable tail wheel.
# Measured on HE177_line.jpg (386 x 518): top view nose LEFT, nose (5, 303.5), 4.0 px/ft (span 411 px = 102.9 ft);
# side view nose LEFT, nose (7.1, 60 = z 0) 4.0 px/ft.  The drawing is the short early fuselage (68.6 ft at the
# drawing's own span scale; A-5 = 72.2 ft): kept the drawing's proportions so the overlay matches.
# Real (A-5): length 22.00 m (72 ft 2 in), span 31.44 m (103 ft 2 in), height 6.40 m (21 ft).
NAME = BASE = 'HE177'
LENGTH = 68.6
S0 = 28.0
FUS = [(0.30, 1.20, 1.60, -1.40, 2.0, 2.0),      # glazed nose
       (1.50, 2.40, 3.00, -3.40, 2.0, 2.0),
       (3.00, 2.75, 3.50, -4.10, 2.0, 2.0),
       (3.50, 2.75, 3.60, -4.30, 5.0, 2.0),      # pilots inside the nose glazing (F51 glass + 2 pilots)
       (7.00, 2.75, 3.60, -4.30, 5.0, 2.0),
       (10.5, 2.75, 3.60, -3.40, 2.2, 2.2),      # end of the Bola gondola
       (44.6, 2.75, 3.60, -3.40, 2.2, 2.2),
       (55.4, 1.90, 3.50, -1.80, 2.1, 2.0),
       (68.6, 0.40, 1.40, 0.60, 2.0, 2.0)]       # tail gun position
K_FUS = 6

DH = np.tan(np.radians(4.5))
def _z(h): return -0.5 + max(0.0, h - 3.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.75, 21.9, 35.6, 3.60), (18.4, 22.4, 35.4, 2.90), (30.9, 24.4, 33.75, 2.00),
         (45.9, 25.6, 31.9, 1.10), (50.5, 26.2, 31.0, 0.70), (51.5, 27.0, 30.0, 0.45)]]
AIL_X = (31.0, 49.0)
FLAP = dict(x0=2.75, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=60.4,
             out=[(53.2, 3.3), (55.8, 10.0), (57.5, 12.6), (60.0, 13.3), (63.5, 13.0), (65.2, 11.2), (65.6, 6.0),
                  (65.2, 3.0), (60.4, 3.0)])]
TP = dict(z=1.4, hinge=63.75, x0=0.5, lens=False,
          out=[(56.25, 0.0), (56.25, 3.0), (58.75, 14.75), (60.0, 15.4), (65.5, 15.4), (66.9, 14.5), (66.9, 3.0),
               (66.9, 0.0)])

NAC_X = 12.1
NAC_Z = _z(NAC_X) + 1.0
FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (2.40, 0.85), 'T': (1.00, 0.40)}
GEAR = dict(main=[dict(pivot=(25.5, NAC_X, -1.0), axle=(25.0, NAC_X, -5.5), fold='out', door=False)],
            tail=dict(pivot=(62.0, -0.6), len=1.6))
GZ = -7.9
PROPS = [dict(s=13.1, x=NAC_X, z=NAC_Z, R=7.4, n=4, col=110, tip=187),
         dict(s=13.1, x=-NAC_X, z=NAC_Z, R=7.4, n=4, col=110, tip=187)]     # VDM 4-blade 4.52 m
CK = dict(kx=1.3, ky=0.8, kyg=0.8, kz=0.3, s0=3.0, z0=2.6, pilots=[(0.0, -1.1), (0.0, 1.1)], ws=2.4, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/HE177/ref/HE177_line.jpg',
           side=dict(o=(7.1, 60.0), ppf=4.0, box=(0, 0, 300, 85)),
           top=dict(o=(5, 303.5), ppf=4.0, box=(0, 85, 300, 518)))

NAC_PROF = [(13.3, 1.00, 1.00, 0.0), (16.3, 2.50, 2.50, 0.0), (24.0, 2.40, 2.60, -0.4), (36.0, 0.50, 0.70, -0.4)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)


# ------------------------------------------------------------------ paint
R76, UPB, RBR, R74, BLK, GLS = 79, 78, 124, 106, 159, 132


def _camo(s, a):
    """RLM 76 base with dark green patchwork and red-brown blotches (night bomber scheme)"""
    i, j = int(np.floor(s / 2.2)), int(np.floor(a / 2.2))
    if (np.sin(i * 12.9898 + j * 78.233) * 43758.55) % 1.0 < 0.24: return R74
    if mottle(s * 0.8, a * 0.8, 3, 0.9, 0.10): return RBR
    return UPB


def _glass(s, z):
    """glazed round nose: light blue panes, dark frames"""
    if s < 3.0 and z > -3.4:
        fr = any(on(s, p, 0.12) for p in (0.9, 2.0)) or any(on(z, p, 0.12) for p in (-1.8, -0.4, 1.0, 2.3))
        return 157 if fr else GLS
    return None


def _code(s, z, left):
    c = INS.balkenkreuz(s - 47.0, z + 0.1, 1.6, 'late')
    if c is not None: return c
    t = text_at('CA', (s - 51.8) if left else (42.2 - s), z + 0.1, 2.2)
    if t == 1: return BLK
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    if 7.0 < s < 10.4 and -4.3 < z < -3.6: return GLS                 # gondola rear gun window
    if 64.6 < s and abs(z - 1.0) < 0.9: return GLS                     # tail gun position
    c = _code(s, z, left)
    if c is not None: return c
    base = BLK if z < -2.6 else _camo(s, z * 1.3)
    k = 'F' if any(on(s, p, 0.07) for p in (10.5, 21.9, 35.6, 44.6, 55.4)) else None
    if on(s, 60.4, 0.07) and z > 3.3: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 3.0 and ax < 2.4: return _glass(s, 0.3 if not bottom else -3.0) or GLS
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if bottom: return BLK
        if np.hypot(ax, s - 7.9) < 1.0 or np.hypot(ax, s - 19.6) < 1.2: return GLS   # FDL 131 / HD 151 turrets
        return _camo(s, ax)
    if bottom and abs(ax - NAC_X) < 2.6 and s < 36.5: return BLK        # black nacelle undersides
    if s > 54.0:
        base = R76 if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 63.75, 0.08) and ax > 0.5 else None)
    c = INS.balkenkreuz(s - chord_s(42.0, 0.45), ax - 42.0, 2.0, 'late')
    if c is not None: return c
    base = R76 if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(NAC_X + 3.0, 31.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
