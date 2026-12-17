# Douglas TBD-1 Devastator (Kuoyi 2026-12-17: TBD_color = Trumpeter 1/32 TBD-1 painting guide, early 1942: blue-grey
# upper, light grey under, star with red centre on both upper and both lower wings and the fuselage, red/white striped
# rudder, black wing-root walkways; TBD_line = small 3-view).  Built NEW with ww2auto: R-1830 cowl, very long
# greenhouse (pilot, bombardier, rear gunner facing aft), low wing with straight LE and rounded tips, outer panels
# FOLD UP when parked (hinge just outboard of the gear), semi-retracting main gear (aft), tail wheel, Hamilton prop,
# Mk 13 torpedo under the fuselage.
# Measured on TBD_color.png (374 x 534): lower side view nose LEFT, spinner tip (18, 462) 6.14 px/ft (length 35 ft);
# top view nose LEFT, spinner (18, 207), span 300 px -> 6.0 px/ft across, 6.1 along; tailplane from TBD_line top view.
# Real: length 35 ft 0 in (10.67 m), span 50 ft 0 in (15.24 m), height 15 ft 1 in, folded span 25 ft 8 in.
NAME = BASE = 'TBD'
LENGTH = 35.0
S0 = 12.0
FUS = [(0.30, 0.40, 0.40, -0.40, 2.0, 2.0),      # spinner tip
       (0.90, 0.90, 0.90, -0.90, 2.0, 2.0),
       (1.00, 2.05, 2.05, -2.25, 2.0, 2.0),      # R-1830 cowl lip
       (3.60, 2.25, 2.45, -2.75, 2.0, 2.1),
       (6.00, 2.20, 2.60, -2.90, 2.2, 2.3),      # windshield base
       (6.50, 2.20, 2.60, -2.90, 5.0, 2.3),      # cockpit deck (long greenhouse, 3 crew)
       (19.0, 1.90, 2.50, -2.20, 5.0, 2.2),
       (19.5, 1.85, 2.45, -1.90, 2.2, 2.2),
       (24.0, 1.35, 2.30, -1.00, 2.1, 2.1),
       (28.5, 0.85, 2.15, -0.25, 2.0, 2.0),
       (34.8, 0.20, 1.30, 0.50, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(4.0))
def _z(h): return -1.9 + (h - 2.2) * DH
HINGE = 12.4                                      # wing fold hinge |x| (folded span 25 ft 8 in)
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.2, 8.20, 21.00, 1.75), (4.0, 8.25, 19.70, 1.62), (6.5, 8.30, 18.80, 1.50), (HINGE, 8.45, 16.80, 1.20), (17.8, 8.90, 14.75, 0.85),
         (21.2, 9.20, 13.80, 0.65), (23.7, 10.20, 12.90, 0.50), (24.8, 11.00, 12.10, 0.40)]]
AIL_X = (0.0, 0.0)                                # ailerons on the folding panel: painted, not moving
FLAP = dict(x0=2.2, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents
AIL_P = (15.0, 23.4)                              # painted aileron span

FINS = [dict(x=0.0, hinge=32.6,
             out=[(26.7, 2.4), (28.8, 4.4), (30.5, 6.0), (31.6, 7.0), (32.9, 7.3), (34.2, 6.7), (35.0, 4.4),
                  (34.9, 1.1), (34.6, 0.2), (33.0, 0.4), (30.0, 1.8)])]
TP = dict(z=0.8, hinge=31.8, x0=0.4, lens=False,
          out=[(26.5, 0.0), (26.5, 1.8), (28.0, 4.5), (29.0, 6.5), (30.2, 8.2), (31.5, 8.75), (32.8, 8.4),
               (33.6, 6.5), (34.0, 2.0), (34.0, 0.0)])

# Kuoyi: carrier torpedo bomber with folding wings -> outer panels fold up (nearly vertical) when parked
FOLD = dict(x=HINGE, roll=95.0)

WHEELS_FT = {'M': (1.20, 0.40), 'T': (0.45, 0.18)}
GEAR = dict(main=[dict(pivot=(7.5, 4.8, -2.4), axle=(9.0, 5.0, -5.9), fold='aft', door=False)],
            tail=dict(pivot=(30.8, -0.6), len=1.2, fixed=True))
GZ = -7.1
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=5.25, n=3, col=159, tip=187)]       # Hamilton Standard 10 ft 6 in
CK = dict(kx=0.9, ky=0.95, kyg=2.05, kz=0.7, s0=6.0, z0=2.6, pilots=[0.0, 5.0, 10.0], ws=0.95, snap=0.9, pz=0.15,
          frames=True, back=[2])
STORES = [('C', 3, 1, ST_BOMB, (0, -9, 0)), ('R', 4, 2, ST_BOMB, (20, -6, 0)), ('L', 4, 1, ST_BOMB, (-20, -6, 0))]
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/TBD/ref/TBD_color.png',
           side=dict(o=(18, 462), ppf=6.14, box=(10, 410, 240, 500)),
           top=dict(o=(18, 207), ppf=6.1, ppa=6.0, es=(1, 0), ea=(0, -1), box=(0, 55, 190, 380)))


# ------------------------------------------------------------------ paint
BLUE, GREY, BLK, WHT, RED = 140, 147, 159, 144, 177
FRAMES = (1.0, 3.6, 6.0, 19.5, 24.0, 28.5)


def _rudder(s, z):
    """early-1942 rudder: 13 horizontal stripes, 7 red / 6 white, red top and bottom"""
    if s < 32.6 or z < 0.2: return None
    i = int((7.35 - z) / (7.15 / 13))
    return RED if i % 2 == 0 else WHT


def _side(s, z, left):
    if s < 1.0: return 157
    r = _rudder(s, z)
    if r is not None: return seam_col(r, 'L' if on(s, 32.6, 0.06) else None)
    c = INS.us_star(s - 21.3, z - 0.5, 1.6, '1941')
    if c is not None: return c
    base = GREY if z < -1.9 + 0.07 * s else BLUE
    k = 'F' if any(on(s, p, 0.06) for p in FRAMES) else None
    if on(s, 32.6, 0.06) and z > 0.2: k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.0: return 157
    base = GREY if bottom else BLUE
    if ax < fus_w(s) + 0.15: return seam_col(base, 'F' if any(on(s, p, 0.06) for p in FRAMES) else None)
    if s > 26.0: return seam_col(base, 'L' if on(s, 31.8, 0.07) and ax > 0.5 else None)
    if not bottom and abs(ax - (2.6 + (s - 8.2) / 12.0 * 2.0)) < 0.6 and ax > 2.3: return BLK   # walkways
    c = INS.us_star(ax - 18.5, chord_s(18.5, 0.45) - s, 2.4, '1941')  # stars on both wings, top and bottom
    if c is not None: return c
    le, te, t, z = wing_sec(ax)
    if AIL_P[0] < ax < AIL_P[1] and on(s, chord_s(ax, 0.75), 0.07): return seam_col(base, 'L')
    if s > chord_s(ax, 0.75) and any(on(ax, p, 0.11) for p in AIL_P): return seam_col(base, 'L')
    if on(ax, HINGE, 0.11): return seam_col(base, 'L')
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(6.5,)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')


# carrier arrestor hook (drawn while lowered)
HOOK = dict(s=31.0)
