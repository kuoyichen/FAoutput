#!/usr/bin/env python3
"""_A6.PIC fixes for the 3D gear / stores (Kuoyi's gear-texture rule, see tools/shgen/a4/a4_pic.py):
  * nose wheel side picture (centre u 198 v 23 counted up from the bottom row, r 8): the fork is drawn over the upper
    half of the circle -> mirror the clean lower half up (v' = 2*23 - v) inside r 9.
  * main wheel (centre 228.5, 41.5, r 15.5) is clean: unchanged.
  * lau(): LAU rocket-pod front (tube mouths) into a free block, LAU_UV (same painter as the A-4).
usage: python3 a6_pic.py IN.PIC OUT.PIC"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'a4'))
import a4_pic
CU, CV, R = 198, 23, 9
LAU_UV = (68, 308, 99, 347)        # = a6_stores.A.LAU_UV (free white block)


def patch(b):
    b = bytearray(b)
    fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18])
    assert fmt == 0 and ps == w * h, 'format-0 PIC expected'
    ro, rs = struct.unpack('<II', b[0x22:0x2a])
    offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
    n = 0
    for v in range(CV + 1, CV + R + 1):
        row, src = offs[h - 1 - v], offs[h - 1 - (2 * CV - v)]
        for u in range(CU - R, CU + R + 1):
            if (u - CU) ** 2 + (v - CV) ** 2 > R * R: continue
            if b[row + u] != b[src + u]: b[row + u] = b[src + u]; n += 1
    if LAU_UV:
        a4_pic.LAU_UV = LAU_UV
        return a4_pic.lau(b, offs, h, n)
    return bytes(b), n


if __name__ == '__main__':
    out, n = patch(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(out); print(sys.argv[2], n, 'texels')
