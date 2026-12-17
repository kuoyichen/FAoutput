# Nakajima Ki-43-II Hayabusa "Oscar" (Kuoyi's KI43_line = Ki-43-II 3-view (side nose LEFT, front, top nose UP),
# KI43_color = four 1/72 profiles; built as the first: 33rd Sentai, 3rd Chutai, Sumatra 1944: olive brown-green
# overall, black anti-glare, yellow wing leading-edge IFF strips, hinomaru with white surround, yellow Sentai arrow
# on the fin).  Built NEW with ww2auto: Ha-115 cowl, slim fuselage, straight-LE wing with forward-swept TE,
# inward-retracting main gear, fixed tail wheel, 3-blade constant-speed prop.
# Measured on KI43_line.jpg (365 x 547): side view nose LEFT, spinner tip (44, 57) 9.6 px/ft; top view nose UP,
# spinner tip (181, 247), 10.18 px/ft along, 9.62 px/ft across (span 35.56 ft = 342 px).
# Real: length 8.92 m (29 ft 3 in), span 10.84 m (35 ft 7 in), height 3.27 m.
NAME = BASE = 'KI43'
LENGTH = 29.2
S0 = 9.0
FUS = [(0.25, 0.30, 0.30, -0.30, 2.0, 2.0),      # spinner tip
       (1.30, 0.75, 0.75, -0.75, 2.0, 2.0),
       (1.70, 1.55, 1.46, -1.35, 2.0, 2.0),      # cowl lip
       (3.20, 1.95, 1.77, -1.88, 2.0, 2.0),
       (5.80, 1.90, 1.88, -2.00, 2.1, 2.2),
       (7.90, 1.45, 2.08, -2.08, 2.2, 2.3),      # windshield base
       (8.40, 1.42, 2.10, -2.08, 5.0, 2.3),      # cockpit deck (F51 glass + pilot)
       (13.0, 1.20, 1.85, -1.95, 5.0, 2.2),
       (13.6, 1.15, 1.77, -1.90, 2.2, 2.2),
       (16.3, 1.00, 1.46, -1.56, 2.0, 2.1),
       (21.5, 0.70, 1.15, -0.94, 2.0, 2.0),
       (25.5, 0.45, 1.00, -0.55, 2.0, 2.0),
       (29.0, 0.10, 0.60, -0.20, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -1.7 + max(0.0, h - 2.5) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.5, 5.20, 14.50, 1.40), (5.0, 5.35, 12.90, 1.15), (7.2, 5.50, 12.10, 1.00), (12.4, 5.70, 10.40, 0.70),
         (16.5, 5.85, 8.70, 0.48), (17.5, 6.10, 8.30, 0.42), (18.0, 6.70, 7.60, 0.38)]]
AIL_X = (10.0, 17.2)
FLAP = dict(x0=2.5, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=27.2,
             out=[(24.1, 1.04), (25.6, 3.85), (26.7, 4.90), (27.7, 5.10), (28.5, 4.70), (29.0, 2.80), (29.2, 0.20),
                  (28.75, -0.50), (27.5, -0.3)])]
TP = dict(z=0.4, hinge=26.3, x0=0.3, lens=False,
          out=[(21.9, 0.0), (21.9, 0.8), (23.5, 4.0), (24.85, 6.8), (25.8, 7.2), (27.0, 7.0), (27.6, 6.0), (27.6, 0.6),
               (27.6, 0.0)])

WHEELS_FT = {'M': (1.00, 0.33), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(6.4, 5.0, -1.8), axle=(6.1, 5.0, -5.7), fold='in', door=True)],
            tail=dict(pivot=(25.2, -0.6), len=0.9, fixed=True))
GZ = -6.7
PROPS = [dict(s=0.8, x=0.0, z=0.0, R=4.75, n=3, col=151, tip=177)]       # Sumitomo 3-blade, 2.9 m
CK = dict(kx=0.75, ky=1.0, kyg=1.0, kz=0.58, s0=7.9, z0=2.08, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 2, 1, ST_TANK, (22, -6, 0)), ('L', 2, 1, ST_TANK, (-22, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/KI43/ref/KI43_line.jpg',
           side=dict(o=(44, 57), ppf=9.6, box=(40, 0, 340, 125)),
           top=dict(o=(181, 247), ppf=10.18, es=(0, 1), ea=(1, 0), box=(0, 240, 365, 547)))


# ------------------------------------------------------------------ paint
OLV, BLK, YEL, RED, WHT = 105, 159, 187, 177, 144
FRAMES = (1.7, 5.8, 7.9, 13.6, 21.5)


def _side(s, z, left):
    if s < 1.3: return 151                                          # bare metal spinner
    if s < 7.9 and z > 1.0: return BLK                              # anti-glare
    c = INS.hinomaru(s - 18.0, z - 0.1, 0.95, edge=0.1, white=0.18)
    if c is not None: return c
    if s > 25.0 and z > 1.3:                                        # 33rd Sentai arrow on the fin (yellow)
        a, b = s - 26.4, z - 3.0
        if abs(b - 0.35 * a) < 0.28 and -1.3 < a < 1.8: return YEL
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 27.2, 0.05) and z > 0.6: k = 'L'
    return seam_col(OLV, k)


def _top(s, ax, bottom):
    if s < 1.3: return 151
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if s < 7.9 and not bottom: return BLK
        return seam_col(OLV, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 21.6: return seam_col(OLV, 'L' if on(s, 26.3, 0.06) and ax > 0.45 else None)
    if 3.0 < ax < 9.0 and s < chord_s(ax, 0.0) + 0.45: return YEL  # IFF strip on the inner leading edge
    c = INS.hinomaru(s - chord_s(13.0, 0.45), ax - 13.0, 1.5, edge=0.12)
    if c is not None: return c
    return seam_col(OLV, seam_wing_generic(s, ax, bottom, panels=(5.0, 12.4)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
