# Kawanishi N1K2-J Shiden-Kai "George" (Kuoyi's N1K_line = N1K2 3-view (side nose LEFT, top nose DOWN, front),
# N1K_color = Shiden profile sheet (N1K2-J top + 343-A15 tail, N1K1-J side views); chosen livery: 343rd Kokutai
# "343-A-15", dark green upper, light grey-green under, hinomaru with white outline, white tail code, yellow IFF
# leading edges, reddish-brown spinner).  Built NEW with ww2auto: big Homare radial, low wing (N1K2), long
# inward-retracting main gear, retractable tail wheel, 4-blade prop.
# Measured on N1K_line.jpg (378 x 529): side view nose LEFT, spinner tip (33, 62) 9.09 px/ft; top view nose DOWN,
# centre x 187.5, spinner tip y 387.5, 9.35 px/ft (span 39.3 ft = 370 px).
# Real (N1K2-J): length 9.35 m (30.7 ft), span 11.99 m (39.3 ft), height 3.96 m.
NAME = BASE = 'N1K'
LENGTH = 30.7
S0 = 10.0
FUS = [(0.20, 0.20, 0.20, -0.20, 2.0, 2.0),      # spinner tip
       (1.00, 0.70, 0.70, -0.70, 2.0, 2.0),
       (1.90, 0.95, 0.95, -0.95, 2.0, 2.0),      # spinner back
       (2.20, 1.85, 1.83, -2.00, 2.0, 2.0),      # cowl lip (Homare radial)
       (4.95, 2.25, 2.10, -2.57, 2.0, 2.0),
       (9.00, 2.27, 2.20, -2.93, 2.3, 2.2),
       (9.40, 2.25, 2.30, -2.95, 2.3, 2.2),      # windshield base
       (9.80, 2.22, 2.35, -2.95, 5.0, 2.2),      # cockpit deck (F51 glass + pilot)
       (15.2, 2.00, 2.35, -2.50, 5.0, 2.2),
       (15.8, 1.95, 2.35, -2.45, 2.2, 2.2),
       (20.6, 1.34, 2.05, -1.60, 2.0, 2.0),
       (25.5, 0.82, 1.83, -1.10, 2.0, 2.0),
       (30.6, 0.10, 0.90, -0.30, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -2.3 + max(0.0, h - 2.95) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.95, 7.50, 15.00, 1.25), (6.0, 7.90, 14.30, 1.10), (9.4, 8.30, 13.60, 0.92), (14.7, 8.60, 12.80, 0.65),
         (18.4, 9.10, 12.00, 0.45), (19.5, 10.3, 11.20, 0.38)]]
AIL_X = (12.0, 18.6)
FLAP = dict(x0=2.95, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=29.0,
             out=[(25.5, 1.75), (26.8, 3.70), (28.05, 5.50), (28.9, 5.87), (30.2, 5.30), (30.75, 3.10), (30.6, 0.50),
                  (30.0, -0.55), (29.0, -0.60)])]
TP = dict(z=0.92, hinge=28.3, x0=0.3, lens=False,
          out=[(25.3, 0.0), (25.3, 1.0), (27.2, 7.0), (28.1, 7.5), (28.8, 7.0), (29.2, 1.0), (29.2, 0.0)])

WHEELS_FT = {'M': (1.05, 0.32), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(7.6, 7.6, -2.6), axle=(7.0, 8.0, -6.25), fold='in', door=True)],
            tail=dict(pivot=(28.4, -0.8), len=1.0))
GZ = -7.3
PROPS = [dict(s=0.8, x=0.0, z=0.0, R=5.4, n=4, col=124, tip=187)]       # 4-blade 3.3 m
CK = dict(kx=0.80, ky=1.0, kyg=1.0, kz=0.95, s0=9.6, z0=2.33, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_TANK, (0, -12, 0)), ('R', 4, 1, ST_BOMB, (31, -4, 0)), ('L', 4, 1, ST_BOMB, (-31, -4, 0))]   # Kuoyi 2026-12-15: bombs out of the gear (was x 25)

OVL = dict(img='/mnt/project-files/ww2auto/N1K/ref/N1K_line.jpg',
           side=dict(o=(33, 62), ppf=9.09, box=(20, 0, 320, 135)),
           top=dict(o=(187.5, 387.5), ppf=9.35, es=(0, -1), ea=(1, 0), box=(0, 95, 378, 392)))


# ------------------------------------------------------------------ paint
DGN, GRY, RED, WHT, YEL, BLK, SPN = 110, 155, 177, 144, 187, 159, 124
FRAMES = (2.2, 4.95, 9.4, 15.8, 20.6, 25.5)


def _side(s, z, left):
    if s < 1.9: return SPN                                          # reddish-brown spinner
    if s > 25.3 and z > 1.6:                                        # fin with white tail code
        t = text_at('343-A15', (s - 28.4) if left else (28.4 - s), z - 4.0, 0.75, edge=0)
        if t == 1: return WHT
        return seam_col(DGN, 'L' if on(s, 29.0, 0.05) else None)
    c = INS.hinomaru(s - 19.2, z - 0.2, 1.2, edge=0.1, white=0.12)
    if c is not None: return c
    upper = z > -1.0 + 0.03 * s
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(DGN if upper else GRY, k)


def _top(s, ax, bottom):
    if s < 1.9: return SPN
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        return seam_col(GRY if bottom else DGN, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 25.0:
        return seam_col(GRY if bottom else DGN, 'L' if on(s, 28.3, 0.06) and ax > 0.45 else None)
    if not bottom and 3.2 < ax < 10.0 and s < chord_s(ax, 0.0) + 0.40: return YEL  # IFF strip
    c = INS.hinomaru(s - chord_s(14.0, 0.45), ax - 14.0, 1.45, edge=0.1, white=0.0 if bottom else 0.12)
    if c is not None: return c
    return seam_col(GRY if bottom else DGN, seam_wing_generic(s, ax, bottom, panels=(6.0, 12.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
