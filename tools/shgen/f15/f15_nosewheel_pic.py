#!/usr/bin/env python3
"""F-15 nose wheel texture: remove the strut stripe (Kuoyi 2026-12-25: "前輪貼圖輪胎與輪鼓部分都有一個錯誤的白條").
The 3D nose wheel (f15_gear.py, HUB_N = u107.5 v175 r8; the picture circle is centred u108) samples the stock side-view picture, where the strut/fork runs
diagonally from the upper left into the hub (palette 155/152/147). Those texels inside the wheel circle are replaced by
the point-mirrored texel (the wheel is round, the lower right is clean; left-right mirror at the tyre edge). Same spot in _F15/_F15A/_F15E/_F15I/_F15G.PIC
(v counts up from the bottom row). Patches format-0 PICs in place: python3 f15_nosewheel_pic.py IN.PIC OUT.PIC"""
import struct, sys, math
CU, CV, R = 108, 175, 9.0
A, B = (102.0, 186.0), (108.4, 175.6)            # strut stripe centre line (u, v)

def band(u, v):
    dx, dy = B[0] - A[0], B[1] - A[1]
    t = max(0, min(1, ((u - A[0]) * dx + (v - A[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(u - A[0] - t * dx, v - A[1] - t * dy) <= 2.0

def patch(b):
    b = bytearray(b)
    fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18])
    assert fmt == 0 and ps == w * h, 'format-0 PIC expected'
    ro, rs = struct.unpack('<II', b[0x22:0x2a])
    offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
    at = lambda u, v: offs[h - v] + u              # v up from the bottom (row = h - v)
    o, n = bytes(b), 0
    for v in range(int(CV - R) - 1, int(CV + R) + 2):
        for u in range(int(CU - R) - 1, int(CU + R) + 2):
            if math.hypot(u - CU, v - CV) > R or not band(u, v): continue
            if u >= CU and v <= CV: continue
            src = o[at(int(2 * CU) - u, 2 * CV - v)]           # point mirror, else left-right mirror (tyre edge)
            if src == 255: src = o[at(int(2 * CU) - u, v)]
            if src == 255: continue
            if b[at(u, v)] != src: b[at(u, v)] = src; n += 1
    return bytes(b), n

if __name__ == '__main__':
    out, n = patch(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(out); print(sys.argv[2], n, 'texels')
