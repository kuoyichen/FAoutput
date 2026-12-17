# Douglas DC-3 / DST "Flagship Texas" (Kuoyi's DC3_line = DC-3 3-view (top nose LEFT, front, side nose LEFT),
# DC3_color = American Airlines DST NC14988 "Flagship Texas" (delivered April 1936): polished natural metal, orange
# leading edges / cowl rings / cheat-line, dark blue "AA" on the left wing top and "NC14988" on the right wing,
# orange and blue tail stripes).  Built NEW with ww2auto: big round fuselage, side-by-side 2-pilot cockpit, low wing
# with swept outer leading edge, two R-1830 nacelles (nacelle() pods on top of the wing), 3-blade Hamilton props,
# main gear forward-retracting into the nacelles (wheel half out), tail wheel.
# Measured on DC3_line.jpg (636 x 481): top view nose LEFT, centre y 237.5, nose x 6.25, 4.87 px/ft (span 95 ft);
# side view nose LEFT, nose (255.4, 424.2 = nacelle line) 4.72 px/ft.
# Real: length 64 ft 8 in (19.7 m), span 95 ft (28.96 m), height 16 ft 11 in.
NAME = BASE = 'DC3'
LENGTH = 64.5
S0 = 25.0
# Kuoyi 2026-12-15: the cockpit must break away from the nose curve like the B-17 / Shuttle: low nose top rising
# slowly to the windscreen base (s 3.3, crease), steep windscreen to s 4.3, then the roof (measured on the overlay).
FUS = [(0.20, 0.80, 3.00, 1.80, 2.0, 2.0),       # nose
       (1.30, 2.00, 3.45, 0.00, 2.0, 2.0),
       (3.30, 2.90, 4.00, -1.00, 2.3, 2.0),      # windshield base (crease)
       (4.30, 3.05, 5.30, -1.25, 2.3, 2.0),      # windshield top (cockpit windows painted in the skin)
       (7.00, 3.40, 6.50, -1.60, 2.2, 2.0),
       (7.60, 3.50, 6.70, -1.65, 2.2, 2.0),
       (11.6, 3.70, 7.10, -1.75, 2.1, 2.0),
       (24.4, 3.85, 7.50, -1.90, 2.1, 2.0),
       (37.2, 3.20, 7.20, -1.20, 2.0, 2.0),
       (50.1, 1.95, 6.00, 1.00, 2.0, 2.0),
       (64.3, 0.30, 4.90, 3.60, 2.0, 2.0)]
K_FUS = 6

DH = np.tan(np.radians(5.0))
def _z(x): return -0.8 + max(0.0, x - 9.6) * DH
WING = [(x, le, te, t, _z(x)) for x, le, te, t in
        [(3.9, 17.5, 32.0, 3.00), (9.6, 17.5, 31.0, 2.70), (16.7, 18.2, 30.6, 2.30), (23.1, 19.3, 30.5, 1.95),
         (35.9, 22.1, 30.5, 1.25), (41.1, 23.8, 30.4, 0.95), (45.0, 25.6, 30.0, 0.60), (46.8, 27.8, 29.2, 0.40)]]
AIL_X = (25.0, 44.0)
FLAP = dict(x0=3.9, deg=35)                 # Kuoyi 2026-12-17: landing flaps root -> aileron (static at rest)
ORDER_EPS = 2.0                             # flap group planes: no extra fuselage split dents

FINS = [dict(x=0.0, hinge=59.4,
             out=[(51.7, 7.1), (55.0, 10.5), (57.8, 14.6), (59.6, 15.1), (61.8, 14.8), (63.3, 13.4), (63.6, 8.0),
                  (63.3, 4.3), (59.4, 4.5)])]
TP = dict(z=4.4, hinge=62.3, x0=0.5, lens=False,
          out=[(53.9, 0.0), (53.9, 3.0), (57.0, 8.0), (59.0, 11.5), (60.3, 13.0), (62.5, 13.3), (64.5, 12.0),
               (64.8, 3.0), (64.8, 0.0)])

NAC_X, NAC_Z = 9.6, 0.0
FORCE_X = None
NACELLES = [dict(x=NAC_X, z=NAC_Z - 0.3, r=2.35, s0=9.6, s1=25.0)]
WHEELS_FT = {'M': (2.20, 0.75), 'T': (1.00, 0.35)}
GEAR = dict(main=[dict(pivot=(17.0, NAC_X, -1.5), axle=(19.0, NAC_X, -7.05), fold='aft', door=False)],
            tail=dict(pivot=(56.0, 1.8), len=2.2))
GZ = -9.25
PROPS = [dict(s=10.0, x=NAC_X, z=NAC_Z, R=5.75, n=3, col=159, tip=187),
         dict(s=10.0, x=-NAC_X, z=NAC_Z, R=5.75, n=3, col=159, tip=187)]   # Hamilton Standard 11 ft 6 in
# Kuoyi 2026-12-15: big airliners use the B-17 way - no bolted-on transparent canopy, the cockpit is the window
# panes in the nose skin (painted glass + metal frames), see _cockpit() below.
CK = None
STORES = []
SIGNED_TB = True

OVL = dict(img='/mnt/project-files/ww2auto/DC3/ref/DC3_line.jpg',
           side=dict(o=(255.4, 424.2), ppf=4.72, box=(245, 345, 570, 481)),
           top=dict(o=(6.25, 237.5), ppf=4.87, es=(1, 0), ea=(0, 1), box=(0, 0, 330, 481)))

NAC_PROF = [(9.6, 0.50, 0.50, 0.0), (11.0, 2.30, 2.30, 0.0), (14.0, 2.35, 2.40, -0.2),
            (20.0, 2.10, 2.20, -0.5), (25.0, 0.40, 0.50, -0.5)]


def EXTRA(M):
    for sx in (1, -1): nacelle(M, sx * NAC_X, NAC_Z, NAC_PROF, K=6)


# ------------------------------------------------------------------ paint
NMF, ORG, BLU, WHT, BLK, GLS = 150, 184, 142, 144, 159, 132
POLISH_BASE = NMF                # Kuoyi 2026-12-17: f10a-style polished natural metal
CKG = 158                       # cockpit glass: dark, as in Kuoyi's DC-3 photos
WINDOWS = [12.5 + 3.4 * i for i in range(7)]


def _roof(s):
    S_ = [f[0] for f in FUS]
    return float(np.interp(s, S_, [f[2] for f in FUS]))


def _cockpit(s, z):
    """DC-3 cockpit glazing on the side (measured on DC3_line side view): front windscreen pane s 3.5..5.0 with a
    raked front edge, side pane 5.25..7.0, sill z 3.55, top 0.45 ft under the roof line; metal posts between."""
    if not (3.3 < s < 6.6 and 4.1 < z < _roof(s) - 0.35): return None
    if s < 3.35 + 0.75 * (z - 4.0): return None                     # windscreen front edge follows the crease
    if s > 4.35: return None                                         # Kuoyi 2026-12-17: no cockpit side panes (metal)
    return CKG


def _side(s, z, left):
    c = _cockpit(s, z)
    if c is not None: return c
    nac = abs(z - NAC_Z) < 2.5 and 9.6 < s < 25.1 and z < 1.6
    if nac and s < 10.6: return BLK                                  # spinners
    if nac and s < 11.6: return ORG                                  # orange cowl ring
    if s > 51.0 and z > 7.4:                                         # tail: orange / blue stripes + registration
        if 9.3 < z < 9.9: return ORG
        if 9.9 < z < 10.3: return BLU
        t = text_at('NC14988', (s - 58.6) if left else (58.6 - s), z - 12.0, 1.0, edge=0)
        if t == 1: return BLU
        return seam_col(NMF, 'L' if on(s, 59.4, 0.08) else None)
    if 6.0 < s < 34.0 and 4.4 < z < 5.6 and any(abs(s - w) < 0.7 for w in WINDOWS): return GLS   # cabin windows
    if 4.0 < s < 50.0 and 3.7 < z < 4.0: return ORG                  # orange cheat-line
    if 4.0 < s < 50.0 and 3.45 < z < 3.7: return BLU
    t = text_at('AMERICAN AIRLINES', (s - 41.5) if left else (41.5 - s), z - 2.5, 0.9, edge=0)
    if t == 1: return BLU
    k = 'F' if any(on(s, p, 0.08) for p in (7.6, 11.6, 24.4, 37.2, 50.1)) else None
    return seam_col(NMF, k)


def _top(s, ax, bottom):
    x = ax                                                          # signed: x < 0 = left wing
    a = abs(x)
    if abs(a - NAC_X) < 1.0 and 9.6 <= s < 10.6: return BLK
    if abs(a - NAC_X) < 2.4 and 10.6 <= s < 11.6: return ORG
    on_fus = a < fus_w(s) + 0.15
    if on_fus and not bottom and 3.4 < s < 4.3 and a < 0.75 * fus_w(s):   # windscreen (steep panel above the crease)
        return NMF if a < 0.15 or s > 4.15 else CKG
    if on_fus: return seam_col(NMF, 'F' if any(on(s, p, 0.08) for p in (24.4, 37.2, 50.1)) else None)
    if s > 52.0:
        if s < 54.6 + 0.42 * a: return ORG                           # orange tailplane leading edge
        return seam_col(NMF, 'L' if on(s, 62.3, 0.09) and a > 0.5 else None)
    if abs(a - NAC_X) < 2.6 and s < 25.1 and s < chord_s(a, 0.0) + 0.7: return seam_col(NMF, None)   # nacelle
    if a > 4.5 and s < chord_s(a, 0.0) + 0.7: return ORG            # orange wing leading edges
    if not bottom:
        sc = chord_s(26.0, 0.5)
        if x < 0:
            t = text_at('AA', x + 26.0, -(s - sc), 5.0, edge=0)
        else:
            t = text_at('NC14988', x - 28.0, -(s - sc), 3.2, edge=0)
        if t == 1: return BLU
    return seam_col(NMF, seam_wing_generic(s, a, bottom, panels=(16.7, 35.9)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL': return _side(s, a, left)
    return _top(s, a, kind == 'B')
