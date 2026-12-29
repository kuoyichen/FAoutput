#!/usr/bin/env python3
"""F-16 one-seat canopy glare (Kuoyi 2026-12-29, after F16D_3 "非常好，把這這個反光也加到 F16C"): the thin white stripe of
F14.SH's canopy (_F14.PIC rows v 95-97, u 31-115) painted along the edge between the side glass and the top glass of the
F-16 canopy, so the canopy outline shows from the side (same place as F16D_3's).  _F16.PIC canopy picture: side glass
0x346e / 0x3653 (v 115 sill .. 137 at the (+-2, fwd 43..51, up 10) edge), top 0x3502 / 0x35d7 (v 137 .. 144), rear
triangles to the canopy tip (0, 28, 10) at (91, 116).  Centre line: (1,137) -> (57,137) [frame bow u 57-63 kept] ->
(64,134) -> (89,118).  Only transparent FF texels are painted; the F-16's own mid-side stripe stays.
usage: f16_glare.py IN.PIC OUT.PIC"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from f16_twoseat import read_pic, write_pic
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
LINE = [(2, 141), (57, 141.5), (64, 140.5), (88, 119)]
# F16_31 (Kuoyi "新白條要再高一點 沿著座艙罩彎曲，兩條可已在頂部很接近"): on the top glass near the centre edge (top face
# 0x3502 v 137 side .. 142-144 centre; rear triangle 0x351d close to its centre edge (63,144)-(91,116)); left and right
# share the picture, so the two stripes run close together along the top.  F16_30 was (1,137) (57,137) (64,134) (89,118).


def main(src, dst, p14=os.path.join(REPO, 'PIC', '_F14.PIC')):
    raw = open(src, 'rb').read(); img = read_pic(raw); f14 = read_pic(open(p14, 'rb').read())
    L = np.array(LINE, float); seg = np.hypot(*np.diff(L, axis=0).T); tot = seg.sum(); n = 0
    for s in np.arange(0, tot, 0.5):
        k = min(np.searchsorted(np.cumsum(seg), s, side='right'), len(seg) - 1)
        t = (s - np.concatenate([[0], np.cumsum(seg)])[k]) / seg[k]
        u, v = L[k] + t * (L[k + 1] - L[k])
        su = round(31 + s / tot * (115 - 31))
        for dv, sv in ((-1, 95), (0, 96), (1, 97)):
            uu, vv = round(u), round(v) + dv; c = f14[sv, su]
            if c == 255 or img[vv, uu] != 255: continue
            img[vv, uu] = c; n += 1
    open(dst, 'wb').write(write_pic(raw, img))
    print(f'{dst}: canopy glare {n} texels')


if __name__ == '__main__':
    main(*sys.argv[1:3])
