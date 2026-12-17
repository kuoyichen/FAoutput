# Heinkel He 219 A-7 Uhu (Kuoyi's HE219_line = He 219 A 3-view (side nose LEFT, top nose UP, front),
# HE219_color = model photo: RLM 76 light blue with dense RLM 75 grey squiggle mottle all over, black Balkenkreuz,
# "..+.L" code with yellow L, SN-2 radar aerials).  Built NEW with ww2auto: slim deep fuselage, shoulder wing, two
# long DB 603 nacelles (annular radiators) projecting far past the trailing edge, twin fins, tricycle gear (nose
# gear aft, mains aft into the nacelles), tandem 2-seat canopy (pilot + radio operator facing aft, frame between).
# Measured on HE219_line.jpg (382 x 523): side view nose LEFT, nose (72.7, 45 = nacelle thrust line) 5.5 px/ft;
# top view nose UP, centre x 191.5, nose y 107.5, 5.91 px/ft (span 60.7 ft = 359 px).
# Real (A-7): length 15.33 m (50.3 ft; 51 ft with the radar), span 18.5 m (60.7 ft), height 4.1 m.
NAME = BASE = 'HE219'
LENGTH = 51.0
S0 = 20.0
FUS = [(0.30, 0.60, 2.40, -0.70, 2.0, 2.0),      # nose (glazed cockpit nose)
       (1.20, 1.30, 3.60, -1.10, 2.0, 2.0),
       (2.40, 1.60, 4.40, -1.35, 2.3, 2.2),      # windshield base
       (2.80, 1.65, 4.50, -1.40, 5.0, 2.2),      # tandem canopy deck
       (8.60, 1.70, 4.70, -1.45, 5.0, 2.2),
       (9.20, 1.70, 4.60, -1.45, 2.2, 2.2),
       (15.3, 1.55, 4.00, -1.60, 2.1, 2.1),
       (24.4, 1.35, 3.20, -1.80, 2.0, 2.0),
       (36.5, 0.97, 1.80, -1.60, 2.0, 2.0),
       (45.6, 0.60, 0.90, -0.60, 2.0, 2.0),
       (50.8, 0.15, 0.60, 0.00, 2.0, 2.0)]
K_FUS = 6                        # Kuoyi 2026-12-15: 8 -> 6 + ORDER_EPS 2.5 so the bomb/torpedo stations fit CODE
ORDER_EPS = 2.5

DH = np.tan(np.radians(5.0))
def _z(x): return 1.3 + max(0.0, x - 8.0) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(1.7, 15.2, 25.8, 1.70), (8.0, 15.15, 25.4, 1.55), (13.0, 15.1, 24.6, 1.35), (17.2, 15.05, 24.1, 1.20),
         (23.9, 15.0, 21.2, 0.95), (29.0, 15.0, 19.5, 0.65), (29.9, 15.3, 18.8, 0.50), (30.3, 15.9, 18.2, 0.40)]]
AIL_X = (20.0, 29.5)
FLAP = dict(x0=1.7, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)

FIN_X = 10.2
_FIN = [(45.6, 0.9), (45.6, 4.6), (46.3, 5.3), (47.4, 5.45), (49.2, 5.1), (50.4, 2.75), (50.4, -0.3), (50.1, -1.5),
        (48.0, -2.1), (46.2, -1.5), (45.8, 0.0)]
FINS = [dict(x=FIN_X, hinge=48.9, out=_FIN), dict(x=-FIN_X, hinge=48.9, out=_FIN)]
TP = dict(z=0.9, hinge=48.2, x0=0.4, lens=False,
          out=[(45.4, 0.0), (45.4, 1.0), (45.0, 9.6), (45.2, FIN_X), (50.3, FIN_X), (50.5, 9.6), (50.4, 0.0)])

NAC_X, NAC_Z = 8.0, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.2, r=2.5, s0=7.6, s1=32.6)]
WHEELS_FT = {'M': (1.50, 0.50), 'T': (1.15, 0.38)}
GEAR = dict(main=[dict(pivot=(17.5, NAC_X, -1.5), axle=(18.9, NAC_X, -5.45), fold='aft', door=False)],
            nose=dict(pivot=(2.5, 0.0, -1.2), axle=(0.8, 0.0, -5.8), fold='aft'))
GZ = -6.95
PROPS = [dict(s=8.2, x=NAC_X, z=NAC_Z, R=5.6, n=3, col=159, tip=159),
         dict(s=8.2, x=-NAC_X, z=NAC_Z, R=5.6, n=3, col=159, tip=159)]     # VDM 3-blade 3.4 m
CK = dict(kx=0.85, ky=1.0, kyg=1.0, kz=1.5, s0=2.6, z0=4.5, pilots=[0.0, 3.4], ws=1.0, snap=0.9, pz=0.1,
          frames=True, back=[1])
STORES = [('C', 3, 1, ST_TORP, (0, -6, 0)), ('R', 4, 2, ST_BOMB, (12, 2, 0)), ('L', 4, 1, ST_BOMB, (-12, 2, 0))]   # Kuoyi 2026-12-15: bomb + torpedo stations
STORE_KINDS = (ST_BOMB, ST_TORP)   # only bomb + torpedo meshes (CODE room)

OVL = dict(img='/mnt/project-files/ww2auto/HE219/ref/HE219_line.jpg',
           side=dict(o=(72.7, 45), ppf=5.5, box=(40, 0, 370, 90)),
           top=dict(o=(191.5, 107.5), ppf=5.91, es=(0, 1), ea=(1, 0), box=(0, 90, 382, 420)))

NAC_PROF = [(7.6, 0.40, 0.40, 0.0), (9.0, 2.20, 2.20, 0.0), (12.0, 2.50, 2.50, -0.1),
            (22.0, 2.20, 2.20, -0.2), (32.6, 0.30, 0.35, 0.0)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)
    # ventral weapons tray (2 x MG 151/20)
    box_loft(M, [(16.0, -0.7, 0.7, -1.70, -1.40), (17.0, -0.9, 0.9, -2.60, -1.45), (26.0, -0.9, 0.9, -2.60, -1.60),
                 (27.5, -0.5, 0.5, -1.95, -1.70)])


# ------------------------------------------------------------------ paint
R76, R75, BLK, YEL, WHT = 79, 156, 159, 187, 144


def _mott(s, a):
    """dense RLM 75 squiggle mottle over RLM 76 (night fighter)"""
    return R75 if mottle(s * 0.9, a * 0.9, 5, 0.75, 0.38) else R76


def _code(s, z, left):
    """D5 (cross) A L (yellow L), left side reads nose->tail"""
    c = INS.balkenkreuz(s - 31.0, z - 1.6, 1.2, 'early')
    if c is not None: return c
    marks = [('D5', 27.4, BLK), ('A', 34.0, BLK), ('L', 35.6, YEL)] if left else \
            [('L', 26.4, YEL), ('A', 28.0, BLK), ('D5', 34.6, BLK)]
    for txt, sc, col in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 1.6, 1.6)
        if t == 1: return col
    return None


def _side(s, z, left):
    nac = abs(z - NAC_Z) < 2.6 and 7.6 < s < 32.7 and z < 1.0
    if nac and s < 9.0: return BLK                                   # black spinners
    c = _code(s, z, left)
    if c is not None: return c
    base = _mott(s, z)
    k = 'F' if any(on(s, p, 0.06) for p in (2.4, 9.2, 15.3, 24.4, 36.5)) else None
    if on(s, 48.9, 0.06) and abs(z - 1.5) < 4.0 and s > 45.0: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if abs(ax - NAC_X) < 1.0 and 7.6 <= s < 9.0: return BLK
    on_fus = ax < fus_w(s) + 0.15
    if on_fus: return R76 if bottom else _mott(s, ax)
    if s > 44.0:
        base = R76 if bottom else _mott(s, ax)
        return seam_col(base, 'L' if on(s, 48.2, 0.07) and ax > 0.4 else None)
    c = INS.balkenkreuz(s - chord_s(22.0, 0.45), ax - 22.0, 1.8, 'early')
    if c is not None: return c
    base = R76 if bottom else _mott(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(10.5, 20.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
