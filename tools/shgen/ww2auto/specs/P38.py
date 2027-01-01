# Lockheed P-38J/L Lightning (Kuoyi's P38_line = P-38 3-view, P38_color = "SCAT 3"-style P-38J: olive drab upper,
# neutral grey under, red rudders, D-Day invasion stripes on the outer wings and booms, 1943 stars with bars on the
# upper LEFT / lower RIGHT wing (SIGNED_TB) and on the booms).  Built NEW with ww2auto: central gondola (FUS), two
# booms with the Allison engines (nacelle() from the spinner to the tail), twin fins + rudders on the booms, tailplane
# between the booms, counter-rotating 3-blade props, tricycle gear (nose leg aft into the gondola, main legs aft into
# the booms).
# Measured on P38_line.png: top view nose UP, centre x 198.5, gondola nose y 63.5, 7.35 px/ft (span 382 px = 52 ft);
# side view nose LEFT, gondola nose x 279.7, thrust line (spinner tip) y 261 = z 0; front view: boom centres +-8.0 ft,
# wing chord ~0.8 ft above the thrust line (engines hang under the wing).
# Real: length 37 ft 10 in (11.53 m), span 52 ft (15.85 m), height 9 ft 10 in.
NAME = BASE = 'P38'
LENGTH = 38.2
S0 = 12.5
SIGNED_TB = True
FUS = [(0.15, 0.25, -0.35, -0.95, 2.0, 2.0),
       (0.72, 0.50, 0.70, -1.67, 2.0, 2.0),
       (2.76, 1.05, 1.05, -2.36, 2.0, 2.0),
       (6.20, 1.69, 1.27, -2.90, 2.1, 2.1),
       (8.40, 1.82, 1.50, -3.00, 2.2, 2.2),      # windshield base
       (8.90, 1.84, 1.50, -3.00, 5.0, 2.3),      # canopy deck
       (14.1, 1.70, 1.45, -2.85, 5.0, 2.2),
       (16.6, 1.25, 1.40, -2.70, 3.0, 2.0),
       (18.3, 0.70, 1.10, -2.20, 2.0, 2.0),
       (19.4, 0.10, 0.50, -1.20, 2.0, 2.0)]
K_FUS = 10

BOOM_X = 8.1
DH = np.tan(np.radians(2.5))
def _z(h): return 0.80 + max(0.0, h - 10.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.9, 10.1, 19.0, 1.30), (6.6, 10.1, 18.0, 1.25), (BOOM_X, 10.4, 17.95, 1.22),
         (13.4, 11.0, 17.3, 1.02), (20.2, 11.6, 16.3, 0.78), (25.0, 12.1, 14.8, 0.50),
         (25.5, 12.4, 14.4, 0.45), (25.9, 12.9, 13.7, 0.42)]]
AIL_X = (15.2, 24.0)

_FIN = [(33.4, 0.7), (34.1, 2.86), (35.0, 4.45), (36.0, 5.17), (37.2, 4.2), (38.0, 2.63), (38.25, 0.82),
        (37.9, -1.0), (37.0, -1.9), (35.75, -2.48), (34.7, -1.8), (33.8, -0.54)]
FINS = [dict(x=BOOM_X, hinge=36.1, out=_FIN), dict(x=-BOOM_X, hinge=36.1, out=_FIN)]
TP = dict(z=0.3, hinge=35.6, x0=0.0, lens=False,
          out=[(33.4, 0.0), (33.4, 10.3), (33.7, 10.9), (34.5, 11.1), (36.2, 11.1), (36.9, 10.8), (37.1, 10.2),
               (37.1, 0.0)])

FORCE_X = None
NACELLES = [dict(x=BOOM_X, z=-0.5, r=2.5, s0=3.5, s1=38.5)]
WHEELS_FT = {'M': (1.36, 0.42), 'T': (0.95, 0.30)}
GEAR = dict(main=[dict(pivot=(14.6, BOOM_X, -1.4), axle=(14.6, BOOM_X, -5.6), fold='aft', door=False)],
            nose=dict(pivot=(5.0, 0.0, -2.0), axle=(4.1, 0.0, -6.05), fold='aft'))
GZ = -7.0
PROPS = [dict(s=4.6, x=BOOM_X, z=0.0, R=5.75, n=3, col=159, tip=187),
         dict(s=4.6, x=-BOOM_X, z=0.0, R=5.75, n=3, col=159, tip=187, ccw=True)]   # Curtiss Electric 11 ft 6 in
CK = dict(kx=1.05, ky=0.85, kyg=0.85, kz=0.86, s0=8.4, z0=1.5, pilots=[0.0], ws=1.0, snap=0.9, pz=0.15)
STORES = [('R', 4, 2, ST_TANK, (14, -3, 0)), ('L', 4, 1, ST_TANK, (-14, -3, 0))]

OVL = dict(img='/mnt/project-files/ww2auto/P38/ref/P38_line.png',
           side=dict(o=(279.7, 261), ppf=7.35, box=(270, 210, 565, 325)),
           top=dict(o=(198.5, 63.5), ppf=7.35, es=(0, 1), ea=(1, 0), box=(0, 55, 400, 345)))

# 2026-12-14: 6-point booms (were 8) + painter tolerance 2.5: the corrected draw-order tree splits faces and the
# crash-fix triangles must still fit in 65,024 B (canopy was hidden by the wing since v1)
BOOM_K = 6
ORDER_EPS = 2.5
BOOM_PROF = [(3.8, 0.20, 0.20, 0.0), (5.4, 0.95, 0.95, 0.0), (5.9, 1.35, 1.90, -0.60), (10.0, 1.90, 2.30, -0.80),
             (14.0, 1.70, 2.20, -0.70), (19.0, 1.40, 1.37, -0.52), (24.5, 1.45, 1.22, -0.17), (33.5, 0.60, 0.48, 0.27),
             (38.2, 0.10, 0.12, 0.30)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * BOOM_X, 0.0, BOOM_PROF, K=BOOM_K)


# ------------------------------------------------------------------ paint
OD, NG, RED, WHT, BLK = 107, 153, 177, 144, 159


def _stripe(t, t0, w=1.6):
    c = INS.invasion_stripes(t, t0, w)
    return c


def _side(s, z, left):
    fin = s > 33.3 and (z > 0.75 or z < -0.45)
    if fin and s > 36.1: return RED                                        # rudders
    if fin: return seam_col(OD, 'L' if on(s, 36.1, 0.06) else None)
    if 21.8 < s < 21.8 + 5 * 0.9:                                          # boom stripes
        c = INS.invasion_stripes(s, 21.8, 0.9)
        if c is not None: return c
    c = INS.us_star(s - 20.8, z - 0.1, 0.80, '1943')
    if c is not None and s > 19.6: return c
    upper = z > -0.6
    base = OD if upper else NG
    k = 'F' if any(on(s, p, 0.06) for p in (5.9, 8.4, 14.1, 19.0, 24.5)) else None
    if on(s, 36.1, 0.06): k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    base = NG if bottom else OD
    boom = abs(ax - BOOM_X) < 1.95
    if boom and 21.8 < s < 21.8 + 4.5:
        c = INS.invasion_stripes(s, 21.8, 0.9)
        if c is not None: return c
    if s > 33.0: return seam_col(base, 'L' if on(s, 35.6, 0.07) and not boom else None)
    if boom or ax < fus_w(s) + 0.15: return base
    if 11.4 < ax < 11.4 + 5 * 1.6:
        c = INS.invasion_stripes(ax, 11.4, 1.6)
        if c is not None: return c
    if (x < 0) != bottom:                                                  # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 21.6, chord_s(21.6, 0.45) - s, 1.75, '1943')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(BOOM_X + 2.0,)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
