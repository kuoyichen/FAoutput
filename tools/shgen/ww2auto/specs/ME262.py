# Messerschmitt Me 262 A-1a Schwalbe (Kuoyi's ME262_line = Me-262A 3-view, ME262_color = HobbyBoss 80369 sheet:
# Me 262 A-1a "9K+LK" of I./KG 51, 1945: RLM 81/82 greens on top with dense mottle on the sides, RLM 76 under,
# light grey Jumo nacelles, red "2" outlined white on the nose, black/white Balkenkreuze).
# Built NEW with ww2auto: triangular-section fuselage (narrow top, flat wide bottom), swept wing with the Jumo 004
# nacelles slung under it (nacelle() pods, dark intake + exhaust cone, no props), high-set tailplane on the fin,
# tricycle gear (main legs fold inward into the fuselage, nose leg aft).  No fin swastika (never drawn).
# Measured on ME262_line.jpg: side nose LEFT, nose (69, 75) 10.45 px/ft; top view nose DOWN, centre x 224.8,
# nose y 529, 10.45 px/ft (span 429 px = 41.0 ft); front view for dihedral and the main gear track.
# Real: length 10.6 m (34.8 ft), span 12.51 m (41.0 ft), height 3.5 m.
NAME = BASE = 'ME262'
LENGTH = 34.6
S0 = 13.5
FUS = [(0.15, 0.25, 0.25, -0.25, 2.0, 2.0),
       (1.05, 0.75, 1.15, -0.86, 2.0, 2.0),
       (2.97, 1.30, 1.72, -1.15, 1.8, 2.4),
       (5.20, 2.00, 2.15, -1.35, 1.8, 2.6),
       (7.75, 2.42, 2.49, -1.50, 1.8, 2.8),
       (12.3, 2.64, 2.62, -1.60, 1.9, 2.8),      # windshield base
       (12.8, 2.64, 2.62, -1.60, 5.0, 2.8),      # cockpit deck
       (17.3, 2.50, 2.62, -1.40, 5.0, 2.8),
       (19.8, 2.15, 2.45, -1.20, 1.8, 2.6),
       (22.1, 1.98, 2.30, -0.86, 1.8, 2.4),
       (26.9, 1.32, 1.72, -0.57, 1.8, 2.2),
       (31.0, 0.50, 1.20, -0.15, 2.0, 2.0),
       (34.5, 0.08, 0.35, 0.05, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(3.5))
def _z(h): return -1.0 + (h - 2.5) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.5, 10.2, 17.9, 1.00), (4.6, 10.9, 17.85, 0.95), (7.1, 11.6, 17.5, 0.90), (8.6, 12.0, 17.1, 0.85),
         (16.8, 14.4, 18.0, 0.60), (19.2, 15.0, 18.2, 0.50), (19.9, 15.4, 17.9, 0.45), (20.4, 16.2, 17.4, 0.40)]]
AIL_X = (12.5, 19.2)

FINS = [dict(x=0.0, hinge=33.2,
             out=[(26.9, 1.5), (29.8, 4.1), (32.4, 6.6), (33.2, 7.0), (34.2, 6.6), (34.7, 3.35), (34.9, 0.86),
                  (34.5, 0.2), (33.0, 0.4), (28.5, 1.2)])]
TP = dict(z=3.16, hinge=32.0, x0=0.0, lens=False,
          out=[(29.4, 0.0), (29.4, 1.0), (32.0, 5.5), (32.3, 5.8), (32.9, 5.8), (33.0, 5.0), (32.8, 0.8), (32.8, 0.0)])

NAC_X, NAC_Z = 7.1, -2.05
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z, r=1.6, s0=6.4, s1=20.0)]
WHEELS_FT = {'M': (1.34, 0.45), 'T': (1.05, 0.35)}
GEAR = dict(main=[dict(pivot=(13.5, 4.4, -1.3), axle=(14.3, 4.4, -4.3), fold='in', door=True)],
            nose=dict(pivot=(2.5, 0.0, -1.0), axle=(1.53, 0.0, -4.3), fold='aft'))
GZ = -5.6
PROPS = []
CK = dict(kx=0.95, ky=0.8, kyg=0.8, kz=0.8, s0=12.3, z0=2.62, pilots=[0.0], ws=0.9, snap=0.9, pz=0.15)
STORES = [('R', 3, 2, ST_BOMB, (4, -6, 9)), ('L', 3, 1, ST_BOMB, (-4, -6, 9)), ('R2', 4, 2, ST_POD, (30, -4, 0)), ('L2', 4, 1, ST_POD, (-30, -4, 0))]
ROCKETS = dict(n=6, dx=2, L=8, r=1.0, col=151, sides=3, post=False)   # Kuoyi 2026-12-14: R4M on wooden racks (2 x 12), 6 per side drawn, one by one (other planes: rocket pods)
# Kuoyi 2026-12-14: R4M on wooden racks (2 x 12), 0.81 m; 6 per side drawn, one by one (not a pod)

OVL = dict(img='/mnt/project-files/ww2auto/ME262/ref/ME262_line.jpg',
           side=dict(o=(69, 75), ppf=10.45, box=(55, 0, 445, 140)),
           top=dict(o=(224.8, 529), ppf=10.45, es=(0, -1), ea=(1, 0), box=(0, 165, 457, 535)))

NAC_PROF = [(6.6, 0.95, 0.95, 0.0), (7.5, 1.30, 1.35, 0.0), (12.0, 1.38, 1.42, 0.0), (17.0, 1.30, 1.30, 0.0),
            (19.0, 0.80, 0.80, 0.05), (19.8, 0.25, 0.25, 0.05)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF)


# ------------------------------------------------------------------ paint
C81, C82, C76, NAC, RED, WHT = 110, 104, 129, 155, 177, 144   # NAC dark grey (Kuoyi 2026-12-14)


def _camo(s, a): return C82 if mottle(s, a, 4, 1.3, 0.42) else C81


def _side(s, z, left):
    nac = abs(z - NAC_Z) < 1.7 and 6.3 < s < 20.2 and z < -0.5
    if nac:
        if s < 6.95 or s > 18.9: return 157                                # intake lip / exhaust cone
        return seam_col(NAC, 'F' if any(on(s, p, 0.06) for p in (7.5, 12.0, 17.0)) else None)
    t = text_at('2', (s - 6.2) if left else (6.2 - s), z - 0.7, 1.9, edge=0.12)
    if t == 1: return RED
    if t == 3: return WHT
    c = INS.balkenkreuz(s - 24.5, z - 0.6, 1.35, 'early')
    if c is not None: return c
    if z > 1.4 or s > 26.5: base = _camo(s, z)
    elif z > -0.9: base = C81 if mottle(s, z, 9, 0.55, 0.30) else (C82 if mottle(s, z, 2, 0.5, 0.22) else C76)
    else: base = C76
    k = 'F' if any(on(s, p, 0.05) for p in (7.75, 12.3, 19.8, 26.9)) else None
    if on(s, 33.2, 0.05) and z > 0.6: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    base = C76 if bottom else _camo(s, ax)
    if abs(ax - NAC_X) < 1.4 and 6.3 < s < 20.2 and bottom: return NAC if 6.95 < s < 18.9 else 157
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return base
    if s > 28.0: return seam_col(base, 'L' if on(s, 32.0, 0.06) and ax > 0.3 else None)
    c = INS.balkenkreuz(s - chord_s(14.5, 0.45), ax - 14.5, 1.45, 'early')
    if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(NAC_X + 1.5,)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
