#!/usr/bin/env python3
"""Move a leading-edge point in the f16_xl_le surface tables (82 n=15 at slot 600) and recompute the 13 fan normals.
F16XL_5 (Kuoyi 2026-12-29 "x 19 y 34 z 1 has two points pulled together, the wing has no thickness -> step at the body"):
the upper-surface copy of (+-19,34,1) goes up to (+-19,34,2), the lower copy stays.
usage: python3 f16xl_lept.py IN.SH OUT.SH 19,34,1 19,34,2 upper|lower|both   (x mirrored on the left)"""
import struct, sys
sys.path[:0] = ['/home/user/FAoutput/tools/shgen', '/home/user/FAoutput/tools/shgen/f15']
from sh_subdivide import pe_sections
from f15_ctl import parse_face, plane_of
src, dst = sys.argv[1:3]
old, new = (tuple(int(v) for v in a.split(',')) for a in sys.argv[3:5]); which = sys.argv[5]
d = bytearray(open(src, 'rb').read()); pe, o, s = pe_sections(d); c = next(x for x in s if x['name'] == 'CODE'); base = c['ro']
cc = bytes(d[base:base + c['vs']]); k = 0; nt = 0
while True:
    k = cc.find(b'\x82\x00\x0f\x00\xc0\x12', k)
    if k < 0: break
    P = [list(struct.unpack_from('<3h', d, base + k + 6 + 6 * i)) for i in range(15)]
    sx = 1 if P[0][0] > 0 else -1; up = P[0][2] > 1
    if which == 'both' or (which == 'upper') == up:
        for i in range(15):
            if P[i] == [sx * old[0], old[1], old[2]]:
                P[i] = [sx * new[0], new[1], new[2]]; struct.pack_into('<3h', d, base + k + 6 + 6 * i, *P[i]); nt += 1
    p = k + 6 + 90
    for j in range(13):
        f = parse_face(bytes(d[base:base + c['vs']]), p); T = [P[i - 600] for i in f['idx']]
        n, pt = plane_of(T, (0, 1 if up else -1, 0), True)
        struct.pack_into('<3h', d, base + f['pl'][0], *[round(v) for v in n])
        struct.pack_into('<3b', d, base + f['pl'][0] + 6, *[round(v) for v in pt]); p = f['end']
    assert d[base + p] == 0x1e
    k += 1
open(dst, 'wb').write(d); print('points moved', nt)
