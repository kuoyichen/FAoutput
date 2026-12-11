# Aichi D3A "Val" (Kuoyi's D3A_line = D3A2 Model 22 3-view, D3A_color = D3A1 EII-214 (Zuikaku) profile:
# IJN dark green upper, ameiro under, black cowl, hinomaru, two white fuselage bands, yellow inner wing LE).
# Built NEW with ww2auto (FA has no Val): elliptical wing, fixed spatted main gear (EXTRA) + fixed tail wheel, 2 crew.
# Measured on D3A_line.jpg (all views ~6.2 px/ft): side spinner tip (123.75, 52.5) 6.18 px/ft; top view nose DOWN
# (centre x 156, spinner y 345, s = (345 - y) / 6.2); front centre x 231.2 / thrust line y 361.2.
# Shape = D3A2 (line drawing), paint = D3A1 (colour reference).  Real D3A2: length 10.23 m, span 14.37 m.
NAME = BASE = 'D3A'
LENGTH = 33.5
S0 = 9.0
FUS = [(0.10, 0.25, 0.25, -0.25, 2.0, 2.0),
       (0.60, 0.55, 0.55, -0.55, 2.0, 2.0),
       (1.20, 0.75, 0.75, -0.75, 2.0, 2.0),      # spinner base
       (1.30, 1.75, 1.60, -1.70, 2.0, 2.0),      # Kinsei cowl lip
       (1.82, 2.00, 1.85, -1.95, 2.0, 2.0),
       (4.25, 2.08, 2.02, -2.20, 2.0, 2.1),
       (6.00, 2.00, 2.05, -2.35, 2.1, 2.2),      # cowl end
       (7.00, 1.85, 2.10, -2.40, 2.2, 2.3),
       (9.10, 1.80, 2.20, -2.40, 2.3, 2.4),      # windshield base
       (9.60, 1.78, 1.90, -2.40, 5.0, 2.4),      # long canopy deck (pilot + gunner)
       (14.0, 1.70, 1.90, -2.30, 5.0, 2.4),
       (18.4, 1.40, 1.85, -1.90, 5.0, 2.3),
       (19.0, 1.35, 1.95, -1.80, 2.1, 2.2),
       (22.1, 1.15, 1.82, -1.35, 2.0, 2.1),
       (24.1, 0.95, 1.72, -1.00, 2.0, 2.0),
       (26.9, 0.70, 1.60, -0.75, 2.0, 2.0),
       (28.1, 0.62, 1.55, -0.60, 2.0, 2.0),
       (30.8, 0.40, 1.30, -0.35, 2.0, 2.0),
       (33.0, 0.15, 0.90, -0.10, 2.0, 2.0),
       (33.5, 0.05, 0.60, 0.00, 2.0, 2.0)]
K_FUS = 12


def _z(h): return -1.45 + 0.065 * (h - 1.8) if h <= 6.5 else -1.145 + 0.083 * (h - 6.5)


WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.8, 6.30, 16.0, 1.45), (5.0, 6.60, 15.6, 1.35), (9.0, 6.94, 15.3, 1.15), (13.0, 7.20, 14.8, 0.95),
         (17.1, 7.58, 14.16, 0.75), (20.0, 8.15, 13.5, 0.60), (21.3, 8.55, 13.06, 0.52), (22.8, 9.8, 12.8, 0.46),
         (23.55, 11.0, 12.4, 0.44)]]
AIL_X = (14.5, 21.3)

FINS = [dict(x=0.0, hinge=30.7,
             out=[(25.0, 1.68), (26.1, 1.75), (27.0, 2.40), (27.7, 3.24), (28.9, 5.26), (30.1, 6.27), (31.35, 6.67),
                  (32.4, 6.07), (32.97, 4.45), (33.2, 1.62), (33.4, 0.20), (31.9, 0.0), (30.7, 0.1)])]
TP = dict(z=1.2, hinge=31.3, x0=0.3, lens=False,
          out=[(27.9, 0.0), (27.95, 2.0), (28.5, 5.0), (29.3, 6.8), (30.3, 7.85), (30.9, 7.97), (31.5, 7.8),
               (32.2, 6.6), (32.5, 5.0), (32.9, 2.0), (33.0, 0.0)])

WHEELS_FT = {'M': (1.0, 0.30), 'T': (0.35, 0.13)}
GEAR = dict(tail=dict(pivot=(30.6, -0.3), len=0.9, fixed=True))     # main gear fixed: spats in EXTRA
GZ = -6.6
PROPS = [dict(s=1.2, x=0.0, z=0.0, R=5.25, n=3, col=151)]           # Sumitomo 3-blade, 3.2 m
CK = dict(kx=0.67, ky=0.9, kyg=1.34, kz=0.73, s0=9.1, z0=1.8, pilots=[0.0, 4.2], ws=0.9, snap=0.9, pz=0.1, frames=True, back=[1])
STORES = [('C', 3, 1, ST_BOMB, (0, -7, 0)), ('R', 4, 2, ST_BOMB, (27, -5, 0)), ('L', 4, 1, ST_BOMB, (-27, -5, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/D3A/ref/D3A_line.jpg',
           side=dict(o=(123.75, 52.5), ppf=6.18, box=(110, 5, 345, 100)),
           top=dict(o=(156, 345), ppf=6.2, es=(0, -1), ea=(1, 0), box=(0, 130, 310, 350)))

SPAT_X, SPAT_Z = 5.65, -4.9


def EXTRA(M):
    """fixed main gear: faired leg from the wing to the spat, tyre bottom painted under the spat"""
    for sx in (1, -1):
        x = sx * SPAT_X
        lathe_body(M, [(6.0, 0.2, 0.3, 0.1), (6.4, 0.55, 1.15, 0.0), (7.2, 0.65, 1.35, -0.05), (8.6, 0.6, 1.25, 0.0),
                       (10.0, 0.4, 0.85, 0.2), (11.25, 0.08, 0.2, 0.5)], x, SPAT_Z, K=6, nose=0.15, tail=0.1)
        box_loft(M, [(7.4, x - 0.3, x + 0.3, SPAT_Z + 1.1, _z(SPAT_X) - 0.5),
                     (8.8, x - 0.1, x + 0.1, SPAT_Z + 1.1, _z(SPAT_X) - 0.5)])


# ------------------------------------------------------------------ paint
GRN, GRN2, AME, BLK, RED, WHT, YEL = 110, 109, 146, 159, 177, 144, 187


def _base_up(s, a): return GRN2 if mottle(s, a, 4, 1.8, 0.12) else GRN      # light wear on the dark green


def _side(s, z, left):
    if s < 1.25: return 151                                         # metal spinner
    if s < 6.0: return BLK                                          # black cowling
    if z < -6.2: return BLK                                         # tyre under the spat
    c = INS.hinomaru(s - 20.9, z + 0.1, 1.0, white=0.15)
    if c is not None: return c
    if 23.8 <= s < 24.25 or 25.1 <= s < 25.55: return WHT             # two white fuselage bands
    t = text_at('EII-214', (s - 30.6) if left else (30.6 - s), z - 4.2, 0.62)
    if t == 1: return WHT
    if s > 26.0 and z > 1.4: base = _base_up(s, z)                  # fin
    elif z > -0.9 + 0.04 * max(0.0, s - 18): base = _base_up(s, z)
    else: base = AME
    k = None
    if any(on(s, p, 0.06) for p in (6.0, 9.1, 19.0, 22.2, 26.0)): k = 'F'
    elif on(s, 30.7, 0.06) and z > 0.2: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.25: return 151
    if s < 6.0 and ax < 2.2: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if 23.8 <= s < 24.25 or 25.1 <= s < 25.55: return WHT
        return AME if bottom else _base_up(s, ax)
    if s > 27.5:                                                    # tailplane
        base = AME if bottom else _base_up(s, ax)
        return seam_col(base, 'L' if on(s, 31.3, 0.07) and ax > 0.35 else None)
    c = INS.hinomaru(s - chord_s(19.0, 0.42), ax - 19.0, 1.75, white=0.0)
    if c is not None: return c
    if bottom: base = AME
    else:
        le, te, t, z = wing_sec(ax)
        base = YEL if (ax < 11.0 and s < le + 0.10 * (te - le) and abs(ax - SPAT_X) > 0.9) else _base_up(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(6.5, 11.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=29.0)
