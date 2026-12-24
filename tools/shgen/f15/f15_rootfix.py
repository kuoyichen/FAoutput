#!/usr/bin/env python3
"""F15_5: close the right-wing upper-surface slit near the tip (runs on the F15_2-stage shape, before renorm).

Kuoyi's F15.SH splits the right wing's outer upper triangle (left side: one face 381-424-427 mirror) into
0x3fd7 (377,378,379) + 0x4021 (381,377,379,383). Point 377 (52,-17,4) sits on the edge 381->378 of the big
wing face 0x3ffa in plan but 0.5 unit above it, so from in front/above at a shallow angle you look under
that ridge into the wing = sky-coloured wedge along the trailing part of the right wing.
Fix: 0x4021 uses 378 instead of 377 (uv of 378 from 0x3fd7) so it shares the straight edge 381->378 with
0x3ffa, and 0x3fd7 is skipped (38 jump over it; it lies inside 0x4021 / 0x4086 now).
usage: f15_rootfix.py IN.SH OUT.SH
"""
import struct
import sys

CODE = 0x400                     # file offset of CODE offset 0 in the F15_2-stage file
TRI, QUAD = 0x3fd7, 0x4021


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    t, q = CODE + TRI, CODE + QUAD
    # both: FC fl=0x06ed (u16 idx, i8 plane point, u16 uv), count at +14, idx at +15
    for a, n in ((t, 3), (q, 4)):
        assert d[a] == 0xFC and struct.unpack_from('<H', d, a + 1)[0] == 0x06ED and d[a + 14] == n, hex(a)
    tri_idx = struct.unpack_from('<3H', d, t + 15)
    quad_idx = list(struct.unpack_from('<4H', d, q + 15))
    assert tri_idx == (377, 378, 379) and quad_idx == [381, 377, 379, 383], (tri_idx, quad_idx)
    uv378 = struct.unpack_from('<2H', d, t + 21 + 4)          # tri uv list starts after 3 idx: t+21
    quad_idx[1] = 378
    struct.pack_into('<4H', d, q + 15, *quad_idx)
    struct.pack_into('<2H', d, q + 23 + 4, *uv378)            # quad uv list starts after 4 idx: q+23
    end = t + 21 + 12
    d[t] = 0x38
    struct.pack_into('<h', d, t + 1, end - (t + 3))
    open(dst, 'wb').write(d)
    print(f'{dst}: right outer wing face 0x{QUAD:x} -> 381,378,379,383 (uv {uv378}), 0x{TRI:x} skipped')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
