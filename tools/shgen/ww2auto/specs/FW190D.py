# Fw 190 D-9 (Kuoyi's FW190D9_Line / FW190D9_color, 2026-12-11).  Official name FW190D (8.3: FW190D_S etc. fit).
# Built NEW with ww2auto (no FA stock Fw 190 shape; the Bf 109 generator pipeline): measured on his D-9 3-view
# (side: spinner tip x 182, 8.65 px/ft; top: span 290 px), real length 10.19 m (33.4 ft), span 10.5 m (34.5 ft).
# Paint: Eduard "White 12" (JV 44 style): RLM 76 sides / under with grey-green mottle, RLM 75 / 83 upper camouflage,
# yellow + red fuselage band, black spinner with white spiral, outline crosses on top, black crosses under.
NAME = BASE = 'FW190D'
LENGTH = 33.4
S0 = 9.5
FUS = [(0.10, 0.30, 0.30, -0.30, 2.0, 2.0),      # spinner (blunt, D-9 VS 111)
       (0.40, 0.66, 0.66, -0.66, 2.0, 2.0),
       (0.95, 0.86, 0.86, -0.86, 2.0, 2.0),      # spinner base
       (1.05, 1.36, 1.42, -1.42, 2.0, 2.0),      # annular radiator ring (cowl front)
       (2.4, 1.42, 1.52, -1.50, 2.1, 2.1),
       (5.0, 1.42, 1.58, -1.50, 2.2, 2.1),
       (8.0, 1.40, 1.62, -1.46, 2.3, 2.2),
       (11.0, 1.38, 1.64, -1.43, 2.4, 2.2),
       (12.7, 1.35, 1.64, -1.41, 2.4, 2.2),      # windshield base
       (13.4, 1.33, 1.58, -1.40, 5.0, 2.2),      # cockpit deck (F51 glass + pilot sit on it)
       (16.5, 1.27, 1.58, -1.35, 5.0, 2.2),
       (18.6, 1.20, 1.62, -1.27, 5.0, 2.2),
       (19.2, 1.16, 2.05, -1.24, 2.0, 2.2),      # behind the hood
       (21.5, 1.02, 1.95, -1.08, 2.1, 2.2),
       (24.0, 0.86, 1.80, -0.90, 2.1, 2.2),
       (26.8, 0.66, 1.54, -0.66, 2.1, 2.1),
       (29.0, 0.48, 1.45, -0.40, 2.0, 2.0),
       (30.8, 0.32, 1.40, -0.05, 2.0, 2.0),
       (31.9, 0.16, 1.36, 0.30, 2.0, 2.0)]
K_FUS = 14

DH = np.tan(np.radians(6.0))
def _z(x): return -1.05 + (x - 1.3) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(1.3, 6.0, 14.1, 1.15), (4.6, 6.9, 13.9, 0.95), (7.6, 7.4, 13.75, 0.80), (11.2, 7.75, 13.3, 0.62),
         (14.2, 8.1, 12.6, 0.48), (15.8, 8.4, 12.0, 0.38), (16.6, 9.0, 11.6, 0.28), (17.15, 9.75, 11.0, 0.18)]]
AIL_X = (9.0, 16.0)

FINS = [dict(x=0.0, hinge=31.6,
             out=[(27.3, 1.45), (28.4, 2.30), (29.4, 3.30), (30.2, 4.20), (30.9, 4.85), (31.5, 5.15), (32.1, 5.22),
                  (32.7, 5.05), (33.15, 4.55), (33.4, 3.70), (33.45, 2.60), (33.35, 1.50), (33.05, 0.75), (32.5, 0.40),
                  (31.6, 0.42)])]
TP = dict(z=1.05, hinge=30.4, x0=0.45, lens=False,
          out=[(27.7, 0.0), (27.35, 1.5), (27.25, 3.0), (27.35, 4.4), (27.7, 5.35), (28.3, 5.85), (29.1, 6.0),
               (29.9, 6.0), (30.7, 5.8), (31.3, 5.2), (31.6, 4.2), (31.7, 2.5), (31.6, 0.6), (31.5, 0.0)])

WHEELS_FT = {'M': (1.15, 0.30), 'T': (0.55, 0.17)}
GEAR = dict(main=[dict(pivot=(9.6, 5.5, -1.75), axle=(7.4, 5.85, -5.15), fold='in', shift=2)],
            tail=dict(pivot=(31.0, -0.4), len=1.75))
GZ = -6.3
PROPS = [dict(s=0.9, x=0.0, z=0.0, R=5.74, n=3, col=111)]
CK = dict(kx=0.78, ky=0.84, kz=0.95, s0=12.7, z0=1.52, pilots=[0.0], ws=0.62, snap=0.9)
STORES = [('C', 3, 1, ST_TANK, (0, -6, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/FW190D/ref/FW190D_line.jpg',
           side=dict(o=(182, 64), ppf=8.65, box=(170, 10, 480, 140)),
           top=dict(o=(28, 189), ppf=8.65, ppa=8.4, box=(15, 35, 330, 345)))


def EXTRA(M):
    # supercharger intake bulge, right side of the cowling
    box_loft(M, [(5.6, 1.30, 1.45, -0.05, 0.35), (6.0, 1.30, 1.62, -0.10, 0.45), (8.4, 1.28, 1.60, -0.10, 0.45),
                 (8.9, 1.28, 1.40, 0.0, 0.30)])


# ------------------------------------------------------------------ paint
GREY76, GREY75, GREEN83, DARK81 = 129, 152, 108, 109
YEL, RED, BLK, WHT = 187, 178, 159, 144


def _spiral(s, a):                          # black spinner with a white spiral
    return WHT if ((s * 2.2 + a * 0.9) % 1.0) < 0.28 else BLK


def _demarc(s): return float(np.interp(s, [1, 9, 13, 19, 24, 30], [0.7, 0.9, 1.25, 1.1, 0.95, 0.9]))


def _band(s): return YEL if 23.8 <= s < 25.2 else RED if 25.2 <= s < 27.0 else None


FRAMES = (12.7, 18.9, 21.2, 23.8, 27.0, 29.3)


def _side(s, z, left):
    if s < 0.95: return _spiral(s, z)
    if s < 1.6: return BLK
    b = _band(s)
    if b: return b
    c = INS.balkenkreuz(s - 20.8, z - 0.15, 1.2, 'early')
    if c is not None: return c
    t = text_at('12', (s - 17.7) if left else (17.7 - s), z - 0.15, 1.75)   # right side read from the right
    if t: return WHT if t == 1 else BLK
    if 4.6 < s < 8.9 and -0.45 < z < -0.05:                        # exhaust stacks (6 each side)
        k = (s - 4.6) / (4.3 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    if s > 27.0:                                                    # fin / rudder: mottled grey
        base = GREY76
        if mottle(s, z, 3, 0.45, 0.30): base = GREY75
        if mottle(s, z, 7, 0.35, 0.12): base = GREEN83
    elif z > _demarc(s): base = DARK81 if mottle(s, z, 1, 1.6, 0.55) else GREEN83
    else:
        base = GREY76
        if z > _demarc(s) - 0.8 and mottle(s, z, 2, 0.4, 0.25): base = GREY75
    k = None
    if s < 9.6:
        if 1.6 < s < 9.5 and on(z, 0.6, 0.06): k = 'L'
        if any(on(s, p, 0.06) for p in (1.65, 5.2, 9.5)): k = 'L'
    elif any(on(s, p, 0.06) for p in FRAMES): k = 'F'
    elif 19 < s < 30 and on(z, 0.35, 0.05): k = 'F'
    if on(s, 31.6, 0.06) and z > 0.4: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 0.95: return _spiral(s, ax)
    if s < 1.6: return BLK
    on_fus = ax < fus_w(s) + 0.2
    if on_fus:
        b = _band(s)
        if b: return b
        if bottom: base = GREY76
        else: base = DARK81 if mottle(s, ax, 1, 1.6, 0.55) else GREEN83
        k = 'F' if any(on(s, p, 0.06) for p in FRAMES) or (s < 9.5 and on(ax, 0.45, 0.08) and not bottom) else None
        return seam_col(base, k)
    if s > 26:                                                      # tailplane
        base = GREY76 if bottom else (GREY75 if mottle(s, ax, 5, 0.9, 0.5) else GREEN83)
        return seam_col(base, 'L' if on(s, 30.4, 0.07) and ax > 0.45 else None)
    if bottom:
        c = INS.balkenkreuz(s - chord_s(11.0, 0.45), ax - 11.0, 1.15, 'early', C=dict(white=BLK, black=BLK))
        if c is not None: return c
        base = GREY76
    else:
        c = INS.balkenkreuz(s - chord_s(10.8, 0.45), ax - 10.8, 1.1, 'late')
        if c is not None: return c
        base = GREY75 if mottle(s * 0.8, ax, 4, 2.2, 0.5) else GREEN83
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.6, 7.6, 12.8)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
