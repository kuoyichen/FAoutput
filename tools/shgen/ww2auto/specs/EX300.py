# Extra EA-300 / 300L aerobatic two-seater (Kuoyi 2026-12-22: "製作特技機 Extra 300，運用二戰螺旋槳機的經驗，翼端要拉白線，
# 起落架不收回，舵面要動，要有透明座艙").  Refs: EX300_line = 3-view (side nose LEFT, top view drawn diagonally, front
# view), EX300_color = red show plane with white/grey chevrons on wings, tail and fuselage (stylised, used for paint only).
# Built NEW with ww2auto: flat-six cowl, slim tandem fuselage, long one-piece bubble canopy (F51 glass + pilot), mid-low
# symmetric wing with no dihedral and near full-span ailerons, big rudder and elevators, FIXED spring-steel main gear
# with wheel pants (EXTRA) + fixed tail wheel, 3-blade MT prop.
# Measured on EX300_line.png (236 x 328): side view spinner tip (10, 37), length 6.95 m over 192 px -> 8.42 px/ft;
# front view centre x 45 (same scale).  Wing planform from the real data + colour top view (root 6.0 ft, tip 2.6 ft).
# Real (Extra 300L): length 6.95 m (22.8 ft), span 8.00 m (26.25 ft), height 2.62 m, wing 10.7 m2.
NAME = BASE = 'EX300'
LENGTH = 22.8
S0 = 8.0
FUS = [(0.15, 0.22, 0.22, -0.22, 2.0, 2.0),      # spinner tip
       (0.70, 0.55, 0.55, -0.55, 2.0, 2.0),
       (1.35, 0.78, 0.78, -0.78, 2.0, 2.0),      # spinner back
       (1.50, 1.30, 0.72, -1.00, 2.4, 2.2),      # cowl lip
       (2.60, 1.50, 0.82, -1.45, 2.5, 2.2),
       (4.70, 1.58, 0.85, -1.90, 2.6, 2.3),      # firewall
       (6.90, 1.52, 0.98, -1.92, 2.6, 2.3),      # windshield base (Kuoyi 2026-12-22 edit: nose top up to 3 units)
       (7.30, 1.48, 0.78, -1.90, 5.0, 2.3),      # cockpit deck (F51 glass + pilot) (F51 glass + pilot)
       (13.1, 1.15, 0.95, -1.52, 5.0, 2.2),
       (13.9, 1.08, 1.45, -1.45, 2.2, 2.2),      # spine behind the canopy
       (16.2, 0.82, 1.05, -1.25, 2.1, 2.1),
       (18.4, 0.58, 0.72, -1.07, 2.0, 2.0),
       (20.8, 0.30, 0.38, -0.72, 2.0, 2.0),
       (21.6, 0.10, 0.25, -0.55, 2.0, 2.0)]
K_FUS = 10

WZ = -0.55                                         # symmetric wing, no dihedral
# Kuoyi 2026-12-22 edit: the aileron trailing edge had a 1-unit dent at the 9 ft station (hand-typed TE off the
# straight root-tip line) -> LE / TE now interpolated on the straight root-to-tip lines (real Extra wing is straight tapered)
def _le(h): return 5.85 + (6.27 - 5.85) * (h - 1.45) / (13.12 - 1.45)
def _te(h): return 11.45 + (8.90 - 11.45) * (h - 1.45) / (13.12 - 1.45)
WING = [(h, _le(h), _te(h), t, WZ) for h, t in [(1.45, 0.85), (5.0, 0.70), (9.0, 0.52), (12.85, 0.34), (13.12, 0.32)]]
AIL_X = (3.3, 12.8)                                # near full-span ailerons
AIL_F = 0.72

FINS = [dict(x=0.0, hinge=21.0,
             out=[(19.0, 0.70), (19.6, 2.10), (20.2, 3.45), (21.85, 3.45), (22.3, 1.60), (22.8, -0.36), (22.6, -0.83),
                  (21.0, -0.83), (20.2, 0.20)])]
TP = dict(z=0.0, hinge=20.6, x0=0.3, lens=False,
          out=[(18.8, 0.0), (18.8, 0.7), (19.2, 4.9), (19.4, 5.25), (21.9, 5.25), (22.0, 4.9), (22.0, 0.9),
               (21.4, 0.0)])

WHEELS_FT = {'M': (0.60, 0.22), 'T': (0.25, 0.09)}
GEAR = dict(tail=dict(pivot=(21.2, -0.75), len=0.75, fixed=True))   # main gear fixed: legs + pants in EXTRA
GZ = -4.2
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=3.28, n=3, col=159, tip=191)]     # MT 3-blade composite, 2.0 m
CK = dict(kx=0.72, ky=1.0, kyg=1.0, kz=0.70, s0=7.2, z0=0.80, pilots=[1.5], ws=0.85, snap=0.9, pz=0.0,
          shoulder=0.55)   # Kuoyi 2026-12-22 edit: glass shoulders x +-4 -> +-2 (rounder bubble)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/EX300/ref/EX300_line.png',
           side=dict(o=(10, 37), ppf=8.42, box=(0, 0, 236, 80)))

PANT_X, PANT_Z = 2.75, -3.6                       # wheel pant centre (wheel axle)


def EXTRA(M):
    """fixed spring-steel main gear: curved flat leg from the belly out to a wheel pant"""
    for sx in (1, -1):
        x = sx * PANT_X
        lathe_body(M, [(4.75, 0.12, 0.15, 0.05), (5.1, 0.30, 0.45, 0.0), (5.8, 0.36, 0.62, -0.02), (6.7, 0.33, 0.55, 0.02),
                       (7.4, 0.20, 0.30, 0.12), (7.8, 0.05, 0.08, 0.2)], x, PANT_Z, K=6, nose=0.12, tail=0.1)
        pts = [(0.55, -1.85), (1.55, -2.35), (2.25, -2.85), (2.62, -3.35)]
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            geo.strut(M, P(5.95, sx * xa, za), P(5.85, sx * xb, zb), 0.5, 'BODY', n=4)


# ------------------------------------------------------------------ paint
RED, WHT, LGR, BLK, SEAM = 161, 144, 146, 159, 179   # 161 = bright red (61,3,3); 177 reads maroon
FRAMES = (1.5, 4.7)


def _band(px, py, pts, w0, w1):
    """distance-to-polyline stripe test with a width going from w0 (first point) to w1 (last)"""
    best = None; L = 0.0; segs = []
    for a, b in zip(pts, pts[1:]): segs.append((a, b, np.hypot(b[0] - a[0], b[1] - a[1])))
    tot = sum(s[2] for s in segs); acc = 0.0
    for a, b, l in segs:
        ax, ay = a; bx, by = b
        t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / max(l * l, 1e-9)))
        d = np.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)))
        f = (acc + t * l) / tot
        if d < w0 + (w1 - w0) * f: return True
        acc += l
    return False


def _wing_chevron(s, ax):
    le, te, t, z = wing_sec(ax)
    p = [(12.9, chord_s(12.9, 0.25)), (4.4, chord_s(4.4, 0.42)), (3.3, te + 0.2)]
    return _band(ax, s, p, 0.12, 0.42)


def _side(s, z, left):
    if z < -2.2:                                                     # wheel pants / legs
        if z < PANT_Z - 0.45 and 5.2 < s < 6.4: return BLK
        return seam_col(RED, None)
    if s < 1.45: return BLK                                          # spinner
    if s > 21.0 and z > 0.4 and _band(s, z, [(21.1, 0.9), (21.9, 2.9)], 0.12, 0.12): return LGR   # rudder flash
    if s > 19.4 and _band(s, z, [(19.6, 0.9), (20.9, 2.6)], 0.10, 0.10): return WHT
    if _band(s, z, [(3.2, -0.95), (8.0, -0.45), (20.5, 0.05)], 0.18, 0.06): return WHT    # cheat line
    if s < 8.5 and _band(s, z, [(2.4, -1.35), (5.5, -1.55), (8.4, -1.0)], 0.16, 0.08): return LGR
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 21.0, 0.05) and z > -0.8: k = 'L'
    return seam_col(RED, k)


def _top(s, ax, bottom):
    if s < 1.45 and ax < 0.9: return BLK
    if PANT_X - 0.6 < ax < PANT_X + 0.6 and s < 8.0 and not (s > wing_sec(ax)[0] - 0.05):
        if bottom and abs(ax - PANT_X) < 0.25 and 5.2 < s < 6.4: return BLK
        return RED
    if ax < fus_w(s) + 0.15:
        return seam_col(RED, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 18.0:                                                     # tailplane: grey leading-edge chevron
        if _band(ax, s, [(5.2, 19.6), (1.2, 19.9), (0.6, 21.6)], 0.15, 0.32): return LGR
        return seam_col(RED, 'L' if on(s, TP['hinge'], 0.05) and ax > 0.5 else None)
    if _wing_chevron(s, ax): return LGR
    return seam_col(RED, seam_wing_generic(s, ax, bottom, panels=()))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')


def seam_col(base, k, light=None):                  # bright red 161 has no darker ramp: seams in dark red 179
    if not k: return base
    return SEAM if base == RED else darker(base, 2 if k == 'L' else 1)
