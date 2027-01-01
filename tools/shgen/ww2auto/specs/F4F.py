# Grumman F4F-4 Wildcat (Kuoyi's F4F_line = F4F 3-view, F4F_color = kit marking guide: US Navy 1942 blue-grey upper,
# light grey under, star (no bars) upper LEFT / lower RIGHT wing (SIGNED_TB) and fuselage sides).  Built NEW with
# ww2auto: barrel R-1830 cowl, mid wing with square tips (flat tip), deep belly, 3-blade Curtiss Electric prop.
# Measured on F4F_line.png: side nose LEFT, hub tip (9, 70) 9.11 px/ft (length 28.75 ft); top view nose LEFT, hub
# (9, 309) 9.11 px/ft (span 38 ft); front view (rotated, up = right) for the dihedral.
# Real: length 28 ft 9 in (8.76 m), span 38 ft 0 in (11.58 m), height 11 ft 10 in.
NAME = BASE = 'F4F'
LENGTH = 28.4
S0 = 10.0
FUS = [(0.30, 0.45, 0.45, -0.45, 2.0, 2.0),      # prop hub
       (1.20, 0.60, 0.60, -0.60, 2.0, 2.0),
       (2.10, 1.85, 1.98, -2.00, 2.0, 2.0),      # cowl lip (R-1830)
       (3.40, 2.05, 2.25, -2.50, 2.0, 2.2),
       (7.00, 1.95, 2.35, -2.75, 2.1, 2.4),
       (9.40, 1.75, 2.60, -2.75, 2.2, 2.4),      # windshield base
       (9.90, 1.70, 2.50, -2.75, 5.0, 2.4),      # cockpit deck
       (14.0, 1.45, 2.50, -2.50, 5.0, 2.3),
       (14.6, 1.40, 2.45, -2.40, 2.2, 2.2),      # turtle deck
       (19.9, 1.05, 2.00, -1.75, 2.1, 2.1),
       (24.3, 0.65, 1.65, -1.00, 2.0, 2.0),
       (28.3, 0.20, 1.00, 0.00, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(6.5))
def _z(h): return -1.1 + (h - 1.9) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.9, 6.70, 14.90, 1.30), (10.0, 6.95, 13.80, 1.00), (17.6, 7.20, 12.60, 0.70), (18.7, 7.40, 12.50, 0.60),
         (19.0, 7.90, 12.20, 0.50)]]
AIL_X = (11.4, 18.0)

FINS = [dict(x=0.0, hinge=26.7,
             out=[(22.0, 2.0), (23.5, 3.4), (24.8, 4.9), (25.6, 5.8), (26.2, 6.25), (27.6, 6.25), (28.2, 5.5),
                  (28.4, 3.3), (28.4, 1.1), (28.1, 0.0), (27.0, -0.2), (25.5, 1.2)])]
TP = dict(z=0.8, hinge=26.5, x0=0.4, lens=False,
          out=[(23.7, 0.0), (23.7, 1.0), (25.6, 6.3), (26.0, 6.7), (27.6, 6.7), (28.1, 6.2), (28.1, 0.0)])

WHEELS_FT = {'M': (1.30, 0.40), 'T': (0.45, 0.18)}
GEAR = dict(main=[dict(pivot=(7.8, 1.9, -2.2), axle=(7.3, 3.4, -6.1), fold='in', door=False)],
            tail=dict(pivot=(24.5, -0.9), len=1.0))
GZ = -7.4
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=4.9, n=3, col=159, tip=187)]       # Curtiss Electric 9 ft 9 in
CK = dict(kx=0.84, ky=0.72, kyg=0.72, kz=0.57, s0=9.4, z0=2.5, pilots=[0.0], ws=0.9, snap=0.9, pz=0.0)
STORES = [('R', 4, 2, ST_TANK, (20, -6, 0)), ('L', 4, 1, ST_TANK, (-20, -6, 0))]
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/F4F/ref/F4F_line.png',
           side=dict(o=(9, 70), ppf=9.11, box=(0, 0, 280, 110)),
           top=dict(o=(9, 309), ppf=9.11, box=(0, 120, 280, 496)))


# ------------------------------------------------------------------ paint
BLUE, GREY = 140, 152  # Light Gray under (Kuoyi 2026-12-17; 147 read white)
FRAMES = (2.1, 9.4, 14.6, 19.9, 24.3)


def _side(s, z, left):
    if s < 1.3: return 157
    c = INS.us_star(s - 17.5, z - 0.1, 1.05, '1942')
    if c is not None: return c
    base = GREY if z < -1.5 + 0.05 * s else BLUE
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 26.7, 0.05) and z > 1.8: k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.3: return 157
    base = GREY if bottom else BLUE
    if ax < fus_w(s) + 0.15: return seam_col(base, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 22.0: return seam_col(base, 'L' if on(s, 26.5, 0.06) and ax > 0.5 else None)
    if (x < 0) != bottom:                                            # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 14.0, chord_s(14.0, 0.45) - s, 2.0, '1942')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(5.0, 10.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=23.0)
