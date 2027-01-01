#!/usr/bin/env python3
"""F-15 nose wheel texture = Kuoyi's hand-painted wheel (2026-12-25, his C:\\Temp\\FAoutput\\F15\\_F15I.PIC).
Replaces the rejected PR #1091 point-mirror fix. The 3D nose wheel (f15_gear.py, HUB_N) samples the stock side-view picture
(circle u108 v175 r8, v counted up from the bottom row); his edit repaints its upper part (u103-112 v179-184).
This writes exactly his texels into any format-0 F-15 PIC (_F15/_F15A/_F15E/_F15I/_F15G...). Idempotent.
usage: python3 f15_nosewheel_pic.py IN.PIC OUT.PIC"""
import struct, sys
KUOYI = {179: {103: 157, 104: 158, 106: 147, 107: 145, 108: 145}, 180: {103: 158, 104: 157, 106: 175, 107: 145, 112: 159}, 181: {103: 159, 104: 158, 105: 157, 106: 157, 107: 155, 110: 158, 111: 158, 112: 159}, 182: {103: 160, 104: 159, 105: 158, 106: 158, 110: 159, 111: 159, 112: 160}, 183: {104: 158, 105: 159, 106: 159, 107: 159, 108: 159, 109: 159, 110: 159}, 184: {105: 158}}   # v -> {u: palette index}

def patch(b):
    b = bytearray(b)
    fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18])
    assert fmt == 0 and ps == w * h, 'format-0 PIC expected'
    ro, rs = struct.unpack('<II', b[0x22:0x2a])
    offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
    n = 0
    for v, row in KUOYI.items():
        for u, x in row.items():
            if b[offs[h - v] + u] != x: b[offs[h - v] + u] = x; n += 1
    return bytes(b), n

if __name__ == '__main__':
    out, n = patch(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(out); print(sys.argv[2], n, 'texels')
