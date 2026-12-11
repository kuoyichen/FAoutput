# Messerschmitt Bf 110 D-3 (Kuoyi's ME110_line = Bf 110 C/D 3-view, ME110_color = Bf 110 D-3 "3U+DT" 9./ZG 26,
# Africa 1941: RLM 71/02 upper splinter, RLM 65 sides and under with dense 02/71 mottle, yellow under the nose and
# engine cowlings).  Built NEW with ww2auto: twin DB 601 nacelles (EXTRA + NACELLES), two props, twin fins at the
# tailplane tips, long 2-seat canopy, gear retracting aft into the nacelles.
# Measured on ME110_line.jpg: side nose to the RIGHT, nose tip (350.3, 50.6) 7.18 px/ft (z 0 = nose centre);
# top view nose DOWN, centre x 206.5, nose y 378, 7.5 px/ft; front centre 206.5, z 0 at y 427.4.
# Real: length 12.07 m (39.6 ft), span 16.25 m (53.3 ft).  Fin swastika left out (as on every build).
NAME = BASE = 'ME110'
LENGTH = 39.6
S0 = 12.5
FUS = [(0.10, 0.30, 0.30, -0.30, 2.0, 2.0),
       (0.60, 0.75, 0.70, -0.75, 2.0, 2.0),
       (1.95, 1.17, 1.30, -1.74, 2.0, 2.2),
       (3.70, 1.45, 1.82, -2.20, 2.1, 2.3),
       (4.90, 1.60, 1.95, -2.40, 2.2, 2.4),      # windshield base
       (5.40, 1.65, 1.90, -2.50, 5.0, 2.5),      # long 2-seat canopy deck
       (10.0, 1.85, 1.90, -2.60, 5.0, 2.6),
       (16.9, 1.85, 1.90, -2.20, 5.0, 2.5),
       (17.5, 1.80, 2.90, -2.15, 2.1, 2.4),
       (19.4, 1.70, 2.83, -1.95, 2.0, 2.3),
       (23.7, 1.25, 2.60, -1.31, 2.0, 2.1),
       (28.1, 0.95, 2.40, -0.88, 2.0, 2.0),
       (33.7, 0.70, 2.15, -0.35, 2.0, 2.0),
       (36.8, 0.50, 2.00, 0.00, 2.0, 2.0),
       (39.3, 0.10, 1.60, 0.60, 2.0, 2.0)]
K_FUS = 10


def _z(h): return -1.5 + (h - 2.0) * 0.113


def _te(h): return 19.2 - (h - 2.0) * 0.153


WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.0, 10.4, _te(2.0), 1.35), (5.3, 10.4, _te(5.3), 1.26), (7.4, 10.4, _te(7.4), 1.20), (14.0, 10.4, _te(14.0), 0.95),
         (20.9, 10.4, _te(20.9), 0.70), (25.0, 10.5, _te(25.0), 0.55), (25.9, 10.8, 15.2, 0.48), (26.65, 11.6, 14.8, 0.44)]]
AIL_X = (17.0, 25.0)

_FIN = [(35.6, 0.30), (35.4, 1.50), (35.5, 3.50), (35.9, 4.50), (36.7, 5.00), (38.0, 5.05), (39.0, 4.60), (39.6, 3.50),
        (39.6, 0.80), (39.2, 0.20), (38.2, -0.20), (36.8, -0.10)]
FINS = [dict(x=7.5, hinge=38.0, out=_FIN), dict(x=-7.5, hinge=38.0, out=_FIN)]
TP = dict(z=1.95, hinge=37.7, x0=0.3, lens=False,
          out=[(35.3, 0.0), (35.3, 7.0), (35.5, 7.5), (39.2, 7.5), (39.4, 7.0), (39.4, 0.0)])

NAC_X, NAC_Z = 7.4, -0.2
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.6, r=2.4, s0=2.0, s1=18.6)]
WHEELS_FT = {'M': (1.53, 0.55), 'T': (0.40, 0.15)}
GEAR = dict(main=[dict(pivot=(12.0, NAC_X, -1.6), axle=(11.0, NAC_X, -5.47), fold='aft', door=False)],
            tail=dict(pivot=(36.8, -0.2), len=1.1))
GZ = -7.0
PROPS = [dict(s=4.1, x=NAC_X, z=NAC_Z, R=4.92, n=3, col=110), dict(s=4.1, x=-NAC_X, z=NAC_Z, R=4.92, n=3, col=110)]
CK = dict(kx=0.73, ky=0.85, kyg=1.73, kz=0.89, s0=4.9, z0=1.9, pilots=[0.0, 7.0], ws=0.95, snap=0.9, pz=0.1, frames=True, back=[1])
STORES = [('C', 3, 1, ST_BOMB, (0, -8, 0)), ('R', 4, 2, ST_TANK, (40, -3, 0)), ('L', 4, 1, ST_TANK, (-40, -3, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/ME110/ref/ME110_line.jpg',
           side=dict(o=(350.3, 50.6), ppf=7.18, es=(-1, 0), box=(55, 10, 360, 80)),
           top=dict(o=(206.5, 378), ppf=7.5, es=(0, -1), ea=(1, 0), box=(0, 75, 414, 375)))


NAC_PROF = [(2.3, 0.45, 0.45, 0.0), (3.1, 0.80, 0.80, 0.0), (3.3, 1.35, 1.55, -0.15),
            (6.0, 1.77, 1.95, -0.55), (10.4, 1.70, 2.25, -0.85), (18.4, 0.40, 0.60, -0.10)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF)


# ------------------------------------------------------------------ paint
G71, R02, B65, YEL, BLK, WHT = 108, 150, 130, 187, 159, 144


def _splinter(s, a): return splinter(s, a, G71, R02, seed=3, cell=3.4)


def _mott(s, z):
    if mottle(s, z, 3, 0.35, 0.30): return R02
    if mottle(s, z, 8, 0.28, 0.12): return G71
    return B65


def _code(s, z, left):
    """3U + DT (left side reads nose->tail; right side DT forward of the cross, 3U aft)"""
    c = INS.balkenkreuz(s - 28.5, z - 0.8, 1.3, 'early')
    if c is not None: return c
    marks = [('3U', 24.6, BLK), ('D', 31.4, YEL), ('T', 33.0, BLK)] if left else \
            [('T', 23.6, BLK), ('D', 25.2, YEL), ('3U', 32.4, BLK)]
    for txt, sc, col in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.8, 1.9)
        if t == 1: return col
        if t == 3: return WHT
    return None


def _side(s, z, left):
    if s < 2.0 and z > -1.0: return WHT                              # white nose tip (D-3 in Africa)
    nac = abs(z - NAC_Z) < 2.6 and 2.0 < s < 18.6 and z < 1.4
    if nac and s < 3.1: return G71                                  # spinners
    if s < 7.0 and z < -1.4: return YEL                             # yellow under the nose / cowls
    c = _code(s, z, left)
    if c is not None: return c
    if z > 2.3 and s < 20: base = _splinter(s, z)
    else: base = _mott(s, z)
    k = 'F' if any(on(s, p, 0.06) for p in (4.9, 17.5, 23.7, 33.7)) else None
    if on(s, 38.0, 0.06) and z > 0.4: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.0 and ax < 1.0: return WHT
    if abs(ax - NAC_X) < 0.9 and 2.0 <= s < 3.1: return G71
    if bottom and (s < 7.0 and (ax < 1.8 or abs(ax - NAC_X) < 1.9)): return YEL
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return B65 if bottom else _splinter(s, ax)
    if s > 35.0:
        base = B65 if bottom else _splinter(s, ax)
        return seam_col(base, 'L' if on(s, 37.7, 0.07) and ax > 0.35 else None)
    c = INS.balkenkreuz(s - chord_s(19.5, 0.42), ax - 19.5, 1.55, 'early')
    if c is not None: return c
    base = B65 if bottom else _splinter(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(10.2, 14.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
