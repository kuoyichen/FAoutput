# Hawker Typhoon Mk IA (Kuoyi's TYPH_line = Typhoon Mk IB 3-view (side nose LEFT, top nose LEFT, front),
# TYPH_color = Typhoon Mk IA profile: ocean grey / dark green, medium sea grey under, sky band + spinner, code "AA",
# C1 fuselage roundel, B upper-wing roundels (yellow outline), car-door canopy).  Built NEW with ww2auto: Napier
# Sabre deep chin radiator nose, thick wing with dihedral, wide-track inward-retracting gear, retractable tail wheel,
# 3-blade de Havilland prop (14 ft).  Mk IA = 12 x .303 Browning.
# Measured on TYPH_line.jpg (400 x 571): side view nose LEFT, spinner tip (42, 46) 9.59 px/ft; top view nose LEFT,
# spinner tip (57, 281) 9.28 px/ft (span 41.6 ft = 388 px).
# Real: length 31 ft 11.5 in (9.73 m), span 41 ft 7 in (12.67 m), height 15 ft 3.5 in.
NAME = BASE = 'TYPH'
LENGTH = 31.9
S0 = 11.0
FUS = [(0.25, 0.35, 0.35, -0.35, 2.0, 2.0),      # spinner tip
       (1.95, 1.35, 1.15, -1.25, 2.0, 2.0),      # spinner back
       (3.40, 1.70, 1.46, -1.75, 2.1, 2.4),      # chin radiator
       (6.00, 1.95, 1.67, -2.15, 2.2, 2.6),
       (8.65, 2.00, 1.77, -2.40, 2.3, 2.5),
       (9.70, 2.02, 1.85, -2.50, 2.3, 2.4),      # windshield base
       (10.2, 2.02, 1.90, -2.55, 5.0, 2.4),      # cockpit deck (F51 glass + pilot)
       (13.4, 1.90, 1.85, -2.50, 5.0, 2.3),
       (15.4, 1.78, 1.60, -2.35, 2.1, 2.2),
       (18.1, 1.42, 1.25, -2.05, 2.0, 2.1),
       (20.8, 1.20, 1.00, -1.82, 2.0, 2.0),
       (26.2, 0.75, 0.55, -1.50, 2.0, 2.0),
       (28.9, 0.48, 0.30, -1.30, 2.0, 2.0),
       (31.4, 0.12, -0.10, -0.80, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(5.5))
def _z(h): return -2.2 + max(0.0, h - 2.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.0, 6.50, 14.20, 1.60), (3.3, 6.20, 13.55, 1.55), (6.0, 6.05, 13.00, 1.40), (9.0, 6.10, 12.30, 1.25),
         (12.0, 6.30, 11.90, 1.10), (15.0, 6.55, 11.65, 0.95), (18.0, 6.90, 11.40, 0.75), (19.7, 7.60, 11.40, 0.62),
         (20.5, 8.60, 11.25, 0.55), (20.85, 10.00, 10.90, 0.50)]]
AIL_X = (13.5, 19.8)
FLAP = dict(x0=2.0, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=29.4,
             out=[(25.9, 0.60), (26.9, 2.70), (27.9, 3.95), (29.2, 4.48), (30.55, 4.27), (31.6, 3.23), (31.9, 1.67),
                  (31.9, -0.90), (31.3, -1.85), (30.2, -2.15), (29.2, -2.0), (28.0, -1.6)])]
TP = dict(z=-0.1, hinge=28.6, x0=0.3, lens=False,
          out=[(25.6, 0.0), (25.6, 1.0), (25.9, 4.5), (26.4, 6.4), (27.3, 7.2), (28.5, 7.15), (29.8, 6.4), (30.6, 4.5),
               (30.7, 1.5), (30.7, 0.0)])

WHEELS_FT = {'M': (1.30, 0.45), 'T': (0.45, 0.17)}
GEAR = dict(main=[dict(pivot=(8.0, 6.8, -1.8), axle=(7.4, 6.8, -6.6), fold='in', door=True)],
            tail=dict(pivot=(27.5, -1.4), len=1.3))
GZ = -7.9
PROPS = [dict(s=0.8, x=0.0, z=0.0, R=7.0, n=3, col=159, tip=187)]       # de Havilland 3-blade, 14 ft
CK = dict(kx=0.82, ky=1.05, kyg=1.05, kz=0.58, s0=9.7, z0=1.85, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('R', 2, 1, ST_BOMB, (36, -5, 0)), ('L', 2, 1, ST_BOMB, (-36, -5, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/TYPH/ref/TYPH_line.jpg',
           side=dict(o=(42, 46), ppf=9.59, box=(30, 0, 370, 85)),
           top=dict(o=(57, 281), ppf=9.28, box=(40, 80, 370, 480)))


# ------------------------------------------------------------------ paint
DGN, OGY, MSG, SKY, BLK, YEL = 107, 155, 151, 98, 159, 187
FRAMES = (1.95, 6.0, 9.7, 15.4, 20.8)


def _camo(s, a):
    """day fighter scheme: dark green / ocean grey in broad sweeping bands"""
    return DGN if np.sin(s * 0.38 - a * 0.50 + 0.7 * np.sin(a * 0.6 + s * 0.15)) > -0.1 else OGY


def _code(s, z, left):
    c = INS.raf_roundel(s - 21.6, z - 0.0, 1.55, 'C1')
    if c is not None: return c
    sc = 18.3 if left else 24.9
    t = text_at('AA', (s - sc) if left else (sc - s), z - 0.0, 1.6, edge=0)
    if t == 1: return SKY
    return None


def _side(s, z, left):
    if s < 1.95: return SKY                                         # sky spinner
    if 24.2 < s < 25.4: return SKY                                  # sky band
    if 28.2 < s < 29.4 and z > 0.4:                                 # fin flash (red fwd)
        c = INS.raf_fin_flash(s - 28.2, z - 0.4, 1.2, 2.6)
        if c is not None: return c
    c = _code(s, z, left)
    if c is not None: return c
    if 2.4 < s < 6.6 and 0.25 < z < 0.65:                          # Sabre exhaust stubs
        k = (s - 2.4) / (4.2 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    upper = z > -1.0 + 0.02 * s
    base = _camo(s, z * 1.4) if upper else MSG
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 29.4, 0.05) and z > 0.2: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.95: return SKY
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if 24.2 < s < 25.4 and not bottom: return SKY
        return MSG if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 25.4:
        base = MSG if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 28.6, 0.06) and ax > 0.45 else None)
    if not bottom:
        c = INS.raf_roundel(s - chord_s(15.5, 0.45), ax - 15.5, 2.25, 'B')
        if c is not None: return c
        if np.hypot(s - chord_s(15.5, 0.45), ax - 15.5) < 2.5: return YEL     # yellow outline (1942)
    base = MSG if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(6.0, 11.4)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
