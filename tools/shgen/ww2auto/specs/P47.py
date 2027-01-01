# Republic P-47D-25 Thunderbolt (Kuoyi's P47_line = P-47D bubble-top 3-view with metre scale, P47_color = photo of a
# natural-metal P-47D: black / white chequered cowl, black / white fuselage invasion stripes behind the star, black
# "X" + "MY" codes, serial 226671 and a black band on the fin).  Built NEW with ww2auto: big oval R-2800 cowl with the
# deep chin, bubble canopy, elliptical wing, 4-blade Curtiss Electric paddle prop, wide track gear folding in,
# centre tank + 2 wing bombs.
# Measured on P47_line.png (236 x 360, small): side nose LEFT, hub (10, 47) 5.32 px/ft (length 36.1 ft); top view nose
# LEFT, hub (10, 243) 5.4 px/ft (span 40.75 ft); front view for the dihedral.
# Real: length 36 ft 1 in (11.0 m), span 40 ft 9 in (12.42 m), height 14 ft 8 in.
NAME = BASE = 'P47'
LENGTH = 36.2
S0 = 11.5
FUS = [(0.20, 0.40, 0.40, -0.40, 2.0, 2.0),      # prop hub
       (1.10, 1.75, 2.07, -2.40, 2.0, 2.0),      # cowl lip
       (2.80, 1.90, 2.45, -3.60, 2.0, 2.3),
       (5.60, 2.20, 2.70, -3.95, 2.1, 2.4),
       (9.40, 2.35, 3.00, -3.95, 2.2, 2.4),
       (11.8, 2.35, 3.00, -3.85, 2.3, 2.4),      # windshield base
       (12.3, 2.30, 2.90, -3.80, 5.0, 2.4),      # cockpit deck (bubble)
       (18.6, 2.10, 2.90, -3.00, 5.0, 2.3),
       (19.2, 2.00, 3.10, -2.90, 2.2, 2.3),
       (21.6, 1.80, 2.80, -2.80, 2.1, 2.2),
       (25.0, 1.40, 2.55, -2.20, 2.0, 2.1),
       (29.1, 0.95, 2.25, -1.60, 2.0, 2.0),
       (33.0, 0.60, 1.60, -0.90, 2.0, 2.0),
       (36.2, 0.15, 0.90, -0.40, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(4.5))
def _z(h): return -1.4 + (h - 1.7) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.7, 7.40, 16.70, 1.40), (10.6, 7.40, 16.10, 1.05), (14.3, 8.00, 15.20, 0.85), (18.0, 8.90, 13.90, 0.65),
         (19.4, 10.0, 12.80, 0.52), (20.2, 11.2, 11.90, 0.45)]]
AIL_X = (10.6, 18.8)

FINS = [dict(x=0.0, hinge=33.8,
             out=[(29.1, 2.25), (30.1, 3.2), (31.6, 6.0), (32.9, 7.3), (34.4, 7.3), (35.7, 5.1), (36.3, 2.25),
                  (35.7, 0.4), (33.8, -0.56), (32.0, 0.5)])]
TP = dict(z=0.4, hinge=33.7, x0=0.4, lens=False,
          out=[(30.0, 0.0), (30.0, 1.0), (31.0, 4.5), (32.0, 7.0), (33.0, 8.5), (34.3, 8.9), (35.5, 8.2), (36.1, 6.0),
               (36.3, 2.5), (36.3, 0.0)])

WHEELS_FT = {'M': (1.45, 0.45), 'T': (0.55, 0.20)}
GEAR = dict(main=[dict(pivot=(8.6, 7.7, -2.3), axle=(7.9, 7.7, -6.8), fold='in', door=True)],
            tail=dict(pivot=(29.7, -0.6), len=1.3))
GZ = -8.25
PROPS = [dict(s=0.9, x=0.0, z=0.0, R=6.5, n=4, col=159, tip=187)]       # Curtiss Electric 13 ft paddle blades
CK = dict(kx=1.0, ky=0.97, kyg=0.97, kz=0.52, s0=11.8, z0=2.9, pilots=[0.0], ws=1.0, snap=0.9, pz=0.0, fcol=None)   # Kuoyi: F51 blue frames suit the P-47
STORES = [('C', 3, 1, ST_TANK, (0, -12, 0)), ('R', 4, 2, ST_BOMB, (22, -9, 0)), ('L', 4, 1, ST_BOMB, (-22, -9, 0)), ('R2', 4, 2, ST_POD, (32, -8, 0)), ('L2', 4, 1, ST_POD, (-32, -8, 0))]
ROCKETS = dict(n=5, dx=4, L=17, r=1.0, col=151, sides=3, post=False)   # Kuoyi 2026-12-14: 5-inch HVAR on zero-length stubs (10 total), one by one (other planes: rocket pods)
# Kuoyi 2026-12-14: 5-inch HVAR on zero-length stubs (10 total), 1.73 m, one by one (not a pod)
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/P47/ref/P47_line.png',
           side=dict(o=(10, 47), ppf=5.32, box=(0, 0, 236, 90)),
           top=dict(o=(10, 243), ppf=5.4, box=(0, 140, 236, 360)))


# ------------------------------------------------------------------ paint
SILV, BLK, WHT, OD = 146, 158, 144, 106
POLISH_BASE = SILV                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (4.6, 11.8, 19.2, 29.1)


def _check(s, a):
    return BLK if (int(np.floor(s / 0.55)) + int(np.floor((a + 10.0) / 0.55))) % 2 else WHT


def _side(s, z, left):
    if s < 1.1: return 147
    if s < 4.6: return _check(s, z)                                  # chequered cowl
    if s > 31.0 and 5.0 < z < 5.7: return BLK                        # fin band
    if s > 31.0:
        t = text_at('226671', (s - 33.4) if left else (33.4 - s), z - 4.3, 0.55, edge=0)
        if t == 1: return BLK
    c = INS.us_star(s - 24.5, z - 0.1, 1.3, '1943')
    if c is not None: return c
    t = text_at('X', (s - 28.4) if left else (28.4 - s), z - 0.1, 1.5, edge=0)
    if t == 1: return BLK
    t = text_at('MY', (s - 20.6) if left else (20.6 - s), z - 0.1, 1.5, edge=0)
    if t == 1: return BLK
    if 22.0 < s < 27.0: return WHT if int((s - 22.0) / 1.0) % 2 == 0 else BLK      # invasion stripes
    if s < 11.8 and z > 2.3: return OD                               # anti-glare panel
    k = 'F' if any(on(s, p, 0.06) for p in FRAMES) else None
    if on(s, 33.8, 0.06) and z > 2.3: k = 'L'
    return seam_col(SILV, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 1.1: return 147
    if s < 4.6 and ax < fus_w(s) + 0.2: return _check(s, x)
    if ax < fus_w(s) + 0.15:
        if 22.0 < s < 27.0: return WHT if int((s - 22.0) / 1.0) % 2 == 0 else BLK
        if not bottom and s < 11.8: return OD
        return seam_col(SILV, 'F' if any(on(s, p, 0.06) for p in FRAMES) else None)
    if s > 28.0: return seam_col(SILV, 'L' if on(s, 33.7, 0.07) and ax > 0.5 else None)
    if (x < 0) != bottom:
        c = INS.us_star(ax - 15.0, chord_s(15.0, 0.45) - s, 2.0, '1943')
        if c is not None: return c
    return seam_col(SILV, seam_wing_generic(s, ax, bottom, panels=(5.5, 10.6)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
