#!/usr/bin/env python3
"""_TCLAW.PIC (256x256, FA global palette, u8 UV) for the Tiger's Claw.
usage: python3 tc_pic.py TEMPLATE.PIC OUT.PIC [preview.png]"""
import sys, os
import numpy as np
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_HERE, '..', 'ww2cv')]
from cv_pic import write_pic, save_png

# tile -> (u0, u1, v0, v1) in PIC pixels
TILES = {
    'DECK': (0, 127, 0, 63), 'LAND': (0, 127, 64, 127), 'CAT': (0, 127, 128, 191), 'BOW': (0, 127, 192, 255),
    'HULL': (128, 255, 0, 127), 'ARMOR': (128, 255, 128, 191), 'WIN': (128, 255, 192, 223),
    'NOZ': (128, 191, 224, 255), 'GRILL': (192, 255, 224, 239), 'PARK': (192, 255, 240, 255),
}
RED, WHITE, YEL, SLOT = 0xa1, 0x90, 0xa4, 0x9d
DECKC, SEAM = 0x96, 0x98

# 7-segment-ish glyphs on a 5x9 grid
GLYPH = {'0': ['11111', '10001', '10001', '10001', '10001', '10001', '10001', '10001', '11111'],
         '7': ['11111', '00001', '00010', '00010', '00100', '00100', '01000', '01000', '01000']}


def deck_base(rng):
    a = np.full((64, 128), DECKC, np.uint8)
    for v in range(0, 64, 16): a[v, :] = SEAM
    for u in range(0, 128, 21): a[:, u] = SEAM
    n = rng.random((64, 128))
    a[n > 0.985] = 0x97
    a[n < 0.01] = 0x95
    return a


def build_img():
    rng = np.random.default_rng(7)
    img = np.full((256, 256), 0x93, np.uint8)
    # DECK: centre dashed red line
    d = deck_base(rng)
    for v in range(0, 64):
        if (v // 8) % 2 == 0: d[v, 62:66] = RED
    img[0:64, 0:128] = d
    # LAND: landing area, red edge lines + dashed white centre
    d = deck_base(rng)
    d[:, 10:13] = RED; d[:, 115:118] = RED
    for v in range(64):
        if (v // 8) % 2 == 0: d[v, 63:65] = WHITE
    img[64:128, 0:128] = d
    # CAT: catapult slot + yellow guide lines
    d = deck_base(rng)
    d[:, 62:66] = SLOT; d[:, 61] = 0x9b; d[:, 66] = 0x9b
    d[:, 44:46] = YEL; d[:, 82:84] = YEL
    img[128:192, 0:128] = d
    # BOW: "07" (read from astern: v grows forward, so draw glyph rows top->bottom = aft->fwd)
    d = deck_base(rng)
    for k, ch in enumerate('07'):
        g = GLYPH[ch]
        u0 = 34 + k * 34
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == '1':
                    # glyph upright when looking forward: row 0 (top of glyph) at the forward end (v high)
                    vv = 56 - r * 5
                    uu = u0 + c * 5
                    d[vv - 4:vv + 1, uu:uu + 5] = WHITE
    img[192:256, 0:128] = d
    # HULL: light grey panels
    h = np.full((128, 128), 0x92, np.uint8)
    for v in range(0, 128, 32): h[v, :] = 0x95
    for u in range(0, 128, 32): h[:, u] = 0x95
    for _ in range(6):
        u, v = rng.integers(0, 100), rng.integers(0, 100)
        w, t = rng.integers(12, 28), rng.integers(10, 24)
        h[v:v + t, u:u + w] = rng.choice([0x91, 0x93])
    img[0:128, 128:256] = h
    # ARMOR: green plates
    g = np.full((64, 128), 0x67, np.uint8)
    for v in range(0, 64, 16): g[v, :] = 0x6a
    for u in range(0, 128, 24): g[:, u] = 0x6a
    n = rng.random((64, 128)); g[n > 0.97] = 0x68; g[n < 0.03] = 0x66
    img[128:192, 128:256] = g
    # WIN: bridge windows
    w = np.full((32, 128), 0x9c, np.uint8)
    w[10:22, 4:124] = 0x8a
    for u in range(4, 124, 10): w[10:22, u] = 0x9e
    w[12:14, 4:124] = 0x88
    img[192:224, 128:256] = w
    # NOZ: engine glow (concentric)
    yy, xx = np.mgrid[0:32, 0:32]
    r = np.hypot(xx - 15.5, yy - 15.5) / 16
    n = np.full((32, 32), 0x9d, np.uint8)
    n[r < 0.95] = 0xaa; n[r < 0.75] = 0xa9; n[r < 0.5] = 0xa8; n[r < 0.25] = 0x90
    img[224:256, 128:160] = n
    img[224:256, 160:192] = n
    # GRILL: dark vents
    gr = np.full((16, 64), 0x9b, np.uint8)
    for v in range(2, 16, 4): gr[v:v + 2, 2:62] = 0x9e
    img[224:240, 192:256] = gr
    # PARK (v7): parking apron cell, u (64 px) along f (~95 vu, aft -> fwd), v (16 px) along x from the deck edge
    # (v 0) to the outer edge (v 15).  Yellow 45 deg lead-in line through the spot centre, rising forward toward the
    # deck centre (nose toward the bow, inward), with a nose bar at its forward end; dark edge line at the outer side.
    pk = np.full((16, 64), DECKC, np.uint8)
    n = rng.random((16, 64)); pk[n > 0.985] = 0x97; pk[n < 0.01] = 0x95
    pk[15, :] = SEAM
    du, dv = 95.0 / 64, 25.0 / 16                      # vu per pixel along f / along x
    for t in np.linspace(-15, 15, 400):                # vu along the line
        f = t * 0.7071; x = -t * 0.7071                # forward = toward the deck (x -> inner = v smaller)
        u, v = int(round(31.5 + f / du)), int(round(7.5 + x / dv))
        if 0 <= u < 64 and 0 <= v < 16: pk[v, max(0, u - 1):u + 1] = YEL
    fu, fv = 31.5 + 15 * 0.7071 / du, 7.5 - 15 * 0.7071 / dv
    for t in np.linspace(-4, 4, 60):                   # nose bar, perpendicular to the line
        u, v = int(round(fu + t * 0.7071 / du)), int(round(fv + t * 0.7071 / dv))
        if 0 <= u < 64 and 0 <= v < 16: pk[v, u] = WHITE
    img[240:256, 192:256] = pk
    return img


def burnt(img, seed=7):
    """wreck texture (_TCLAW_A.PIC): every colour darkened to ~40 % (nearest palette colour of the same hue family)
    plus soot blotches and scorch streaks"""
    pal = np.frombuffer(open(os.path.join(_HERE, '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768],
                        np.uint8).reshape(256, 3).astype(float)
    ok = np.zeros(256, bool); ok[0x40:0xb0] = True                   # ordinary colours only (no magenta/specials)
    lut = np.arange(256, dtype=np.uint8)
    for c in range(256):
        if not ok[c]: continue
        t = pal[c] * 0.4
        dd = ((pal - t) ** 2).sum(1); dd[~ok] = 1e18
        lut[c] = int(dd.argmin())
    out = lut[img]
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:256, 0:256]
    for _ in range(60):
        cx, cy, r = rng.integers(0, 256), rng.integers(0, 256), rng.integers(6, 26)
        m = (xx - cx) ** 2 + (yy - cy) ** 2 < r * r
        m &= rng.random((256, 256)) < 0.75
        out[m] = rng.choice([0x9d, 0x9e, 0x9e])
    return out


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    img = build_img()
    if os.environ.get('TC_WRECK'): img = burnt(img)
    write_pic(sys.argv[1], sys.argv[2], img)
    if len(sys.argv) > 3: save_png(img, sys.argv[3])
    print('ok', sys.argv[2])
