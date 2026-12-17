# Boeing B-29 Superfortress (Kuoyi's B29_line = B-29 3-view (top nose LEFT, side nose LEFT, front), B29_color = model
# photos: natural metal overall, red fin top with a black tail letter, star-and-bar on the fuselage sides, upper LEFT and
# lower RIGHT wing (SIGNED_TB), glazed round nose).  Built NEW with ww2auto: long round pressurised fuselage, glazed
# stepless nose (pilots inside it), high-aspect mid wing, four R-3350 nacelles (nacelle() pods), 4-blade props,
# huge fin with the long dorsal fillet, tricycle gear (mains forward into the inner nacelles, nose leg aft), tail turret.
# Measured on B29_line.png (492 x 406): top view nose LEFT, centre y 204.4, nose x 16.7, 2.81 px/ft (span 141.25 ft);
# side view nose LEFT, nose (188.3, 104 = fuselage axis) 2.82 px/ft.
# Real: length 99 ft (30.18 m), span 141 ft 3 in (43.05 m), height 27 ft 9 in.
NAME = BASE = 'B29'
LENGTH = 99.0
S0 = 43.0
FUS = [(0.30, 1.50, 1.50, -1.50, 2.0, 2.0),      # glazed nose
       (2.00, 3.40, 3.40, -3.30, 2.0, 2.0),
       (4.60, 4.40, 4.50, -4.40, 2.0, 2.0),
       (5.00, 4.50, 4.60, -4.50, 5.0, 2.0),      # pilots inside the nose glazing (F51 glass + 2 pilots)
       (8.00, 4.65, 4.80, -4.80, 5.0, 2.0),
       (68.0, 4.65, 4.80, -4.60, 2.0, 2.0),
       (85.7, 2.40, 4.20, -1.10, 2.0, 2.0),
       (93.0, 1.60, 3.60, 0.50, 2.0, 2.0),
       (98.8, 0.60, 2.80, 1.40, 2.0, 2.0)]       # tail turret
K_FUS = 6
ORDER_EPS = 2.5

DH = np.tan(np.radians(4.5))
def _z(h): return 0.0 + (h - 4.65) * DH
WING = [(h, le, te, t, _z(h)) for h, le, te, t in
        [(4.65, 30.6, 46.4, 3.50), (31.2, 32.1, 44.6, 2.50), (50.0, 33.2, 43.6, 1.80),
         (69.6, 34.5, 42.0, 0.80), (70.6, 35.5, 40.5, 0.60)]]
AIL_X = (50.0, 69.0)
FLAP = dict(x0=4.65, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)

FINS = [dict(x=0.0, hinge=89.7,
             out=[(68.0, 4.8), (76.0, 8.5), (82.0, 14.0), (85.0, 19.5), (86.5, 22.5), (88.7, 23.3), (91.5, 22.6),
                  (93.5, 18.0), (95.5, 10.0), (96.8, 5.6), (96.0, 4.0), (89.7, 4.0)])]
TP = dict(z=3.3, hinge=91.0, x0=0.6, lens=False,
          out=[(83.0, 0.0), (83.0, 4.5), (85.5, 15.0), (87.0, 20.0), (88.5, 21.3), (91.0, 21.3), (93.9, 19.0),
               (96.0, 7.0), (96.9, 4.5), (96.9, 0.0)])

NAC_I, NAC_O = 17.3, 31.2
ZI, ZO = _z(NAC_I) - 0.6, _z(NAC_O) - 0.6
FORCE_X = None
NACELLES = [dict(x=NAC_I, z=ZI, r=2.8, s0=19.8, s1=46.0), dict(x=NAC_O, z=ZO, r=2.8, s0=22.7, s1=43.0)]
WHEELS_FT = {'M': (2.35, 0.75), 'T': (1.50, 0.50)}
GEAR = dict(main=[dict(pivot=(33.0, NAC_I, -2.0), axle=(36.9, NAC_I, -7.0), fold='aft', door=False)],
            nose=dict(pivot=(9.0, 0.0, -3.5), axle=(6.0, 0.0, -7.8), fold='aft'))
GZ = -9.3
PROPS = [dict(s=20.2, x=sx * NAC_I, z=ZI, R=8.1, n=4, col=159, tip=187) for sx in (1, -1)] + \
        [dict(s=23.1, x=sx * NAC_O, z=ZO, R=8.1, n=4, col=159, tip=187) for sx in (1, -1)]   # Hamilton 16 ft 7 in
CK = dict(kx=1.3, ky=0.8, kyg=0.8, kz=0.3, s0=4.8, z0=4.6, pilots=[(0.0, -1.2), (0.0, 1.2)], ws=2.4, snap=0.9, pz=0.0)
STORES = []
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/B29/ref/B29_line.png',
           side=dict(o=(188.3, 104), ppf=2.82, box=(180, 30, 480, 140)),
           top=dict(o=(16.7, 204.4), ppf=2.81, es=(1, 0), ea=(0, 1), box=(0, 0, 310, 360)))

NAC_PROF_I = [(19.8, 0.60, 0.60, 0.0), (21.8, 2.80, 2.80, 0.0), (36.0, 2.40, 2.60, -0.4),
              (46.0, 0.50, 0.60, -0.3)]
NAC_PROF_O = [(22.7, 0.60, 0.60, 0.0), (24.7, 2.80, 2.80, 0.0), (35.0, 2.30, 2.40, -0.3),
              (43.0, 0.50, 0.60, -0.2)]


def EXTRA(M):
    for sx in (1, -1):
        nacelle(M, sx * NAC_I, ZI, NAC_PROF_I, K=4)
        nacelle(M, sx * NAC_O, ZO, NAC_PROF_O, K=4)


# ------------------------------------------------------------------ paint
SILV, RED, WHT, BLK, GLS = 146, 177, 144, 159, 131
POLISH_BASE = SILV
# mid-wing: the inner wing panels between the nacelles take the SIDE block at fuselage-centre height -> keep that band
# plain silver-grey (no blue reflection band there)
POLISH_BANDS = [(18, 78), (34, 130), (44, 48), (114, 150), (132, 154), (152, 79), (181, 149)]
#                 # Kuoyi 2026-12-17: f10a-style polished natural metal (ww2auto polish)


def _glass(s, z):
    if s < 8.4 and z > -2.0:
        fr = any(on(s, p, 0.15) for p in (1.2, 2.6, 4.2, 6.0)) or any(on(z, p, 0.15) for p in (-0.5, 1.2, 2.8))
        return 157 if fr else GLS
    if s > 97.0: return GLS                                          # tail turret glazing
    return None


def _side(s, z, left):
    g = _glass(s, z)
    if g is not None: return g
    if s > 80.0 and z > 17.0: return RED                             # red fin top
    if s > 84.0 and 9.0 < z < 15.0:
        t = text_at('Z', (s - 90.0) if left else (90.0 - s), z - 12.0, 3.6, edge=0)
        if t == 1: return BLK
    c = INS.us_star(s - 60.0, z - 0.5, 2.6, '1943')
    if c is not None: return c
    k = 'F' if any(on(s, p, 0.15) for p in (8.6, 30.6, 46.4, 68.0, 85.7)) else None
    if on(s, 89.7, 0.12) and z > 4.0: k = 'L'
    return seam_col(SILV, k)


def _top(s, ax, bottom):
    x = ax; a = abs(x)
    if s < 8.4 and a < 3.0 and not bottom: return _glass(s, 2.0)
    on_fus = a < fus_w(s) + 0.2
    if on_fus: return seam_col(SILV, 'F' if any(on(s, p, 0.15) for p in (30.6, 46.4, 68.0)) else None)
    if s > 82.0:
        return seam_col(SILV, 'L' if on(s, 91.0, 0.15) and a > 1.0 else None)
    if (x < 0) != bottom:                                            # star upper LEFT / lower RIGHT
        c = INS.us_star(s - chord_s(52.0, 0.45), a - 52.0, 3.6, '1943')
        if c is not None: return c
    return seam_col(SILV, seam_wing_generic(s, a, bottom, panels=(17.3, 50.0)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
