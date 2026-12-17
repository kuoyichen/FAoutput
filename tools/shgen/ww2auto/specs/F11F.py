# Grumman F11F-1 Tiger (US Navy 1956-, Blue Angels 1957-69).  Built NEW with ww2auto like the F-86F (side intakes,
# thin 35 deg wing whose tips fold DOWN 90 deg when parked, all-moving low tailplane).
# Kuoyi 2026-12-17: refs F11F_line (3-view: side + top nose LEFT, front view), F11F_fold + F11F_color (VF-33 "AF"
# F11F-1 in the museum: light gull grey over white, yellow black-edged lightning bolts on fin and nose, black "AF",
# "NAVY", folded tips).  Kuoyi: "F11F Tiger（翼端摺疊）".  New F11F.SH / _F11F.PIC / F11F.PT (TIGRE/TIG = other).
# Measured on F11F_line.png (294 x 491): 5.75 px/ft (nose x 11.25 -> fin TE x 281 = 46.9 ft real length); side datum
# y 76, top centre y 249.5; drawing span 3 % short of 31 ft 7.5 in -> SPAN_K 1.03.  Tip fold hinge |x| 13.7 (folded
# span 27 ft 4 in), tips fold straight down.
# Korean War jets use the MiG-17 canopy (Kuoyi 2026-12-16) -> CK donor='M17', floor_skin.
NAME = BASE = 'F11F'
SIGNED_TB = True
LENGTH = 46.9
S0 = 25.0
PPF = 5.75
def _zy(y): return (76 - y) / PPF
FUS = [(0.00, 0.15, -0.70, -1.10, 2.0, 2.0),      # nose tip
       (1.52, 0.70, _zy(77), _zy(86), 2.0, 2.0),
       (2.90, 1.04, _zy(75), _zy(87), 2.0, 2.0),
       (4.30, 1.22, _zy(73), _zy(89), 2.0, 2.0),
       (6.40, 1.45, _zy(70), _zy(90), 2.0, 2.0),
       (7.60, 1.48, 0.96, _zy(90.5), 5.0, 2.0),    # windshield base
       (10.6, 1.60, 1.55, _zy(91), 5.0, 2.0),
       (13.4, 1.90, 2.05, _zy(92), 5.0, 2.1),
       (14.0, 2.90, 2.15, _zy(92), 5.0, 2.2),     # intake lips (step = black intake faces)
       (18.5, 3.00, 2.60, _zy(92), 5.0, 2.2),     # canopy rear
       (19.3, 3.00, 2.60, _zy(92), 2.1, 2.2),
       (26.0, 2.70, 2.60, _zy(92), 2.1, 2.1),
       (32.1, 2.35, 2.60, _zy(91), 2.1, 2.1),
       (37.7, 2.35, 2.60, _zy(88), 2.0, 2.0),
       (42.6, 1.90, 2.40, _zy(85), 2.0, 2.0),
       (44.6, 1.57, 2.26, _zy(82), 2.0, 2.0)]     # nozzle (back cap = black exhaust)
K_FUS = 8

SPAN_K = 1.03
HINGE = 13.7
TIP = 15.8
def _le(x): return 21.4 + (x - 3.9) * 0.88
def _te(x): return 30.2 + (x - 3.9) * 0.528
def _z(x): return -0.20
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(3.0, 0.75), (7.5, 0.62), (HINGE, 0.45), (TIP, 0.38)]]
AIL_X = (8.0, 13.2)
FLAP = dict(x0=3.0, deg=40)                 # Kuoyi 2026-12-17: flaps root -> aileron
ORDER_CONORMAL = 0.95   # 2026-12-17: thin side faces inside a plane's EPS band are not 'coplanar' (MIG15 far tank drew over the tail)

# fin: LE root s 35.9 -> tip z 9.9 -> TE s 46.9 down to s 44.8 at the nozzle top; rudder hinge s 44.0
FINS = [dict(x=0.0, hinge=44.0,
             out=[(35.9, 2.6), (38.5, 4.8), (41.5, 7.5), (44.1, 9.74), (45.0, 9.95), (46.4, 9.95), (46.9, 9.6),
                  (44.8, 2.13), (40.0, 2.55)])]
# all-moving low tailplane (z -0.5), half span 7.2 ft, pivot s 40.5
TP = dict(z=-0.5, hinge=40.5, x0=1.0, lens=False, allmove=True,
          out=[(38.3, 0.0), (38.3, 1.0), (43.0, 7.0), (43.3, 7.2), (44.4, 7.2), (44.4, 6.8), (44.0, 1.0), (44.0, 0.0)])
FOLD = dict(x=HINGE, roll=-90.0)                          # tips fold straight DOWN (F11F_fold photo)

WHEELS_FT = {'M': (1.00, 0.46), 'T': (0.75, 0.36)}
GEAR = dict(main=[dict(pivot=(27.5, 3.4, -1.5), axle=(28.0, 3.6, -3.6), fold='in', door=True)],
            nose=dict(pivot=(13.8, 0.0, -2.2), axle=(13.0, 0.0, -3.85), fold='aft'))
GZ = -4.6
HOOK = dict(s=41.5)
PROPS = []
# MiG-17 canopy: windscreen base s 7.6 z 0.96, rear s 18.5, top z 3.3
CK = dict(donor='M17', kx=1.10, ky=1.75, kz=1.70, s0=7.6, z0=0.96, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# Kuoyi 2026-12-17: draw the 4 AIM-9B with FA's own F14/F18 Sidewinder shape (SIDEM.SH, 2.9 m) on PT hp 3/4
AAM = dict(sh='SIDEM.SH', L=29, drop=2.0, pylon=(8, -8))
STORES = [('R', 3, 2, ST_AAM, (28, -6, -6)), ('L', 3, 1, ST_AAM, (-28, -6, -6)),
          ('R2', 4, 2, ST_AAM, (38, -6, -10)), ('L2', 4, 1, ST_AAM, (-38, -6, -10))]

OVL = dict(img='/mnt/project-files/korea/F11F/ref/F11F_line.png',
           side=dict(o=(11.25, 76), ppf=PPF, box=(0, 5, 290, 110)),
           top=dict(o=(10, 249.5), ppf=PPF, es=(1, 0), ea=(0, -1), box=(0, 150, 290, 340)))


# ------------------------------------------------------------------ paint (F11F_color: VF-33 gull grey / white)
LGG, LGG2, WHT, BLK, YEL = 147, 146, 144, 159, 187
FRAMES = (6.4, 13.4, 19.3, 32.1, 37.7)


def _tri(t): return 2 * abs(t - np.floor(t + 0.5))


def _bolt(d, t, w0, w1, edge=0.12):
    """lightning bolt band: d = distance across the band axis, t = along it; zig-zag offset"""
    dd = d - 0.45 * _tri(t / 2.2)
    if not (w0 <= dd <= w1): return None
    return BLK if (dd - w0 < edge or w1 - dd < edge) else YEL


def _side(s, z, left):
    if s > 44.4 and z < 1.6: return BLK                             # nozzle
    if 13.4 <= s <= 14.0 and z < 1.6: return BLK                    # intake openings
    if s > 35.5 and z > 2.65:                                       # fin
        ux, uz = 8.2 / 10.87, 7.14 / 10.87                          # LE direction
        ds, dz = s - 35.9, z - 2.6
        c = _bolt(ds * uz - dz * ux, ds * ux + dz * uz, 1.0, 2.5)
        if c is not None:
            if c == YEL:
                for k in range(5):                                   # small black stars along the bolt
                    if INS.red_star(ds * uz - dz * ux - 1.75, ds * ux + dz * uz - 2.0 - 1.4 * k, 0.28): return BLK
            return c
        if text_at('AF', (s - 43.3) if left else (43.3 - s), z - 4.6, 1.4, edge=0) == 1: return BLK
        if text_at('1828', (s - 43.5) if left else (43.5 - s), z - 3.3, 0.7, edge=0) == 1: return BLK
        return seam_col(LGG, 'L' if on(s, 44.0, 0.05) else None)
    if 2.0 < s < 12.0:                                               # nose bolt
        c = _bolt(z + 0.1, s, -0.3, 0.3, edge=0.09)
        if c is not None: return c
    if z < -1.0: return WHT                                          # white under-side
    c = INS.us_star(s - 21.0, z - 0.4, 0.9, '1947')
    if c is not None: return c
    if text_at('NAVY', (s - 33.0) if left else (33.0 - s), z - 0.3, 1.2, edge=0) == 1: return BLK
    if text_at('VF-33', (s - 33.2) if left else (33.2 - s), z + 0.8, 0.45, edge=0) == 1: return BLK
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(LGG, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s > 44.4 and ax < 1.3: return BLK
    base = WHT if bottom else LGG
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return seam_col(base, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 38.0 and ax < 7.4: return seam_col(WHT if bottom else LGG, None)     # all-moving tailplane
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05: return base
    if on(ax, HINGE, 0.06): return LGG2                              # fold line
    if s > _te(ax) - 1.1 and ax > 3.5: return seam_col(WHT, None)    # white flaps / ailerons
    up_left = (x < 0) != bottom
    if up_left:
        c = INS.us_star(ax - 9.5, chord_s(9.5, 0.45) - s, 1.3, '1947')
        if c is not None: return c
    elif bottom:
        if text_at('NAVY', (ax - 9.0) if x < 0 else (9.0 - ax), chord_s(ax, 0.45) - s, 1.5, edge=0) == 1: return BLK
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(8.0, HINGE)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
