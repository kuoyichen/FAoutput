# Kawasaki Ki-45 KAI Toryu "Nick" (Kuoyi's KI45_line = Ki-45 KAI 3-view (front, top nose UP, side nose LEFT),
# KI45_color = Ki-45 KAI profile sheet: natural metal with dense dark-green squiggle camouflage on top and sides,
# hinomaru with white outline, red diagonal fuselage flash, orange unit marking on the fin, yellow IFF leading edges,
# red/white striped spinners).  Built NEW with ww2auto: slim deep fuselage, two Ha-102 radial nacelles (nacelle()
# pods), long greenhouse canopy with pilot + rear gunner facing aft (frame between), main gear aft into the nacelles,
# retractable tail wheel, 3-blade props.
# Measured on KI45_line.png (399 x 501): top view nose UP, centre x 199, nose y 114, 7.5 px/ft (span 50 ft);
# side view nose LEFT, nose (66.7, 446.7 = nacelle thrust line) 7.53 px/ft.
# Real (KAI c): length 11.0 m (36.1 ft), span 15.02 m (49.3 ft), height 3.7 m.
NAME = BASE = 'KI45'
LENGTH = 36.1
S0 = 12.0
FUS = [(0.20, 0.40, 1.55, 0.45, 2.0, 2.0),       # nose
       (1.20, 1.00, 2.50, -0.30, 2.0, 2.0),
       (3.50, 1.50, 3.05, -0.90, 2.3, 2.0),      # windshield base
       (3.90, 1.55, 3.10, -1.00, 5.0, 2.0),      # long greenhouse deck (pilot + gunner)
       (15.6, 1.70, 3.10, -1.35, 5.0, 2.0),
       (16.4, 1.60, 2.95, -1.33, 2.2, 2.0),
       (23.5, 1.00, 2.20, -0.90, 2.0, 2.0),
       (28.1, 0.67, 2.10, -0.10, 2.0, 2.0),
       (35.8, 0.15, 1.20, 0.45, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(5.0))
def _z(x): return -0.3 + max(0.0, x - 2.5) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(2.5, 7.1, 14.1, 1.50), (6.4, 7.2, 14.4, 1.35), (19.9, 7.8, 12.8, 0.80), (24.1, 8.6, 11.2, 0.50), (24.9, 9.3, 10.5, 0.40)]]
AIL_X = (14.5, 23.5)
FLAP = dict(x0=2.5, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=33.2,
             out=[(27.5, 2.0), (30.0, 4.3), (32.3, 6.4), (33.6, 7.1), (35.6, 5.6), (36.1, 3.0), (35.4, 0.4), (33.6, 0.0),
                  (31.0, 0.3)])]
TP = dict(z=1.55, hinge=32.2, x0=0.4, lens=False,
          out=[(28.5, 0.0), (28.5, 1.0), (29.3, 4.5), (30.6, 7.0), (31.8, 8.6), (32.7, 8.4), (33.1, 7.0), (33.2, 0.0)])

NAC_X, NAC_Z = 6.4, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.2, r=1.95, s0=1.8, s1=15.3)]
WHEELS_FT = {'M': (1.33, 0.42), 'T': (0.50, 0.18)}
GEAR = dict(main=[dict(pivot=(9.0, NAC_X, -1.0), axle=(7.1, NAC_X, -4.86), fold='aft', door=False)],
            tail=dict(pivot=(29.9, -0.1), len=1.0))
GZ = -6.2
PROPS = [dict(s=2.1, x=NAC_X, z=NAC_Z, R=4.75, n=3, col=124, tip=187),
         dict(s=2.1, x=-NAC_X, z=NAC_Z, R=4.75, n=3, col=124, tip=187)]     # 3-blade 2.9 m
CK = dict(kx=0.75, ky=1.0, kyg=1.0, kz=1.0, s0=3.7, z0=3.1, pilots=[0.0, 7.0], ws=0.9, snap=0.9, pz=0.1,
          frames=True, back=[1])
STORES = [('R', 3, 1, ST_TANK, (20, -2, 0)), ('L', 3, 1, ST_TANK, (-20, -2, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/KI45/ref/KI45_line.png',
           side=dict(o=(66.7, 446.7), ppf=7.53, box=(45, 385, 345, 501)),
           top=dict(o=(199, 114), ppf=7.5, es=(0, 1), ea=(1, 0), box=(0, 100, 399, 385)))

NAC_PROF = [(1.8, 0.40, 0.40, 0.0), (3.2, 1.85, 1.85, 0.0), (6.0, 1.95, 2.00, -0.2),
            (15.3, 0.35, 0.45, -0.2)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)


# ------------------------------------------------------------------ paint
NMF, DGN, RED, WHT, YEL, ORG, BLK = 150, 110, 177, 144, 187, 184, 159
POLISH_BASE = NMF                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)


def _camo(s, a): return DGN if mottle(s * 0.75, a * 0.75, 7, 0.9, 0.45) else NMF


def _spinner(s):
    return RED if int(s / 0.35) % 2 == 0 else WHT                     # red/white striped spinners


def _side(s, z, left):
    nac = abs(z - NAC_Z) < 2.1 and 1.8 < s < 15.4 and z < 1.2
    if nac and s < 2.8: return _spinner(s)
    if nac and s < 3.6: return BLK                                     # cowl ring
    if s > 27.0 and z > 2.2:                                           # fin: orange unit marking
        d = (z - 2.4) - 0.9 * (s - 29.5)
        if abs(d) < 0.45 and z > 2.6: return ORG
        return seam_col(_camo(s, z), 'L' if on(s, 33.2, 0.06) else None)
    c = INS.hinomaru(s - 21.5, z - 0.8, 1.15, edge=0.1, white=0.12)
    if c is not None: return c
    d = (z - 0.8) + 1.2 * (s - 18.2)                                    # red diagonal flash ahead of the hinomaru
    if abs(d) < 0.30 and -1.2 < z < 2.9: return RED
    upper = z > -0.6 + 0.02 * s
    base = _camo(s, z) if upper else NMF
    k = 'F' if any(on(s, p, 0.06) for p in (3.5, 16.4, 23.5, 28.1)) else None
    return seam_col(base, k)


def _top(s, ax, bottom):
    if abs(ax - NAC_X) < 0.9 and 1.8 <= s < 2.8: return _spinner(s)
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return NMF if bottom else _camo(s, ax)
    if s > 28.0:
        base = NMF if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 32.2, 0.07) and ax > 0.4 else None)
    if not bottom and 2.5 < ax < 4.6 and s < chord_s(ax, 0.0) + 0.45: return YEL   # IFF strip inboard
    c = INS.hinomaru(s - chord_s(18.5, 0.45), ax - 18.5, 1.5, edge=0.1, white=0.0 if bottom else 0.12)
    if c is not None: return c
    base = NMF if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(9.0, 14.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
