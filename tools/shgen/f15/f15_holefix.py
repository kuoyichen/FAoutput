#!/usr/bin/env python3
"""F15_13: close the see-through holes at the intake/fuselage joints (Kuoyi 2026-12-24, seen from below).

Five small factory faces between the fuselage chin and the intake inner walls (0x1ff1, 0x2003, 0x20b5 right,
0x2122, 0x2431 left) sit in a branch that renorm_all.cjs (core.cjs traversal) does not reach, so they kept the
factory plane (fwd 44..48) after Kuoyi's nose stretch moved their points to fwd 50..59. FA culls a face by its
stored plane, so with the stale plane it skipped them from below = sky-coloured holes.
Fix: recompute the stored normal (-Newell, order x, up, fwd) and the plane point for exactly these faces.
usage: f15_holefix.py IN.SH OUT.SH   (runs on the F15_2-stage shape, before renorm/stores)
"""
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections, parse_face

FACES = (0x1ff1, 0x2003, 0x20b5, 0x2122, 0x2431)


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = memoryview(d)[code['ro']:code['ro'] + code['vs']]
    o = bytes(c).find(b'\x82\x00')
    n, t = struct.unpack_from('<HH', c, o + 2)
    assert t == 0 and n > 400
    V = [struct.unpack_from('<3h', c, o + 6 + 6 * k) for k in range(n)]       # (x, fwd, up)
    for fo in FACES:
        f = parse_face(bytes(c), fo)
        assert f and f['fl'] == 0x263 and f['n'] == 3, hex(fo)
        P = [V[i] for i in f['idx']]
        nw = [0.0, 0.0, 0.0]
        for a, b in zip(P, P[1:] + P[:1]):
            nw[0] += (a[1] - b[1]) * (a[2] + b[2]); nw[1] += (a[2] - b[2]) * (a[0] + b[0]); nw[2] += (a[0] - b[0]) * (a[1] + b[1])
        L = math.sqrt(sum(v * v for v in nw))
        old = struct.unpack_from('<3h', c, fo + 5)
        new = (round(-nw[0] / L * 32767), round(-nw[2] / L * 32767), round(-nw[1] / L * 32767))
        cos = sum(a * b for a, b in zip(old, new)) / 32767 ** 2
        struct.pack_into('<3h', c, fo + 5, *new)
        struct.pack_into('<3b', c, fo + 11, P[0][0], P[0][2], P[0][1])
        print(f'face 0x{fo:x} {f["idx"]}: normal {old} -> {new} (cos {cos:.2f}), plane point {P[0]}')
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
