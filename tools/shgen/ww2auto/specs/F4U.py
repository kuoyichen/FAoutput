# Vought F4U-1A Corsair (Kuoyi's F4U_line = F4U-1 3-view, F4U_color = German F4U info sheet: US Navy 1943 tri-colour,
# non-spec sea blue upper, intermediate blue sides, white under, star-and-bar insignia (upper LEFT / lower RIGHT wing,
# SIGNED_TB) and fuselage sides, white "96").  Built NEW with ww2auto: inverted gull wing (anhedral inner panel to
# the knuckle, then dihedral), big round R-2800 cowl, raised canopy, 3-blade Hamilton Standard prop, main legs aft at
# the knuckle, retractable tail wheel; centre drop tank + 2 wing bombs.
# Measured on F4U_line.jpg: side nose LEFT, prop hub (15, 68) 7.84 px/ft (length); top view nose LEFT, hub (15, 300.9),
# 7.84 px/ft along the fuselage; the drawing's span is ~4 % long, so the wing half-span uses 8.2 px/ft (real 41 ft);
# front view (up = +x) for the gull: root z -1.0, knuckle 4.6 ft out at z -2.3, tip z -0.5.
# Real: length 33 ft 4 in (10.16 m), span 40 ft 11 in (12.48 m), height 16 ft 1 in.
NAME = BASE = 'F4U'
LENGTH = 33.4
S0 = 9.0
FUS = [(0.30, 0.60, 0.60, -0.60, 2.0, 2.0),      # prop hub
       (0.90, 2.30, 2.30, -2.40, 2.0, 2.0),      # cowl lip (R-2800)
       (4.46, 2.45, 2.46, -2.50, 2.0, 2.0),
       (8.00, 2.45, 2.70, -2.45, 2.1, 2.1),
       (12.1, 2.40, 2.80, -2.30, 2.2, 2.2),      # windshield base
       (12.6, 2.38, 2.80, -2.25, 5.0, 2.2),      # cockpit deck
       (17.2, 2.00, 2.80, -1.90, 5.0, 2.1),
       (18.0, 1.90, 3.80, -1.75, 2.1, 2.1),      # canopy rear fairing
       (20.4, 1.67, 3.57, -1.40, 2.1, 2.0),
       (23.6, 1.39, 3.06, -0.57, 2.0, 2.0),
       (26.8, 1.07, 2.60, -0.10, 2.0, 2.0),
       (30.0, 0.68, 2.00, 0.38, 2.0, 2.0),
       (33.3, 0.12, 1.10, 0.80, 2.0, 2.0)]
K_FUS = 12

KNEE = 4.6
def _z(h): return -1.0 - (h - 2.0) * 0.5 if h <= KNEE else -2.3 + (h - KNEE) * 0.117
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.0, 6.45, 15.4, 1.60), (KNEE, 6.4, 15.4, 1.50), (9.4, 6.4, 15.4, 1.25), (13.2, 6.35, 14.6, 1.00),
         (16.3, 6.3, 14.0, 0.80), (18.6, 6.35, 13.4, 0.66), (19.7, 7.0, 12.6, 0.55), (20.3, 8.0, 11.6, 0.48),
         (20.5, 9.0, 10.5, 0.44)]]
AIL_X = (12.0, 19.0)

FINS = [dict(x=0.0, hinge=27.9,
             out=[(25.1, 2.6), (26.2, 4.4), (27.2, 5.9), (27.7, 6.44), (29.0, 6.6), (29.7, 6.6), (30.0, 5.8),
                  (30.45, 2.6), (30.6, 1.6), (29.5, 1.5), (27.0, 2.2)])]
TP = dict(z=1.6, hinge=31.0, x0=0.4, lens=False,
          out=[(28.1, 0.0), (28.2, 2.0), (28.6, 5.0), (29.2, 7.2), (29.9, 8.3), (30.6, 8.6), (31.6, 8.5), (32.3, 7.5),
               (32.4, 0.0)])

FORCE_X = None
WHEELS_FT = {'M': (1.35, 0.42), 'T': (0.60, 0.22)}
GEAR = dict(main=[dict(pivot=(7.5, 5.3, -2.6), axle=(7.0, 5.3, -6.25), fold='aft', door=True)],
            tail=dict(pivot=(28.5, 0.0), len=2.45))
GZ = -7.6
PROPS = [dict(s=0.4, x=0.0, z=0.0, R=6.6, n=3, col=159, tip=187)]     # Hamilton Standard 13 ft 1 in
CK = dict(kx=0.85, ky=0.9, kyg=0.8, kz=1.1, s0=12.1, z0=2.8, pilots=[0.0], ws=1.9, snap=0.9, pz=0.2)
STORES = [('C', 3, 1, ST_TANK, (0, -8, 0)), ('R', 4, 2, ST_BOMB, (20, -8, 0)), ('L', 4, 1, ST_BOMB, (-20, -8, 0)), ('R2', 4, 2, ST_POD, (34, -7, 0)), ('L2', 4, 1, ST_POD, (-34, -7, 0))]
# Kuoyi 2026-12-14: 5-inch HVAR (8 total), one by one (not a pod)
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/F4U/ref/F4U_line.jpg',
           side=dict(o=(15, 68), ppf=7.84, box=(0, 15, 285, 100)),
           top=dict(o=(15, 300.9), ppf=7.84, box=(0, 125, 285, 475)))


# ------------------------------------------------------------------ paint
SEA, INT, WHT = 141, 138, 145


def _side(s, z, left):
    c = INS.us_star(s - 22.3, z - 0.9, 1.15, '1943')
    if c is not None: return c
    t = text_at('96', (s - 18.4) if left else (18.4 - s), z + 0.2, 1.3, edge=0)
    if t == 1: return 144
    zt = fus_zt(s)
    if s < 0.9: base = SEA
    elif z > zt - 0.55: base = SEA
    elif z > -1.4: base = INT
    else: base = WHT
    k = 'F' if any(on(s, p, 0.05) for p in (4.46, 12.1, 20.4, 26.8)) else None
    if on(s, 0.9, 0.08): k = 'L'
    if on(s, 27.9, 0.05) and z > 2.4: k = 'L'
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    base = WHT if bottom else SEA
    if ax < fus_w(s) + 0.15: return base
    if s > 27.0: return seam_col(base, 'L' if on(s, 31.0, 0.06) and ax > 0.5 else None)
    if (x < 0) != bottom:                                                  # upper LEFT, lower RIGHT
        c = INS.us_star(ax - 15.0, chord_s(15.0, 0.45) - s, 2.2, '1943')
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(KNEE, 9.4)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')

# carrier arrestor hook (Kuoyi 2026-12-11): drawn while lowered (H key)
HOOK = dict(s=27.0)
