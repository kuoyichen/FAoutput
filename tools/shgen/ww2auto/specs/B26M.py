# Martin B-26B Marauder (Kuoyi 2026-12-17: B26M_line = Martin B-26 Marauder 3-view with section cuts, B26M_color =
# photo of the B-26B "Valkyrie" 42-95864 / 71-B: olive drab with neutral grey under, D-Day invasion stripes on the
# wings and the rear fuselage, white star-and-bar, "71" / "B" codes, light group triangle on the fin with the yellow
# serial 295864, red "Valkyrie" nose art).  Name B26M: JKP601 already has B26.PT = Douglas B-26K Invader.
# Built NEW with ww2auto: round cigar fuselage with the glazed bombardier nose, side-by-side cockpit as window panes
# in the skin (Kuoyi 2026-12-15 rule for bombers: no bolted-on canopy), dorsal Martin turret, tail turret glazing,
# mid wing, two R-2800 nacelles under the wing running past the trailing edge, 4-blade props, single tall fin,
# tricycle gear (main legs aft into the nacelles, nose leg aft).
# Measured on B26M_line.png (362 x 552): side nose LEFT, nose (27, 70) 4.72 px/ft (length 58.25 ft); top view nose
# DOWN, nose (178, 424) 4.72 px/ft along s, 4.79 px/ft across (span 71 ft); front view: dihedral 2.7 deg, nacelle
# centres 11.1 ft out and 1.3 ft under the fuselage centre line.
# Real: length 58 ft 3 in (17.75 m), span 71 ft 0 in (21.64 m), height 21 ft 6 in.
NAME = BASE = 'B26M'
LENGTH = 58.25
S0 = 24.0
FUS = [(0.15, 0.35, 0.45, -0.35, 2.0, 2.0),      # glazed nose tip
       (1.70, 1.50, 1.90, -1.70, 2.0, 2.0),
       (3.80, 2.40, 2.75, -2.75, 2.0, 2.0),      # end of the glazed nose
       (5.90, 3.15, 3.30, -3.40, 2.0, 2.0),
       (8.00, 3.50, 3.60, -3.80, 2.2, 2.0),      # windscreen base (crease)
       (9.30, 3.55, 4.70, -3.90, 2.4, 2.0),      # windscreen top
       (13.5, 3.75, 4.80, -4.00, 2.3, 2.0),
       (17.0, 3.90, 4.20, -4.10, 2.0, 2.0),
       (26.0, 4.00, 3.90, -4.20, 2.0, 2.0),
       (36.7, 3.40, 3.10, -4.10, 2.0, 2.0),
       (42.0, 2.90, 2.60, -3.60, 2.0, 2.0),
       (47.2, 2.30, 2.50, -2.50, 2.0, 2.0),
       (52.5, 1.40, 2.10, -1.50, 2.0, 2.0),
       (55.7, 0.90, 1.50, -1.20, 2.0, 2.0),
       (58.0, 0.30, 0.60, -0.50, 2.0, 2.0)]
K_FUS = 8
ORDER_EPS = 2.5

DH = np.tan(np.radians(2.7))
def _z(h): return -0.3 + (h - 4.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(4.0, 21.0, 33.1, 2.10), (11.1, 21.3, 32.0, 1.85), (14.2, 21.6, 31.8, 1.70), (22.5, 22.5, 30.7, 1.35),
         (30.9, 23.7, 29.4, 1.00), (34.0, 24.4, 28.6, 0.75), (34.8, 25.2, 27.9, 0.60), (35.4, 26.0, 27.2, 0.50)]]
AIL_X = (22.5, 32.0)
FLAP = dict(x0=4.0, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)

FINS = [dict(x=0.0, hinge=52.5,
             out=[(46.6, 2.5), (48.3, 8.5), (49.8, 11.7), (51.5, 13.1), (52.8, 12.9), (54.0, 11.0), (54.7, 8.5),
                  (55.3, 4.2), (55.3, 2.1), (52.0, 1.5), (49.0, 2.0)])]
TP = dict(z=1.8, hinge=53.4, x0=0.4, lens=False,
          out=[(48.3, 0.0), (48.3, 2.0), (50.0, 6.0), (51.2, 10.5), (52.2, 13.8), (53.2, 14.6), (54.6, 14.4),
               (55.4, 13.0), (55.6, 8.0), (55.9, 2.0), (55.9, 0.0)])

NAC_X, NAC_Z = 11.1, -1.3
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.2, r=2.5, s0=11.6, s1=35.8)]
WHEELS_FT = {'M': (1.80, 0.60), 'T': (1.20, 0.40)}
GEAR = dict(main=[dict(pivot=(24.0, NAC_X, -2.6), axle=(26.1, NAC_X, -6.6), fold='aft', door=False)],
            nose=dict(pivot=(8.5, 0.0, -3.5), axle=(6.4, 0.0, -7.2), fold='aft'))
GZ = -8.4
PROPS = [dict(s=11.4, x=NAC_X, z=NAC_Z, R=6.75, n=4, col=159, tip=187),
         dict(s=11.4, x=-NAC_X, z=NAC_Z, R=6.75, n=4, col=159, tip=187)]     # Curtiss Electric 13 ft 6 in
CK = None                                          # cockpit = window panes in the skin (see _cockpit)
STORES = []                                        # 4,000 lb in the internal bay

OVL = dict(img='/mnt/project-files/ww2auto/B26M/ref/B26M_line.png',
           side=dict(o=(27, 70), ppf=4.72, box=(15, 0, 315, 110)),
           top=dict(o=(178, 424), ppf=4.72, ppa=4.79, es=(0, -1), ea=(1, 0), box=(0, 145, 362, 470)))

NAC_PROF = [(11.6, 0.50, 0.50, 0.0), (12.6, 2.10, 2.10, 0.0), (13.6, 2.45, 2.45, 0.0), (20.0, 2.25, 2.55, -0.35),
            (32.0, 1.10, 1.40, -0.2), (35.8, 0.20, 0.30, 0.0)]
TUR_S, TUR_Z = 39.4, 3.2


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)
    lathe_body(M, [(38.4, 0.5, 0.5), (38.8, 1.15, 1.15), (39.4, 1.4, 1.4), (40.0, 1.15, 1.15), (40.4, 0.5, 0.5)],
               0.0, TUR_Z, K=8, nose=0.1, tail=0.1)                 # Martin 250CE dorsal turret


# ------------------------------------------------------------------ paint
OD, GREY, GLS, YEL, WHT, BLK, RED, CKG = 106, 145, 131, 187, 144, 159, 177, 158
STRIPES_FUS = (31.0, 36.0)                         # D-Day stripes on the rear fuselage (5 x 1 ft)
STRIPES_WING = (14.0, 24.0)                        # on each wing, outboard of the nacelle (5 x 2 ft)


def _roof(s):
    return float(np.interp(s, [f[0] for f in FUS], [f[2] for f in FUS]))


def _stripe(t, t0, t1):
    """5 equal D-Day stripes white / black / white / black / white between t0 and t1"""
    if not (t0 <= t < t1): return None
    return WHT if int((t - t0) / ((t1 - t0) / 5)) % 2 == 0 else BLK


def _glass(s, a):
    """glazed bombardier nose (s < 3.8) and tail turret (s > 56.0): light blue panes with dark frames"""
    if s < 3.8:
        return 157 if any(on(s, p, 0.12) for p in (1.3, 2.6)) or any(on(a, p, 0.12) for p in (-1.2, 0.0, 1.2)) else GLS
    if s > 56.0: return 157 if on(s, 57.0, 0.1) else GLS
    return None


def _cockpit(s, z):
    """side-by-side cockpit as window panes in the skin: windscreen s 8.0..9.3 raked, side panes to s 13.0"""
    if not (7.9 < s < 13.0 and 3.0 < z < _roof(s) - 0.3): return None
    if s < 7.9 + 0.9 * (z - 3.0): return None
    if on(s, 9.4, 0.15) or on(s, 11.3, 0.15): return OD           # posts
    return CKG


def _side(s, z, left):
    if abs(z) < 2.6 and (s < 3.8 or s > 56.0):
        g = _glass(s, z)
        if g is not None: return g
    c = _cockpit(s, z)
    if c is not None: return c
    nac = abs(z - NAC_Z) < 2.6 and 11.6 < s < 36.0 and z < 1.3
    if nac and s < 12.4: return BLK                                 # spinners / cowl front
    if s > 46.0 and z > 3.2:                                         # fin: light group triangle + yellow serial
        if 8.8 < z < 12.6 and abs(s - 51.4) < (12.6 - z) * 0.42: return WHT
        t = text_at('295864', (s - 51.6) if left else (51.6 - s), z - 7.4, 0.9, edge=0)
        if t == 1: return YEL
        return seam_col(OD, 'L' if on(s, 52.5, 0.08) else None)
    st = _stripe(s, *STRIPES_FUS)
    if st is not None and not nac: return st
    c = INS.us_star(s - 40.5, z - 0.0, 1.5, '1943')
    if c is not None: return c
    s71, sB = (37.6, 43.6) if left else (43.6, 37.6)                  # reads "71 * B" on both sides
    for txt, sc in (('71', s71), ('B', sB)):
        if text_at(txt, (s - sc) if left else (sc - s), z - 0.0, 2.2, edge=0) == 1: return WHT
    t = text_at('Valkyrie', (s - 8.0) if left else (8.0 - s), z + 1.0, 1.2, edge=0)
    if t == 1 and not nac: return RED
    base = GREY if z < -2.4 else OD
    k = 'F' if any(on(s, p, 0.08) for p in (8.0, 17.0, 26.0, 36.7, 47.2)) else None
    return seam_col(base, k)


def _top(s, x, bottom):
    a = abs(x)
    base = GREY if bottom else OD
    on_fus = a < fus_w(s) + 0.2
    if on_fus and (s < 3.8 or s > 56.0):
        g = _glass(s, x)
        if g is not None: return g
    if on_fus and not bottom and 7.9 < s < 9.3 and a < 0.75 * fus_w(s):   # windscreen
        return OD if a < 0.15 else CKG
    if on_fus and not bottom and 9.3 <= s < 13.0 and a > 0.55 * fus_w(s):  # side panes on the upper sides
        return OD if on(s, 11.3, 0.15) else CKG
    if on_fus and not bottom and a < 1.5 and abs(s - TUR_S) < 1.1:   # dorsal turret dome
        return 157 if on(s, TUR_S, 0.1) else GLS
    if on_fus:
        st = _stripe(s, *STRIPES_FUS)
        if st is not None: return st
        return seam_col(base, 'F' if any(on(s, p, 0.08) for p in (17.0, 26.0, 36.7, 47.2)) else None)
    if abs(a - NAC_X) < 1.0 and s < 12.4: return BLK
    if s > 46.0: return seam_col(base, 'L' if on(s, 53.4, 0.08) and a > 0.5 else None)
    if abs(a - NAC_X) < 2.6 and s < chord_s(a, 0.0) + 0.5: return seam_col(base, None)   # nacelle front
    st = _stripe(a, *STRIPES_WING)
    if st is not None: return st
    if (x < 0) != bottom:                                            # star upper LEFT, lower RIGHT
        c = INS.us_star(a - 28.0, chord_s(28.0, 0.45) - s, 2.2, '1943')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, a, bottom, panels=(14.2, 22.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
SIGNED_TB = True
