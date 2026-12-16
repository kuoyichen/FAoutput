# North American F-86F-30 Sabre (Korean War day fighter, 4th / 51st FIW style: natural metal, black-edged yellow
# ID bands on the fuselage and wings, black anti-glare panel, 1947 US star-and-bar).  Built NEW with ww2auto (jet:
# nose intake, no prop): round fuselage with the open nose intake (black lip disc), 35 deg swept 6-3 wing (low-mid,
# 3 deg dihedral), swept fin + low-set swept tailplane, long bubble canopy, tricycle gear (main legs fold inward,
# nose leg aft).
# v1 (2026-12-16): drawn from published dimensions only (no 3-view yet); OVL is added when Kuoyi's F86F_line arrives.
# Real: length 11.44 m (37.5 ft), span 11.31 m (37.1 ft, 6-3 wing), height 4.49 m (14.7 ft), wing 28.1 m2 (302 ft2),
# sweep 35 deg at 25 % chord, tailplane span 12.75 ft.
NAME = BASE = 'F86F'
SIGNED_TB = True
LENGTH = 37.5
S0 = 18.0
FUS = [(0.00, 1.18, 1.00, -1.15, 2.0, 2.0),      # intake lip (front cap = black intake)
       (0.30, 1.34, 1.18, -1.32, 2.0, 2.0),
       (2.00, 1.65, 1.55, -1.70, 2.0, 2.0),
       (4.50, 1.98, 1.95, -2.10, 2.0, 2.0),
       (7.80, 2.20, 2.25, -2.42, 2.0, 2.1),      # windshield base
       (8.40, 2.24, 2.30, -2.48, 5.0, 2.1),      # cockpit deck
       (15.6, 2.36, 2.40, -2.70, 5.0, 2.2),
       (16.3, 2.36, 2.55, -2.75, 2.1, 2.2),      # behind the canopy: spine
       (21.0, 2.32, 2.45, -2.70, 2.1, 2.2),
       (25.0, 2.08, 2.20, -2.25, 2.0, 2.1),
       (29.0, 1.74, 1.92, -1.72, 2.0, 2.0),
       (33.0, 1.38, 1.58, -1.25, 2.0, 2.0),
       (36.6, 1.06, 1.18, -0.90, 2.0, 2.0),
       (37.5, 0.96, 1.06, -0.80, 2.0, 2.0)]      # tail pipe (back cap = black exhaust)
K_FUS = 12

DH = np.tan(np.radians(3.0))
SW = np.tan(np.radians(37.5))                    # LE sweep (35 deg at 25 % chord)
def _z(x): return -1.30 + (x - 2.3) * DH
def _le(x): return 13.2 + (x - 2.3) * SW
def _te(x): return 23.4 + (x - 2.3) * (31.36 - 23.4) / 16.25
WING = [(x, _le(x), _te(x), t, _z(x)) for x, t in
        [(2.3, 1.05), (5.0, 0.95), (9.0, 0.80), (13.0, 0.66), (17.0, 0.55)]] + \
       [(18.2, _le(18.2) + 0.25, _te(18.2) - 0.1, 0.52, _z(18.2)), (18.55, _le(18.55) + 0.8, _te(18.55) - 0.4, 0.48, _z(18.55))]
AIL_X = (9.0, 17.0)

FINS = [dict(x=0.0, hinge=35.3,
             out=[(26.5, 1.6), (28.6, 2.6), (30.8, 5.4), (33.0, 8.3), (33.8, 8.85), (34.8, 9.0), (35.6, 8.85),
                  (36.4, 4.8), (37.3, 1.5), (37.1, 0.9), (30.0, 1.3)])]
TP = dict(z=1.1, hinge=35.9, x0=1.0, lens=False,
          out=[(31.6, 0.0), (31.6, 1.0), (35.0, 6.1), (35.4, 6.37), (37.0, 6.37), (37.4, 6.0), (36.5, 1.0), (36.5, 0.0)])

WHEELS_FT = {'M': (1.12, 0.52), 'T': (0.86, 0.36)}
GEAR = dict(main=[dict(pivot=(19.0, 3.0, -1.6), axle=(19.6, 4.15, -4.5), fold='in', door=True)],
            nose=dict(pivot=(6.8, 0.0, -1.9), axle=(6.2, 0.0, -4.75), fold='aft'))
GZ = -5.62
PROPS = []
CK = dict(kx=0.85, ky=1.25, kz=1.35, s0=8.4, z0=2.3, pilots=[0.0], ws=0.75, snap=0.9, pz=0.2)
STORES = [('R', 3, 2, ST_TANK, (20, -7, -4)), ('L', 3, 1, ST_TANK, (-20, -7, -4)),
          ('R2', 4, 2, ST_BOMB, (31, -6, -10)), ('L2', 4, 1, ST_BOMB, (-31, -6, -10))]


# ------------------------------------------------------------------ paint
SILVER, SILV2, BLK, YEL, DARK = 146, 147, 159, 187, 157
FRAMES = (4.5, 7.8, 16.3, 21.0, 25.5, 30.0)
BAND_F = (27.0, 29.0)                     # fuselage ID band (s) incl. black edges
BAND_W = (12.8, 14.8)                     # wing ID band (|x|), chordwise


def _band(t, t0, t1, edge=0.22):
    if not (t0 <= t <= t1): return None
    return BLK if (t - t0 < edge or t1 - t < edge) else YEL


def _side(s, z, left):
    if s < 0.12: return BLK                                          # intake
    if s > 37.35: return DARK                                        # tail pipe
    if s < 0.9: return SILV2                                         # intake lip ring
    if 1.0 < s < 8.0 and z > 1.45: return BLK                         # anti-glare panel
    c = _band(s, *BAND_F)
    if c is not None and z < 1.9 + 0.1 * (s - 27): return c
    c = INS.us_star(s - 23.3, z + 0.1, 0.95, '1947')
    if c is not None: return c
    if 1.6 < s < 3.6 and -0.8 < z < 0.5 and on(z, -0.15, 0.16) and int((s - 1.6) / 0.66) % 2 == 0: return DARK   # gun ports
    k = None
    if any(on(s, p, 0.05) for p in FRAMES): k = 'L'
    elif on(s, 35.3, 0.05) and z > 1.5: k = 'L'
    elif on(s, 35.9, 0.05) and abs(z - 1.1) < 0.4: k = 'L'
    return seam_col(SILVER, k)


def _top(s, x, bottom):
    ax = abs(x)
    if s < 0.12: return BLK
    if s > 37.35: return DARK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if not bottom and 1.0 < s < 8.0: return BLK
        c = _band(s, *BAND_F)
        if c is not None: return c
        return seam_col(SILVER, 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 30.5 and ax < 7.0 and s > _le(ax) + 4.0:                    # tailplane
        return seam_col(SILVER, 'L' if on(s, 35.9, 0.06) and ax > 1.0 else None)
    if s < _le(ax) - 0.05 or s > _te(ax) + 0.05 or ax > 18.6: return SILVER
    c = _band(ax, *BAND_W)
    if c is not None: return c
    if (x < 0) != bottom:                                                  # upper LEFT, lower RIGHT star
        c = INS.us_star(ax - 9.2, chord_s(9.2, 0.42) - s, 1.45, '1947')
        if c is not None: return c
    return seam_col(SILVER, seam_wing_generic(s, ax, bottom, panels=(5.0, 9.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
