# P-51D Mustang (Kuoyi's P51D_line = P-51K-10-NT 3-view, P51D_color = DRAW Decal P51-200 "Galloping Ghost" Race 77,
# NX79111 in 1949: essentially stock P-51D, bare metal fuselage, black anti-glare panel, white wings, black 77).
# Built NEW with ww2auto (FA's F51.SH is a Bf 108-like trainer, nothing of a Mustang to morph).
# Measured on P51D_lineR.png (side view as drawn, spinner tip x 41.7 / thrust line y 957 of the original, 19.53 px/ft;
# top view rotated 50.8 deg level, nose (20, 661), 19.6 px/ft; front view for wing / tail heights).
# Real: length 32 ft 3 in (9.83 m), span 37 ft 0.5 in (11.28 m), tailplane span 13 ft 2 in, track 11 ft 10 in.
NAME = BASE = 'P51D'
LENGTH = 32.25
S0 = 10.5
FUS = [(0.10, 0.22, 0.22, -0.22, 2.0, 2.0),      # pointed spinner
       (0.45, 0.52, 0.55, -0.52, 2.0, 2.0),
       (1.10, 0.86, 0.92, -0.86, 2.0, 2.0),
       (1.75, 1.04, 1.10, -1.04, 2.0, 2.0),      # spinner base
       (2.30, 1.10, 1.21, -1.18, 2.0, 2.0),      # cowl front
       (4.10, 1.38, 1.47, -1.58, 2.1, 2.1),
       (6.60, 1.45, 1.72, -2.12, 2.2, 2.2),
       (9.20, 1.48, 1.85, -2.58, 2.3, 2.4),
       (11.0, 1.47, 1.85, -2.66, 2.4, 2.5),      # windshield base
       (11.6, 1.46, 1.82, -2.72, 5.0, 2.6),      # cockpit deck (F51 glass + pilot)
       (12.8, 1.45, 1.80, -3.15, 5.0, 2.8),      # radiator scoop lip
       (15.4, 1.42, 1.80, -3.58, 5.0, 2.8),
       (18.3, 1.38, 1.80, -3.30, 5.0, 2.7),
       (18.9, 1.36, 1.74, -3.15, 2.2, 2.6),      # behind the bubble
       (21.9, 1.07, 1.59, -2.20, 2.1, 2.3),
       (23.7, 0.92, 1.50, -1.70, 2.1, 2.2),      # scoop exit
       (25.7, 0.73, 1.43, -1.28, 2.0, 2.1),
       (28.2, 0.55, 1.28, -0.82, 2.0, 2.0),
       (30.0, 0.42, 1.04, -0.35, 2.0, 2.0),
       (31.4, 0.25, 0.86, 0.00, 2.0, 2.0),
       (32.1, 0.08, 0.72, 0.25, 2.0, 2.0)]
K_FUS = 14

DH = np.tan(np.radians(5.0))                    # 5 deg dihedral, low wing (front view)
def _z(x): return -1.95 + (x - 1.5) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(1.5, 8.55, 17.45, 1.30), (4.0, 9.15, 16.95, 1.18), (6.6, 9.50, 16.45, 1.05), (11.8, 9.85, 15.45, 0.80),
         (16.0, 10.10, 14.65, 0.58), (17.4, 10.30, 14.40, 0.50), (18.1, 10.65, 14.33, 0.48), (18.5, 11.30, 14.20, 0.46)]]
AIL_X = (12.2, 17.2)

FINS = [dict(x=0.0, hinge=30.1,
             out=[(25.0, 1.45), (26.3, 1.75), (27.4, 2.32), (28.07, 2.83), (28.55, 4.0), (29.0, 5.22), (29.44, 5.57),
                  (30.1, 5.60), (30.7, 5.58), (31.15, 5.48), (31.5, 4.97), (31.7, 3.8), (31.83, 2.58), (32.05, 1.5),
                  (32.2, 0.9), (32.2, 0.45), (31.9, 0.1), (31.4, 0.0), (30.1, 0.1)])]
TP = dict(z=0.88, hinge=28.3, x0=0.45, lens=False,
          out=[(26.0, 0.0), (25.95, 0.7), (26.3, 3.0), (26.75, 5.8), (27.0, 6.3), (27.5, 6.55), (28.5, 6.58),
               (29.3, 6.45), (29.6, 6.0), (29.75, 3.5), (29.9, 0.7), (29.9, 0.0)])

WHEELS_FT = {'M': (1.12, 0.34), 'T': (0.48, 0.18)}
GEAR = dict(main=[dict(pivot=(9.7, 5.4, -2.2), axle=(9.15, 5.92, -5.55), fold='in', shift=2)],
            tail=dict(pivot=(25.3, -0.9), len=1.4))
GZ = -6.67
PROPS = [dict(s=1.55, x=0.0, z=0.0, R=5.58, n=4, col=159, tip=187)]   # Hamilton Standard 24D50, 11 ft 2 in
CK = dict(kx=0.73, ky=1.09, kz=0.645, s0=11.0, z0=1.75, pilots=[0.0], ws=0.65, snap=0.9, pz=0.25)
STORES = [('R', 3, 2, ST_TANK, (22, -6, 0)), ('L', 3, 1, ST_TANK, (-22, -6, 0)), ('R2', 4, 2, ST_POD, (34, -6, -2)), ('L2', 4, 1, ST_POD, (-34, -6, -2))]
# Kuoyi 2026-12-14: 5-inch HVAR (6 total), one by one (not a pod)

OVL = dict(img='/mnt/project-files/ww2auto/P51D/ref/P51D_lineR.png',
           side=dict(o=(41.7, 127), ppf=19.53, box=(20, 0, 700, 280)),
           top=dict(o=(20, 661), ppf=19.6, box=(0, 290, 700, 1041)))


# ------------------------------------------------------------------ paint
SILVER, SILV2, WHITE, BLK, RED, WHT = 146, 147, 144, 159, 178, 144
POLISH_BASE = SILVER                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (2.3, 9.4, 18.9, 23.6, 27.4)


def _disc(ds, dz, r):
    d = np.hypot(ds, dz)
    if d < r * 0.32: return WHT
    if d < r: return RED
    return None


def _side(s, z, left):
    if s < 2.3: return SILVER if s > 0.2 else SILV2
    if s < 11.2 and z > 1.15: return BLK                            # anti-glare panel
    c = _disc(s - 17.4, z - 0.05, 0.62)
    if c is not None: return c
    c = _disc(s - 29.3, z - 3.0, 0.52)
    if c is not None: return c
    t = text_at('77', (s - 21.4) if left else (21.4 - s), z + 0.15, 2.6)
    if t == 1: return BLK
    if 3.8 < s < 8.6 and 0.05 < z < 0.5:                            # 6 exhaust stacks each side
        k = (s - 3.8) / (4.8 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    base = SILVER
    k = None
    if any(on(s, p, 0.06) for p in FRAMES): k = 'L'
    elif s < 9.4 and (on(z, 0.62, 0.05) or on(z, -0.75, 0.05)): k = 'F'
    elif 11 < s < 30 and on(z, -0.2, 0.05): k = 'F'
    elif on(s, 30.1, 0.06) and z > 0.3: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.3: return SILVER if s > 0.2 else SILV2
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and s < 11.2: return BLK
        k = 'F' if any(on(s, p, 0.06) for p in FRAMES) else None
        return seam_col(SILVER, k)
    if s > 24.5:                                                    # tailplane: bare metal
        return seam_col(SILVER, 'L' if on(s, 28.3, 0.07) and ax > 0.45 else None)
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(4.0, 6.6, 9.8, 12.2)))   # was WHITE: Kuoyi 2026-12-17 metal


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
