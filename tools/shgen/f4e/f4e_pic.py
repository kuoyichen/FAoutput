#!/usr/bin/env python3
"""_F4E.PIC = _F4J.PIC + a skin block for the F-4E's grey nose section (Kuoyi 2026-12-24 18:42: "灰色部分要有貼圖，貼圖上要有
蒙皮紋，裁切機身有蒙皮紋的部分來用，蒙皮紋要跟原先機頭的接好").
The stock nose side is textured from u 112 (fwd 74) to u 168 (fwd 55), 3 texels per unit, rows v 242..280. The new section
(fwd 74..92) maps to u 112..58 in the same rows (f4e_stores.py).  u 58..111 x v 238..273 is used by no face, so it gets a crop
of the stock nose skin (u 113..166) keeping only straight seam lines (colours 155-157, runs >= 6 texels: no modex, no V, no red triangle), plus a
seam at the radome joint (u 58).  --bg N fills the rest of the block with colour N instead of 0xFF (face colour shows):
Kuoyi 2026-12-25 long-nose camo F-4Es: desert 86 (the sand of _F4D), Vietnam 108 (the green of _F4B), no camo pattern.
Usage: python3 f4e_pic.py _F4J.PIC _F4E.PIC [--bg N]"""
import struct, sys
d = bytearray(open(sys.argv[1], 'rb').read())
fmt, w, h = struct.unpack_from('<HII', d, 0)
ro = struct.unpack_from('<I', d, 0x22)[0]
rows = struct.unpack_from('<%dI' % h, d, ro)
at = lambda u, v: rows[h - 1 - v] + u              # rows are stored bottom-up
SEAM, BG = {155, 156, 157}, (int(sys.argv[sys.argv.index('--bg') + 1]) if '--bg' in sys.argv else 0xFF)
U0, U1, V0, V1 = 113, 167, 238, 274
src = {(u, v): d[at(u, v)] for u in range(U0, U1) for v in range(V0, V1)}
MODEX = (125, 142, 250, 264)                         # the '101' digits' grey outlines (u0, u1, v0, v1)
seam = lambda u, v: src.get((u, v)) in SEAM and not (MODEX[0] <= u < MODEX[1] and MODEX[2] <= v < MODEX[3])
RUN = 6                                              # keep straight seam runs only (drops the V chevron's dashes and letters)
keep = set()
for v in range(V0, V1):
    u = U0
    while u < U1:
        e = u
        while e < U1 and seam(e, v): e += 1
        if e - u >= RUN: keep |= {(k, v) for k in range(u, e)}
        u = e + 1
for u in range(U0, U1):
    v = V0
    while v < V1:
        e = v
        while e < V1 and seam(u, e): e += 1
        if e - v >= RUN: keep |= {(u, k) for k in range(v, e)}
        v = e + 1
for v in range(V0, V1):
    for u in range(58, 112):
        q = (u + 55, v)
        d[at(u, v)] = src[q] if q in keep else BG
    d[at(58, v)] = 155                               # radome joint
    if BG != 0xFF and d[at(112, v)] in SEAM: d[at(112, v)] = BG   # stock nose front edge (old radome joint, now mid-nose at fwd 74): Kuoyi 2026-12-25 grey line on camo
open(sys.argv[2], 'wb').write(d)
print(f'{sys.argv[2]}: nose skin block u 58..111 v 238..273')
