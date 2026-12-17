# Nakajima Ki-44-II Shoki "Tojo" (Kuoyi's KI44_line = small Ki-44 3-view (side nose LEFT, top nose LEFT, front),
# KI44_color = Osprey profile: 85th? home-defence Shoki 1945, dark green upper / natural metal under, red fin and
# rudder, white "25", hinomaru with white home-defence bands, yellow IFF leading edges).  Built NEW with ww2auto: big
# Ha-109 cowl on a short slim fuselage, short-span straight-LE wing, inward-retracting main gear, retractable tail
# wheel, 3-blade constant-speed prop.
# Measured on KI44_line.jpg (250 x 253): side view nose LEFT, spinner tip (7, 30) 5.8 px/ft; top view nose LEFT,
# spinner tip (7, 155) 5.8 px/ft (span 31 ft = 179 px).  Small drawing: +-0.2 ft.
# Real: length 8.84 m (29 ft), span 9.45 m (31 ft), height 3.25 m.
NAME = BASE = 'KI44'
LENGTH = 29.5
S0 = 9.0
FUS = [(0.25, 0.30, 0.30, -0.30, 2.0, 2.0),      # spinner tip
       (1.40, 0.95, 1.10, -1.00, 2.0, 2.0),
       (1.90, 1.90, 1.90, -2.20, 2.0, 2.0),      # cowl lip
       (4.80, 2.20, 2.07, -2.60, 2.0, 2.1),
       (7.40, 1.60, 2.07, -2.40, 2.2, 2.2),
       (9.70, 1.45, 2.24, -2.40, 2.3, 2.3),      # windshield base
       (10.2, 1.42, 2.26, -2.40, 5.0, 2.3),      # cockpit deck (F51 glass + pilot)
       (15.1, 1.05, 2.00, -2.05, 5.0, 2.2),
       (15.7, 1.00, 1.90, -2.00, 2.2, 2.2),
       (19.5, 0.78, 1.64, -1.45, 2.0, 2.0),
       (24.7, 0.52, 1.20, -0.50, 2.0, 2.0),
       (29.2, 0.10, 0.70, 0.00, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -2.0 + max(0.0, h - 2.1) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.1, 5.70, 12.90, 1.15), (4.3, 5.70, 11.90, 1.05), (7.8, 5.75, 10.90, 0.85), (11.2, 5.80, 10.00, 0.65),
         (13.8, 6.00, 9.30, 0.50), (14.8, 6.40, 8.80, 0.44), (15.3, 7.40, 8.00, 0.40)]]
AIL_X = (8.5, 14.5)
FLAP = dict(x0=2.1, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=27.8,
             out=[(25.0, 1.20), (26.4, 3.10), (27.2, 4.10), (28.1, 4.50), (29.0, 3.80), (29.5, 1.70), (29.3, -0.35),
                  (28.4, -0.50), (27.0, -0.2)])]
TP = dict(z=0.5, hinge=24.9, x0=0.3, lens=False,
          out=[(22.6, 0.0), (22.6, 0.6), (23.6, 3.4), (24.4, 5.3), (25.3, 5.7), (26.0, 5.2), (26.1, 2.0), (26.1, 0.0)])

WHEELS_FT = {'M': (1.00, 0.33), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(6.4, 5.6, -2.0), axle=(6.1, 5.6, -5.5), fold='in', door=True)],
            tail=dict(pivot=(25.6, -0.2), len=0.9))
GZ = -6.5
PROPS = [dict(s=0.8, x=0.0, z=0.0, R=4.9, n=3, col=151, tip=177)]       # Sumitomo 3-blade, 3.0 m
CK = dict(kx=0.72, ky=1.0, kyg=1.0, kz=0.58, s0=9.7, z0=2.24, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 2, 1, ST_TANK, (20, -6, 0)), ('L', 2, 1, ST_TANK, (-20, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/KI44/ref/KI44_line.jpg',
           side=dict(o=(7, 30), ppf=5.8, box=(0, 0, 185, 55)),
           top=dict(o=(7, 155), ppf=5.8, box=(0, 60, 185, 250)))


# ------------------------------------------------------------------ paint
DGN, NMF, RED, WHT, YEL, BLK = 110, 150, 177, 144, 187, 159
POLISH_BASE = NMF                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (1.9, 4.8, 9.7, 15.7, 19.5, 24.7)


def _side(s, z, left):
    if s < 1.4: return RED                                          # red spinner
    if s > 24.6 and z > 1.0: return RED                             # red fin and rudder
    c = INS.hinomaru(s - 17.5, z - 0.1, 0.95, edge=0.1)
    if c is not None: return c
    if 16.0 < s < 19.0 and z > -1.5: return WHT                     # home-defence band behind the hinomaru
    t = text_at('25', (s - 21.8) if left else (21.8 - s), z - 0.2, 0.9, edge=0)
    if t == 1: return WHT
    upper = z > -0.9 + 0.03 * s
    base = DGN if upper else NMF
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 27.8, 0.05) and z > 0.6: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.4: return RED
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        return NMF if bottom else seam_col(DGN, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 22.4:
        base = NMF if bottom else DGN
        return seam_col(base, 'L' if on(s, 24.9, 0.06) and ax > 0.45 else None)
    if 2.5 < ax < 8.0 and s < chord_s(ax, 0.0) + 0.40: return YEL  # IFF strip
    if not bottom and abs(ax - 11.0) < 1.75 and abs(s - chord_s(11.0, 0.45)) < 1.75:     # white square behind the hinomaru
        c = INS.hinomaru(s - chord_s(11.0, 0.45), ax - 11.0, 1.35, edge=0.12)
        return c if c is not None else WHT
    c = INS.hinomaru(s - chord_s(11.0, 0.45), ax - 11.0, 1.35, edge=0.12)
    if c is not None: return c
    base = NMF if bottom else DGN
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.3, 11.2)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
