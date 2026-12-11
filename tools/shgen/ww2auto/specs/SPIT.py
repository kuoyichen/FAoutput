# Supermarine Spitfire FR Mk XIVe (Kuoyi's SPIT_line = FR Mk XIVe 3-view (perspective top view, used for the side
# only), SPIT_color = Hobby Search marking guide: RB188 "DL-K" 91 Sqn, West Malling 1944, dark green / ocean grey,
# medium sea grey under, sky band + spinner, C1 roundels, yellow wing LE).  Built NEW with ww2auto: Griffon long
# nose, elliptical wing (smooth tips, rule 1), outward-retracting narrow-track main gear, 5-blade Rotol prop.
# Measured on SPIT_color.png (841 x 1200): side nose LEFT, spinner tip (31, 161) 23.7 px/ft (length 32.67 ft);
# top view nose UP, spinner (415, 545) 20.0 px/ft (span 36.8 ft).
# Real: length 32 ft 8 in (9.96 m), span 36 ft 10 in (11.23 m), height 12 ft 8 in.
NAME = BASE = 'SPIT'
LENGTH = 32.7
S0 = 11.0
FUS = [(0.30, 0.35, 0.35, -0.35, 2.0, 2.0),      # spinner tip
       (1.40, 0.95, 0.80, -0.85, 2.0, 2.0),
       (2.80, 1.15, 0.85, -1.22, 2.0, 2.0),      # spinner back / cowl
       (3.75, 1.25, 1.20, -1.43, 2.1, 2.1),
       (8.00, 1.30, 1.62, -1.65, 2.2, 2.2),
       (12.6, 1.25, 1.73, -1.65, 2.2, 2.2),      # windshield base
       (13.1, 1.22, 1.73, -1.68, 5.0, 2.2),      # cockpit deck
       (16.0, 1.10, 1.95, -1.90, 5.0, 2.2),
       (16.5, 1.08, 2.45, -1.92, 2.2, 2.2),      # turtle deck behind the hood
       (21.7, 0.85, 2.15, -1.15, 2.1, 2.1),
       (27.0, 0.50, 1.94, -0.45, 2.0, 2.0),
       (32.6, 0.08, 1.50, 0.10, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(6.0))
def _z(h): return -1.45 + (h - 1.6) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.6, 8.50, 15.80, 1.10), (6.75, 8.25, 15.50, 0.95), (13.25, 8.65, 14.00, 0.60), (16.25, 9.25, 12.75, 0.42),
         (17.6, 9.85, 11.85, 0.33), (18.2, 10.40, 11.20, 0.28), (18.4, 10.75, 10.85, 0.26)]]
AIL_X = (10.5, 16.8)

FINS = [dict(x=0.0, hinge=30.8,
             out=[(27.3, 1.94), (27.9, 2.79), (28.7, 3.63), (29.1, 4.6), (29.9, 5.32), (31.2, 5.02), (32.3, 3.65),
                  (32.7, 1.73), (32.4, 0.89), (32.0, -0.10), (30.8, 0.10), (29.5, 1.0)])]
TP = dict(z=0.65, hinge=30.3, x0=0.3, lens=False,
          out=[(27.4, 0.0), (27.4, 1.0), (27.8, 3.0), (28.6, 4.4), (29.5, 5.05), (30.5, 4.7), (31.3, 3.5),
               (31.8, 1.5), (31.9, 0.0)])

WHEELS_FT = {'M': (1.15, 0.33), 'T': (0.40, 0.15)}
GEAR = dict(main=[dict(pivot=(9.0, 3.2, -1.7), axle=(8.4, 2.9, -5.7), fold='out', shift=2)],
            tail=dict(pivot=(30.5, -0.3), len=1.0, fixed=True))
GZ = -6.85
PROPS = [dict(s=1.4, x=0.0, z=0.0, R=5.2, n=5, col=159, tip=187)]       # Rotol 5-blade, 10 ft 5 in
CK = dict(kx=0.72, ky=0.85, kyg=0.85, kz=0.55, s0=12.6, z0=1.73, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = [('C', 3, 1, ST_BOMB, (0, -7, 0)), ('R', 4, 2, ST_BOMB, (24, -5, 0)), ('L', 4, 1, ST_BOMB, (-24, -5, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/SPIT/ref/SPIT_color.png',
           side=dict(o=(31, 161), ppf=23.7, box=(0, 20, 841, 240)),
           top=dict(o=(415, 545), ppf=20.0, es=(0, 1), ea=(1, 0), box=(0, 530, 841, 1200)))


# ------------------------------------------------------------------ paint
DGN, OGY, MSG, SKY, BLK, YEL = 107, 155, 151, 98, 159, 187
FRAMES = (2.8, 7.0, 12.6, 16.5, 21.7)


def _camo(s, a): return DGN if mottle(s * 0.5, a * 0.5, 9, 1.6, 0.5) else OGY


def _code(s, z, left):
    """DL (roundel) K on both sides; port reads DL forward, starboard K forward"""
    c = INS.raf_roundel(s - 21.3, z - 0.3, 1.45, 'C1')
    if c is not None: return c
    marks = [('DL', 17.6), ('K', 24.8)] if left else [('K', 17.8), ('DL', 25.0)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.3, 1.9, edge=0)
        if t == 1: return SKY
    t = text_at('RB188', (s - 27.0) if left else (27.0 - s), z - 0.3, 0.5, edge=0)
    if t == 1: return BLK
    return None


def _side(s, z, left):
    if s < 2.8: return SKY                                          # sky spinner
    if 25.7 < s < 27.0 and z > -0.4: return SKY                     # sky band
    c = INS.raf_fin_flash(s - 29.5, z - 2.2, 1.7, 2.4)
    if c is not None and s > 29.3 and z > 2.0: return c
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > -0.6 + 0.03 * s
    base = _camo(s, z * 1.6) if upper else MSG
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 30.8, 0.05) and z > 1.9: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.8: return SKY
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if 25.7 < s < 27.0 and not bottom: return SKY
        return MSG if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 27.0:
        base = MSG if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 30.3, 0.06) and ax > 0.5 else None)
    if not bottom and ax > 6.5 and s < chord_s(ax, 0.0) + 0.35: return YEL       # yellow LE strip
    c = INS.raf_roundel(s - chord_s(13.0, 0.45), ax - 13.0, 2.4 if not bottom else 1.6, 'B' if not bottom else 'C1')
    if c is not None: return c
    base = MSG if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(6.75, 13.25)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
