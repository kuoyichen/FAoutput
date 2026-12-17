# Mikoyan-Gurevich MiG-15bis "Fagot-B" (Korean War).  Built NEW with ww2auto like the F-86F (jet: nose intake, no prop).
# Kuoyi 2026-12-17: refs MIG15_line (Wikimedia-style 3-view, top view nose LEFT) + MIG15_color (silver, red "1051",
# red stars), "依據 F86 的經驗 ... 若本來就有同名的就蓋掉" -> MIG15BIS.PT overwritten (shape mig15.SH, new).
# Measured on MIG15_line.png (355 x 563): side + top views share 9.75 px/ft (nose x 17 -> tailplane tips x 341 =
# 33.2 ft real length); side datum y 389 (z 0, fuselage mid), ground y 428; top centre y 175.5.  The drawing's span is
# 5 % short of the real 10.08 m -> span stations x 1.05.  Real: length 10.11 m, span 10.08 m, height 3.7 m,
# 35 deg sweep, -2 deg anhedral, tailplane span 3.18 m high on the fin.
# Korean War jets use the MiG-17 canopy (Kuoyi 2026-12-16) -> CK donor='M17', floor_skin.
NAME = BASE = 'MIG15'
SIGNED_TB = True
LENGTH = 33.2
S0 = 13.0
PPF = 9.75
def _s(col): return (col - 17) / PPF
FUS = [(0.00, 1.55, 1.62, -1.95, 2.0, 2.0),      # intake lip (front cap = black intake)
       (0.60, 1.80, 1.85, -2.20, 2.0, 2.0),
       (1.60, 2.05, 2.05, -2.35, 2.0, 2.0),
       (3.20, 2.22, 2.30, -2.42, 2.0, 2.0),
       (4.60, 2.30, 2.42, -2.45, 5.0, 2.0),      # windshield base
       (8.70, 2.40, 2.50, -2.48, 5.0, 2.1),
       (13.2, 2.40, 2.42, -2.46, 5.0, 2.1),      # canopy rear
       (13.8, 2.40, 2.40, -2.45, 2.1, 2.1),
       (17.5, 2.35, 2.30, -2.35, 2.1, 2.1),
       (20.0, 2.20, 2.25, -2.10, 2.0, 2.0),
       (22.5, 1.98, 2.10, -1.70, 2.0, 2.0),
       (25.0, 1.70, 1.95, -1.25, 2.0, 2.0),
       (27.0, 1.48, 1.80, -1.05, 2.0, 2.0),
       (28.0, 1.40, 1.74, -1.10, 2.0, 2.0)]      # tail pipe (back cap = black exhaust)
K_FUS = 12

AH = np.tan(np.radians(-2.0))
SPAN_K = 1.05
def _d(x): return x / SPAN_K * PPF                   # half-span ft -> drawing px from the centre line
def _le(x): return _s(98 + (_d(x) - 25.5) / 1.46)
def _te(x): return _s(172 + (_d(x) - 28.0) / 1.71)
def _z(x): return -0.30 + (x - 2.4) * AH
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(2.4, 0.80), (5.0, 0.72), (9.0, 0.62), (13.0, 0.52), (15.6, 0.46)]] + \
       [(16.2, _le(16.2) + 0.15, _te(16.2) - 0.10, 0.43, _z(16.2)), (16.55, _le(16.55) + 0.60, _te(16.55) - 0.35, 0.40, _z(16.55))]
AIL_X = (9.5, 15.6)
FLAP = dict(x0=2.4, deg=55)                 # Kuoyi 2026-12-17: TsAGI-style landing flaps root -> aileron
ORDER_CONORMAL = 0.95   # 2026-12-17: thin side faces inside a plane's EPS band are not 'coplanar' (MIG15 far tank drew over the tail)

# fin: LE base (s 19.5, z 2.4) -> tip LE (29.0, 7.9), tip TE (32.9, 7.6), TE base (27.0, 1.8); rudder hinge ~s 30.4
FINS = [dict(x=0.0, hinge=30.4,
             out=[(19.5, 2.25), (21.5, 2.9), (29.0, 7.75), (29.6, 7.95), (32.4, 7.95), (32.9, 7.6), (30.0, 4.0),
                  (28.3, 1.9), (24.0, 2.1)])]
# tailplane high on the fin (z 5.3), 45 deg LE sweep, half span 5.2 ft; elevators (not all-moving)
TP = dict(z=5.3, hinge=31.0, x0=0.0, lens=False,
          out=[(27.6, 0.0), (27.6, 0.5), (31.7, 4.9), (32.1, 5.2), (33.0, 5.2), (33.2, 4.9), (30.6, 0.5), (30.6, 0.0)])

WHEELS_FT = {'M': (1.10, 0.48), 'T': (0.80, 0.33)}
GEAR = dict(main=[dict(pivot=(12.9, 6.3, -0.55), axle=(13.6, 6.3, -2.9), fold='in', door=True)],
            nose=dict(pivot=(3.9, 0.0, -2.0), axle=(3.4, 0.0, -3.2), fold='aft'))
GZ = -4.0
PROPS = []
# MiG-17 canopy (M17 units): windscreen base fwd 32 up 6 -> s 4.6 z 2.45; rear fwd 13 -> s 13.2; top up 10 -> z 3.85
CK = dict(donor='M17', kx=1.25, ky=1.38, kz=1.06, s0=4.6, z0=2.45, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
# 2 x 400 l drop tanks (or 2 x FAB-100/250) under the wings at |x| ~9 ft
STORES = [('R', 4, 2, ST_TANK, (27, -5, -2)), ('L', 4, 1, ST_TANK, (-27, -5, -2))]

OVL = dict(img='/mnt/project-files/korea/MIG15/ref/MIG15_line.png',
           side=dict(o=(17, 389), ppf=PPF, box=(5, 300, 350, 432)),
           top=dict(o=(17, 175.5), ppf=PPF, es=(1, 0), ea=(0, -1), box=(5, 45, 350, 335)))


# ------------------------------------------------------------------ paint (MIG15_color: bare metal, red "1051")
SILVER, SILV2, BLK, DARK, RED = 146, 147, 159, 157, 177
POLISH_BASE = SILVER                  # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)
FRAMES = (4.6, 13.8, 17.5, 20.0, 25.0)
INTAKE = 0.45


def _side(s, z, left):
    if s < INTAKE: return BLK
    if s > 27.8 and z < 1.6: return DARK                             # tail pipe
    if s < 0.70: return SILV2                                        # intake lip ring
    if s > 19.0 and z > 2.3:                                         # fin: small star, rudder hinge
        c = INS.red_star(s - 27.2, z - 4.3, 0.75, white=0.12)
        if c is not None: return c
        return seam_col(SILVER, 'L' if on(s, 30.4, 0.05) else None)
    c = INS.red_star(s - 21.0, z - 0.1, 1.15, white=0.15)          # fuselage star (white-edged red star)
    if c is not None: return c
    if text_at('1051', (s - 3.6) if left else (3.6 - s), z + 0.2, 1.7, edge=0) == 1: return RED
    k = 'L' if any(on(s, p, 0.05) for p in FRAMES) else None
    return seam_col(SILVER, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < INTAKE: return BLK
    if s > 27.8 and ax < 1.0: return DARK
    if ax < fus_w(s) + 0.15:
        return seam_col(SILVER, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 26.5 and ax < 5.4:                                         # tailplane + elevator hinge
        return seam_col(SILVER, 'L' if on(s, 31.0 + 0.25 * ax, 0.06) else None)
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05 or ax > 16.7: return SILVER
    if ax > 4.5 and any(on(ax, f, 0.07) for f in (6.8, 11.2)): return SILV2    # two wing fences (painted lines)
    c = INS.red_star(ax - 12.3, chord_s(12.3, 0.45) - s, 1.4, white=0.15)  # red stars, upper and lower, both wings
    if c is not None: return c
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(5.0, 9.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
