# Mikoyan-Gurevich MiG-3 (Kuoyi's MIG3_line = small MiG-3 3-view (side nose LEFT, top nose LEFT, front),
# MIG3_color = HAD Models 48131 decal sheet; built as profile 1: "white 42", 401 IAP, Moscow front 1941: AMT-4 green
# with AMT-6 black blotches, AMT-7 light blue under, black nose, red stars, white 42 on the fin).
# Built NEW with ww2auto: long slim AM-35A nose, belly radiator under the cockpit, mid-aft cockpit, tapered wing with
# dihedral, inward-retracting main gear, retractable tail wheel, 3-blade VISh-22E prop.
# Measured on MIG3_line.jpg (207 x 244): side view nose LEFT, spinner tip (1, 27) 5.4 px/ft; top view nose LEFT,
# spinner tip (2, 151) 5.3 px/ft (span 33.5 ft = 178 px).  Small drawing: +-0.2 ft.
# Real: length 8.25 m (27 ft 1 in), span 10.2 m (33 ft 6 in), height 3.5 m.
NAME = BASE = 'MIG3'
LENGTH = 27.1
S0 = 10.0
FUS = [(0.20, 0.25, 0.25, -0.25, 2.0, 2.0),      # spinner tip
       (2.00, 1.05, 1.15, -1.30, 2.0, 2.0),      # spinner back
       (4.40, 1.45, 1.45, -1.95, 2.1, 2.4),
       (8.10, 1.70, 1.50, -2.35, 2.2, 2.4),
       (10.4, 1.75, 1.50, -2.90, 2.2, 2.4),      # belly radiator starts
       (12.4, 1.75, 1.52, -3.20, 2.3, 2.4),      # windshield base
       (12.9, 1.72, 1.55, -3.25, 5.0, 2.4),      # cockpit deck (F51 glass + pilot)
       (16.6, 1.30, 1.45, -2.80, 5.0, 2.3),
       (17.2, 1.20, 1.60, -2.40, 2.2, 2.2),      # spine behind the hood
       (20.4, 0.85, 1.05, -1.45, 2.0, 2.0),
       (24.2, 0.47, 0.75, -0.80, 2.0, 2.0),
       (26.9, 0.10, 0.35, -0.30, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(6.0))
def _z(h): return -1.9 + max(0.0, h - 1.9) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.9, 7.20, 15.30, 1.15), (4.0, 7.45, 14.30, 1.05), (9.6, 8.30, 13.40, 0.78),
         (13.4, 8.90, 12.80, 0.60), (15.3, 9.10, 12.30, 0.50), (16.3, 9.60, 11.70, 0.45), (16.75, 10.40, 11.10, 0.42)]]
AIL_X = (9.0, 16.0)
FLAP = dict(x0=1.9, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=25.2,
             out=[(22.9, 0.90), (23.9, 3.10), (24.8, 4.40), (25.7, 4.40), (26.7, 3.10), (27.0, 0.90), (26.9, 0.00),
                  (26.3, -0.50), (25.4, -0.65), (24.4, -0.3)])]
TP = dict(z=0.4, hinge=24.6, x0=0.3, lens=False,
          out=[(21.8, 0.0), (21.8, 0.7), (22.8, 2.5), (23.6, 4.5), (24.3, 5.8), (25.0, 5.7), (25.6, 4.5), (25.9, 2.5),
               (25.9, 0.6), (25.9, 0.0)])

WHEELS_FT = {'M': (1.07, 0.33), 'T': (0.35, 0.13)}
GEAR = dict(main=[dict(pivot=(8.6, 4.6, -1.8), axle=(8.0, 4.6, -5.4), fold='in', door=True)],
            tail=dict(pivot=(23.8, -0.9), len=0.9))
GZ = -6.0
PROPS = [dict(s=0.7, x=0.0, z=0.0, R=4.9, n=3, col=159, tip=187)]       # VISh-22E 3-blade, 3.0 m
CK = dict(kx=0.70, ky=1.0, kyg=1.0, kz=0.50, s0=12.4, z0=1.52, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 3, 1, ST_BOMB, (20, -6, 0)), ('L', 3, 1, ST_BOMB, (-20, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/MIG3/ref/MIG3_line.jpg',
           side=dict(o=(1, 27), ppf=5.4, box=(0, 0, 150, 48)),
           top=dict(o=(2, 151), ppf=5.3, box=(0, 55, 150, 244)))


# ------------------------------------------------------------------ paint
GRN, BLK, LBL, RED, WHT = 107, 159, 79, 177, 144
FRAMES = (2.0, 4.4, 8.1, 12.4, 17.2, 20.4)


def _camo(s, a):
    return BLK if mottle(s, a, seed=11, scale=2.6, frac=0.38) else GRN


def _side(s, z, left):
    if s < 2.0: return BLK                                          # black spinner + nose
    if s < 6.0 and z > -0.6: return BLK
    if s > 23.4 and z > 1.2:
        t = text_at('42', (s - 25.1) if left else (25.1 - s), z - 2.4, 1.6, edge=0)
        if t == 1: return WHT
    c = INS.red_star(s - 18.4, z - 0.05, 0.85)
    if c is not None: return c
    if 2.4 < s < 6.0 and -0.4 < z < 0.05:                          # 6 exhaust stubs
        k = (s - 2.4) / (3.6 / 6) % 1.0
        return 157 if 0.2 < k < 0.75 else BLK
    upper = z > -1.0 + 0.02 * s
    base = _camo(s, z * 1.5) if upper else LBL
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 25.2, 0.05) and z > 0.6: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if s < 6.0 and not bottom: return BLK
        return LBL if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 21.6:
        base = LBL if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 24.6, 0.06) and ax > 0.45 else None)
    if bottom:
        c = INS.red_star(s - chord_s(12.0, 0.45), ax - 12.0, 2.0)
        if c is not None: return c
    base = LBL if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.0, 9.6)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
