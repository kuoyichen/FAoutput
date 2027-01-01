# Messerschmitt Bf 109G-6 (Kuoyi's BF109G_line = Bf 109G-6 3-view (front, diagonal top, side nose LEFT; MG 131
# "Beulen" bulges), BF109G_color = Eduard marking guide: JG 54 "Grünherz" Gruppenkommandeur (double chevron + bar),
# grey-green / olive mottle, RLM 76 under, yellow lower cowl, wing-tip undersides and fuselage band, early crosses).
# Built NEW with ww2auto on the Bf 109F-4 tables that Kuoyi tuned in game (tools/shgen/bf109/bf109.py: same airframe,
# fuselage 8.95 m, wing 9.92 m): DB 605 nose with the MG 131 bulges (EXTRA), larger tail wheel fixed down, outward
# retracting splayed main legs, 3-blade VDM prop.  Diagonal top view not measured (F-4 planform kept).
# Real Bf 109G-6: length 8.95 m (29 ft 4 in), span 9.925 m (32 ft 7 in), height 2.6 m.
NAME = BASE = 'BF109G'
LENGTH = 29.3
S0 = 10.0
FUS = [(0.30, 0.38, 0.38, -0.38, 2.0, 2.0),      # spinner
       (0.70, 0.75, 0.75, -0.75, 2.0, 2.0),
       (1.30, 1.04, 1.04, -1.04, 2.0, 2.0),      # spinner back plate
       (1.70, 1.30, 1.14, -1.12, 2.2, 2.2),      # cowling front
       (2.50, 1.50, 1.35, -1.46, 2.3, 2.2),
       (3.60, 1.56, 1.47, -1.80, 2.4, 2.0),
       (5.40, 1.57, 1.56, -2.00, 2.4, 1.9),      # chin oil cooler
       (7.50, 1.62, 1.58, -1.88, 2.4, 2.2),
       (9.45, 1.64, 1.60, -1.88, 2.4, 2.4),      # windshield base
       (10.15, 1.62, 1.45, -1.88, 5.0, 2.4),     # cockpit deck (F51 glass + pilot)
       (13.9, 1.45, 1.45, -1.78, 5.0, 2.4),      # rear of the hood
       (14.6, 1.38, 2.39, -1.72, 2.0, 2.4),
       (18.6, 1.12, 2.28, -1.30, 2.2, 2.4),
       (22.6, 0.80, 2.02, -0.66, 2.2, 2.3),
       (26.3, 0.42, 1.72, 0.18, 2.1, 2.1),
       (29.1, 0.12, 1.58, 0.90, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(5.5))
def _z(h): return -1.45 + (h - 1.2) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.2, 6.72, 13.65, 0.98), (4.0, 6.90, 13.10, 0.86), (8.0, 7.08, 12.25, 0.72), (12.0, 7.33, 11.35, 0.56),
         (14.5, 7.50, 10.74, 0.46), (15.5, 7.85, 10.45, 0.40), (16.05, 8.45, 10.0, 0.30), (16.25, 9.0, 9.45, 0.26)]]
AIL_X = (8.6, 14.2)

FINS = [dict(x=0.0, hinge=27.6,
             out=[(23.35, 1.70), (24.10, 2.15), (24.75, 2.75), (25.25, 3.35), (25.65, 3.85), (26.00, 4.25),
                  (26.40, 4.55), (26.85, 4.70), (27.30, 4.70), (27.75, 4.55), (28.15, 4.25), (28.50, 3.85),
                  (28.80, 3.30), (29.02, 2.70), (29.17, 2.05), (29.24, 1.45), (29.22, 0.95), (28.60, 1.10)])]
TP = dict(z=2.25, hinge=27.0, x0=0.35, lens=False,
          out=[(25.05, 0.0), (25.15, 1.40), (25.28, 2.40), (25.45, 3.20), (25.70, 3.80), (26.00, 4.20), (26.35, 4.42),
               (26.75, 4.45), (27.10, 4.30), (27.42, 3.95), (27.68, 3.40), (27.85, 2.60), (27.93, 1.60), (27.95, 0.0)])

WHEELS_FT = {'M': (1.04, 0.30), 'T': (0.45, 0.18)}
GEAR = dict(main=[dict(pivot=(7.9, 1.75, -1.85), axle=(6.86, 2.74, -4.31), fold='out', shift=2)],
            tail=dict(pivot=(27.4, 0.5), len=1.6, fixed=True))
GZ = -5.3
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=4.9, n=3, col=158, tip=None)]       # VDM 9-12087 3-blade, 3.0 m
CK = dict(kx=0.83, ky=0.68, kyg=0.68, kz=0.62, s0=9.45, z0=1.60, pilots=[0.0], ws=0.75, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_BOMB, (0, -6, 0))]


def EXTRA(M):
    for sx in (1, -1):        # MG 131 "Beulen" bulges over the breeches in front of the windshield
        x = sx * 0.95
        box_loft(M, [(5.6, x - 0.12, x + 0.12, 1.35, 1.45), (6.3, x - 0.32, x + 0.32, 1.40, 1.85),
                     (8.4, x - 0.34, x + 0.34, 1.45, 1.88), (9.2, x - 0.20, x + 0.20, 1.50, 1.65)])


OVL = dict(img='/mnt/project-files/ww2auto/BF109G/ref/BF109G_line.jpg',
           side=dict(o=(31, 521), ppf=14.27, es=(0.985, 0.174), ea=(0.174, -0.985), box=(0, 480, 476, 644)))


# ------------------------------------------------------------------ paint
OLV, GGR, L76, YEL, BLK, WHT, GRN = 105, 104, 79, 187, 159, 144, 113
FRAMES = (1.7, 5.4, 9.45, 14.6, 18.6, 22.6)


def _camo(s, a):
    return OLV if mottle(s, a, seed=5, scale=1.1, frac=0.45) else GGR


def _heart(a, b, r):
    """JG 54 green heart"""
    x, y = a / r, b / r + 0.15
    return (x * x + (y - np.sqrt(abs(x)) * 0.8) ** 2) < 0.9


def _side(s, z, left):
    if s < 1.3:                                                     # black-green spinner, white spiral
        return WHT if (np.degrees(np.arctan2(z, 0.6)) + s * 400) % 120 < 25 else 158
    if s < 9.0 and z < -0.3: return YEL                             # yellow lower cowling
    if 22.8 < s < 24.2: return YEL                                  # yellow fuselage band
    c = INS.balkenkreuz(s - 19.4, z - 0.45, 1.05, 'early')
    if c is not None: return c
    if s > 26.8 and z > 2.3:                                        # tail swastika omitted (FA, Kuoyi: never drawn)
        pass
    a = (s - 15.6) if left else (15.6 - s)                          # Gruppenkommandeur double chevron + bar
    if abs(a) < 1.6 and abs(z - 0.45) < 0.65:
        d = abs(z - 0.45)
        for off in (0.0, 0.55):
            if abs((-a if left else a) - off + d * 1.4 - 0.9) < 0.16 and d < 0.6: return WHT
    if 16.9 < s < 17.2 and abs(z - 0.45) < 0.5: return WHT
    if _heart(s - 11.6, z - 0.4, 0.55): return GRN
    if 2.6 < s < 6.2 and 0.15 < z < 0.5:                           # 6 exhaust stubs
        k = (s - 2.6) / (3.6 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    upper = z > -0.6 + 0.03 * s
    base = _camo(s, z * 1.6) if upper else L76
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 27.6, 0.05) and z > 1.8: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.3: return 158
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if bottom and s < 9.0: return YEL
        if 22.8 < s < 24.2: return YEL
        return L76 if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 24.9:
        base = L76 if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 27.0, 0.06) and ax > 0.45 else None)
    if bottom and ax > 13.3: return YEL                             # yellow wing-tip undersides
    c = INS.balkenkreuz(s - chord_s(11.6, 0.45), ax - 11.6, 1.15, 'early')
    if c is not None: return c
    base = L76 if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.0, 8.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
