# North American B-25J Mitchell (Kuoyi's B25_line = B-25J 3-view with section cuts, B25_color = 3D model of a B-25J:
# olive drab upper / sides, neutral grey under, star-and-bar on the fuselage sides and both upper wings, yellow tail
# number on the outer fins).  Built NEW with ww2auto: slab-sided fuselage with the glazed bombardier nose, side-by-side
# cockpit (F51 glass scaled, 2 pilots), dorsal turret glazing, tail gunner glazing, gull wing (inner panel dihedral,
# outer panels drooping), two Wright R-2600 nacelles (nacelle() pods) running past the trailing edge, 3-blade props,
# twin oval fins on the tailplane tips, tricycle gear (main legs aft into the nacelles, nose leg aft).
# Measured on B25_line.jpg: side nose LEFT, nose (58, 76) 7.07 px/ft (length 52.9 ft); top view nose DOWN, nose
# (237.5, 527) 7.07 px/ft along s, span 6.94 px/ft (67.6 ft); front view for the gull (root 1.5, knee 1.9, tip 0.3).
# Real: length 52 ft 11 in (16.13 m), span 67 ft 7 in (20.6 m), height 16 ft 4 in.
NAME = BASE = 'B25'
LENGTH = 52.9
S0 = 22.0
FUS = [(0.20, 0.50, 0.70, -0.80, 2.0, 2.0),      # glazed nose
       (1.70, 1.20, 2.00, -1.70, 2.0, 2.0),
       (3.80, 1.60, 2.70, -2.20, 2.1, 2.1),
       (7.10, 2.20, 3.00, -2.26, 2.2, 2.2),      # windshield base
       (7.60, 2.25, 3.00, -2.26, 5.0, 2.2),      # cockpit deck (2 pilots)
       (13.0, 2.30, 3.00, -2.26, 5.0, 2.2),
       (13.5, 2.30, 4.10, -2.26, 2.3, 2.2),
       (22.0, 2.25, 4.10, -2.26, 2.3, 2.2),
       (31.4, 2.00, 3.70, -1.80, 2.2, 2.1),
       (37.0, 1.75, 3.25, -1.30, 2.1, 2.0),
       (44.8, 1.30, 2.55, -0.05, 2.0, 2.0),
       (48.4, 1.05, 2.00, 0.50, 2.0, 2.0),
       (52.6, 0.40, 1.70, 1.00, 2.0, 2.0)]
K_FUS = 10

KNEE = 9.4
def _z(h): return 1.5 + (h - 2.3) * 0.4 / (KNEE - 2.3) if h <= KNEE else 1.9 - (h - KNEE) * 1.6 / (33.6 - KNEE)
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.3, 17.5, 27.9, 1.75), (5.0, 17.7, 27.5, 1.65), (KNEE, 17.9, 26.6, 1.50), (13.0, 18.2, 26.2, 1.35),
         (22.0, 18.7, 25.1, 1.00), (30.3, 19.1, 24.0, 0.70), (32.4, 19.6, 23.4, 0.60), (33.2, 20.3, 22.6, 0.50),
         (33.6, 21.0, 21.8, 0.45)]]
AIL_X = (19.5, 31.0)

FIN_X = 10.7
_FIN = [(46.3, 1.6), (46.6, 4.0), (47.0, 6.5), (47.6, 7.6), (48.4, 7.9), (50.5, 7.9), (51.2, 6.5), (51.5, 3.7),
        (51.2, 0.85), (49.8, 0.0), (47.7, 0.3)]
FINS = [dict(x=FIN_X, hinge=49.4, out=_FIN), dict(x=-FIN_X, hinge=49.4, out=_FIN)]
TP = dict(z=2.55, hinge=48.8, x0=0.4, lens=False,
          out=[(43.8, 0.0), (43.8, 1.8), (46.7, FIN_X), (51.2, FIN_X), (51.2, 0.0)])

NAC_X, NAC_Z = 9.4, 0.57
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.2, r=2.6, s0=11.4, s1=31.5)]
WHEELS_FT = {'M': (1.55, 0.50), 'T': (0.85, 0.30)}
GEAR = dict(main=[dict(pivot=(20.5, NAC_X, -1.2), axle=(21.5, NAC_X, -5.1), fold='aft', door=False)],
            nose=dict(pivot=(6.5, 0.0, -2.0), axle=(5.5, 0.0, -5.8), fold='aft'))
GZ = -6.65
PROPS = [dict(s=11.8, x=NAC_X, z=NAC_Z, R=6.3, n=3, col=159, tip=187),
         dict(s=11.8, x=-NAC_X, z=NAC_Z, R=6.3, n=3, col=159, tip=187)]      # Hamilton Standard 12 ft 7 in
CK = dict(kx=1.1, ky=0.83, kyg=0.83, kz=0.45, s0=7.1, z0=3.0, pilots=[(0.0, -1.0), (0.0, 1.0)], ws=2.0, snap=0.9,
          pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/B25/ref/B25_line.jpg',
           side=dict(o=(58, 76), ppf=7.07, box=(40, 10, 445, 130)),
           top=dict(o=(237.5, 527), ppf=7.07, es=(0, -1), ea=(1, 0), box=(0, 140, 479, 535)))

NAC_PROF = [(11.6, 0.40, 0.40, 0.0), (12.4, 1.70, 1.70, 0.0), (13.0, 2.20, 2.20, 0.0), (16.0, 2.20, 2.30, -0.20),
            (24.0, 1.60, 2.00, -0.30), (31.4, 0.50, 0.70, -0.20)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF)


# ------------------------------------------------------------------ paint
OD, GREY, GLS, YEL = 106, 145, 131, 187


def _glass(s, a):
    """glazed bombardier nose and tail gunner position: light blue panes with dark frames"""
    if s < 4.6:
        return 157 if any(on(s, p, 0.12) for p in (1.2, 2.4, 3.5)) or any(on(a, p, 0.12) for p in (-1.0, 0.2, 1.4)) else GLS
    if s > 51.3: return 157 if on(s, 52.0, 0.1) else GLS
    return None


def _side(s, z, left):
    if abs(z) < 2.4 and (s < 4.6 or s > 51.3):
        g = _glass(s, z)
        if g is not None: return g
    if s > 46.0 and z > 3.0:                                         # outer fins: tail number
        t = text_at('430861', (s - 49.4) if left else (49.4 - s), z - 5.0, 0.75, edge=0)
        if t == 1: return YEL
    c = INS.us_star(s - 34.5, z - 1.0, 1.3, '1943')
    if c is not None: return c
    base = GREY if z < -1.2 else OD
    k = 'F' if any(on(s, p, 0.08) for p in (7.1, 13.5, 22.0, 31.4, 44.8)) else None
    if on(s, 49.4, 0.08) and z > 3.0: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    base = GREY if bottom else OD
    if ax < fus_w(s) + 0.2 and (s < 4.6 or s > 51.3):
        g = _glass(s, ax)
        if g is not None: return g
    if not bottom and ax < 1.5 and 15.0 < s < 18.2:                  # dorsal turret
        return 157 if on(s, 16.6, 0.1) else GLS
    if ax < fus_w(s) + 0.15: return base
    if s > 42.0: return seam_col(base, 'L' if on(s, 48.8, 0.08) and ax > 0.5 else None)
    if not bottom:
        c = INS.us_star(ax - 24.0, chord_s(24.0, 0.45) - s, 2.3, '1943')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(KNEE + 2.6, 19.5)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
