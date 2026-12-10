# Bell P-39 Airacobra (Kuoyi's P39_line = P-39 3-view, P39_color = P-39 profile set: olive drab upper / sides, light
# grey under, red wing tips, orange spinner with red ring, star-and-bar with red surround (Jun-Sep 1943) upper LEFT /
# lower RIGHT wing (SIGNED_TB) and fuselage sides, yellow "Y", serial 25689 on the fin).  Built NEW with ww2auto:
# mid-engine fighter with car-door cabin, tricycle gear (nose leg aft, main legs fold in), 3-blade prop.
# Measured on P39_line.jpg: side nose LEFT, spinner tip (8, 53) 9.37 px/ft (length 30.2 ft); top view nose LEFT,
# spinner tip (7, 278), 9.37 px/ft along s; the drawing's span is ~3 % short, so the half span uses 9.12 px/ft
# (real 34 ft); gear from the ghost wheels in the side view.
# Real: length 30 ft 2 in (9.19 m), span 34 ft 0 in (10.36 m), height 12 ft 5 in.
NAME = BASE = 'P39'
LENGTH = 30.2
S0 = 12.0
FUS = [(0.10, 0.18, 0.18, -0.18, 2.0, 2.0),      # spinner tip
       (0.80, 0.55, 0.55, -0.55, 2.0, 2.0),
       (1.60, 0.80, 0.85, -0.96, 2.0, 2.0),      # spinner back
       (4.50, 1.07, 1.39, -2.00, 2.1, 2.2),
       (7.70, 1.28, 1.60, -2.56, 2.2, 2.3),      # windshield base
       (8.20, 1.28, 1.50, -2.85, 5.0, 2.4),      # cabin deck (F51 glass + pilot)
       (12.4, 1.28, 1.50, -3.10, 5.0, 2.4),
       (13.0, 1.28, 2.60, -3.05, 2.2, 2.4),      # behind the cabin (engine deck, intake)
       (15.2, 1.22, 2.35, -2.35, 2.1, 2.3),
       (17.8, 1.07, 1.70, -1.80, 2.1, 2.2),
       (20.5, 0.85, 1.39, -1.40, 2.0, 2.0),
       (23.0, 0.66, 1.42, -1.15, 2.0, 2.0),
       (25.8, 0.43, 1.30, -0.96, 2.0, 2.0),
       (29.0, 0.20, 0.90, -0.50, 2.0, 2.0),
       (30.2, 0.05, 0.60, -0.10, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(5.0))
def _z(h): return -2.0 + (h - 1.3) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.3, 9.20, 17.20, 1.20), (2.5, 9.20, 16.90, 1.15), (8.6, 9.40, 15.50, 0.90), (13.0, 9.50, 14.70, 0.70),
         (15.2, 9.60, 14.20, 0.58), (16.4, 10.00, 13.10, 0.50), (16.85, 10.60, 12.30, 0.45), (17.0, 11.20, 11.60, 0.42)]]
AIL_X = (7.5, 15.2)

FINS = [dict(x=0.0, hinge=28.1,
             out=[(23.5, 1.45), (25.2, 2.30), (26.5, 3.50), (27.2, 4.40), (27.85, 4.70), (28.6, 4.70), (29.3, 4.05),
                  (29.9, 2.45), (30.2, 0.85), (30.0, -0.20), (29.3, -0.75), (28.1, -0.60), (27.0, 0.30)])]
TP = dict(z=0.3, hinge=27.96, x0=0.4, lens=False,
          out=[(24.6, 0.0), (24.6, 0.99), (25.5, 5.06), (26.28, 6.0), (27.51, 6.38), (28.52, 6.0), (29.08, 4.51), (29.3, 2.75), (29.42, 0.99), (29.42, 0.0)])

WHEELS_FT = {'M': (1.08, 0.36), 'T': (0.80, 0.28)}
GEAR = dict(main=[dict(pivot=(12.7, 5.6, -2.1), axle=(12.7, 5.6, -5.5), fold='in', door=True)],
            nose=dict(pivot=(4.3, 0.0, -2.0), axle=(3.6, 0.0, -5.8), fold='aft'))
GZ = -6.6
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=5.2, n=3, col=159, tip=187)]       # Curtiss Electric 10 ft 4 in
CK = dict(kx=0.73, ky=0.85, kyg=0.66, kz=0.55, s0=7.7, z0=1.5, pilots=[0.0], ws=0.7, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_TANK, (0, -9, 0))]
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/P39/ref/P39_line.jpg',
           side=dict(o=(8, 53), ppf=9.37, box=(0, 0, 305, 120)),
           top=dict(o=(7, 278), ppf=9.37, box=(0, 118, 305, 440)))


# ------------------------------------------------------------------ paint
OD, GREY, RED, ORANGE, YEL = 106, 145, 177, 185, 187
FRAMES = (1.6, 7.7, 13.0, 17.8, 23.0)


def _side(s, z, left):
    if s < 1.0: return ORANGE
    if s < 1.6: return RED
    c = INS.us_star(s - 17.6, z - 0.15, 0.75, '1943r')
    if c is not None: return c
    t = text_at('Y', (s - 20.6) if left else (20.6 - s), z - 0.1, 1.0)
    if t == 1: return YEL
    if s > 26.0:
        t = text_at('25689', (s - 27.0) if left else (27.0 - s), z - 3.3, 0.45)
        if t == 1: return YEL
    base = GREY if z < fus_zb(s) * 0.5 else OD
    k = None
    if any(on(s, p, 0.05) for p in FRAMES): k = 'F'
    elif on(s, 28.1, 0.05) and z > 1.2: k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.0: return ORANGE
    if s < 1.6: return RED
    base = GREY if bottom else OD
    if ax < fus_w(s) + 0.15:
        return seam_col(base, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 24.0: return seam_col(base, 'L' if on(s, 27.96, 0.06) and ax > 0.45 else None)
    if ax > 15.6: return RED                                         # red wing tips
    if (x < 0) != bottom:                                            # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 11.5, chord_s(11.5, 0.45) - s, 1.5, '1943r')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(2.5, 8.6, 13.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
