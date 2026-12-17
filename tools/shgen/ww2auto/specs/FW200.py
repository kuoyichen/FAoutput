# Focke-Wulf Fw 200C-3 Condor (Kuoyi's FW200_line = Fw 200C-3/U1 3-view (top nose LEFT, side nose LEFT, front),
# FW200_color = Trumpeter marking guide "KE+IX" W.Nr. 0099 of KG 40: RLM 70/71 splinter upper, RLM 65 under, yellow
# fuselage band and yellow under-wing tips, Balkenkreuz on the fuselage and both wing surfaces).  Built NEW with
# ww2auto: long slim airliner fuselage with stepped glazed cockpit, ventral "Bola" gondola (box_loft), forward dorsal
# turret and rear dorsal gun position painted, straight-tapered low wing with four BMW-Bramo 323 nacelles
# (nacelle() pods), 3-blade VDM props, main gear forward into the inner nacelles, tail wheel.
# Measured on FW200_line.jpg (637 x 482): top view nose LEFT, nose (2.5, 242.5), 4.405 px/ft (span 475 px = 107.8 ft);
# side view nose LEFT, nose tip (285, 399.3) 4.44 px/ft.
# Real (C-3): length 23.45 m (76 ft 11 in), span 32.85 m (107 ft 9 in), height 6.30 m (20 ft 8 in).
NAME = BASE = 'FW200'
LENGTH = 76.0
S0 = 33.5
FUS = [(0.30, 0.60, 0.60, -0.60, 2.0, 2.0),
       (2.50, 1.90, 2.50, -1.80, 2.0, 2.0),
       (4.10, 2.60, 3.30, -2.60, 2.2, 2.4),      # windshield base
       (4.60, 2.80, 3.50, -2.80, 5.0, 2.4),      # cockpit deck
       (9.00, 3.30, 4.40, -3.50, 5.0, 2.4),
       (40.0, 3.30, 4.40, -2.60, 2.2, 2.4),
       (55.0, 2.60, 4.00, -1.70, 2.2, 2.3),
       (66.0, 1.60, 3.60, -0.50, 2.0, 2.0),
       (76.0, 0.40, 2.30, 0.80, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(5.0))
def _z(h): return -2.8 + max(0.0, h - 4.0) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(3.4, 19.3, 35.8, 3.40), (23.5, 21.2, 34.7, 2.55), (38.0, 23.3, 33.8, 1.70),
         (50.5, 26.4, 32.6, 0.90), (53.4, 28.5, 31.5, 0.60), (54.0, 29.6, 30.8, 0.40)]]
AIL_X = (33.0, 51.0)
FLAP = dict(x0=3.4, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=72.6,
             out=[(66.2, 3.6), (68.8, 10.5), (69.6, 12.0), (71.5, 12.3), (74.8, 12.0), (75.8, 10.0), (76.5, 3.0),
                  (76.2, 1.5), (72.6, 1.5)])]
TP = dict(z=1.5, hinge=71.2, x0=0.5, lens=False,
          out=[(65.8, 0.0), (65.8, 3.0), (68.5, 14.0), (69.5, 16.5), (74.0, 16.5), (75.3, 15.0), (75.6, 3.0),
               (75.6, 0.0)])

NAC_I, NAC_O = 9.9, 21.9
ZI, ZO = _z(NAC_I) + 0.3, _z(NAC_O) + 0.3
FORCE_X = None
NACELLES = [dict(x=NAC_I, z=ZI, r=2.3, s0=8.5, s1=23.3), dict(x=NAC_O, z=ZO, r=2.3, s0=12.9, s1=25.5)]
WHEELS_FT = {'M': (2.30, 0.80), 'T': (0.80, 0.35)}
# Kuoyi 2026-12-14: legs rake FORWARD (wheel ahead of the pivot, photos), still fold forward into the nacelle; pivot
# at the nacelle bottom: leg 30 deg from vertical, folded wheel centre ~ nacelle centre (ZI -2.0)
GEAR = dict(main=[dict(pivot=(20.5, NAC_I, -4.4), axle=(17.73, NAC_I, -9.2), fold='fwd', door=False)],
            tail=dict(pivot=(68.5, -0.8), len=1.8))
GZ = -11.5
PROPS = [dict(s=8.3, x=NAC_I, z=ZI, R=5.4, n=3, col=110, tip=None), dict(s=8.3, x=-NAC_I, z=ZI, R=5.4, n=3, col=110, tip=None),
         dict(s=12.7, x=NAC_O, z=ZO, R=5.4, n=3, col=110, tip=None), dict(s=12.7, x=-NAC_O, z=ZO, R=5.4, n=3, col=110, tip=None)]
CK = dict(kx=1.2, ky=0.9, kyg=0.9, kz=0.8, s0=4.1, z0=3.3, pilots=[(0.0, -1.0), (0.0, 1.0)], ws=2.0, snap=0.9, pz=0.0)
STORES = []

OVL = dict(img='/mnt/project-files/ww2auto/FW200/ref/FW200_line.jpg',
           side=dict(o=(285, 399.3), ppf=4.44, box=(270, 320, 637, 450)),
           top=dict(o=(2.5, 242.5), ppf=4.405, box=(0, 0, 340, 482)))

NAC_PROF_I = [(8.5, 1.00, 1.00, 0.0), (10.5, 2.20, 2.40, 0.0), (17.0, 2.00, 2.20, -0.3), (23.3, 0.40, 0.50, -0.2)]
NAC_PROF_O = [(12.9, 1.00, 1.00, 0.0), (14.9, 2.20, 2.40, 0.0), (20.0, 2.00, 2.20, -0.3), (25.5, 0.40, 0.50, -0.2)]


def EXTRA(M):
    for sx in (1, -1):
        nacelle(M, sx * NAC_I, ZI, NAC_PROF_I, K=4)
        nacelle(M, sx * NAC_O, ZO, NAC_PROF_O, K=4)
    box_loft(M, [(11.0, -0.6, 0.6, -3.7, -3.3), (13.0, -1.1, 1.1, -5.0, -3.2), (29.0, -1.1, 1.1, -5.0, -2.9),
                 (33.0, -0.6, 0.6, -3.6, -2.8)])                    # ventral "Bola" gondola


# ------------------------------------------------------------------ paint
R70, R71, R65, BLK, YEL, GLS = 110, 108, 130, 159, 187, 132


def _splinter(s, a): return splinter(s, a, R70, R71, seed=5, cell=4.5)


def _code(s, z, left):
    """KE (cross) IX: black, yellow band forward of the codes"""
    if 42.8 < s < 44.4 and z > -3.0: return YEL
    c = INS.balkenkreuz(s - 51.5, z + 0.2, 1.8, 'early')
    if c is not None: return c
    marks = [('KE', 47.2), ('IX', 55.8)] if left else [('IX', 47.2), ('KE', 55.8)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z + 0.2, 2.4)
        if t == 1: return BLK
    return None


def _side(s, z, left):
    if 4.1 < s < 8.6 and z > 1.6:                                    # cockpit glazing frames
        if any(on(s, p, 0.12) for p in (5.4, 6.8, 8.2)): return 157
    if 30.0 < s < 33.0 and -4.5 < z < -3.4: return GLS              # gondola rear gun window
    c = _code(s, z, left)
    if c is not None: return c
    upper = z > -1.6 or (s > 55.0 and z > -0.8)
    base = _splinter(s, z) if upper else R65
    k = 'F' if any(on(s, p, 0.07) for p in (9.0, 20.0, 40.0, 55.0)) else None
    if on(s, 72.6, 0.07) and z > 3.6: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        if bottom: return YEL if 42.8 < s < 44.4 else R65
        if np.hypot(ax, s - 13.5) < 1.2: return GLS                    # forward dorsal turret
        if ax < 0.9 and 52.5 < s < 55.0: return GLS                     # rear dorsal gun position
        return _splinter(s, ax)
    if s > 64.0:
        base = R65 if bottom else _splinter(s, ax)
        return seam_col(base, 'L' if on(s, 71.2, 0.08) and ax > 0.5 else None)
    if bottom and ax > 46.0: return YEL                                 # yellow under-wing tips
    c = INS.balkenkreuz(s - chord_s(42.0, 0.45), ax - 42.0, 2.2, 'early')
    if c is not None: return c
    base = R65 if bottom else _splinter(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(NAC_I + 2.4, NAC_O + 2.4)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
