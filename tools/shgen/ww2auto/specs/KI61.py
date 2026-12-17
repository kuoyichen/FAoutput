# Kawasaki Ki-61-I Hei Hien "Tony" (Kuoyi's KI61_line = Ki-61 3-view (side nose LEFT, top nose DOWN, front),
# KI61_color = Osprey profile sheet; chosen livery: 244th Sentai 1945, natural metal overall, black anti-dazzle
# panel, reddish-brown spinner, red fin and rudder with the white 244th lightning unit mark, red fuselage band behind
# the hinomaru and a thin red flash, hinomaru without white outline, yellow IFF leading edges).  Built NEW with
# ww2auto: slim pointed inline-engine nose (Ha-40 = licence DB 601), long high-aspect wing, ventral radiator bath,
# inward-retracting main gear, retractable tail wheel, 3-blade prop.
# Measured on KI61_line.jpg (580 x 528): side view nose LEFT, spinner tip (129, 70) 9.4 px/ft; top view nose DOWN,
# spinner tip (188, 403) 9.25 px/ft (span 39.4 ft = 362 px); front view 8.8 px/ft (main wheels +-7.5 ft).
# Real: length 8.94 m (29.3 ft), span 12.0 m (39.4 ft), height 3.70 m.
NAME = BASE = 'KI61'
LENGTH = 29.3
S0 = 10.0
FUS = [(0.20, 0.22, 0.22, -0.22, 2.0, 2.0),      # spinner tip
       (1.00, 0.70, 0.75, -0.75, 2.0, 2.0),
       (1.70, 0.90, 1.10, -1.05, 2.0, 2.0),      # spinner back / nose
       (4.30, 1.35, 1.95, -1.25, 2.0, 2.0),
       (7.40, 1.55, 2.45, -1.30, 2.1, 2.1),
       (10.2, 1.50, 2.75, -1.30, 2.3, 2.2),      # windshield base
       (10.6, 1.48, 2.80, -1.30, 5.0, 2.2),      # cockpit deck (F51 glass + pilot)
       (15.8, 1.35, 2.85, -1.20, 5.0, 2.2),
       (16.4, 1.30, 2.85, -1.15, 2.2, 2.2),
       (19.7, 1.08, 2.73, -1.00, 2.0, 2.0),
       (23.8, 0.75, 2.50, -0.60, 2.0, 2.0),
       (29.1, 0.10, 1.50, 0.50, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -0.85 + max(0.0, h - 1.6) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.6, 7.60, 14.90, 1.10), (4.0, 7.80, 14.40, 1.00), (7.2, 8.00, 13.90, 0.85), (11.6, 8.40, 13.05, 0.65),
         (15.9, 8.70, 12.40, 0.48), (18.0, 9.10, 12.10, 0.40), (18.7, 10.0, 11.30, 0.35)]]
AIL_X = (11.0, 17.6)
FLAP = dict(x0=1.6, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=27.4,
             out=[(23.8, 2.40), (25.4, 3.90), (27.0, 5.40), (28.1, 5.55), (29.0, 5.00), (29.35, 3.30), (29.2, 1.20),
                  (28.85, 0.40), (27.4, 0.30)])]
TP = dict(z=1.5, hinge=27.4, x0=0.3, lens=False,
          out=[(25.6, 0.0), (25.6, 0.5), (26.2, 3.5), (26.7, 5.4), (27.3, 5.9), (27.9, 5.6), (28.2, 3.0), (28.3, 0.0)])

# ventral radiator bath (Ki-61 hallmark), behind the wing root
def EXTRA(M):
    box_loft(M, [(11.8, -0.55, 0.55, -1.32, -1.05), (13.0, -0.75, 0.75, -2.20, -1.05), (17.6, -0.70, 0.70, -2.25, -0.95),
                 (19.8, -0.30, 0.30, -1.05, -0.85)])

WHEELS_FT = {'M': (0.95, 0.30), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(8.8, 6.6, -0.6), axle=(8.8, 7.0, -5.0), fold='in', door=True)],
            tail=dict(pivot=(26.3, -0.3), len=0.8))
GZ = -5.95
PROPS = [dict(s=0.6, x=0.0, z=0.0, R=4.9, n=3, col=124, tip=187)]       # 3-blade 3.0 m, reddish-brown
CK = dict(kx=0.72, ky=1.0, kyg=1.0, kz=0.55, s0=10.4, z0=2.82, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 2, 1, ST_TANK, (25, -2, 0)), ('L', 2, 1, ST_TANK, (-25, -2, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/KI61/ref/KI61_line.jpg',
           side=dict(o=(129, 70), ppf=9.4, box=(110, 0, 430, 135)),
           top=dict(o=(188, 403), ppf=9.25, es=(0, -1), ea=(1, 0), box=(0, 120, 380, 410)))


# ------------------------------------------------------------------ paint
NMF, RED, WHT, YEL, BLK, SPN = 150, 177, 144, 187, 159, 124
POLISH_BASE = NMF                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (1.7, 4.3, 7.4, 10.2, 16.4, 19.7, 23.8)


def _bolt(s, z):
    """white 244th Sentai lightning across the red fin: zig-zag band."""
    # three straight legs (s0,z0)-(s1,z1), half width 0.22
    legs = [((24.9, 2.9), (27.3, 4.6)), ((27.3, 4.6), (26.9, 3.4)), ((26.9, 3.4), (29.2, 4.6))]
    for (a0, b0), (a1, b1) in legs:
        ds, dz = a1 - a0, b1 - b0
        L2 = ds * ds + dz * dz
        t = max(0.0, min(1.0, ((s - a0) * ds + (z - b0) * dz) / L2))
        if (s - a0 - t * ds) ** 2 + (z - b0 - t * dz) ** 2 < 0.22 ** 2: return True
    return False


def _side(s, z, left):
    if s < 1.7: return SPN                                          # reddish-brown spinner
    if s > 23.6 and z > 2.2:                                        # red fin and rudder + white lightning
        return WHT if _bolt(s, z) else (seam_col(RED, 'L') if on(s, 27.4, 0.05) else RED)
    c = INS.hinomaru(s - 18.6, z - 0.9, 1.0, edge=0.1)
    if c is not None: return c
    if 20.9 < s < 21.6: return RED                                  # red fuselage band
    if 2.0 < s < 16.4 and abs(z - 0.35) < 0.10: return RED          # thin red flash along the side
    if z > 1.75 and 1.7 < s < 10.3: return BLK                      # anti-dazzle panel on the nose
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(NMF, k)


def _top(s, ax, bottom):
    if s < 1.7: return SPN
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and s < 10.3 and ax < 0.9: return BLK
        if not bottom and 20.9 < s < 21.6: return RED
        return seam_col(NMF, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 25.0:
        return seam_col(NMF, 'L' if on(s, 27.4, 0.06) and ax > 0.45 else None)
    if 3.0 < ax < 10.5 and s < chord_s(ax, 0.0) + 0.40: return YEL  # IFF strip
    c = INS.hinomaru(s - chord_s(13.5, 0.45), ax - 13.5, 1.45, edge=0.1)
    if c is not None: return c
    return seam_col(NMF, seam_wing_generic(s, ax, bottom, panels=(4.0, 11.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
