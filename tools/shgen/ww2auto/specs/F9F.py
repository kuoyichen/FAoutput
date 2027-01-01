# Grumman F9F-2 Panther (Korean War, US Navy).  Built NEW with ww2auto like the F-86F (wing-root intakes, tip tanks,
# outer wings fold up when parked).
# Kuoyi 2026-12-17: refs F9F_line (3-view, side + top nose LEFT), F9F_fold (BuAer drawing: folded wings 62 deg,
# span 38 ft 0 in) and F9F_color (VF-51 "S 109": glossy sea blue, white NAVY / VF51 / 109, red nose + fin tips).
# "依據 F86 的經驗 ... 若本來就有同名的就蓋掉" -> F9F.PT overwritten (was the F9F-5 on f9f5.SH), shape f9f.SH (new).
# Measured on F9F_line.png (465 x 430): 8.07 px/ft (nose x 8 -> rudder TE x 310 = 37.4 ft real length); side datum
# y 80, top centre y 276.7.  The drawing's span to the tank centres is 3 % short -> SPAN_K 1.03.  Fold hinge |x| 6.0
# (F9F_fold front view).  Real: length 11.35 m, span 11.58 m (tanks), height 3.45 m, wing 23.2 m2 (250 ft2).
# Korean War jets use the MiG-17 canopy (Kuoyi 2026-12-16) -> CK donor='M17', floor_skin.
NAME = BASE = 'F9F'
SIGNED_TB = True
LENGTH = 37.4
S0 = 18.0
PPF = 8.07
def _s(col): return (col - 8) / PPF
def _zy(y): return (80 - y) / PPF
FUS = [(0.00, 0.15, _zy(82), _zy(85), 2.0, 2.0),       # nose tip (red)
       (0.99, 0.56, _zy(78), _zy(89), 2.0, 2.0),
       (2.48, 1.30, _zy(73), _zy(94), 2.0, 2.0),
       (3.97, 1.67, _zy(70), _zy(97), 2.0, 2.0),
       (5.95, 2.04, _zy(68), _zy(99), 2.0, 2.0),
       (7.70, 2.29, _zy(66), _zy(100), 5.0, 2.0),       # windshield base
       (11.4, 2.48, _zy(63.5), _zy(103), 5.0, 2.1),
       (16.4, 2.62, _zy(60.5), _zy(103), 5.0, 2.1),      # canopy rear
       (17.2, 2.62, _zy(60.5), _zy(103), 2.1, 2.1),
       (20.3, 2.48, _zy(61.5), _zy(103), 2.1, 2.1),
       (24.3, 2.30, _zy(61), _zy(103), 2.1, 2.1),
       (27.3, 2.05, _zy(60), _zy(101), 2.0, 2.0),
       (29.7, 1.80, _zy(60), _zy(99), 2.0, 2.0),
       (31.7, 1.55, _zy(62), _zy(99), 2.0, 2.0),
       (33.6, 1.25, _zy(68), _zy(95), 2.0, 2.0)]        # tail pipe (back cap = black exhaust)
K_FUS = 8

DH = np.tan(np.radians(3.0))
SPAN_K = 1.03
TIP = 17.9                                                # tip-tank centre (= wing tip)
HINGE = 6.0                                               # wing fold hinge |x| (F9F_fold)
def _d(x): return x / SPAN_K * PPF
def _le(x):
    d = _d(x)
    return _s(137 + (d - 43.7) * 6 / 88) if d >= 43.7 else _s(137 - (43.7 - d) * 5 / 25.7)
def _te(x):
    d = _d(x)
    return _s(196 - (d - 71.7) * 0.2667) if d >= 40 else _s(204.4 + (40 - d) * 1.6)   # root fillet back to col 240
def _z(x): return -1.35 + (x - 2.4) * DH
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(2.4, 1.10), (HINGE, 0.95), (11.0, 0.77), (TIP, 0.58)]]
AIL_X = (0.0, 0.0)                                        # ailerons on the folding panel: painted, not moving
FLAP = dict(x0=2.4, deg=40)                 # Kuoyi 2026-12-17: inner-wing flaps up to the fold hinge
ORDER_CONORMAL = 0.95   # 2026-12-17: thin side faces inside a plane's EPS band are not 'coplanar' (MIG15 far tank drew over the tail)

# fin (side): LE root s 27.0 -> tip z 9.2 at s 35.7 -> TE s 37.4, rudder down to z 1.0 under the fuselage end
FINS = [dict(x=0.0, hinge=35.7,
             out=[(27.0, 2.55), (28.2, 3.2), (29.2, 3.84), (30.2, 4.6), (31.2, 5.45), (32.2, 6.4), (33.2, 7.2),
                  (34.2, 8.05), (35.2, 8.9), (35.7, 9.2), (36.6, 9.2), (37.3, 8.8), (37.4, 7.4), (37.6, 1.6),
                  (37.2, 1.0), (33.6, 1.1), (31.0, 2.35)])]
# tailplane at mid-fin (z 4.46), half span 8.7 ft, rounded tips, elevator hinge s 35.6
TP = dict(z=4.46, hinge=35.6, x0=0.0, lens=False,
          out=[(32.5, 0.0), (32.5, 1.2), (34.6, 8.0), (35.2, 8.7), (36.3, 8.7), (36.8, 8.2), (36.8, 1.2), (36.8, 0.0)])

# 120 US gal tip tanks centred on the wing tips (top view x 128..199 -> s 14.9..23.7, 2.2 ft diameter)
NACELLES = [dict(x=TIP, z=_z(TIP), r=1.1, s0=14.9, s1=23.7)]
TANK_PROF = [(14.9, 0.12, 0.12, 0.0), (15.9, 0.80, 0.80, 0.0), (18.4, 1.10, 1.10, 0.0),
             (22.3, 0.62, 0.62, 0.0), (23.7, 0.10, 0.10, 0.0)]


# Kuoyi: "F9F Panther (摺翼)": outer panels + tip tanks fold up about the hinge (BuAer drawing 62 deg; measured
# 66-68 deg on its front view) when parked: gear down, stopped, on the ground, throttle low
FOLD = dict(x=HINGE, roll=66.0, extra=lambda M, sx: nacelle(M, sx * TIP, _z(TIP), TANK_PROF, K=6))


WHEELS_FT = {'M': (1.05, 0.45), 'T': (0.75, 0.32)}
GEAR = dict(main=[dict(pivot=(18.2, 3.9, -1.6), axle=(18.7, 4.1, -3.3), fold='in', door=True)],
            nose=dict(pivot=(7.4, 0.0, -1.9), axle=(6.9, 0.0, -3.6), fold='aft'))
GZ = -4.35
HOOK = dict(s=32.6)
PROPS = []
# MiG-17 canopy: windscreen base s 7.7 z 1.85, rear s 16.4, top z 3.35 (side view canopy y 53)
CK = dict(donor='M17', kx=1.25, ky=1.40, kz=1.08, s0=7.7, z0=1.85, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# 2 x 1,000 lb bombs (Mk-82 stand-in) on inboard racks + 6 x 5 in HVAR (outer panels fold, keep stores inboard)
STORES = [('R', 3, 2, ST_BOMB, (8, -8, 0)), ('L', 3, 1, ST_BOMB, (-8, -8, 0))]   # Kuoyi 2026-12-17: 12 hit the main gear

OVL = dict(img='/mnt/project-files/korea/F9F/ref/F9F_line.png',
           side=dict(o=(8, 80), ppf=PPF, box=(0, 0, 320, 120)),
           top=dict(o=(8, 276.7), ppf=PPF, es=(1, 0), ea=(0, -1), box=(0, 125, 320, 430)))


# ------------------------------------------------------------------ paint (F9F_color: VF-51 glossy sea blue)
GSB, GSB2, BLK, WHT, RED = 143, 142, 159, 144, 177
FRAMES = (5.95, 7.7, 17.2, 24.3, 29.7)


def _side(s, z, left):
    if s < 0.6: return RED                                          # red nose tip
    if s > 33.4 and z < 1.0: return BLK                             # tail pipe
    if s > 26.5 and z > 2.3:
        if z > 8.4: return RED                                      # red fin tip
        if text_at('S', (s - 33.4) if left else (33.4 - s), z - 6.6, 1.5, edge=0) == 1: return WHT
        return seam_col(GSB, 'L' if on(s, 35.7, 0.05) else None)
    c = INS.us_star(s - 13.6, z + 0.6, 1.0, '1947')
    if c is not None: return c
    if text_at('109', (s - 4.4) if left else (4.4 - s), z + 0.3, 1.2, edge=0) == 1: return WHT
    if text_at('NAVY', (s - 26.5) if left else (26.5 - s), z - 0.6, 1.1, edge=0) == 1: return WHT
    if text_at('VF51', (s - 26.6) if left else (26.6 - s), z + 0.6, 0.55, edge=0) == 1: return WHT
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(GSB, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 0.6: return RED
    if s > 33.4 and ax < 1.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if ax > TIP - 1.2 and 14.8 < s < 23.8:                          # tip tanks, red noses
        return RED if s < 15.6 else GSB
    if on_fus: return seam_col(GSB, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 32.0 and ax < 8.8:                                       # tailplane + elevator hinge
        return seam_col(GSB, 'L' if on(s, 35.6, 0.06) else None)
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05: return GSB
    if 2.5 < ax < 5.2 and s < _le(ax) + 0.45: return BLK            # wing-root intakes
    if on(ax, HINGE, 0.06): return GSB2                              # fold line
    up_left = (x < 0) != bottom
    if up_left:
        c = INS.us_star(ax - 12.0, chord_s(12.0, 0.45) - s, 1.4, '1947')
        if c is not None: return c
    elif not bottom:
        if text_at('S 109', (ax - 11.5) if x > 0 else (11.5 - ax), chord_s(ax, 0.45) - s, 1.8, edge=0) == 1: return WHT
    else:
        if text_at('NAVY', (ax - 11.5) if x < 0 else (11.5 - ax), chord_s(ax, 0.45) - s, 1.8, edge=0) == 1: return WHT
    return seam_col(GSB, seam_wing_generic(s, ax, bottom, panels=(HINGE, 10.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
