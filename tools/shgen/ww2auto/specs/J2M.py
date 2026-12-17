# Mitsubishi J2M3 Raiden "Jack" (Kuoyi's J2M_line = J2M 3-view (side nose RIGHT, top nose DOWN, front),
# J2M_color = four Raiden profiles; chosen livery: 352nd Kokutai "352-37" (Lt Aoki), dark green upper, grey under,
# hinomaru with white outline, yellow lightning flashes on the fuselage side, white tail code, yellow IFF leading
# edges, ventral drop tank).  Built NEW with ww2auto: fat Kasei radial body with the long extended cowl, short
# laminar wing, inward-retracting main gear, retractable tail wheel, 4-blade VDM prop.
# Measured on J2M_line.jpg (350 x 571): side view nose RIGHT, spinner tip (308, 82) 9.22 px/ft; top view nose DOWN,
# centre x 172, span 35.5 ft = 335 px (9.45 px/ft), rudder end y 130 -> spinner tip y 430.
# Real (J2M3): length 9.70 m (31.8 ft), span 10.82 m (35.5 ft), height 3.95 m.
NAME = BASE = 'J2M'
LENGTH = 31.8
S0 = 11.0
FUS = [(0.20, 0.20, 0.20, -0.20, 2.0, 2.0),      # spinner tip
       (0.90, 0.65, 0.73, -0.70, 2.0, 2.0),
       (1.60, 1.05, 1.25, -1.35, 2.0, 2.0),
       (2.34, 1.45, 1.81, -2.10, 2.0, 2.0),      # extended cowl
       (4.30, 2.10, 2.35, -2.85, 2.0, 2.0),
       (6.90, 2.40, 2.53, -3.05, 2.0, 2.0),
       (11.5, 2.30, 2.70, -2.90, 2.3, 2.2),      # windshield base
       (11.9, 2.25, 2.75, -2.90, 5.0, 2.2),      # cockpit deck (F51 glass + pilot)
       (18.0, 1.85, 2.95, -2.55, 5.0, 2.2),
       (18.6, 1.80, 2.95, -2.45, 2.2, 2.2),
       (21.5, 1.45, 2.53, -2.00, 2.0, 2.0),
       (25.4, 1.10, 1.80, -1.20, 2.0, 2.0),
       (31.4, 0.10, 0.40, -0.25, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -2.2 + max(0.0, h - 2.3) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.3, 8.50, 16.40, 1.25), (5.0, 8.65, 15.60, 1.10), (7.6, 8.80, 14.90, 0.95), (12.9, 9.30, 14.20, 0.70),
         (16.0, 10.0, 13.60, 0.50), (16.9, 11.0, 12.80, 0.40)]]
AIL_X = (9.5, 16.0)
FLAP = dict(x0=2.3, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=29.0,
             out=[(24.8, 1.70), (26.3, 4.00), (27.8, 6.15), (28.9, 6.20), (30.2, 5.50), (30.7, 3.40), (31.3, 0.50),
                  (31.5, -0.20), (29.0, -0.40)])]
TP = dict(z=0.73, hinge=28.3, x0=0.3, lens=False,
          out=[(25.2, 0.0), (25.2, 1.2), (26.5, 6.6), (27.6, 7.4), (28.6, 7.2), (29.2, 6.0), (29.7, 1.2), (29.7, 0.0)])

WHEELS_FT = {'M': (1.05, 0.32), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(8.6, 6.3, -2.1), axle=(8.1, 6.6, -5.5), fold='in', door=True)],
            tail=dict(pivot=(30.0, -0.5), len=1.0))
GZ = -6.55
PROPS = [dict(s=0.8, x=0.0, z=0.0, R=5.4, n=4, col=124, tip=187)]       # VDM 4-blade 3.3 m
CK = dict(kx=0.80, ky=1.0, kyg=1.0, kz=0.95, s0=11.7, z0=2.75, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_TANK, (0, -12, 0)), ('R', 4, 1, ST_BOMB, (25, -4, 0)), ('L', 4, 1, ST_BOMB, (-25, -4, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/J2M/ref/J2M_line.jpg',
           side=dict(o=(308, 82), ppf=9.22, es=(-1, 0), box=(5, 5, 315, 150)),
           top=dict(o=(172, 430), ppf=9.45, es=(0, -1), ea=(-1, 0), box=(0, 125, 350, 440)))


# ------------------------------------------------------------------ paint
DGN, GRY, RED, WHT, YEL, ORG, BLK = 110, 155, 177, 144, 187, 184, 159
FRAMES = (2.34, 6.9, 11.5, 18.6, 21.5, 25.4)


def _flash(s, z):
    """352 Ku yellow lightning flashes (two forward-pointing chevrons) between cockpit and hinomaru."""
    for k, c in ((0.0, YEL), (0.9, ORG)):
        a = s - (13.6 + k)
        if 0.0 < a < 5.0:
            d = abs((z + 0.2) - (-0.45 * a)) if a < 2.5 else abs((z + 0.2) - (-1.125 + 0.45 * (a - 2.5)))
            if d < 0.28: return c
    return None


def _side(s, z, left):
    if s < 1.0: return GRY                                          # grey spinner
    if s > 24.5 and z > 1.0:                                        # fin with white tail code
        t = text_at('352-37', (s - 28.6) if left else (28.6 - s), z - 4.4, 0.8, edge=0)
        if t == 1: return WHT
        return seam_col(DGN, 'L' if on(s, 29.0, 0.05) else None)
    c = INS.hinomaru(s - 20.6, z - 0.1, 1.25, edge=0.1, white=0.12)
    if c is not None: return c
    c = _flash(s, z)
    if c is not None: return c
    upper = z > -1.2 + 0.03 * s
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(DGN if upper else GRY, k)


def _top(s, ax, bottom):
    if s < 1.0: return GRY
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        return seam_col(GRY if bottom else DGN, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 24.5:
        return seam_col(GRY if bottom else DGN, 'L' if on(s, 28.3, 0.06) and ax > 0.45 else None)
    if not bottom and 3.0 < ax < 9.0 and s < chord_s(ax, 0.0) + 0.40: return YEL   # IFF strip
    c = INS.hinomaru(s - chord_s(12.0, 0.45), ax - 12.0, 1.4, edge=0.1, white=0.0 if bottom else 0.12)
    if c is not None: return c
    return seam_col(GRY if bottom else DGN, seam_wing_generic(s, ax, bottom, panels=(5.0, 11.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
