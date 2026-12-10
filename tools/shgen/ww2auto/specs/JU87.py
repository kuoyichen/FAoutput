# Junkers Ju 87 B-2 "Stuka" (Kuoyi's JU87_line = Ju 87 B 3-view, JU87_color = side profile: RLM 70/71 upper,
# RLM 65 under, yellow fuselage band, white-edged Balkenkreuz).  Built NEW with ww2auto (no FA Stuka shape):
# inverted gull wing (WING z column), fixed spatted main gear (EXTRA, body faces) and fixed tail wheel.
# Measured on JU87_line.png: side spinner tip (191.9, 301.6) 7.90 px/ft; top nose (7.8, 189.7) 8.09 px/ft;
# front centre x 337.8 / thrust line y 58.9 for the gull (root z -1.5, kink at 5.2 ft z -1.95, tip z +0.85).
# Real: length 11.0 m (36.1 ft), span 13.8 m (45.3 ft), tailplane span ~4.9 m.
# Fin swastika of the colour reference is left out (no swastika in any of our builds; Balkenkreuze kept).
NAME = BASE = 'JU87'
LENGTH = 36.1
S0 = 12.5
FUS = [(0.10, 0.25, 0.25, -0.25, 2.0, 2.0),
       (0.87, 0.70, 0.76, -0.66, 2.0, 2.0),
       (2.25, 1.40, 1.15, -1.20, 2.0, 2.0),      # cowl front (spinner base)
       (3.6, 1.55, 1.35, -2.30, 2.1, 2.3),       # chin radiator
       (4.9, 1.62, 1.50, -2.50, 2.2, 2.6),
       (6.8, 1.66, 1.70, -2.50, 2.2, 2.6),
       (9.5, 1.62, 2.10, -2.35, 2.3, 2.4),
       (11.15, 1.52, 2.20, -2.30, 2.4, 2.4),     # windshield base
       (11.7, 1.48, 2.00, -2.30, 5.0, 2.4),      # long greenhouse deck (pilot + gunner)
       (16.4, 1.35, 1.90, -2.40, 5.0, 2.4),
       (19.5, 1.18, 1.80, -2.20, 5.0, 2.3),
       (20.2, 1.12, 1.68, -2.05, 2.1, 2.2),
       (22.2, 1.00, 1.67, -1.83, 2.0, 2.1),
       (24.1, 0.93, 1.72, -1.60, 2.0, 2.0),
       (26.2, 0.78, 1.80, -1.40, 2.0, 2.0),
       (28.0, 0.62, 1.85, -1.15, 2.0, 2.0),
       (30.2, 0.50, 1.85, -0.85, 2.0, 2.0),
       (32.0, 0.39, 1.80, -0.60, 2.0, 2.0),
       (34.1, 0.22, 1.60, -0.33, 2.0, 2.0),
       (35.8, 0.06, 1.20, -0.12, 2.0, 2.0)]
K_FUS = 14


def _z(h):                                     # inverted gull: anhedral to the gear kink, then ~9 deg dihedral
    return -1.5 - 0.45 * (h - 1.6) / 3.6 if h <= 5.2 else -1.95 + (h - 5.2) * 0.161


def _te(h): return 20.1 + (2.06 - h) * 0.3063        # + Junkers double-wing flap / aileron


WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.6, 10.96, _te(1.6), 1.45), (3.5, 10.96, _te(3.5), 1.35), (5.2, 10.96, _te(5.2), 1.25),
         (8.0, 10.96, _te(8.0), 1.05), (12.0, 10.96, _te(12.0), 0.85), (16.0, 10.96, _te(16.0), 0.62),
         (20.0, 10.96, _te(20.0), 0.48), (21.8, 11.0, 14.0, 0.46), (22.6, 11.4, 13.7, 0.44)]]
AIL_X = (12.5, 21.0)

FINS = [dict(x=0.0, hinge=34.1,
             out=[(22.0, 1.60), (24.0, 1.72), (26.2, 1.86), (28.0, 2.30), (29.35, 2.86), (30.5, 3.60), (31.3, 4.24),
                  (32.1, 5.82), (32.5, 6.00), (33.5, 6.05), (35.3, 5.82), (35.9, 5.03), (36.1, 3.90), (36.1, 1.50),
                  (35.8, 0.10), (35.0, -0.10), (34.1, 0.0)])]
TP = dict(z=1.54, hinge=32.6, x0=0.3, lens=False,
          out=[(30.2, 0.0), (30.2, 7.6), (30.4, 8.1), (30.8, 8.25), (33.3, 8.25), (33.65, 7.9), (33.65, 0.0)])

WHEELS_FT = {'M': (1.38, 0.40), 'T': (0.42, 0.16)}
GEAR = dict(tail=dict(pivot=(33.0, -0.45), len=1.25, fixed=True))    # main gear fixed: spats in EXTRA
GZ = -7.6
PROPS = [dict(s=1.6, x=0.0, z=0.0, R=5.58, n=3, col=110)]          # Junkers VS 5, 3.4 m
CK = dict(kx=0.67, ky=0.85, kyg=1.2, kz=1.02, s0=11.15, z0=1.75, pilots=[0.0, 3.6], ws=0.75, snap=0.9, pz=0.1)
STORES = [('C', 3, 1, ST_BOMB, (0, -7, 0)), ('R', 4, 2, ST_BOMB, (26, -6, 0)), ('L', 4, 1, ST_BOMB, (-26, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/JU87/ref/JU87_line.png',
           side=dict(o=(191.9, 301.6), ppf=7.90, box=(180, 235, 500, 375)),
           top=dict(o=(7.8, 189.7), ppf=8.09, box=(0, 0, 320, 378)))

SPAT_X, SPAT_Z = 5.25, -5.9


def EXTRA(M):
    """fixed main gear: faired leg from the gull kink to a streamlined spat, wheel bottom out of the spat"""
    for sx in (1, -1):
        x = sx * SPAT_X
        lathe_body(M, [(7.8, 0.15, 0.25, 0.25), (8.3, 0.55, 1.1, -0.1), (9.3, 0.75, 1.5, -0.05), (10.4, 0.72, 1.45, 0.05),
                       (11.6, 0.45, 0.85, 0.55), (12.6, 0.08, 0.20, 1.45)], x, SPAT_Z, K=6, nose=0.15, tail=0.1)
        box_loft(M, [(9.6, x - 0.32, x + 0.32, SPAT_Z + 1.3, _z(SPAT_X) - 0.1),
                     (11.2, x - 0.12, x + 0.12, SPAT_Z + 1.7, _z(SPAT_X) - 0.1)])



# ------------------------------------------------------------------ paint
G70, G71, B65, YEL, BLK, WHT = 110, 107, 130, 187, 159, 144
FRAMES = (2.25, 6.9, 9.6, 20.4, 24.0, 28.0)


def _splinter(s, a): return G70 if (int((s * 0.9 + a * 0.55) / 2.9) + int((a - s * 0.35) / 3.4)) % 2 else G71


def _side(s, z, left):
    if s < 2.25: return G70
    if 26.2 <= s < 27.5: return YEL
    c = INS.balkenkreuz(s - 24.9, z - 0.15, 1.12, 'early')
    if c is not None: return c
    if z < -7.05: return BLK                                       # tyre below the spat
    if 3.0 < s < 6.4 and -0.55 < z < -0.2:                         # exhaust stacks
        k = (s - 3.0) / (3.4 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    if s > 30.0 and z > 1.6: base = _splinter(s, z)                 # fin / rudder
    elif z > -1.6 + 0.12 * max(0, s - 20) / 4: base = _splinter(s, z)
    else: base = B65
    k = None
    if any(on(s, p, 0.06) for p in FRAMES): k = 'F'
    elif 2.3 < s < 9.5 and on(z, 0.55, 0.05): k = 'L'
    elif on(s, 34.1, 0.06) and z > 0.2: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.25: return G70
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if 26.2 <= s < 27.5: return YEL
        base = B65 if bottom else _splinter(s, ax)
        return seam_col(base, 'F' if any(on(s, p, 0.06) for p in FRAMES) else None)
    if s > 29.5:                                                    # tailplane
        base = B65 if bottom else _splinter(s, ax)
        return seam_col(base, 'L' if on(s, 32.6, 0.07) and ax > 0.35 else None)
    if bottom:
        c = INS.balkenkreuz(s - chord_s(15.0, 0.42), ax - 15.0, 1.6, 'early')
        if c is not None: return c
        base = B65
    else:
        c = INS.balkenkreuz(s - chord_s(15.0, 0.42), ax - 15.0, 1.6, 'early')
        if c is not None: return c
        base = _splinter(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(5.2, 8.0, 16.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
