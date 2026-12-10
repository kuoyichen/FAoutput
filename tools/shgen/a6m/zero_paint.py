"""ZERO21_2 skin (Kuoyi 2026-12-09: "the texture is too messy, redo it all from the reference pictures, cover the
whole body with texture, no tail code"). Every skin face (colour 148/101/157, textured or not) gets a planar-projected
UV in one of four new PIC regions appended under the stock PIC (cockpit / pilot / glass / engine / gear-door / hook
blocks stay where they are):
  TOP / BOTTOM  (x, fwd)   faces whose normal is mostly up / down
  SIDE          (fwd, up)  faces whose normal is mostly sideways (both sides share it: the paint is symmetric)
  FRONT         (x, up)    faces whose normal is mostly fore / aft
at D texels per unit, painted from the world position of each texel: light grey (ameiro-like) skin, black cowling,
hinomaru on the wings (top + bottom) and fuselage sides, red fuselage band, subtle panel / control-surface lines."""
import numpy as np, copy, os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ww2'))
from ww2_planar import Planar          # shared WWII planar skin (tools/shgen/ww2), byte-identical to the old code here
import ww2_insignia as INS

D = 2.0
X0, X1 = -60.0, 60.0              # span
F0, F1 = -56.0, 40.0              # fwd (tail .. spinner)
Z0, Z1 = -18.0, 18.0              # up
W = int((X1 - X0) * D)            # 240
HT = int((F1 - F0) * D)           # 192 rows (top / bottom)
HS = int((Z1 - Z0) * D)           # 72 rows (side / front)
SKIN_COLS = (148, 101, 157)
# ZERO21_5 (gear-down crash): FA keeps a 1024-entry row-pointer table per PIC (0x55C070); a taller PIC (1043 rows in
# _2.._4) overflows it and overwrites FA.EXE's import table -> crash the first time those faces are drawn. COMPACT
# draws the plain-noise FRONT block at D/2 and the black NOSE block at D/4 so the PIC stays far below 1024 rows.
COMPACT = os.environ.get('Z21_COMPACT', '1') == '1'
SC = dict(front=0.5, nose=0.25) if COMPACT else {}
def hb(kind): return int(round(HS * SC.get(kind, 1.0)))
MAX_ROWS = 1024

GREY, GREY_L, GREY_D, LINE = 149, 148, 150, 152      # skin + panel line
BLACK, BLACK_D = 159, 160
RED, RED_D = 177, 176                                  # deep red: FA lights textured faces up the 176-187 ramp (179 went orange)
SURF = 151                                             # fabric control surfaces, slightly darker
COWL_REAR, COWL_FRONT = 19.0, 31.2                     # paint_a6m (cowling)
WING_H = (46.3, 9.0, 4.6)                              # |x|, fwd, r (hino.py)
FUS_H = (-12.4, 0.6, 4.3)                              # fwd, up, r
BAND = (-23.4, -19.4)                                  # fuselage band (fwd), behind the fuselage hinomaru
ELEV_HINGE, RUD_HINGE = -41.0, -45.5
AIL = (32.0, 52.0)                                     # aileron span |x| (painted outline, SEAMS)
AIL_OLD = (36.0, 54.0)                                 # ZERO21_2 line (behind the trailing edge: unseen)
import os
SEAMS = os.environ.get('Z21_SEAMS', '1') == '1'                                         # ZERO21_3 (Kuoyi): some panel lines from the 3-view
FAINT = 151                                            # lighter seam (spars, access panels)
COWL_SEAM = 157                                        # cowling panel seams on the black


def wing_le(ax): return 20.0 - (ax - 6) * 0.104        # wing planform from the mesh (root x 6: LE 20 / TE -5,
def wing_te(ax): return -5.0 + (ax - 6) * 0.1875       # x 54: LE 15 / TE 4)


def seam_plan(kind, x, fw, c):
    """panel lines of the top / bottom blocks (texel at span x, fwd fw); c = colour so far"""
    ax = abs(x); h = 0.26                                # half line width (1 texel at D = 2)
    if 6.5 < ax < 53.5:
        le, te = wing_le(ax), wing_te(ax); ch = le - te
        if te - 1 < fw < le + 1:
            if abs(fw - (le - 0.28 * ch)) < h: return FAINT                    # main spar
            if AIL[0] < ax < AIL[1] and abs(fw - (te + 0.27 * ch)) < h: return LINE   # aileron hinge
            if (abs(ax - AIL[0]) < h or abs(ax - AIL[1]) < h) and te - 0.5 < fw < te + 0.27 * ch: return LINE
            if 36 < ax < 41 and abs(fw - (te + 0.12 * ch)) < h and kind == 'top': return LINE     # trim tab
            if (abs(ax - 36) < h or abs(ax - 41) < h) and te < fw < te + 0.12 * ch and kind == 'top': return LINE
            if 7 < ax < 29.5 and abs(fw - (te + 0.22 * ch)) < h: return LINE   # flap hinge line
            # gun bay / ammunition hatch (20 mm cannon) and fuel filler cap
            g0, g1, f0, f1 = 19.5, 24.5, le - 0.62 * ch, le - 0.36 * ch
            if g0 < ax < g1 and (abs(fw - f0) < h or abs(fw - f1) < h): return FAINT
            if f0 < fw < f1 and (abs(ax - g0) < h or abs(ax - g1) < h): return FAINT
            if kind == 'top' and abs(np.hypot(ax - 12.5, fw - 8.0) - 0.9) < h: return LINE
            if kind == 'top' and x < 0 and 7.5 < ax < 11.5 and 0 < fw < le - 1:  # left wing-root walkway
                return GREY_D if (abs(ax - 7.5) > h and abs(ax - 11.5) > h) else LINE
    if ax < 6.5:                                         # frames carried over the spine / belly
        for fr in (-5.0, -29.0, -36.0):
            if abs(fw - fr) < h * 0.8 and not (COWL_REAR < fw): return LINE
    if 4 < ax < 22 and ELEV_HINGE - 4 < fw < ELEV_HINGE - 1 and 7 < ax < 11 and abs(fw - (ELEV_HINGE - 3)) < h:
        return LINE                                      # elevator trim tab
    if COWL_REAR < fw < COWL_FRONT + 6 and ax < 7 and (abs(fw - 25.5) < h or abs(ax - 4.2) < h and fw < 25.5):
        return COWL_SEAM
    return c


def seam_side(fw, z, c):
    h = 0.26
    if COWL_REAR < fw < COWL_FRONT + 6:
        if abs(fw - 25.5) < h or (abs(z - 1.5) < h and fw < 25.5): return COWL_SEAM
        if 19.3 < fw < 21.5 and z < 0 and abs((fw - 19.3) * 4 % 2.4 - 1.2) < h: return COWL_SEAM   # cowl flaps
        return c
    if -44 < fw < -5 and abs(z - 1.0) < h and abs(np.hypot(fw - FUS_H[0], z - FUS_H[1]) - FUS_H[2]) > 0.6 \
            and np.hypot(fw - FUS_H[0], z - FUS_H[1]) > FUS_H[2]: return FAINT              # longeron seam
    if -34 < fw < -30.5 and 1.5 < z < 4.5 and (abs(fw + 34) < h or abs(fw + 30.5) < h or abs(z - 1.5) < h or abs(z - 4.5) < h):
        return FAINT                                     # access hatch
    if RUD_HINGE - 6 < fw < RUD_HINGE - 4 and 7 < z < 9 and (abs(z - 7) < h or abs(z - 9) < h):
        return LINE                                      # rudder trim tab
    if abs(fw - (RUD_HINGE - 6)) < h and 7 < z < 9: return LINE
    if 13 < fw < 19 and abs(fw - 14.5) < h and z < 6: return FAINT       # front fuselage / wing-root frame
    return c


def _rear_side(P, n, a):
    """rear fuselage: keep the hinomaru / band whole (faces only partly sideways use the side block)"""
    m = P.mean(0)
    if abs(m[0]) < 8 and m[1] < -4 and a[0] > (0.1 if abs(m[1] - FUS_H[0]) < 7 else 0.3): return 'side'
    return None


PL = Planar(D, (X0, X1), (F0, F1), (Z0, Z1), sc=SC, nose_fwd=COWL_REAR - 1, side_rule=_rear_side, check=COMPACT,
            max_rows=MAX_ROWS)


def regions(base): return PL.regions(base)
def affine(kind, R): return PL.affine(kind, R)
def kind_of(P): return PL.kind_of(P)
def retexture(faces, R, stats): PL.retexture(faces, R, stats, SKIN_COLS, 148)


def paint(px, R):
    """paint the four blocks into px (rows R[...] .. R['end'])"""
    rng = np.random.default_rng(21)
    def skin(): return GREY if rng.random() < 0.8 else (GREY_L if rng.random() < 0.6 else GREY_D)
    C = dict(red=RED, red_d=RED_D)
    def colour(kind, x, fw, z):
        if kind in ('top', 'bottom'):
            ax = abs(x)
            c = skin()
            if COWL_REAR < fw < COWL_FRONT + 6 and ax < 7: c = BLACK if rng.random() < 0.9 else BLACK_D
            if BAND[0] < fw < BAND[1] and ax < 4.0: c = RED
            if fw < ELEV_HINGE and ax > 4: c = SURF          # elevators
            if abs(fw - ELEV_HINGE) < 0.3 and ax > 4: c = LINE
            if SEAMS and not (BAND[0] < fw < BAND[1] and ax < 4): c = seam_plan(kind, x, fw, c)
            if not SEAMS:                                    # ZERO21_2 (kept byte-identical)
                if AIL_OLD[0] < ax < AIL_OLD[1] and -0.2 < fw - (-1.0 + 0.06 * (ax - 36)) < 0.3: c = LINE
                if (abs(ax - AIL_OLD[0]) < 0.25 or abs(ax - AIL_OLD[1]) < 0.25) and -4 < fw < -0.8: c = LINE
            h = INS.hinomaru(ax - WING_H[0], fw - WING_H[1], WING_H[2], edge=0.35, C=C)     # wing hinomaru
            if h is not None: c = h
            if kind == 'top' and 6.5 < ax < 7.0 and -6 < fw < 14: c = LINE          # wing root fillet seam
            return c
        if kind == 'side':
            c = skin()
            if COWL_REAR < fw < COWL_FRONT + 6: c = BLACK if rng.random() < 0.9 else BLACK_D
            if abs(fw - COWL_REAR) < 0.25: c = BLACK_D
            if BAND[0] < fw < BAND[1]: c = RED
            if fw < RUD_HINGE and z > 4: c = SURF                # rudder
            if abs(fw - RUD_HINGE) < 0.3 and z > 4: c = LINE
            for fr in (-5.0, -29.0, -36.0):                       # fuselage frame seams
                if abs(fw - fr) < (0.26 if SEAMS else 0.2) and z < 8: c = LINE
            if SEAMS and not BAND[0] < fw < BAND[1]: c = seam_side(fw, z, c)
            h = INS.hinomaru(fw - FUS_H[0], z - FUS_H[1], FUS_H[2], edge=0.35, C=C)        # fuselage hinomaru
            if h is not None: c = h
            return c
        return skin() if kind == 'front' else (BLACK if rng.random() < 0.9 else BLACK_D)
    if COMPACT: return PL.paint(px, R, colour)
    # FRONT / NOSE at full size (ZERO21_2/_3, kept byte-identical): front and nose texels interleaved
    px = PL.paint(px, R, colour, kinds=('top', 'bottom', 'side'))
    for v in range(HS):
        for u in range(W):
            px[R['front'] + v, u] = skin()
            px[R['nose'] + v, u] = BLACK if rng.random() < 0.9 else BLACK_D
    return px
