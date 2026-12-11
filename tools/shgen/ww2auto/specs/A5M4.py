# Mitsubishi A5M4 "Claude" (Kuoyi's A5M4_line = A5M4 3-view, A5M4_color = A5M2b profile of the 12th Kokutai, China
# 1938: light grey overall, black cowl, red tail with white "3-154", hinomaru, two thin red fuselage lines).  Built NEW
# with ww2auto: Kotobuki drum cowl, slim fuselage, elliptical low wing, fixed spatted main gear (EXTRA) + fixed tail
# skid wheel, 2-blade prop; open cockpit with the F51 windscreen only (Kuoyi 2026-12-11: A5M4 has no hood).
# Measured on A5M4_line.png (250 x 328, small): side nose LEFT, hub (8, 43) 6.37 px/ft (length 24.8 ft); top view nose
# LEFT, hub (8, 206) 6.37 px/ft (span 36.1 ft).
# Real: length 7.565 m (24.8 ft), span 11.0 m (36.1 ft), height 3.2 m.
NAME = BASE = 'A5M4'
LENGTH = 24.8
S0 = 7.0
FUS = [(0.20, 0.30, 0.30, -0.30, 2.0, 2.0),      # prop hub
       (0.80, 1.70, 1.90, -1.90, 2.0, 2.0),      # Kotobuki cowl lip
       (1.50, 1.95, 2.15, -2.15, 2.0, 2.0),
       (3.00, 1.95, 2.20, -2.20, 2.0, 2.0),
       (4.50, 1.75, 1.90, -1.80, 2.1, 2.1),
       (5.50, 1.65, 1.75, -1.60, 2.2, 2.2),      # windshield base
       (6.00, 1.62, 1.70, -1.55, 5.0, 2.2),      # cockpit deck
       (9.80, 1.30, 1.70, -1.40, 5.0, 2.1),
       (10.3, 1.25, 2.40, -1.35, 2.2, 2.1),      # headrest fairing
       (14.4, 0.95, 2.00, -1.10, 2.1, 2.0),
       (18.4, 0.63, 1.60, -0.80, 2.0, 2.0),
       (21.5, 0.42, 1.20, -0.60, 2.0, 2.0),
       (24.8, 0.08, 0.70, -0.20, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(5.0))
def _z(h): return -1.0 + (h - 1.6) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.6, 3.80, 11.0, 1.10), (7.2, 3.80, 10.0, 0.90), (11.9, 3.90, 9.40, 0.75), (15.9, 4.70, 8.20, 0.58),
         (17.6, 5.60, 7.40, 0.48), (18.1, 6.20, 6.70, 0.44)]]
AIL_X = (7.2, 16.6)

FINS = [dict(x=0.0, hinge=22.6,
             out=[(19.9, 2.0), (21.0, 3.0), (22.0, 3.9), (22.6, 4.7), (23.9, 4.4), (24.6, 3.2), (24.8, 2.0),
                  (24.8, 0.5), (23.9, -0.8), (22.6, -0.6), (21.5, 0.6)])]
TP = dict(z=0.0, hinge=22.3, x0=0.3, lens=False,
          out=[(20.6, 0.0), (20.6, 1.0), (20.8, 3.0), (21.3, 4.6), (21.9, 5.3), (22.6, 5.1), (23.2, 4.0), (23.5, 2.0),
               (23.5, 0.0)])

WHEELS_FT = {'M': (0.90, 0.28), 'T': (0.30, 0.10)}
GEAR = dict(tail=dict(pivot=(23.3, -0.5), len=0.7, fixed=True))   # main gear fixed: spats in EXTRA
GZ = -5.5
PROPS = [dict(s=0.6, x=0.0, z=0.0, R=4.7, n=2, col=151)]            # 2-blade fixed pitch, 2.9 m
CK = dict(kx=0.75, ky=0.62, kyg=0.62, kz=0.52, s0=5.5, z0=1.7, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0, open=True)   # A5M4 = open cockpit + windscreen
STORES = [('C', 3, 1, ST_TANK, (0, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/A5M4/ref/A5M4_line.png',
           side=dict(o=(8, 43), ppf=6.37, box=(0, 0, 180, 80)),
           top=dict(o=(8, 206), ppf=6.37, box=(0, 80, 180, 328)))

SPAT_X, SPAT_Z = 4.7, -4.6


def EXTRA(M):
    """fixed main gear: spat + faired leg up to the wing"""
    for sx in (1, -1):
        x = sx * SPAT_X
        lathe_body(M, [(2.7, 0.2, 0.3, 0.1), (3.1, 0.5, 1.0, 0.0), (3.9, 0.58, 1.15, -0.05), (5.2, 0.55, 1.1, 0.0),
                       (6.6, 0.38, 0.75, 0.2), (8.0, 0.08, 0.2, 0.5)], x, SPAT_Z, K=6, nose=0.15, tail=0.1)
        box_loft(M, [(4.0, x - 0.25, x + 0.25, SPAT_Z + 0.9, _z(SPAT_X) - 0.4),
                     (5.2, x - 0.1, x + 0.1, SPAT_Z + 0.9, _z(SPAT_X) - 0.4)])


# ------------------------------------------------------------------ paint
GREY, BLK, RED, WHT = 146, 159, 177, 144
FRAMES = (3.0, 5.5, 10.3, 14.4)


def _red_tail(s, z): return s > 21.0 - 0.3 * z


def _side(s, z, left):
    if z < SPAT_Z - 0.45 and 3.0 < s < 6.0: return BLK              # tyre bottom under the fixed spat
    if z < -2.6: return seam_col(GREY, None)                          # spat / leg (not the cowl)
    if s < 3.0: return BLK if s > 0.7 else 151
    if _red_tail(s, z):
        t = text_at('3', (s - 22.8) if left else (22.8 - s), z - 3.7, 0.7, edge=0)
        if t == 1: return WHT
        t = text_at('154', (s - 22.9) if left else (22.9 - s), z - 2.4, 1.0, edge=0)
        if t == 1: return WHT
        return RED
    c = INS.hinomaru(s - 13.0, z - 0.3, 1.0)
    if c is not None: return c
    if on(s, 16.8, 0.05) or on(s, 17.3, 0.05): return RED
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(GREY, k)


def _top(s, ax, bottom):
    if bottom and abs(ax - SPAT_X) < 0.3 and 3.2 < s < 5.6: return BLK   # tyre seen from below
    if s < 3.0 and ax > 2.4: return GREY                                    # spat nose, not the cowl
    if s < 3.0: return BLK if s > 0.7 else 151
    if ax < fus_w(s) + 0.15:
        return RED if s > 21.0 else seam_col(GREY, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 19.5: return seam_col(GREY, 'L' if on(s, 22.3, 0.05) and ax > 0.4 else None)
    c = INS.hinomaru(s - chord_s(12.0, 0.45), ax - 12.0, 1.7)
    if c is not None: return c
    return seam_col(GREY, seam_wing_generic(s, ax, bottom, panels=(4.7, 7.2)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=21.5)
