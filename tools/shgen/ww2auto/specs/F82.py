# North American F-82 Twin Mustang (Kuoyi 2026-12-18 "韓戰有雙野馬 F-82 依據此前經驗製作 要有 flap 鋁原色").
# Refs: F82_line = NAA 3-view 123-00-339D (inch dimensions: STA 0 = 8.965" aft of the spinner tip, fuselages 172" apart,
# span 614.76", main track 200.75", tailplane chord 58.5", centre chord 116.967", 50 deg flaps, 6 deg outer dihedral),
# F82_color = "FQ-678" bare metal profile (red spinners, black anti-glare, orange fin caps, 1947 star-and-bar).
# Built NEW with ww2auto + the twin-fuselage support added for it (FUS_X): two Mustang fuselages, the wing runs through
# both (flat centre section, 6 deg outer panels), centre + outer flaps (FLAP bays), one centre tailplane between the
# fins, two cockpits (F51 canopy, pilot left / radar operator right), counter-rotating 4-blade props, two tail wheels.
# Measured on F82_line.png: side view spinner tip x 395 / thrust line y 322, 30.24 px/ft along s, 30.6 px/ft up;
# top view rotated 0.74 deg level, 30.24 px/ft along s but 32.23 px/ft across (the scan is stretched across) ->
# F82_lineR.png = side as drawn + top view rotated and rescaled across to 30.24 px/ft (nose centre 929.8, 1840).
# Real (F-82G, 1947 Pilot's Handbook via Wikipedia): length 39 ft 5 in, span 51 ft 3 in, height 11 ft 10 in.
NAME = BASE = 'F82'
LENGTH = 39.4
S0 = 12.0
SIGNED_TB = True                  # USAF 1947 star-and-bar upper LEFT / lower RIGHT wing
FUS_X = 22 / 3.048                # fuselage centres +-22 units (172" / 2 = 86" = 21.8 units)
FUS = [(0.10, 0.20, 0.20, -0.20, 2.0, 2.0),      # pointed spinner
       (1.95, 1.02, 1.10, -1.12, 2.0, 2.0),      # spinner base
       (2.40, 1.10, 1.30, -1.40, 2.0, 2.0),      # cowl front
       (4.10, 1.30, 1.58, -2.00, 2.1, 2.1),
       (6.50, 1.42, 1.85, -2.45, 2.2, 2.2),
       (11.5, 1.47, 2.38, -2.83, 2.4, 2.5),      # windshield base
       (12.0, 1.47, 2.40, -2.85, 5.0, 2.6),      # cockpit deck (F51 glass + crew)
       (13.6, 1.45, 2.40, -3.30, 5.0, 2.8),      # radiator scoop lip
       (19.0, 1.38, 2.38, -3.80, 5.0, 2.7),
       (19.6, 1.36, 2.33, -3.55, 2.2, 2.6),      # behind the canopy
       (26.0, 1.12, 1.98, -2.45, 2.1, 2.2),      # scoop exit
       (30.0, 1.00, 1.80, -1.85, 2.0, 2.1),
       (38.6, 0.30, 1.00, -0.35, 2.0, 2.0),
       (39.4, 0.08, 0.70, 0.10, 2.0, 2.0)]
K_FUS = 8
# CODE room (two fuselages, two cockpits, 20 parts): the C4-range rerun may move up to 14 parts in front of the tree,
# tank + bomb meshes only, a light lathe 1,000 lb bomb (AN-M65: 1.75 m x 0.48 m), the left prop reuses the right
# prop's blades (handed rotation kept), CODE grown to the 64 KB file limit
PARTS_FIRST_MAX = 14
STORE_KINDS = (ST_TANK, ST_BOMB)
BOMB_LATHE = (17.5, 2.4)
TANK_SIDES = 6
TANK_PROF = [(11, 0), (7, 2.5), (-5, 2.8), (-13, 0)]
GROW = 0xA800

DH = np.tan(np.radians(6.0))                     # flat centre section, 6 deg outer panels (front view)
X_IN, X_OUT = FUS_X - 1.47, FUS_X + 1.47         # wing stations on the fuselage walls (the wing runs through)
def _z(x): return -1.85 + max(0.0, x - X_OUT) * DH
def _le(x): return 10.6 + (x - X_OUT) * (11.9 - 10.6) / (24.3 - X_OUT)
def _te(x): return 20.7 + (x - X_OUT) * (17.6 - 20.7) / (24.3 - X_OUT)
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(0.0, 10.7, 20.6, 1.45), (X_IN, 10.7, 20.6, 1.45), (X_OUT, 10.6, 20.7, 1.45),
         (13.3, _le(13.3), _te(13.3), 1.20), (17.6, _le(17.6), _te(17.6), 0.95), (24.0, _le(24.0), _te(24.0), 0.60),
         (24.6, 12.20, 17.40, 0.50), (25.15, 12.75, 17.00, 0.45), (25.5, 13.45, 16.55, 0.42), (25.62, 14.2, 15.95, 0.40)]]
AIL_X = (17.6, 24.0)
FLAP = dict(bays=[(0.0, X_IN), (X_OUT, None)], deg=50)   # drawing: 50 deg flaps; centre flap between the fuselages
ROOT_COLLAR = False               # the wing runs through both fuselages
WING_BELLY = False

_FIN = [(26.0, 1.75), (30.0, 2.25), (33.6, 2.85), (34.4, 3.05), (35.0, 3.7), (35.8, 5.0), (36.6, 6.4), (37.2, 7.25),
        (37.6, 7.5), (38.9, 7.5), (39.35, 7.15), (39.55, 6.0), (39.6, 3.0), (39.5, 1.4), (39.2, 0.7), (38.0, 0.75),
        (34.0, 1.35), (30.0, 1.6)]
FINS = [dict(x=FUS_X, hinge=38.7, out=_FIN), dict(x=-FUS_X, hinge=38.7, out=_FIN)]
TP = dict(z=2.5, hinge=37.6, x0=0.0, lens=False,         # one centre tailplane between the fins (no outer stabs)
          out=[(34.15, 0.0), (34.15, FUS_X), (39.3, FUS_X), (39.3, 0.0)])

WHEELS_FT = {'M': (1.12, 0.34), 'T': (0.48, 0.18)}
GEAR = dict(main=[dict(pivot=(13.2, 8.36, -2.4), axle=(12.6, 8.36, -5.52), fold='in', shift=2, door=False)],   # track 200.75"
            tail=dict(pivot=(35.2, -0.95), len=1.35))
GZ = -6.64                        # 79.625" from the thrust line to the ground
PROPS = [dict(s=2.0, x=FUS_X, z=0.0, R=5.46, n=4, col=159, tip=187),
         dict(s=2.0, x=-FUS_X, z=0.0, R=5.46, n=4, col=159, tip=187, ccw=True, blades_of=0)]   # Aeroproducts 10 ft 11 in, handed
CK = dict(kx=0.73, ky=1.09, kz=0.645, s0=11.6, z0=2.30, pilots=[0.0], ws=0.65, snap=0.9, pz=0.25)
STORES = [('R', 3, 2, ST_TANK, (33, -8, 0)), ('L', 3, 1, ST_TANK, (-33, -8, 0)),
          ('R2', 4, 2, ST_BOMB, (44, -7, -3)), ('L2', 4, 1, ST_BOMB, (-44, -7, -3))]

OVL = dict(img='/mnt/project-files/korea/F82/ref/F82_lineR.png',
           side=dict(o=(395, 322), ppf=30.24, ppa=30.6, box=(300, 40, 1660, 470)),
           top=dict(o=(929.8, 1840), ppf=30.24, es=(0, -1), ea=(1, 0), box=(60, 600, 1820, 1897)))


# ------------------------------------------------------------------ paint (F82_color: bare metal "FQ-678")
SILVER, SILV2, BLK, RED, ORANGE = 146, 147, 159, 178, 185
POLISH_BASE = SILVER              # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (2.4, 9.2, 19.6, 26.0, 33.5)


def _fin_cap(s, z): return z > 5.9 and s > 35.3


def _side(s, z, left):
    if s < 1.95: return RED                                          # red spinners
    fin = s > 34.2 and z > fus_zt(min(s, 39.3)) + 0.25
    if fin:
        if _fin_cap(s, z): return ORANGE if not on(s, 38.7, 0.05) else darker(ORANGE, 1)
        return seam_col(SILVER, 'L' if on(s, 38.7, 0.06) else None)
    zt = fus_zt(s) if 0 < s < LENGTH else 0
    if 2.4 < s < 11.6 and z > zt - 0.42: return BLK                  # anti-glare on the nose top
    if 11.6 <= s < 20.2 and 1.35 < z < 2.6: return BLK               # ... and along the canopy sills
    c = INS.us_star(s - 26.8, z + 0.3, 0.86, '1947')
    if c is not None: return c
    if text_at('FQ-678', (s - 31.8) if left else (31.8 - s), z + 0.35, 1.25) == 1: return BLK
    if 3.3 < s < 7.6 and -0.15 < z < 0.35:                           # 6 exhaust stacks each side
        k = (s - 3.3) / (4.3 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    k = None
    if any(on(s, p, 0.06) for p in FRAMES): k = 'L'
    elif s < 9.2 and (on(z, 0.62, 0.05) or on(z, -0.75, 0.05)): k = 'F'
    elif 12 < s < 34 and on(z, -0.2, 0.05): k = 'F'
    return seam_col(SILVER, k)


def _top(s, x, bottom):
    ax = abs(x); af = fdx(x)
    if s < 1.95 and af < 1.2: return RED
    on_fus = af < fus_w(s) + 0.15
    if on_fus:
        if not bottom and 2.4 < s < 11.6: return BLK
        k = 'F' if any(on(s, p, 0.06) for p in FRAMES) else None
        return seam_col(SILVER, k)
    if s > 33.8:                                                     # centre tailplane: bare metal, elevator hinge
        return seam_col(SILVER, 'L' if on(s, 37.6, 0.07) else None)
    if (x < 0) != bottom and ax > 12:                                # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 20.0, chord_s(20.0, 0.45) - s, 1.75, '1947')
        if c is not None: return c
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(X_OUT + 2.0, 13.3)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
