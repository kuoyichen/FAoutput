#!/usr/bin/env python3
"""flame_size.py IN.SH OUT.SH HX VZ0 VZ1: resize the F100C flame cross in place (82 at slot 474, 12 points):
horizontal sheet half width HX, vertical sheet up VZ0..VZ1 (F100C_7, Kuoyi 2026-12-27 "噴焰太小，調整到跟噴口一樣大":
the flame art fills ~78% of its quad, so the nozzle ring x +-4 / up -4..5 needs HX 5, up -5..6). UVs map by extents and
the sheet planes (x 0, up 1) don't move, so only the 8 cross points change."""
import sys, struct
src, dst, HX, VZ0, VZ1 = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6])
d = bytearray(open(src, 'rb').read())
hdr = struct.pack('<BBHH', 0x82, 0, 12, 474 * 8); i = d.find(hdr); assert i > 0 and d.find(hdr, i + 1) < 0
for k in range(8):
    x, f, u = struct.unpack_from('<3h', d, i + 6 + 6 * k)
    if k < 4: u = VZ1 if u > 1 else VZ0
    else: x = HX if x > 0 else -HX
    struct.pack_into('<3h', d, i + 6 + 6 * k, x, f, u)
open(dst, 'wb').write(d); print('flame cross', [struct.unpack_from('<3h', d, i + 6 + 6 * k) for k in range(8)])
