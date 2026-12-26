#!/usr/bin/env python3
"""A-4 nose wheel picture without the stock strut on it (Kuoyi 2026-12-26 17:52).
The stock side-view nose gear in _A4.PIC has the fork leg drawn over the left half of the wheel circle (u 227..237,
v 8..18 counted up from the bottom row, centre u 232 v 13): u 228..230 at v 12..19.  The 3D wheel (a4_gear.py HUB_N)
spins that circle, so the leg showed up as a white/grey blob turning with the wheel.
Fix (Kuoyi's rule): mirror the clean right half of the wheel over the covered left half (u' = 2*232 - u), inside r 6;
then the hub (r < 4) lower half, which has a white block (v 10..11, palette 175; Kuoyi 17:58), from its upper half (v' = 2*13 - v).
Kuoyi 22:37 "火箭筒前面要加孔洞貼圖": lau() paints the rocket-pod front (a4_stores.LAU_UV, a free white block no face
used) = grey face with the 19 tube mouths of a LAU-61 (hex pattern, dark rim + black bore).
usage: python3 a4_pic.py IN.PIC OUT.PIC"""
import struct, sys
CU, CV, R, RH = 232, 13, 6, 4


def patch(b):
    b = bytearray(b)
    fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18])
    assert fmt == 0 and ps == w * h, 'format-0 PIC expected'
    ro, rs = struct.unpack('<II', b[0x22:0x2a])
    offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
    n = 0
    for v in range(CV - R, CV + R + 1):
        row = offs[h - 1 - v]
        for u in range(CU - R, CU):
            if (u - CU) ** 2 + (v - CV) ** 2 > R * R: continue
            x = b[row + 2 * CU - u]
            if b[row + u] != x: b[row + u] = x; n += 1
    for v in range(CV - RH, CV):
        row, src = offs[h - 1 - v], offs[h - 1 - (2 * CV - v)]
        for u in range(CU - RH, CU + RH + 1):
            if (u - CU) ** 2 + (v - CV) ** 2 >= RH * RH: continue
            if b[row + u] != b[src + u]: b[row + u] = b[src + u]; n += 1
    return lau(b, offs, h, n)


LAU_UV = (199, 257, 230, 296)
FACE, RIM, BORE = 148, 156, 160


def lau(b, offs, h, n):
    import math
    u0, v0, u1, v1 = LAU_UV
    cu, cv, ru, rv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0 + 1) / 2, (v1 - v0 + 1) / 2
    holes = [(0, 0)] + [(.4 * math.cos(math.radians(a)), .4 * math.sin(math.radians(a))) for a in range(30, 390, 60)]
    holes += [(.8 * math.cos(math.radians(a)), .8 * math.sin(math.radians(a))) for a in range(30, 390, 60)]
    holes += [(.693 * math.cos(math.radians(a)), .693 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    for v in range(v0, v1 + 1):
        row = offs[h - 1 - v]
        for u in range(u0, u1 + 1):
            x, y = (u + .5 - cu) / ru, (v + .5 - cv) / rv
            d = min(math.hypot(x - hx, y - hy) for hx, hy in holes)
            c = BORE if d < .12 else RIM if d < .17 else FACE
            if b[row + u] != c: b[row + u] = c; n += 1
    return bytes(b), n


if __name__ == '__main__':
    out, n = patch(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(out); print(sys.argv[2], n, 'texels')
