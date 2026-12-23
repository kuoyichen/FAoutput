# Northrop YF-23 Black Widow II (PAV-1 "801", 1990 ATF prototype).  Kuoyi 2026-12-21: "YF-23 之前做的很不好，現在全新
#重做，不用從 F-22 改，一樣有兩張圖，座艙拿 F22 的座艙來用，注意可動翼面、彈艙".  Built NEW with ww2auto (no F-22 / ATF
# geometry): chined forebody, diamond wing (LE +40 deg, TE -40 deg), two engine nacelles = faceted humps on the wing with
# the trapezoid intakes under it, exhaust troughs on the aft deck, all-moving V tails (ruddervators, VTAIL), flaperons +
# ailerons, belly weapon bay doors on FA's _PLbayOpen / _PLbayDoorPos (BAY), the F-22's own canopy + pilot (CK donor F22).
# Refs: YF23_color.png (the-blueprints 4-view, 1665 x 2040): top view nose (96, 414) 18.86 px/ft (67.4 ft = 1271 px,
# span 43.7 ft), side view nose (98, 905 = wing / chine plane) 18.80 px/ft, front view centre x 410, wing y 1106, 18.74
# px/ft; YF23_line.png (small dimensioned 3-view): gear stations (nose s 14.5, main s 39, track +-6.6 ft, ground -6.1).
# Real: length 67 ft 5 in (20.6 m), span 43 ft 7 in (13.3 m), height 13 ft 11 in (4.3 m), wing 900 ft2.
# Coordinates: s ft aft of the nose, x right, z up from the wing / chine plane.
NAME = BASE = 'F23'
SIGNED_TB = True
LENGTH = 67.4
S0 = 33.0
K_FUS = 12
CRASH_FIX = False


def _chine(s): return float(np.interp(s, [0.0, 4.0, 8.0], [-0.74, -0.15, 0.0]))


FUS_ZC = lambda s, zt, zb: _chine(s)
#        s      w     zt     zb    n_up n_lo
FUS = [(0.3, 0.17, -0.62, -0.86, 1.6, 1.2),
       (1.0, 0.58, -0.37, -1.12, 1.6, 1.2),
       (2.1, 1.11, -0.11, -1.44, 1.6, 1.2),
       (3.2, 1.64, 0.25, -1.72, 1.6, 1.3),
       (4.3, 1.96, 0.50, -1.82, 1.7, 1.3),
       (6.4, 2.28, 1.20, -1.98, 1.8, 1.4),
       (8.8, 2.52, 2.00, -2.07, 2.0, 1.5),      # windscreen base
       (12.7, 3.02, 2.10, -2.13, 2.0, 1.6),
       (15.2, 3.25, 2.35, -2.13, 2.0, 1.6),
       (17.2, 3.50, 3.00, -2.13, 2.0, 1.6),     # canopy rear
       (19.1, 3.70, 3.30, -2.13, 2.0, 1.6),
       (22.3, 3.80, 3.20, -2.13, 2.0, 1.6),
       (24.5, 3.80, 3.15, -2.13, 2.0, 1.6),     # weapon bay front (same lower ring as 34.5 -> flat doors)
       (34.5, 3.80, 2.75, -2.13, 2.0, 1.6),     # weapon bay rear
       (42.0, 3.40, 1.90, -2.00, 2.0, 1.6),
       (50.0, 3.00, 1.30, -1.80, 2.0, 1.6),
       (57.0, 3.20, 1.00, -1.30, 2.0, 1.6),
       (63.9, 3.40, 0.60, -0.60, 2.0, 1.6),     # deck between the exhaust troughs
       (67.2, 0.30, 0.15, -0.15, 2.0, 2.0)]
BAY = dict(s0=24.5, s1=34.5, k=(5, 6, 7), depth=1.4, col=157, inner=152)


def _le(x): return 24.39 + (x - 5.73) / 1.187
def _te(x): return 42.42 + (20.52 - x) / 1.177


WING = [(x, _le(x), _te(x), t, 0.0) for x, t in
        [(3.0, 0.9), (6.0, 0.8), (9.0, 0.65), (14.5, 0.45), (17.5, 0.35), (20.5, 0.25), (21.85, 0.2)]]
WING_BELLY = False
AIL_X = (14.5, 20.5)
FLAP = dict(x0=9.0, deg=30)                # flaperons inboard (down 30 with FA's flaps), ailerons outboard
ORDER_CONORMAL = 0.95

FINS = []
TP = None
# all-moving V tails: root on the nacelle's outer slope, 38 deg above horizontal (50 deg cant), spindle at s 58.5
VTAIL = dict(root=(7.6, 0.6), dih=38.0, hinge=58.5, pmax=20, rmax=15, lim=25,
             out=[(53.7, 0.0), (60.45, 11.3), (63.4, 11.3), (67.5, 3.3), (66.3, 0.0)])

# nacelles: 8-point faceted rings (x, z) per station, right side; [top-in, top-out, wing-out top, wing-out bottom,
# duct bottom-out, duct bottom-in, duct in (under the wing), hump in]; ds = per-point s offsets (raked intake / nozzle)
NAC = [(28.6, [(3.6, 0.40), (6.0, 0.40), (8.6, 0.30), (9.6, -0.30), (9.0, -2.90), (4.6, -2.90), (3.9, -0.30), (3.4, 0.20)],
        [-0.6, -0.6, -0.6, -0.6, 1.4, 1.4, -0.6, -0.6]),
       (33.0, [(3.4, 1.80), (6.0, 1.80), (8.6, 0.25), (9.5, -0.30), (8.9, -2.95), (4.6, -2.95), (3.8, -0.30), (3.1, 0.90)], None),
       (40.0, [(3.4, 2.50), (5.8, 2.50), (8.5, 0.20), (9.0, -0.30), (8.5, -2.60), (4.5, -2.60), (3.7, -0.30), (3.1, 1.00)], None),
       (48.0, [(3.5, 2.50), (5.8, 2.50), (8.3, 0.20), (8.4, -0.30), (7.8, -2.00), (4.4, -2.00), (3.7, -0.30), (3.2, 1.00)], None),
       (55.5, [(3.6, 2.45), (5.9, 2.45), (8.2, 0.40), (7.8, -0.30), (7.2, -1.30), (4.3, -1.30), (3.8, -0.30), (3.3, 0.90)], None),
       (63.3, [(3.9, 0.90), (6.6, 1.00), (8.6, 0.50), (8.4, 0.00), (7.6, -0.40), (4.2, -0.50), (3.9, -0.20), (3.8, 0.30)],
        [0.0, 1.2, 3.0, 3.0, 1.7, 0.0, 0.0, 0.0])]
INTAKE_COL, NOZ_COL = 159, 157

# Kuoyi 2026-12-22 ("左翼右翼和機身的美軍軍徽拿掉，把傳統的FA國徽放回尾翼和主翼上下，可找原廠F22拿國徽貼面"): no painted
# US stars; FA's own insignia faces as stock F22.SH (E0 slots: 3 left wing top, 4 right wing bottom, 0/1 tails)
DECALS = [dict(kind='wing', slot=3, x=-12.3, s=38.7, h=2.1, top=True),
          dict(kind='wing', slot=4, x=12.3, s=38.7, h=2.1, top=False),
          dict(kind='vtail', s=61.7, d=5.6, h=2.0, sides=('out', 'in'))]
# Kuoyi 2026-12-22 ("加上F22的高速動作氣流煙霧"): F-22 high-G smoke puffs from the wing-root leading edges
SMOKE = dict(s=23.6, x=4.6, z=1.0)
# Kuoyi 2026-12-22 ("須有f22的可動噴嘴能力，不用有可動元件，不用噴焰"): F22 auto pitch TV, no nozzle parts / flame
# Kuoyi 2026-12-23: "取消拉桿隨動向量推力的功能" (F23_13 off), then back on with a dead zone (TV_DZ)
TV = True
# Kuoyi 2026-12-23: dead zone ("能拉桿到一半以後才起動向量推力", then "最後1/4 才起動"): TV only in the last quarter of stick, ramping to full
TV_DZ = 192


TROUGH_Z = 0.45          # trough floor height (ft) at the nozzle face (front of the trough)


def trough(M, sx, ids):
    """Kuoyi 2026-12-22: the engines exhaust into recessed troughs on the aft deck (not out of the nacelle ends):
    the last nacelle segment's top face becomes a recess: black nozzle face at the front, side walls, a floor that
    ramps up to the trailing edge.  The nacelle end cap is plain skin."""
    a, b = ids[-2], ids[-1]
    k0, k1 = (0, 1) if sx > 0 else (len(a) - 1, len(a) - 2)      # top-in, top-out (left rings are reversed)
    A0, A1, B0, B1 = [np.array(M.V[i], float) for i in (a[k0], a[k1], b[k0], b[k1])]
    zf = TROUGH_Z * U
    F0, F1 = A0.copy(), A1.copy(); F0[2] = zf; F1[2] = zf
    C = (A0 + A1 + B0 + B1 + F0 + F1) / 6.0                       # inside the recess
    def face(pts, col):
        Pp = np.array(pts, float)
        n = np.cross(Pp[1] - Pp[0], Pp[-1] - Pp[0]); n /= (np.linalg.norm(n) or 1)
        if np.dot(n, C - Pp.mean(0)) < 0: n = -n                   # walls face into the trough
        M.F.append(([M.add(tuple(p)) for p in pts], col, False, tuple(n)))
    face([A0, A1, F1, F0], 160 | core.UNLIT)              # nozzle exit (front wall)
    face([F0, F1, B1, B0], 160 | core.UNLIT)              # floor, ramps up to the trailing edge
    face([A0, F0, B0], 158)                  # inner wall
    face([A1, B1, F1], 158)                  # outer wall


def EXTRA(M):
    for sx in (1, -1):
        rings = []
        for s, pts, ds in NAC:
            ds = ds or [0.0] * len(pts)
            rings.append([P(s + d, sx * x, z) for (x, z), d in zip(pts, ds)])
        if sx < 0: rings = [r[::-1] for r in rings]
        ids = [[M.add(p) for p in r] for r in rings]
        K = len(ids[0])
        last = len(ids) - 2
        for j, (a, b) in enumerate(zip(ids, ids[1:])):
            ca = np.mean([M.V[i] for i in a], 0); cb = np.mean([M.V[i] for i in b], 0)
            for k in range(K):
                if j == last and k == (0 if sx > 0 else K - 2): continue    # top of the last segment = exhaust trough
                f = [a[k], a[(k + 1) % K], b[(k + 1) % K], b[k]]
                Pp = np.array([M.V[i] for i in f], float)
                n = np.cross(Pp[2] - Pp[0], Pp[3] - Pp[1]); n /= (np.linalg.norm(n) or 1)
                if np.dot(n, Pp.mean(0) - (ca + cb) / 2) < 0: n = -n; f = f[::-1]
                M.F.append((f, 'BODY', False, tuple(n)))
        trough(M, sx, ids)
        # Kuoyi 2026-12-23: the intake face's top strip (z -0.3..0.4) lies inside the wing behind its LE and showed
        # through the wing from above (painter order) -> the black intake face is only the part under the wing
        lo = [i for i in ids[0] if M.V[i][2] <= -0.29 * U]
        for r, col, sg in ((lo, INTAKE_COL, 1), (ids[-1], 'BODY', -1)):
            Pp = np.array([M.V[i] for i in r], float)
            g = np.cross(Pp[1] - Pp[0], Pp[2] - Pp[0])
            if col == INTAKE_COL:
                n = g / (np.linalg.norm(g) or 1)
                if n[1] * sg < 0: n = -n
            else:
                n = np.array([0.0, sg, 0.0])
            f = list(r) if np.dot(g, n) > 0 else list(r)[::-1]
            M.F.append((f, col, False, tuple(n)))


WHEELS_FT = {'M': (1.45, 0.45), 'T': (1.0, 0.35)}
GEAR = dict(main=[dict(pivot=(37.5, 6.6, -2.4), axle=(38.6, 6.6, -4.75), fold='fwd', door=True)],
            nose=dict(pivot=(13.2, 0.0, -1.9), axle=(14.2, 0.0, -5.2), fold='aft'))
GZ = -6.2
PROPS = []
# F-22 canopy (F22.SH units): windscreen base front fwd 82 up 6 -> s 8.8 z 2.0; length 31 -> 8.7 ft; top up 13 -> z 4.25
CK = dict(donor='F22', kx=1.0, ky=0.86, kz=1.0, s0=8.8, z0=2.0, pilots=[0.0], snap=0.92, pz=0.0, floor_skin=True)
STORES = []

OVL = dict(img='/mnt/project-files/yf23v2/ref/YF23_color.png',
           side=dict(o=(98, 905), ppf=18.80, box=(80, 740, 1380, 970)),
           top=dict(o=(96, 414), ppf=18.86, es=(1, 0), ea=(0, -1), box=(80, 0, 1380, 830)))


# ------------------------------------------------------------------ paint (PAV-1 "801": two greys)
LT, DK, BOT, TR, SEAM_ = 153, 78, 152, 156, None   # Kuoyi 2026-12-22: grey like the F-14 (was 148/147 grey-white), blue unchanged


def _wing_dark(s, ax):
    """dark upper wing panel inside a light border.  Kuoyi 2026-12-22 (F23_6: "主翼上的藍色三角塊塗裝太規則 參考 F22 把邊緣
    做的迷彩一點"): every edge wanders (two sine terms each, like the F-22 camo patches)"""
    e_in = 9.0 + 0.7 * np.sin(s * 0.8 + 0.5) + 0.4 * np.sin(s * 2.1)
    e_out = 19.4 + 0.9 * np.sin(s * 0.9 + 1.2) + 0.45 * np.sin(s * 2.3 + 0.4)
    if ax < e_in or ax > e_out: return False
    le = _le(ax) + 1.8 + 0.9 * np.sin(ax * 0.95 + 0.3) + 0.5 * np.sin(ax * 2.6 + 1.1)
    te = _te(ax) - 1.6 - 0.9 * np.sin(ax * 1.1 + 2.0) - 0.5 * np.sin(ax * 2.9)
    return le < s < te


def _blotch(s, ax):
    """irregular blue-grey field over the top of the fuselage / nacelles (wavy outer edge, a few light islands)"""
    w = 7.4 + 0.9 * np.sin(s * 0.55) + 0.6 * np.sin(s * 1.37 + 1.0)            # outer edge |x| (wing light border)
    if ax > w: return False
    if s > 63.6 + 0.8 * np.sin(ax * 1.9): return False                        # tail end stays light
    isl = np.sin(s * 0.42 + ax * 0.9) + np.sin(s * 0.9 - ax * 1.3 + 2.0)      # light islands (blotchy look)
    return isl < 1.45


def _trough(s, ax): return 56.0 < s < 63.3 and 3.95 < ax < 6.0


def _fin_paint(s, z):
    """V tail: light border, dark inner field (side projection, z = height)"""
    if z < 1.4: return LT
    r = (z - 0.6) / np.sin(np.radians(38))
    le = 53.8 + (60.5 - 53.8) * r / 11.3; te = 66.3 + (63.2 - 66.3) * r / 11.3
    if 1.0 < r < 10.0 and le + 1.2 < s < te - 1.0: return DK
    return LT


def _side(s, z, left):
    if s > 53.0 and z > 1.3: return _fin_paint(s, z)
    if s < 1.2: return LT
    if s < 22.0 and z > 0.5: base = DK
    elif 22.0 <= s < 47.0 and z > 2.0 and abs(z - 2.5) > 0.2: base = DK
    else: base = LT
    k = 'F' if any(on(s, p, 0.05) for p in (4.3, 8.8, 19.1, 34.5)) else None
    return seam_col(base, k)


def _top(s, x, bottom):
    ax = abs(x)
    if bottom:
        if 24.5 < s < 34.5 and ax < 1.6 and (on(ax, 0.0, 0.04) or on(s, 24.6, 0.06) or on(s, 34.4, 0.06)): return 155
        return seam_col(BOT, seam_wing_generic(s, ax, True, panels=(9.0,)) if ax > 9.5 else None)
    if ax < 3.0 and s < 47.0: return DK if s > 1.5 else LT           # forebody top + spine
    # Kuoyi 2026-12-21 (F23_2 "機身頂部太多白塊 塗成不規則淺藍"): spine, aft deck and nacelle humps = the same blue-grey
    # as the forebody, with an irregular (wavy) edge instead of the old light blocks
    if ax <= 9.0 and s > 22.0 and _blotch(s, ax): return DK
    if ax < 3.4: return LT
    if 3.4 <= ax <= 9.0 and s > 28.0: return LT                       # nacelle humps (outer edge)
    if s < 26.0 and ax < 4.2: return DK
    base = DK if _wing_dark(s, ax) else LT
    return seam_col(base, seam_wing_generic(s, ax, False, panels=(9.0,)) if ax > 9.5 else None)


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
