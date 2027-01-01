# Heinkel He 162 A-2 Spatz / Volksjaeger (Kuoyi's HE162_line = He 162 3-view, HE162_color = profile of W.Nr. 120074
# "11", Staffelkapitaen 3./JG 1, Leck, April-May 1945: RLM 81/82 green upper, 76 light blue under, red arrow + red/
# white nose, yellow intake ring, white "11", late Balkenkreuze; the fin swastika is NOT drawn).  Built NEW with
# ww2auto: slim fuselage, shoulder wing, BMW 003 pod on the back (lathe_body + pylon), twin fins on the tailplane tips
# (the real tailplane anhedral is left flat: thin two-sided tail rule), tricycle gear, no prop.
# Measured on HE162_line.png (250 x 198, small): side nose LEFT, tip (20, 33) 5.56 px/ft (length 29.7 ft); top view
# nose LEFT, tip (20, 122.5) 5.56 px/ft (span 23.0 ft drawn, real 23.6 ft).
# Real: length 9.05 m (29.7 ft), span 7.2 m (23.6 ft), height 2.6 m.
NAME = BASE = 'HE162'
LENGTH = 29.7
S0 = 14.0
FUS = [(0.30, 0.25, 0.25, -0.25, 2.0, 2.0),      # nose tip
       (1.80, 0.95, 0.90, -0.90, 2.0, 2.0),
       (3.10, 1.30, 1.26, -1.17, 2.2, 2.1),      # windshield base
       (3.60, 1.35, 1.26, -1.20, 5.0, 2.1),      # cockpit deck
       (8.10, 1.45, 1.35, -1.26, 5.0, 2.1),
       (8.60, 1.45, 1.50, -1.28, 2.2, 2.1),
       (12.6, 1.45, 1.60, -1.35, 2.2, 2.1),
       (17.1, 1.20, 1.26, -0.90, 2.1, 2.0),
       (20.7, 0.90, 1.00, -0.45, 2.0, 2.0),
       (26.0, 0.55, 0.90, 0.00, 2.0, 2.0),
       (29.6, 0.25, 0.70, 0.36, 2.0, 2.0)]
K_FUS = 10

SPAN_K = 11.8 / 11.6
DH = np.tan(np.radians(3.0))
def _z(h): return 1.15 + (h - 1.4) * DH
def _te(h): return 18.9 - 0.48 * (h - 1.5)
WING = [(h * SPAN_K if h > 2 else h, le, te, t, _z(h * SPAN_K if h > 2 else h)) for h, le, te, t in
        [(1.4, 11.70, 18.90, 0.90), (5.0, 11.70, _te(5.0), 0.75), (10.0, 11.75, _te(10.0), 0.50),
         (10.9, 11.85, _te(10.9), 0.42), (11.4, 12.10, 14.15, 0.36), (11.6, 12.50, 13.80, 0.32)]]
AIL_X = (6.5, 10.9)

TP_X = 6.0
FINS = [dict(x=sx * TP_X, hinge=28.6,
             out=[(26.6, -0.6), (26.6, 4.4), (27.0, 5.0), (29.0, 5.0), (29.5, 4.6), (29.5, -0.3), (29.1, -0.8),
                  (27.0, -0.9)]) for sx in (1, -1)]
TP = dict(z=0.4, hinge=28.6, x0=0.3, lens=False,
          out=[(25.4, 0.0), (25.4, 1.0), (26.4, 2.5), (26.6, TP_X), (29.6, TP_X), (29.8, 0.0)])

WHEELS_FT = {'M': (1.00, 0.33), 'T': (0.70, 0.25)}
GEAR = dict(main=[dict(pivot=(12.4, 1.3, -1.0), axle=(13.2, 2.6, -2.5), fold='fwd', door=True)],
            nose=dict(pivot=(5.0, 0.0, -0.8), axle=(4.4, 0.0, -2.8), fold='aft'))
GZ = -3.5
PROPS = []
CK = dict(kx=0.85, ky=0.9, kyg=0.9, kz=0.7, s0=3.1, z0=1.26, pilots=[0.0], ws=0.9, snap=0.9, pz=0.1)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/HE162/ref/HE162_line.png',
           side=dict(o=(20, 33), ppf=5.56, box=(0, 0, 195, 62)),
           top=dict(o=(20, 122.5), ppf=5.56, box=(0, 58, 195, 192)))

POD_Z = 3.3
POD = [(9.4, 1.00, 1.00), (10.2, 1.42, 1.42), (13.5, 1.50, 1.50), (17.5, 1.35, 1.35), (19.6, 0.95, 0.95),
       (20.7, 0.55, 0.55)]


def EXTRA(M):
    """BMW 003 pod on the back + its pylon"""
    lathe_body(M, POD, 0.0, POD_Z, K=10, nose=0.15, tail=0.3)
    box_loft(M, [(11.0, -0.3, 0.3, 1.2, POD_Z - 1.2), (17.8, -0.3, 0.3, 1.1, POD_Z - 1.2)])


# ------------------------------------------------------------------ paint
C81, C82, C76, RED, WHT, YEL, BLK = 110, 104, 129, 177, 144, 187, 159


def _camo(s, a): return C82 if mottle(s, a, 6, 1.3, 0.42) else C81


def _pod(s):
    if s < 10.1: return YEL if s > 9.7 else BLK                         # intake ring
    if s > 19.9: return 157                                             # exhaust
    return 104                                                          # solid body green, no panel lines (Kuoyi 2026-12-14)


def _side(s, z, left):
    if z > 1.75 + 0.05 * max(0.0, s - 18.0) and 9.3 < s < 20.8: return _pod(s)
    if s < 1.2: return RED if s < 0.6 else WHT                          # red / white nose
    if abs(z + 0.1 - 0.25 * (s - 1.2)) < 0.12 and s < 4.0: return RED   # red arrow shaft
    t = text_at('11', (s - 14.0) if left else (14.0 - s), z - 0.0, 1.5, edge=0)
    if t == 1: return WHT
    c = INS.balkenkreuz(s - 23.0, z - 0.45, 0.85, 'late')
    if c is not None: return c
    base = _camo(s, z) if z > -0.5 + 0.03 * s else C76
    k = 'F' if any(on(s, p, 0.05) for p in (3.1, 8.6, 17.1, 22.0)) else None
    if on(s, 28.6, 0.05) and abs(z - 2.0) < 3.0: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if not bottom and ax < 1.6 and 9.3 < s < 20.8: return _pod(s)
    if s < 1.2: return RED if s < 0.6 else WHT
    base = C76 if bottom else _camo(s, ax)
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return base
    if s > 25.0: return seam_col(base, 'L' if on(s, 28.6, 0.06) and ax > 0.3 else None)
    c = INS.balkenkreuz(s - chord_s(7.5, 0.45), ax - 7.5, 1.3, 'late' if not bottom else 'early')
    if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.0,)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
