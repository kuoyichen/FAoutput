# Mitsubishi G4M1 Model 11 "Betty" (Kuoyi's G4M1_line = G4M1 3-view, G4M1_color = Arma Hobby G4M1 sheet, profile 1:
# "359" of the 705 Kokutai, Rabaul, June 1943: IJN dark green upper, light grey under, black cowlings, yellow inner
# wing leading edges, hinomaru on the fuselage and both wing surfaces, white "359" on the fin).
# Built NEW with ww2auto: cigar fuselage with the stepped cockpit (F51 glass scaled up, 2 pilots side by side),
# glazed nose + tail turret painted, two Kasei nacelles (nacelle() pods), 4-blade props, gear aft into the nacelles,
# retractable tail wheel; bombs / torpedo carried internally (no external stores drawn).
# Measured on G4M1_line.jpg (204 x 247, small): side nose LEFT, nose (2.1, 29), 2.345 px/ft; top view nose LEFT,
# centre y 149.2, 2.345 px/ft (span 192.5 px = 82 ft); outline widths trimmed ~10 % for the thick lines.
# Real: length 19.97 m (65.5 ft), span 24.89 m (81.7 ft), height 6.0 m.
NAME = BASE = 'G4M1'
LENGTH = 65.5
S0 = 22.0
FUS = [(0.20, 0.50, 0.45, -0.55, 2.0, 2.0),
       (1.24, 1.30, 1.40, -2.00, 2.0, 2.0),
       (3.37, 2.20, 2.50, -3.20, 2.0, 2.0),
       (6.50, 2.75, 3.20, -4.30, 2.0, 2.1),
       (9.77, 3.10, 3.60, -4.70, 2.1, 2.2),      # cockpit glazing front
       (10.3, 3.15, 3.65, -4.80, 5.0, 2.2),      # cockpit deck
       (18.6, 3.55, 3.85, -4.90, 5.0, 2.2),
       (19.4, 3.60, 3.85, -4.90, 2.2, 2.2),
       (31.0, 3.40, 3.85, -4.90, 2.2, 2.2),
       (41.7, 3.10, 3.70, -4.30, 2.1, 2.1),
       (50.3, 2.40, 3.30, -3.10, 2.0, 2.0),
       (58.8, 1.60, 2.60, -1.90, 2.0, 2.0),
       (63.1, 1.00, 1.60, -1.00, 2.0, 2.0),
       (65.5, 0.25, 0.60, -0.20, 2.0, 2.0)]
K_FUS = 10

DH = np.tan(np.radians(4.0))
def _z(h): return -0.80 + (h - 3.4) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(3.4, 18.3, 31.1, 2.40), (8.0, 18.7, 31.0, 2.20), (10.3, 18.8, 30.9, 2.10), (12.6, 18.9, 30.8, 2.00),
         (20.0, 19.4, 30.0, 1.60), (30.0, 19.9, 28.7, 1.20), (38.0, 20.4, 27.7, 0.90), (40.5, 21.0, 26.3, 0.60),
         (41.0, 21.6, 25.0, 0.50)]]
AIL_X = (26.0, 39.0)

FINS = [dict(x=0.0, hinge=60.0,
             out=[(50.3, 3.3), (53.9, 8.1), (57.0, 10.5), (60.0, 11.5), (61.8, 10.8), (62.8, 8.1), (63.4, 4.4),
                  (63.3, 1.4), (60.0, 1.6), (53.0, 2.6)])]
TP = dict(z=1.4, hinge=58.8, x0=0.4, lens=False,
          out=[(53.5, 0.0), (53.6, 8.0), (54.2, 13.0), (55.2, 15.8), (56.8, 16.8), (58.8, 16.8), (60.6, 16.0),
               (61.4, 14.0), (61.4, 0.0)])

NAC_X, NAC_Z = 10.3, -0.5
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.7, s0=7.5, s1=23.5)]
WHEELS_FT = {'M': (1.95, 0.60), 'T': (0.80, 0.30)}
GEAR = dict(main=[dict(pivot=(15.5, NAC_X, -1.5), axle=(16.5, NAC_X, -6.3), fold='aft', door=False)],
            tail=dict(pivot=(55.0, -1.8), len=1.4))
GZ = -8.25
PROPS = [dict(s=9.0, x=NAC_X, z=NAC_Z, R=5.58, n=4, col=158), dict(s=9.0, x=-NAC_X, z=NAC_Z, R=5.58, n=4, col=158)]
CK = dict(kx=1.5, ky=1.3, kyg=1.4, kz=0.85, s0=9.8, z0=3.65, pilots=[(0.0, -1.1), (0.0, 1.1)], ws=1.9, snap=0.9,
          pz=0.15)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/G4M1/ref/G4M1_line.jpg',
           side=dict(o=(2.1, 29.0), ppf=2.345, box=(0, 0, 160, 46)),
           top=dict(o=(2.1, 149.2), ppf=2.345, box=(0, 50, 160, 247)))

NAC_PROF = [(8.0, 0.40, 0.40, 0.0), (9.0, 1.40, 1.40, 0.0), (9.6, 2.20, 2.20, 0.0), (14.0, 2.45, 2.45, -0.10),
            (19.5, 2.00, 2.30, -0.30), (23.0, 0.50, 0.60, -0.30)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF)


# ------------------------------------------------------------------ paint
DGN, LGY, BLK, YEL, GLS, WHT = 108, 147, 159, 187, 131, 144


def _glass(s, z):
    """glazed nose and tail turret: light blue panes with dark frames"""
    if s < 4.0 or s > 63.2:
        fr = any(on(s, p, 0.12) for p in (1.2, 2.4, 3.4, 64.0, 64.8)) or any(on(z, p, 0.12) for p in (-1.0, 0.0, 1.0))
        return 157 if fr else GLS
    return None


def _side(s, z, left):
    nac = abs(z - NAC_Z) < 2.8 and 7.5 < s < 23.5 and abs(z - NAC_Z) < 2.8
    g = _glass(s, z)
    if g is not None: return g
    if nac and s < 13.0: return BLK                                       # cowlings
    if s > 56.5:
        t = text_at('359', (s - 59.6) if left else (59.6 - s), z - 7.6, 2.0, edge=0)
        if t == 1: return WHT
    c = INS.hinomaru(s - 38.0, z + 0.2, 2.4)
    if c is not None: return c
    upper = z > -1.2 + 0.4 * np.sin(s * 0.7)
    base = DGN if upper else LGY
    k = 'F' if any(on(s, p, 0.06) for p in (9.8, 19.4, 31.0, 41.7, 50.3)) else None
    if on(s, 60.0, 0.06) and z > 1.5: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    base = LGY if bottom else DGN
    if s < 4.0 or s > 63.2:
        g = _glass(s, ax)
        if g is not None and ax < fus_w(s) + 0.2: return g
    if abs(ax - NAC_X) < 2.6 and 7.5 < s < 13.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return base
    if s > 50.0: return seam_col(base, 'L' if on(s, 58.8, 0.07) and ax > 0.5 else None)
    le = wing_sec(ax)[0]
    if not bottom and 3.6 < ax < 20.0 and le - 0.1 <= s < le + 1.4: return YEL     # yellow inner LE (ID)
    c = INS.hinomaru(s - chord_s(30.0, 0.45), ax - 30.0, 3.2)
    if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(14.0, 20.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
