# Grumman F8F-1 Bearcat (Kuoyi's F8F_line = Johan Visschedijk F8F-1 3-view (top nose LEFT, front, side nose LEFT),
# F8F_color = photo of a Bearcat in post-war glossy sea blue: white "NAVY", red-orange fuselage band, white "98" and
# "F", 1947 star-and-bar with red stripe).  Built NEW with ww2auto: big R-2800 cowl, compact fuselage, bubble canopy,
# straight tapered square-tip wing with dihedral, inward-retracting main gear, retractable tail wheel, 4-blade
# Aeroproducts prop (12 ft 7 in), carrier hook.
# Measured on F8F_line.jpg (492 x 406): side view nose LEFT, hub tip (213, 307) 9.3 px/ft (values below read at
# 9.1 px/ft and scaled by K); top view nose LEFT, hub (13, 185), 8.85 px/ft along, 9.2 px/ft across (span 35.83 ft).
# Real: length 28 ft 3 in (8.61 m), span 35 ft 10 in (10.92 m), height 13 ft 10 in.
NAME = BASE = 'F8F'
K = 9.1 / 9.3
LENGTH = 28.5
S0 = 10.0
FUS = [(s * K, w, zt * K, zb * K, nu, nl) for s, w, zt, zb, nu, nl in
       [(0.15, 0.30, 0.30, -0.30, 2.0, 2.0),      # prop hub
        (0.90, 0.50, 0.50, -0.50, 2.0, 2.0),
        (1.00, 1.60, 2.40, -2.60, 2.0, 2.0),      # cowl lip
        (1.60, 1.85, 2.70, -2.90, 2.0, 2.0),
        (4.00, 1.95, 2.97, -3.10, 2.1, 2.1),
        (6.80, 1.85, 3.20, -3.30, 2.2, 2.2),
        (10.6, 1.65, 3.60, -3.40, 2.3, 2.3),      # windshield base
        (11.1, 1.62, 3.65, -3.40, 5.0, 2.3),      # cockpit deck (F51 glass + pilot)
        (17.2, 1.20, 2.75, -2.97, 5.0, 2.2),
        (17.8, 1.15, 2.60, -2.90, 2.2, 2.2),
        (20.6, 0.87, 2.10, -2.64, 2.0, 2.0),
        (23.3, 0.60, 1.54, -2.30, 2.0, 2.0),
        (26.1, 0.35, 1.10, -1.98, 2.0, 2.0),
        (29.0, 0.10, 0.80, -1.40, 2.0, 2.0)]]
K_FUS = 10

DH = np.tan(np.radians(7.5))
def _z(h): return -2.1 + max(0.0, h - 1.85) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.85, 5.10, 14.90, 1.70), (5.0, 5.40, 14.30, 1.45), (9.0, 5.85, 13.40, 1.15), (13.5, 6.30, 12.60, 0.85),
         (17.6, 6.65, 11.95, 0.52), (17.9, 6.70, 11.90, 0.50)]]
AIL_X = (11.0, 17.3)
FLAP = dict(x0=1.85, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=28.2 * K,
             out=[(s * K, z * K) for s, z in [(24.9, 1.30), (26.6, 3.50), (27.4, 5.40), (28.2, 6.60), (28.9, 6.50),
                                              (29.1, 5.20), (29.2, 0.77), (29.0, -0.60), (27.7, -0.40), (26.5, 0.2)]])]
TP = dict(z=0.77 * K, hinge=26.0, x0=0.3, lens=False,
          out=[(22.9, 0.0), (22.9, 0.6), (25.1, 8.15), (25.65, 8.9), (27.7, 8.15), (28.1, 0.8), (28.1, 0.0)])

WHEELS_FT = {'M': (1.20, 0.40), 'T': (0.45, 0.17)}
GEAR = dict(main=[dict(pivot=(5.6, 5.4, -2.4), axle=(6.6, 5.4, -6.6), fold='in', door=True)],
            tail=dict(pivot=(24.8, -1.9), len=1.0))
GZ = -7.6
PROPS = [dict(s=0.6, x=0.0, z=0.0, R=6.3, n=4, col=159, tip=187)]       # Aeroproducts 4-blade, 12 ft 7 in
CK = dict(kx=0.78, ky=1.12, kyg=1.12, kz=0.62, s0=10.4, z0=3.55, pilots=[0.0], ws=0.85, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_TANK, (0, -11, 0)), ('R', 4, 1, ST_BOMB, (20, -7, 0)), ('L', 4, 1, ST_BOMB, (-20, -7, 0))]
SIGNED_TB = True
HOOK = dict(s=26.5)

OVL = dict(img='/mnt/project-files/ww2auto/F8F/ref/F8F_line.jpg',
           side=dict(o=(213, 307), ppf=9.3, box=(210, 235, 492, 380)),
           top=dict(o=(13, 185), ppf=8.85, box=(0, 15, 280, 330)))


# ------------------------------------------------------------------ paint
GSB, WHT, ORG, RED, BLU = 143, 144, 182, 177, 141
FRAMES = (1.6, 6.8, 10.6, 17.8, 23.3)


def star47(a, b, r):
    """1947 US insignia: 1943 star-and-bar with a red stripe in the middle of each bar"""
    c = INS.us_star(a, b, r, '1943')
    if c is None: return None
    top = r * np.sin(np.radians(18)); bot = top - 0.5 * r
    if np.hypot(a, b) > r and abs(a) <= 2 * r and abs(b - (top + bot) / 2) < 0.09 * r: return RED
    return c


def _side(s, z, left):
    if s < 0.9: return GSB
    if 18.6 < s < 20.0: return ORG                                  # red-orange fuselage band
    c = star47(s - 11.6, z + 0.7, 1.05)
    if c is not None: return c
    t = text_at('NAVY', (s - 16.2) if left else (16.2 - s), z - 0.2, 0.9, edge=0)
    if t == 1: return WHT
    t = text_at('98', (s - 5.5) if left else (5.5 - s), z + 0.2, 1.7, edge=0)
    if t == 1: return WHT
    if s > 25.5 and z > 2.0:
        t = text_at('F', (s - 27.0) if left else (27.0 - s), z - 3.6, 1.9, edge=0)
        if t == 1: return WHT
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 1.0, 0.08): k = 'L'
    if on(s, 28.2 * K, 0.05) and z > 1.0: k = 'L'
    return seam_col(GSB, k)


def _top(s, x, bottom):
    ax = abs(x)
    if ax < fus_w(s) + 0.15:
        if 18.6 < s < 20.0: return ORG
        return seam_col(GSB, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 22.5: return seam_col(GSB, 'L' if on(s, 26.0, 0.06) and ax > 0.5 else None)
    if (x < 0) != bottom:                                           # star upper LEFT, lower RIGHT
        c = star47(ax - 13.0, chord_s(13.0, 0.45) - s, 1.9)
        if c is not None: return c
    if (x > 0) and not bottom:                                      # "98 F" on the upper right wing
        t = text_at('98', ax - 12.0, chord_s(12.0, 0.4) - s, 2.0, edge=0)
        if t == 1: return WHT
    return seam_col(GSB, seam_wing_generic(s, ax, bottom, panels=(5.0, 9.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
