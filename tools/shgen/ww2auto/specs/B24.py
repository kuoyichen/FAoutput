# Consolidated B-24J Liberator (Kuoyi's B24_line = USAAF dimensioned 3-view (nose + ball turret airplanes), B24_color =
# B-24 profile: natural metal, green anti-glare nose, green dragon nose art along the fuselage, red / white striped
# fins, star-and-bar upper LEFT / lower RIGHT wing (SIGNED_TB) and fuselage sides).  Built NEW with ww2auto: deep
# slab-sided fuselage, nose turret glazing, side-by-side cockpit (F51 glass scaled, 2 pilots), high Davis wing on top
# of the fuselage, four R-1830 oval nacelles (nacelle() pods) under the wing, 3-blade props, twin oval fins on the
# tailplane tips, tricycle gear (main legs fold into the wing, nose leg aft).
# Measured on B24_line.png: side nose RIGHT, nose (327, 445) 3.68 px/ft (length 67.6 ft, dims 67' 7 5/8", 21' 4 3/4"
# nose -> wing LE, root chord 14' 0", nose wheel 11' 2 3/4", wheel base 16' 0", tread 25' 7 1/2"); top view nose
# DOWN, nose (205, 263) 3.68 px/ft along s, span 3.64 px/ft (110 ft); engines from the dims (11' 1", 14' 6").
# Real: length 67 ft 8 in (20.6 m), span 110 ft (33.5 m), height 17 ft 11 in.
NAME = BASE = 'B24'
LENGTH = 67.6
S0 = 25.0
FUS = [(0.30, 1.20, 1.80, -2.40, 2.0, 2.0),      # nose turret
       (1.90, 2.30, 2.70, -3.30, 2.2, 2.2),
       (7.00, 2.90, 3.90, -4.90, 2.6, 2.6),      # windshield base
       (7.50, 2.90, 3.80, -5.00, 5.0, 2.6),      # cockpit deck (2 pilots)
       (13.0, 2.90, 3.80, -5.40, 5.0, 2.6),
       (13.5, 2.90, 4.00, -5.40, 2.6, 2.6),
       (34.5, 2.90, 3.00, -5.60, 2.6, 2.6),
       (41.3, 2.70, 2.50, -4.60, 2.5, 2.4),
       (48.0, 2.30, 2.20, -3.30, 2.3, 2.2),
       (55.0, 1.80, 1.80, -2.20, 2.1, 2.1),
       (61.7, 1.30, 1.40, -1.40, 2.0, 2.0),
       (66.0, 0.90, 0.90, -0.90, 2.0, 2.0),      # tail turret
       (67.5, 0.40, 0.40, -0.40, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(3.0))
def _z(h): return 3.6 + (h - 2.75) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.75, 20.9, 34.2, 2.90), (11.1, 21.2, 33.4, 2.60), (25.6, 22.6, 32.5, 2.00), (40.0, 23.7, 31.0, 1.40),
         (50.0, 24.7, 29.6, 1.00), (53.5, 25.4, 28.8, 0.80), (54.6, 26.1, 28.0, 0.70), (55.0, 26.8, 27.3, 0.65)]]
AIL_X = (41.8, 53.5)
WING_BELLY = False

FIN_X = 13.0
_FIN = [(61.05 + 4.75 * np.sin(a), 2.7 + 7.3 * np.cos(a)) for a in np.radians(np.arange(0, 360, 36))]
FINS = [dict(x=FIN_X, hinge=61.6, out=_FIN), dict(x=-FIN_X, hinge=61.6, out=_FIN)]
TP = dict(z=2.2, hinge=61.8, x0=0.4, lens=False,
          out=[(57.0, 0.0), (57.0, 12.0), (57.4, FIN_X), (64.5, FIN_X), (64.5, 0.0)])

NAC_I, NAC_O = 11.1, 25.6
ZI, ZO = _z(NAC_I) - 2.0, _z(NAC_O) - 2.0
FORCE_X = None
NACELLES = [dict(x=NAC_I, z=ZI, r=2.6, s0=12.6, s1=33.5), dict(x=NAC_O, z=ZO, r=2.6, s0=12.6, s1=33.5)]
WHEELS_FT = {'M': (2.35, 0.75), 'T': (1.35, 0.45)}
GEAR = dict(main=[dict(pivot=(26.0, 12.8, 1.0), axle=(27.0, 12.8, -5.8), fold='in', door=False)],
            nose=dict(pivot=(10.6, 0.0, -3.0), axle=(11.2, 0.0, -6.8), fold='aft'))
GZ = -8.15
PROPS = [dict(s=13.0, x=sx * x, z=z, R=5.8, n=3, col=159, tip=187) for x, z in ((NAC_I, ZI), (NAC_O, ZO)) for sx in (1, -1)]
CK = dict(kx=1.3, ky=0.8, kyg=0.8, kz=0.4, s0=7.0, z0=3.8, pilots=[(0.0, -1.1), (0.0, 1.1)], ws=2.4, snap=0.9, pz=0.0)
STORES = []
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/B24/ref/B24_line.png',
           side=dict(o=(327, 445), ppf=3.68, es=(-1, 0), box=(60, 395, 370, 491)),
           top=dict(o=(205, 263), ppf=3.68, es=(0, -1), ea=(1, 0), box=(0, 0, 407, 280)))

NAC_PROF = [(12.6, 0.60, 0.60, 0.0), (13.4, 1.60, 1.90, 0.0), (15.0, 1.90, 2.30, 0.0), (22.0, 1.70, 2.10, 0.3),
            (33.5, 0.50, 0.60, 1.2)]


def EXTRA(M):
    for sx in (1, -1):
        nacelle(M, sx * NAC_I, ZI, NAC_PROF, K=5)
        nacelle(M, sx * NAC_O, ZO, NAC_PROF, K=5)


# ------------------------------------------------------------------ paint
SILV, GRN, GRN_D, GLS, RED, WHT, BLK = 146, 104, 108, 131, 177, 144, 159


def _glass(s, a):
    if s < 2.2 or s > 65.5:
        return 157 if any(on(s, p, 0.15) for p in (1.0, 66.5)) or on(a, 0.0, 0.12) else GLS
    return None


def _dragon(s, z):
    """green dragon nose art: a sinuous body from the cockpit aft, head forward"""
    if not 10.0 < s < 50.0: return None
    t = (s - 10.0) / 40.0
    zc = -1.2 + 1.5 * np.sin((s - 10.0) / 4.5) * (1 - 0.5 * t)
    hw = 0.95 * (1 - 0.75 * t)
    if s < 12.5: hw *= 0.6 + 0.4 * (s - 10.0) / 2.5
    d = abs(z - zc)
    if d < hw: return GRN_D if d > hw - 0.15 or on(s, round(s / 1.2) * 1.2, 0.08) else GRN
    if s < 13.5 and abs(z - zc - hw - 0.25) < 0.25 and on(s, 11.0 + round((s - 11.0) / 0.8) * 0.8, 0.12): return GRN_D
    return None


def _side(s, z, left):
    if abs(z) < 2.7 and (s < 2.2 or s > 65.5):
        g = _glass(s, z)
        if g is not None: return g
    if s > 56.0 and (z > 3.0 or z < -0.8):                           # outer fins: red / white stripes
        return RED if int(np.floor((z + 0.6 * (s - 56.0)) / 1.2)) % 2 == 0 else WHT
    if s < 9.0 and z > 2.6: return GRN                               # anti-glare
    c = INS.us_star(s - 47.0, z - 0.2, 1.6, '1943')
    if c is not None: return c
    c = _dragon(s, z)
    if c is not None: return c
    k = 'F' if any(on(s, p, 0.1) for p in (7.0, 13.5, 20.9, 34.5, 41.3, 55.0)) else None
    if on(s, 61.6, 0.1) and abs(z) > 1.5: k = 'L'
    return seam_col(SILV, k)


def _top(s, x, bottom):
    ax = abs(x)
    if ax < fus_w(s) + 0.2 and (s < 2.2 or s > 65.5):
        g = _glass(s, ax)
        if g is not None: return g
    if not bottom and ax < 1.6 and 9.5 < s < 12.0: return 157 if on(s, 10.7, 0.12) else GLS    # top turret
    if not bottom and ax < fus_w(s) + 0.15 and s < 9.0: return GRN
    if ax < fus_w(s) + 0.15: return SILV
    if s > 55.0: return seam_col(SILV, 'L' if on(s, 61.8, 0.1) and ax > 0.5 else None)
    if (x < 0) != bottom:
        c = INS.us_star(ax - 40.0, chord_s(40.0, 0.45) - s, 3.2, '1943')
        if c is not None: return c
    return seam_col(SILV, seam_wing_generic(s, ax, bottom, panels=(NAC_I + 3.0, NAC_O + 3.0, 41.8)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
