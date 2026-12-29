#!/usr/bin/env python3
"""Su-27 (SU27F.SH, base Su-27 of SU27.PT) canopy glare (Kuoyi 2026-12-29: "Su-27 的座艙罩頂部不明顯，在頂部像F-16 這樣也加入
反光白細條").  Same method as tools/shgen/f16/f16_glare.py (F16_31): the thin white stripe of F14.SH's canopy (_F14.PIC
rows v 95-97, u 31-115) resampled along a line on the canopy TOP glass, only into transparent FF texels.

_su27f.PIC canopy picture (SU27F.SH LOD 0 glass, flags 0x74c):
  top glass  L 0x424f (fwd 88..78, x -2 edge v 75 .. x 0 centre v 80), R 0x4300 (x 2 edge v 73 .. centre v 76-77)
  side glass L 0x41fa v 63 sill .. 75, R 0x435b v 63 .. 73 (stock frame line v 72 + small glint v 71-73 kept)
  rear top   L 0x42c6 (73,80)(74,75)(89,74) to the canopy tip (0,64,11)
  frame bows u 25-28 (fwd 88) and u 69-72 (fwd ~78.5) are opaque and stay.
Left and right top faces share rows 76-78, so the stripe shows on both sides of the canopy top, close to the centre.
usage: su27_glare.py IN.PIC OUT.PIC"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'f16'))
from f16_twoseat import read_pic, write_pic

LINES = [[(26, 77), (73, 77), (88, 74.5)],   # top glass centre band, then down the left rear-top triangle
         [(74, 70.5), (88, 66.5)]]           # right rear-top triangle near its centre edge (also shows near the top of the rear side glass)


def paint(img, f14, line):
    L = np.array(line, float); seg = np.hypot(*np.diff(L, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); tot = cum[-1]
    n = 0
    for s in np.arange(0, tot, 0.5):
        k = min(np.searchsorted(cum, s, side='right') - 1, len(seg) - 1)
        u, v = L[k] + (s - cum[k]) / seg[k] * (L[k + 1] - L[k])
        su = round(31 + s / tot * (115 - 31))
        for dv, sv in ((-1, 95), (0, 96), (1, 97)):
            uu, vv = round(u), round(v) + dv; c = f14[sv, su]
            if c == 255 or img[vv, uu] != 255: continue
            img[vv, uu] = c; n += 1
    return n


def main(src, dst, p14=os.path.join(REPO, 'PIC', '_F14.PIC')):
    raw = open(src, 'rb').read(); img = read_pic(raw); f14 = read_pic(open(p14, 'rb').read())
    n = sum(paint(img, f14, ln) for ln in LINES)
    open(dst, 'wb').write(write_pic(raw, img))
    print(f'{dst}: canopy glare {n} texels')


if __name__ == '__main__':
    main(*sys.argv[1:3])
