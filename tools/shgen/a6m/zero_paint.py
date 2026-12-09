"""ZERO21_2 skin (Kuoyi 2026-12-09: "the texture is too messy, redo it all from the reference pictures, cover the
whole body with texture, no tail code"). Every skin face (colour 148/101/157, textured or not) gets a planar-projected
UV in one of four new PIC regions appended under the stock PIC (cockpit / pilot / glass / engine / gear-door / hook
blocks stay where they are):
  TOP / BOTTOM  (x, fwd)   faces whose normal is mostly up / down
  SIDE          (fwd, up)  faces whose normal is mostly sideways (both sides share it: the paint is symmetric)
  FRONT         (x, up)    faces whose normal is mostly fore / aft
at D texels per unit, painted from the world position of each texel: light grey (ameiro-like) skin, black cowling,
hinomaru on the wings (top + bottom) and fuselage sides, red fuselage band, subtle panel / control-surface lines."""
import numpy as np, copy

D = 2.0
X0, X1 = -60.0, 60.0              # span
F0, F1 = -56.0, 40.0              # fwd (tail .. spinner)
Z0, Z1 = -18.0, 18.0              # up
W = int((X1 - X0) * D)            # 240
HT = int((F1 - F0) * D)           # 192 rows (top / bottom)
HS = int((Z1 - Z0) * D)           # 72 rows (side / front)
SKIN_COLS = (148, 101, 157)

GREY, GREY_L, GREY_D, LINE = 149, 148, 150, 152      # skin + panel line
BLACK, BLACK_D = 159, 160
RED, RED_D = 177, 176                                  # deep red: FA lights textured faces up the 176-187 ramp (179 went orange)
SURF = 151                                             # fabric control surfaces, slightly darker
COWL_REAR, COWL_FRONT = 19.0, 31.2                     # paint_a6m (cowling)
WING_H = (46.3, 9.0, 4.6)                              # |x|, fwd, r (hino.py)
FUS_H = (-12.4, 0.6, 4.3)                              # fwd, up, r
BAND = (-23.4, -19.4)                                  # fuselage band (fwd), behind the fuselage hinomaru
ELEV_HINGE, RUD_HINGE = -41.0, -45.5
AIL = (36.0, 54.0)                                     # aileron span |x| (painted line only)


def regions(base):
    """row offsets of the 4 blocks under the stock PIC (base rows)"""
    return dict(top=base, bottom=base + HT, side=base + 2 * HT, front=base + 2 * HT + HS, nose=base + 2 * HT + 2 * HS,
                end=base + 2 * HT + 3 * HS)


def affine(kind, R):
    """4x2 matrix: [x, fwd, up, 1] @ A -> (u, v)"""
    A = np.zeros((4, 2))
    if kind in ('top', 'bottom'):
        A[0, 0] = D; A[3, 0] = -X0 * D
        A[1, 1] = -D; A[3, 1] = F1 * D + R[kind]
    elif kind == 'side':
        A[1, 0] = -D; A[3, 0] = F1 * D
        A[2, 1] = -D; A[3, 1] = Z1 * D + R['side']
    else:
        A[0, 0] = D; A[3, 0] = -X0 * D
        A[2, 1] = -D; A[3, 1] = Z1 * D + R[kind]
    return A


def kind_of(P):
    n = np.zeros(3)
    for k in range(len(P)): n -= np.cross(P[k], P[(k + 1) % len(P)])      # outward normal (f6geom.orient convention)
    L = np.linalg.norm(n)
    if L < 1e-9: return 'top'
    n /= L; a = np.abs(n)
    m = P.mean(0)
    if abs(m[0]) < 8 and m[1] < -4 and a[0] > (0.1 if abs(m[1] - FUS_H[0]) < 7 else 0.3): return 'side'     # rear fuselage: keep the hinomaru / band whole
    if a[2] >= a[0] and a[2] >= a[1]: return 'top' if n[2] > 0 else 'bottom'
    if a[0] >= a[1]: return 'side'
    return 'nose' if P[:, 1].mean() > COWL_REAR - 1 else 'front'


def retexture(faces, R, stats):
    """give every skin face a new record with the planar UV map (cond / normal kept)"""
    for f in faces:
        r = f.rec
        if r.col not in SKIN_COLS: continue
        P = f.P()
        k = kind_of(P)
        r2 = copy.copy(r)
        r2.uv = None; r2.aff = affine(k, R)
        r2.col = 148
        r2.fl = (r.fl | 0x8C) & ~0x10            # textured, flat-lit like the stock skin (0x2ed); never transparent
        f.rec = r2
        stats[k] = stats.get(k, 0) + 1


def paint(px, R):
    """paint the four blocks into px (rows R[...] .. R['end'])"""
    rng = np.random.default_rng(21)
    h = R['end']
    if px.shape[0] < h: px = np.vstack([px, np.full((h - px.shape[0], px.shape[1]), 255, np.uint8)])
    def skin(): return GREY if rng.random() < 0.8 else (GREY_L if rng.random() < 0.6 else GREY_D)
    # TOP / BOTTOM
    for kind in ('top', 'bottom'):
        for v in range(HT):
            fw = F1 - (v + 0.5) / D
            for u in range(W):
                x = X0 + (u + 0.5) / D; ax = abs(x)
                c = skin()
                if COWL_REAR < fw < COWL_FRONT + 6 and ax < 7: c = BLACK if rng.random() < 0.9 else BLACK_D
                if BAND[0] < fw < BAND[1] and ax < 4.0: c = RED
                if fw < ELEV_HINGE and ax > 4: c = SURF          # elevators
                if abs(fw - ELEV_HINGE) < 0.3 and ax > 4: c = LINE
                if AIL[0] < ax < AIL[1] and -0.2 < fw - (-1.0 + 0.06 * (ax - 36)) < 0.3: c = LINE   # aileron hinge line
                if (abs(ax - AIL[0]) < 0.25 or abs(ax - AIL[1]) < 0.25) and -4 < fw < -0.8: c = LINE
                d = np.hypot(ax - WING_H[0], fw - WING_H[1])
                if d < WING_H[2]: c = RED if d < WING_H[2] - 0.35 else RED_D
                if kind == 'top' and 6.5 < ax < 7.0 and -6 < fw < 14: c = LINE          # wing root fillet seam
                px[R[kind] + v, u] = c
    # SIDE (fwd, up)
    for v in range(HS):
        z = Z1 - (v + 0.5) / D
        for u in range(int((F1 - F0) * D)):
            fw = F1 - (u + 0.5) / D
            c = skin()
            if COWL_REAR < fw < COWL_FRONT + 6: c = BLACK if rng.random() < 0.9 else BLACK_D
            if abs(fw - COWL_REAR) < 0.25: c = BLACK_D
            if BAND[0] < fw < BAND[1]: c = RED
            if fw < RUD_HINGE and z > 4: c = SURF                # rudder
            if abs(fw - RUD_HINGE) < 0.3 and z > 4: c = LINE
            for fr in (-5.0, -29.0, -36.0):                       # fuselage frame seams
                if abs(fw - fr) < 0.2 and z < 8: c = LINE
            d = np.hypot(fw - FUS_H[0], z - FUS_H[1])
            if d < FUS_H[2]: c = RED if d < FUS_H[2] - 0.35 else RED_D
            px[R['side'] + v, u] = c
    # FRONT (x, up): wing leading / trailing edges, fin / stab edges ; NOSE: fore/aft faces of the cowling = black
    for v in range(HS):
        for u in range(W):
            px[R['front'] + v, u] = skin()
            px[R['nose'] + v, u] = BLACK if rng.random() < 0.9 else BLACK_D
    return px
