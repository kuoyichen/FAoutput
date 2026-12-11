# Messerschmitt Me 163B-1a Komet (Kuoyi's ME163_line = Me 163B 3-view, ME163_color = LF Models M7237 camouflage
# mask sheet: RLM 70 black green / 71 dark green soft-edged pattern on top, RLM 65 light blue sides and under).
# Built NEW with ww2auto: tailless rocket interceptor, short teardrop fuselage, swept wing with elevons (AIL_X over
# the whole trailing edge, no tailplane), tall fin + rudder, small bubble canopy, 2-blade nose generator prop, retractable
# landing skid (no wheels).  Balkenkreuze added (period markings rule).
# Measured on ME163_line.jpg: side nose LEFT, nose (6, 74) 12.84 px/ft; top view nose LEFT, centre y 314,
# 12.84 px/ft (span 393 px = 30.6 ft).
# Real: length 5.98 m (19.6 ft), span 9.33 m (30.6 ft), height 2.75 m.
NAME = BASE = 'ME163'
LENGTH = 19.5
S0 = 9.0
FUS = [(0.15, 0.35, 0.35, -0.35, 2.0, 2.0),
       (0.70, 0.70, 0.85, -0.66, 2.0, 2.0),
       (1.50, 1.05, 1.45, -1.10, 2.0, 2.0),
       (3.00, 1.55, 1.85, -1.62, 2.1, 2.3),      # windshield base
       (3.50, 1.60, 2.00, -1.70, 5.0, 2.4),      # cockpit deck
       (8.30, 1.58, 2.00, -1.75, 5.0, 2.4),
       (9.00, 1.55, 2.18, -1.75, 2.1, 2.4),
       (11.2, 1.45, 2.18, -1.72, 2.0, 2.4),
       (14.1, 1.10, 1.67, -1.60, 2.0, 2.3),
       (17.0, 0.70, 1.20, -1.20, 2.0, 2.1),
       (19.0, 0.30, 0.62, -0.66, 2.0, 2.0),
       (19.5, 0.10, 0.10, -0.25, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(1.0))
def _z(h): return -0.20 + (h - 1.5) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(1.5, 4.6, 14.5, 1.40), (2.9, 5.2, 13.0, 1.30), (8.0, 7.9, 13.9, 0.95), (13.0, 10.4, 14.75, 0.60),
         (14.6, 11.2, 15.0, 0.50), (15.1, 11.8, 15.0, 0.45), (15.3, 12.6, 14.8, 0.40)]]
AIL_X = (3.8, 14.4)

FINS = [dict(x=0.0, hinge=17.7,
             out=[(14.3, 1.8), (15.9, 5.18), (16.0, 5.33), (18.8, 5.33), (19.0, 4.98), (19.2, 1.09), (19.0, 0.6),
                  (16.5, 1.2)])]
TP = None

FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (1.15, 0.40), 'T': (0.49, 0.18)}
# Kuoyi 2026-12-11: the Komet lands on a retractable skid, no wheels (take-off dolly / tail wheel not drawn)
GEAR = dict(skid=dict(pivot=(5.6, -1.72), hw=0.36, t=0.12, col=129,
                      line=[(4.5, -1.85), (5.0, -2.25), (5.6, -2.42), (10.0, -2.42), (10.4, -2.30)],
                      struts=[(5.6, 0.22, -1.72, 5.6), (8.6, 0.0, -1.74, 8.6), (7.2, 0.0, -1.74, 8.6)]))
GZ = -2.42
PROPS = [dict(s=0.05, x=0.0, z=0.0, R=0.65, n=2, col=158)]          # wind-driven generator
CK = dict(kx=0.85, ky=0.8, kyg=0.8, kz=0.55, s0=3.0, z0=2.0, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0,
          rail=0.3, glint=5)   # Kuoyi 2026-12-11: top rails + white glints further in (canopy looked too wide)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/ME163/ref/ME163_line.jpg',
           side=dict(o=(6, 74), ppf=12.84, box=(0, 0, 265, 115)),
           top=dict(o=(6, 314), ppf=12.84, box=(0, 110, 265, 520)))


# ------------------------------------------------------------------ paint
C70, C71, C65 = 110, 105, 129


def _camo(s, a): return splinter(s, a, C70, C71, seed=5, cell=2.2)


def _side(s, z, left):
    c = INS.balkenkreuz(s - 12.0, z - 0.2, 1.0, 'early')
    if c is not None: return c
    if z > 1.2 or (s > 14.0 and z > 0.6): base = _camo(s, z)
    elif z > -0.6: base = C71 if mottle(s, z, 6, 0.45, 0.28) else C65
    else: base = C65
    k = 'F' if any(on(s, p, 0.04) for p in (3.0, 8.3, 14.1)) else None
    if on(s, 17.7, 0.04) and z > 1.2: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    base = C65 if bottom else _camo(s, ax)
    if ax < fus_w(s) + 0.1: return base
    c = INS.balkenkreuz(s - chord_s(10.0, 0.40), ax - 10.0, 1.2, 'early')
    if c is not None: return c
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(8.6,), flap=False))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
