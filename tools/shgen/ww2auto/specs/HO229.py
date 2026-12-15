# Horten Ho 229 / Gotha Go 229 V3 flying wing (Kuoyi's HO229_line = Ho 229 3-view (front, perspective side, top
# nose UP), HO229_color = Zoukei-Mura SWS model: RLM 81 / 82 upper, RLM 76 under, crosses on both wing surfaces,
# black-red-yellow bands across the centre trailing-edge point).  Built NEW with ww2auto: no tail at all (FINS = [],
# TP = None); the wide flat centre body (cockpit + the two Jumo 004 bays) is the fuselage, swept outer wing with the
# "W" trailing edge (forward at mid span, back to the centre point), elevons on the outer wing, small bubble canopy,
# tall tricycle gear (big nose wheel aft, main legs inward).  Jumo intakes / exhausts painted on the body.
# Measured on HO229_line.png (545 x 366): top view nose UP, centre x 272, nose y 125, 9.64 px/ft (span 530 px = 55 ft);
# front view for heights (canopy top 2.8 ft, ground -6.4 ft).  The side view is a perspective sketch (not measured).
# Real (V3): length 7.47 m (24 ft 6 in), span 16.76 m (55 ft), height 2.81 m (9 ft 2 in), wing 50.2 m2.
NAME = BASE = 'HO229'
LENGTH = 24.5
S0 = 11.0
FUS = [(0.90, 0.80, 0.60, -0.40, 2.0, 2.0),
       (1.80, 2.20, 1.30, -1.20, 2.2, 2.2),      # windshield base
       (2.20, 2.60, 1.50, -1.40, 5.0, 2.2),      # cockpit deck
       (5.00, 3.60, 1.80, -1.70, 5.0, 2.2),
       (8.00, 3.90, 1.80, -1.70, 2.4, 2.4),
       (14.0, 3.90, 1.50, -1.50, 2.4, 2.4),
       (20.0, 3.90, 0.90, -0.80, 2.4, 2.4),
       (22.5, 1.90, 0.50, -0.40, 2.2, 2.2),
       (24.4, 0.30, 0.15, -0.10, 2.0, 2.0)]
K_FUS = 8

DH = np.tan(np.radians(2.0))
def _z(h): return 0.0 + max(0.0, h - 3.9) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(3.9, 2.8, 20.0, 2.60), (5.2, 3.6, 18.7, 2.30), (10.9, 7.0, 15.6, 1.60), (20.0, 12.5, 18.8, 0.90),
         (25.7, 16.0, 20.8, 0.50), (27.3, 17.8, 20.0, 0.35), (27.6, 18.8, 19.4, 0.30)]]
AIL_X = (16.0, 25.5)

FINS = []
TP = None

FORCE_X = None
NACELLES = []
WHEELS_FT = {'M': (1.00, 0.40), 'T': (1.25, 0.45)}
GEAR = dict(main=[dict(pivot=(13.5, 5.9, -1.4), axle=(13.5, 5.9, -5.4), fold='in', door=True)],
            nose=dict(pivot=(5.5, 0.0, -1.5), axle=(3.5, 0.0, -5.15), fold='aft'))
GZ = -6.4
PROPS = []
CK = dict(kx=0.85, ky=0.8, kyg=0.8, kz=1.2, s0=1.8, z0=1.3, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/HO229/ref/HO229_line.png',
           top=dict(o=(272, 125), ppf=9.64, es=(0, 1), ea=(1, 0), box=(0, 120, 545, 366)))


# ------------------------------------------------------------------ paint
R81, R82, R76, BLK, RED, YEL, WHT = 94, 105, 79, 159, 177, 187, 144


def _camo(s, a): return R82 if mottle(s * 0.7, a * 0.7, 2, 1.6, 0.5) else R81


FLAG = False      # Kuoyi 2026-12-15: drop the odd tail bands, the tail is the same green as the body


def _flag(s, ax):
    """black-red-yellow bands across the centre trailing-edge point (Kuoyi's colour reference)"""
    if FLAG and ax < 4.5 and 19.6 < s < 22.6:
        k = int((s - 19.6) / 1.0)
        return (BLK, RED, YEL)[min(k, 2)]
    return None


def _side(s, z, left):
    if s < 2.0 and abs(z) < 0.9: return 157                           # Jumo intake lips (front of the body)
    if 14.3 < s < 16.0 and abs(z) < 0.7: return 157                    # exhausts
    if FLAG and s > 19.6: return _flag(s, 0.0) or R76
    upper = z > -0.3
    base = _camo(s, z * 1.6) if upper else R76
    return seam_col(base, 'F' if any(on(s, p, 0.05) for p in (5.0, 8.0, 14.0)) else None)


def _top(s, ax, bottom):
    f = _flag(s, ax)
    if f is not None: return f
    on_fus = ax < fus_w(s) + 0.12
    if on_fus:
        if abs(ax - 2.0) < 0.9 and s < 2.2: return 157                  # intakes
        return R76 if bottom else _camo(s, ax)
    c = INS.balkenkreuz(s - chord_s(19.0, 0.5), ax - 19.0, 1.9, 'early')
    if c is not None: return c
    base = R76 if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(10.9, 16.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
