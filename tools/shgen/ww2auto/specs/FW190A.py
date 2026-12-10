# Fw 190 A-8 (Kuoyi's FW190A8_line / FW190A8_color, 2026-12-11).  Official name FW190A (8.3).
# Built from the FW190D (D-9) ww2auto spec: same wing, tail, gear and cockpit; real A-8 = D-9 minus the 0.6 m nose
# extension and the 0.5 m rear plug (length 8.95 m = 29.4 ft vs 10.19 m), BMW 801 radial cowl (1.29 m) instead of the
# Jumo 213 annular radiator nose; A-8 side view (spinner x 17, 13.37 px/ft) used for the nose / cowl / canopy heights.
# Paint: Eduard "Blue 13": RLM 74/75 upper splinter, RLM 76 sides with mottle, yellow under the cowling, red RVT band,
# blue 13 with white edge, black spinner with white spiral.
exec(open(os.path.join(HERE, 'specs', 'FW190D.py')).read())
NAME = BASE = 'FW190A'
LENGTH = 29.4
DN, DP, PLUG = 2.43, 4.07, 21.5        # cockpit / wing shift, shift aft of the D-9 rear plug, plug station (D-9 s)
def _sh(s): return s - (DP if s > PLUG else DN)
# A-8 side view (thrust line y 622, 13.37 px/ft): deeper fuselage than the D-9 drawing, lower spine
FUS = [(0.10, 0.36, 0.36, -0.36, 2.0, 2.0), (0.45, 0.80, 0.80, -0.80, 2.0, 2.0), (1.25, 1.12, 1.12, -1.12, 2.0, 2.0),
       (1.35, 1.98, 1.75, -1.95, 2.0, 2.0),      # BMW 801 cowl ring
       (3.0, 2.10, 1.72, -2.00, 2.1, 2.0), (5.5, 2.08, 1.66, -2.08, 2.2, 2.0), (7.0, 1.92, 1.56, -2.20, 2.2, 2.0),
       (8.6, 1.55, 1.46, -2.32, 2.3, 2.1), (10.1, 1.38, 1.44, -2.38, 2.4, 2.2),
       (10.6, 1.36, 1.40, -2.40, 5.0, 2.2), (13.5, 1.30, 1.40, -2.38, 5.0, 2.2), (15.9, 1.22, 1.42, -2.32, 5.0, 2.2),
       (16.4, 1.18, 1.60, -2.28, 2.0, 2.2), (19.0, 1.04, 1.42, -2.00, 2.1, 2.2), (22.0, 0.84, 1.22, -1.60, 2.1, 2.2),
       (24.5, 0.62, 1.10, -1.25, 2.1, 2.1), (26.5, 0.44, 1.04, -0.95, 2.0, 2.0), (28.0, 0.26, 1.00, -0.62, 2.0, 2.0),
       (28.7, 0.13, 0.96, -0.42, 2.0, 2.0)]
WING = [(x, le - DN, te - DN, t, z - 0.85) for x, le, te, t, z in WING]
FINS = [dict(fn, hinge=fn['hinge'] - DP, out=[(s - DP, z - 0.35) for s, z in fn['out']]) for fn in FINS]
TP = dict(TP, z=0.72, hinge=TP['hinge'] - DP, out=[(s - DP, x) for s, x in TP['out']])
GEAR = dict(main=[dict(pivot=(7.1, 5.5, -2.45), axle=(5.4, 5.85, -5.6), fold='in', shift=2)],
            tail=dict(pivot=(27.2, -1.0), len=1.5))
GZ = -6.75
PROPS = [dict(s=1.2, x=0.0, z=0.0, R=5.41, n=3, col=111)]
CK = dict(CK, s0=10.1, z0=1.38, ky=0.82)
S0 = 9.5 - DN
STORES = [('C', 3, 1, ST_BOMB, (0, -6, 0))]
OVL = dict(img='/mnt/project-files/ww2auto/FW190A/ref/FW190A_line.jpg',
           side=dict(o=(17, 612), ppf=13.37, box=(5, 540, 420, 712)))


def EXTRA(M):
    # BMW 801 exhaust fairings / lower cowl scoops are paint; MG 131 hump in front of the windshield
    box_loft(M, [(7.2, -0.45, 0.45, 1.40, 1.55), (7.6, -0.50, 0.50, 1.40, 1.80), (9.4, -0.50, 0.50, 1.40, 1.72),
                 (9.9, -0.40, 0.40, 1.40, 1.52)])


# ------------------------------------------------------------------ paint
GREY76, GREY75, GREY74 = 129, 152, 156
BLUE = 141


def _band(s): return RED if 19.9 <= s < 21.6 else None


def _demarc(s): return float(np.interp(s, [1, 8, 10, 15, 21, 26], [0.9, 1.0, 1.05, 0.9, 0.7, 0.6]))


FRAMES = (10.3, 16.4, 18.7, 21.7, 24.0)


def _side(s, z, left):
    if s < 1.3: return _spiral(s, z)
    if 1.3 <= s < 1.55: return 153
    if s < 7.0 and z < -1.3: return YEL                              # yellow under the cowling
    b = _band(s)
    if b: return b
    c = INS.balkenkreuz(s - 18.2, z + 0.25, 1.15, 'early')
    if c is not None: return c
    t = text_at('13', (s - 14.9) if left else (14.9 - s), z + 0.2, 1.9)
    if t: return BLUE if t == 1 else WHT
    if 2.8 < s < 6.8 and -1.0 < z < -0.55:                           # exhaust stain
        return 157 if ((s * 3) % 1.0) < 0.5 else 156
    if s > 22.8:
        base = GREY76
        if mottle(s, z, 3, 0.45, 0.28): base = GREY75
        if mottle(s, z, 7, 0.35, 0.12): base = GREY74
    elif z > _demarc(s): base = GREY74 if mottle(s, z, 1, 1.5, 0.5) else GREY75
    else:
        base = GREY76
        if z > _demarc(s) - 0.9 and mottle(s, z, 2, 0.4, 0.25): base = GREY75
    k = None
    if s < 7.2:
        if any(on(s, p, 0.06) for p in (1.6, 4.3, 7.1)): k = 'L'
        if on(z, 0.4, 0.06) and 1.6 < s < 7.1: k = 'L'
    elif any(on(s, p, 0.06) for p in FRAMES): k = 'F'
    elif 15 < s < 26 and on(z, 0.35, 0.05): k = 'F'
    if on(s, TP['hinge'] + 1.2, 0.06) and z > 0.4: pass
    if on(s, FINS[0]['hinge'], 0.06) and z > 0.4: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 1.3: return _spiral(s, ax)
    if 1.3 <= s < 1.55: return 153
    on_fus = ax < fus_w(s) + 0.2
    if on_fus:
        b = _band(s)
        if b: return b
        if bottom: base = YEL if s < 7.0 else GREY76
        else: base = GREY74 if mottle(s, ax, 1, 1.5, 0.5) else GREY75
        k = 'F' if any(on(s, p, 0.06) for p in FRAMES) else None
        return seam_col(base, k)
    if s > 22:
        base = GREY76 if bottom else (GREY75 if (int((s + ax * 0.8) / 1.6) % 2) else GREY74)
        return seam_col(base, 'L' if on(s, TP['hinge'], 0.07) and ax > 0.45 else None)
    if bottom:
        c = INS.balkenkreuz(s - chord_s(11.0, 0.45), ax - 11.0, 1.15, 'early')
        if c is not None: return c
        base = GREY76
    else:
        c = INS.balkenkreuz(s - chord_s(10.8, 0.45), ax - 10.8, 1.1, 'early')
        if c is not None: return c
        # splinter: straight-edged polygons
        base = GREY74 if (int((s * 0.9 + ax * 0.55) / 2.6) + int((ax - s * 0.3) / 3.1)) % 2 else GREY75
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(4.6, 7.6, 12.8)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
