# Hawker Hurricane Mk I (Kuoyi's HURR_line = Hurricane Mk I 3-view (front, top nose UP, side nose LEFT),
# HURR_color = AML marking guide: V6619 "NN-V", 310 (Czechoslovak) Sqn, Sept 1940: dark earth / dark green, sky
# under, B roundels on the upper wing, A1 on the fuselage, A on the lower wing, 1940 fin flash, sky spinner).
# Built NEW with ww2auto: Merlin III nose, thick wing with flat centre section and dihedral outer panels, deep
# ventral radiator, raised spine behind the hood, inward-retracting wide-track main gear, fixed tail wheel,
# 3-blade Rotol constant-speed prop.
# Measured on HURR_line.png (512 x 390): side view nose LEFT, spinner tip (8, 290) 9.25 px/ft; top view nose UP,
# spinner (322, 88) 9.08 px/ft (span 40 ft = 363 px).
# Real: length 31 ft 4 in (9.55 m), span 40 ft (12.19 m), height 13 ft 1.5 in.
NAME = BASE = 'HURR'
LENGTH = 31.35
S0 = 11.0
FUS = [(0.15, 0.25, 0.25, -0.25, 2.0, 2.0),      # spinner tip
       (1.00, 0.80, 0.80, -0.80, 2.0, 2.0),
       (2.70, 1.20, 1.10, -1.20, 2.0, 2.0),      # spinner back
       (4.50, 1.70, 1.46, -1.73, 2.1, 2.4),
       (7.20, 2.15, 1.73, -2.30, 2.2, 2.5),
       (9.60, 2.30, 1.73, -3.00, 2.3, 2.4),      # windshield base
       (10.1, 2.30, 1.75, -3.10, 5.0, 2.4),      # cockpit deck (F51 glass + pilot)
       (14.8, 2.25, 1.85, -3.15, 5.0, 2.3),
       (15.4, 2.10, 2.40, -3.10, 2.2, 2.3),      # raised spine behind the hood
       (18.0, 1.90, 1.95, -2.70, 2.1, 2.2),
       (20.6, 1.62, 1.40, -2.38, 2.0, 2.1),
       (23.3, 1.28, 0.70, -2.05, 2.0, 2.0),
       (26.1, 0.98, 0.25, -1.70, 2.0, 2.0),
       (28.9, 0.55, -0.05, -1.35, 2.0, 2.0),
       (31.0, 0.12, -0.45, -1.00, 2.0, 2.0)]
K_FUS = 12

DH = np.tan(np.radians(3.5))
def _z(h): return -2.4 + max(0.0, h - 5.6) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(2.2, 7.05, 15.10, 1.50), (5.6, 7.30, 14.30, 1.35), (10.6, 7.80, 13.50, 1.05), (14.2, 8.00, 13.10, 0.85),
         (17.4, 8.40, 12.50, 0.65), (18.9, 8.90, 12.20, 0.58), (19.7, 9.60, 11.70, 0.52), (20.0, 10.50, 10.90, 0.48)]]
AIL_X = (12.5, 19.2)
FLAP = dict(x0=2.2, deg=40)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=29.0,
             out=[(25.1, 0.20), (26.2, 1.60), (27.5, 3.60), (28.5, 4.65), (29.9, 4.30), (30.9, 3.00), (31.35, 1.10),
                  (31.2, -0.30), (30.7, -1.25), (29.0, -1.15), (27.5, -0.4)])]
TP = dict(z=0.55, hinge=29.1, x0=0.3, lens=False,
          out=[(26.0, 0.0), (26.0, 0.9), (26.4, 2.5), (26.9, 4.2), (27.6, 5.2), (28.6, 5.6), (29.8, 5.5), (30.6, 5.0),
               (30.9, 3.5), (30.9, 1.0), (30.9, 0.0)])

WHEELS_FT = {'M': (1.15, 0.38), 'T': (0.38, 0.15)}
GEAR = dict(main=[dict(pivot=(8.4, 4.4, -2.5), axle=(7.5, 3.9, -5.6), fold='in', door=True)],
            tail=dict(pivot=(26.4, -1.6), len=1.0, fixed=True))
GZ = -6.75
PROPS = [dict(s=1.0, x=0.0, z=0.0, R=5.65, n=3, col=159, tip=187)]       # Rotol 3-blade, 11 ft 3 in
CK = dict(kx=0.75, ky=1.0, kyg=1.0, kz=0.55, s0=9.6, z0=1.73, pilots=[0.0], ws=0.8, snap=0.9, pz=0.0)
STORES = []


def EXTRA(M):
    # deep ventral radiator bath under the wing centre section (Merlin glycol + oil cooler)
    box_loft(M, [(10.6, -0.85, 0.85, -3.20, -3.05), (11.4, -1.00, 1.00, -3.95, -3.05), (14.4, -1.00, 1.00, -3.95, -3.05),
                 (15.8, -0.80, 0.80, -3.25, -2.95)])


OVL = dict(img='/mnt/project-files/ww2auto/HURR/ref/HURR_line.png',
           side=dict(o=(8, 290), ppf=9.25, box=(0, 230, 310, 360)),
           top=dict(o=(322, 88), ppf=9.08, es=(0, 1), ea=(1, 0), box=(120, 80, 510, 380)))


# ------------------------------------------------------------------ paint
EARTH, DGN, SKY, BLK, WHT = 93, 108, 98, 159, 144
FRAMES = (2.7, 7.2, 10.1, 15.4, 20.6, 26.1)


def _camo(s, a):
    """1940 temperate land scheme: dark earth / dark green in broad curved bands"""
    return DGN if np.sin(s * 0.42 + a * 0.55 + 0.6 * np.sin(a * 0.8 - s * 0.2)) > 0.0 else EARTH


def _code(s, z, left):
    """NN (roundel) V: port reads NN forward, starboard V forward"""
    c = INS.raf_roundel(s - 20.4, z - 0.2, 1.55, 'A1')
    if c is not None: return c
    marks = [('NN', 16.3), ('V', 23.9)] if left else [('V', 16.6), ('NN', 24.2)]
    for txt, sc in marks:
        t = text_at(txt, (s - sc) if left else (sc - s), z - 0.15, 1.9, edge=0)
        if t == 1: return SKY
    t = text_at('V6619', (s - 27.2) if left else (27.2 - s), z + 0.5, 0.5, edge=0)
    if t == 1: return BLK
    return None


def _side(s, z, left):
    if s < 2.7: return SKY                                          # sky spinner
    if 27.6 < s < 29.0 and z > 0.9:                                 # 1940 fin flash (red fwd)
        c = INS.raf_fin_flash(s - 27.6, z - 0.9, 1.4, 2.8, '1940')
        if c is not None: return c
    c = _code(s, z, left)
    if c is not None: return c
    if 3.2 < s < 6.4 and 0.0 < z < 0.45:                           # 6 ejector exhaust stubs each side
        k = (s - 3.2) / (3.2 / 6) % 1.0
        return BLK if 0.2 < k < 0.75 else 157
    upper = z > -1.2 + 0.03 * s
    base = _camo(s, z * 1.4) if upper else SKY
    k = 'F' if any(on(s, p, 0.05) for p in FRAMES) else None
    if on(s, 29.0, 0.05) and z > 0.6: k = 'L'
    return seam_col(base, k)


def _top(s, ax, bottom):
    if s < 2.7: return SKY
    on_fus = ax < fus_w(s) + 0.15
    if on_fus:
        return SKY if bottom else seam_col(_camo(s, ax), 'F' if any(on(s, p, 0.05) for p in FRAMES) else None)
    if s > 25.8:
        base = SKY if bottom else _camo(s, ax)
        return seam_col(base, 'L' if on(s, 29.1, 0.06) and ax > 0.45 else None)
    c = INS.raf_roundel(s - chord_s(13.2, 0.45), ax - 13.2, 2.5 if not bottom else 2.0, 'B' if not bottom else 'A')
    if c is not None: return c
    base = SKY if bottom else _camo(s, ax)
    return seam_col(base, seam_wing_generic(s, ax, bottom, panels=(5.6, 10.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
