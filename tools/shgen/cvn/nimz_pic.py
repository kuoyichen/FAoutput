#!/usr/bin/env python3
"""_NIMZ.PIC for the Nimitz overhaul: 256 x 1024, FA global palette.
rows 0..255   : hull / wall / sponson tiles (TILES)
rows 256..1023: the whole flight deck as one map (u across X DX0..DX1, v along f F_FWD..F_AFT), traced from the
                plan view of the reference 3-view (median filtered to drop the watermark), recoloured in the stock
                NIMZ deck colours (navy-grey 0x48..0x4c dither, light grey lines, yellow/red/white marks).
usage: python3 nimz_pic.py template256.PIC _NIMZ.PIC [preview.png]"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [HERE, os.path.join(HERE, '..', 'invincible'), os.path.join(HERE, '..', 'ww2cv')]
import nimz_geom as G
import inv_pic as P

DX0, DX1 = -106.0, 99.0
DV0, DV1 = 256, 1023
TILES = {
    'WALL':  (0, 63, 0, 31),       # overhang side wall z ZD..ZK (gallery deck, catwalk rail)
    'HULLL': (64, 127, 0, 31),     # hull z ZK..ZB: grey, black boot-top, red below the waterline
    'HDOOR': (128, 191, 0, 31),    # hull side with the hangar-bay door (closed)
    'SPON':  (192, 255, 0, 31),    # sponson side
    'ELEV':  (0, 63, 32, 95),      # elevator platform top
    'DECKMAP': (0, 255, DV0, DV1),
}
H, HL, HD, HDD, BLK = 0x96, 0x94, 0x98, 0x9a, 0x9f
NAVY = [0x48, 0x49, 0x4a, 0x4b, 0x4c]
LGREY, WHITE, YEL, RED = 0x92, 0x91, 0xbc, 0xb1

def u_of(X): return (X - DX0) * 255.0 / (DX1 - DX0)
def v_of(f): return DV0 + (G.F_FWD - f) * (DV1 - DV0) / (G.F_FWD - G.F_AFT)

REF = os.path.join(HERE, 'ref', 'nimitz_3view.png')
PLAN_Y0 = 1180            # plan view crop offset in the 3-view

def deck_map(rng):
    im = Image.open(REF).convert('RGB').crop((0, PLAN_Y0, 3032, 1884)).filter(ImageFilter.MedianFilter(5))
    a = np.asarray(im).astype(float)
    h, w = DV1 - DV0 + 1, 256
    vv, uu = np.mgrid[0:h, 0:w].astype(float)
    f = G.F_FWD - (vv + 0.5) * (G.F_FWD - G.F_AFT) / h
    X = DX0 + (uu + 0.5) * (DX1 - DX0) / w
    px = np.clip((1199 - f * G.K).round().astype(int), 0, a.shape[1] - 1)
    py = np.clip((315 - X * G.K).round().astype(int), 0, a.shape[0] - 1)
    c = a[py, px]; r, g, b = c[..., 0], c[..., 1], c[..., 2]; L = c.mean(-1)
    stain = P.blobs(rng, h, w, 60, 6, 22)
    bay = np.tile(P.BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    t = np.clip(stain * 0.45 + rng.random((h, w)) * 0.35 + 0.1, 0, 0.999)
    out = np.where(t + (bay - 0.5) * 0.3 > 0.62, NAVY[2], NAVY[1]).astype(np.uint8)
    out[(stain > 0.75) & (bay > 0.6)] = NAVY[3]
    out[(L > 140) & (L <= 215)] = LGREY
    out[L > 215] = WHITE
    out[L < 45] = BLK
    out[(r > 150) & (g > 110) & (b < 90)] = YEL
    out[(r > 110) & (g < 70) & (b < 70)] = RED
    marks(out, f, X)
    bow_number(out, h)
    return out

def bow_number(out, h):
    """white '68' at the bow, upright for a pilot approaching from astern (glyph top toward the bow)"""
    P.FONT.setdefault('6', ["01110", "10000", "10000", "11110", "10001", "10001", "01110"])
    P.FONT.setdefault('8', ["01110", "10001", "10001", "01110", "10001", "10001", "01110"])
    v0 = int(round((G.F_FWD - 382) * h / (G.F_FWD - G.F_AFT)))
    u0 = int(round(u_of(-2))) - 22
    for k, ch in enumerate('68'):
        P.side_glyph(out, ch, u0 + k * 24 + 1, v0 + 1, 4, BLK)
        P.side_glyph(out, ch, u0 + k * 24, v0, 4, WHITE)

def seg(f, X, a, b, w):
    (fa, xa), (fb, xb) = a, b
    d = np.array([fb - fa, xb - xa]); L = np.hypot(*d); d /= L
    t = (f - fa) * d[0] + (X - xa) * d[1]
    n = np.abs(-(f - fa) * d[1] + (X - xa) * d[0])
    return (t >= 0) & (t <= L) & (n <= w)

def marks(out, f, X):
    for (s0, s1) in G.CATS:                                       # catapult tracks (two rails) + shuttle slot
        out[seg(f, X, s0, s1, 1.6) & ~seg(f, X, s0, s1, 0.6)] = LGREY
        out[seg(f, X, s0, s1, 0.5)] = BLK
        d = np.array(s1, float) - np.array(s0, float); d /= np.hypot(*d)
        jb = np.array(s0) - d * 9                                  # JBD panel aft of the shuttle start
        out[seg(f, X, tuple(jb - d * 2), tuple(jb + d * 2), 8) & ~seg(f, X, tuple(jb - d * 1.3), tuple(jb + d * 1.3), 7.2)] = YEL
    (fa, xa), (fb, xb) = G.LAND                                    # arresting wires: across the landing line
    d = np.array([fb - fa, xb - xa], float); d /= np.hypot(*d); n = np.array([-d[1], d[0]])
    for fw in G.WIRES:
        c = np.array([fw, G.lc(fw)])
        a, b = c - n * 40, c + n * 40
        out[seg(f, X, tuple(a), tuple(b), 0.45)] = BLK
        for e in (a, b): out[seg(f, X, tuple(e - d * 1.5), tuple(e + d * 1.5), 1.6)] = LGREY   # deck sheaves
    for name, poly in G.ELEV:                                      # elevator edge: yellow / red dashes
        for k in range(len(poly)):
            a, b = poly[k], poly[(k + 1) % len(poly)]
            m = seg(f, X, (a[1], a[0]), (b[1], b[0]), 0.9)
            dash = ((f + X) // 4).astype(int) % 2 == 0
            out[m & dash] = YEL; out[m & ~dash] = RED

def wall(rng):
    a = np.full((32, 64), H, np.uint8)
    a[0:2, :] = HL; a[2, :] = 0x9b
    for u in range(0, 64, 3): a[3:6, u] = HD          # catwalk rail
    a[7, :] = HD
    for u in range(4, 64, 12): a[12:15, u:u + 5] = BLK  # gallery ports
    a[20, :] = HD; a[31, :] = HDD
    return a

def hull_low(rng):
    a = np.full((32, 64), H, np.uint8)                 # z ZK(34) .. ZB(-3)
    zrow = lambda z: int(round((G.ZK - z) * 32 / (G.ZK - G.ZB)))
    a[0, :] = HDD
    for u in range(0, 64, 16): a[1:zrow(2), u] = np.where(rng.random(zrow(2) - 1) < .5, HD, a[1:zrow(2), u])
    a[zrow(2):zrow(0.3), :] = BLK
    a[zrow(0.3):, :] = 0xb0
    return a

def hull_door(rng):
    a = hull_low(rng)
    zrow = lambda z: int(round((G.ZK - z) * 32 / (G.ZK - G.ZB)))
    a[1:zrow(G.ZH), 6:58] = 0x9c                       # closed hangar door (rolling panels)
    for v in range(2, zrow(G.ZH), 3): a[v, 6:58] = HDD
    a[1:zrow(G.ZH), 6] = HDD; a[1:zrow(G.ZH), 57] = HDD
    return a

def spon(rng):
    a = np.full((32, 64), H, np.uint8); a[0:2, :] = HL; a[31, :] = HDD
    for u in range(0, 64, 8): a[2:31, u] = HD
    return a

def elev(rng):
    a = np.full((64, 64), NAVY[2], np.uint8)
    t = P.blobs(rng, 64, 64, 6, 4, 12)
    a[t > 0.5] = NAVY[1]
    a[0:2, :] = YEL; a[-2:, :] = YEL; a[:, 0:2] = YEL; a[:, -2:] = YEL       # edge marking
    for k in range(4, 60, 8): a[k:k + 4, 0:2] = BLK; a[k:k + 4, -2:] = BLK
    return a

def build_img():
    rng = np.random.default_rng(68)
    img = np.full((1024, 256), H, np.uint8)
    def put(name, arr):
        u0, u1, v0, v1 = TILES[name]
        assert arr.shape == (v1 - v0 + 1, u1 - u0 + 1), (name, arr.shape)
        img[v0:v1 + 1, u0:u1 + 1] = arr
    put('WALL', wall(rng)); put('HULLL', hull_low(rng)); put('HDOOR', hull_door(rng)); put('SPON', spon(rng))
    put('ELEV', elev(rng)); put('DECKMAP', deck_map(rng))
    return img

if __name__ == '__main__':
    import cv_pic
    img = build_img()
    cv_pic.write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3: cv_pic.save_png(img, sys.argv[3], 2)
    print(sys.argv[2], img.shape)
