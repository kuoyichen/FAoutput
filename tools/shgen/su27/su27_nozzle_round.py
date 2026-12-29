#!/usr/bin/env python3
"""SU27F nozzles made round to match the F-14-style AB flame (Kuoyi 2026-12-30: "Su27F 的噴口不是正圓，調成正圓並符合噴焰大小").
The LOD 0 nozzle end rings at fwd -58 were tall ovals (x 7..16 = 9 wide, up -9..2 = 11 tall) while the flame cross
(F0 block 82 buffer, 16 verts) is 9 x 9: x +-(7..16), up -8..1, centre (+-11.5, -3.5).  Each ring vertex of the main
buffer (CODE 0x82, all duplicate copies) is moved onto a circle r ~4.5-4.95 about that centre (integer grid points
(+-0.5,+-4.5) (+-3.5,+-3.5) (+-4.5,+-1.5)); the left cap's interior points are scaled the same way (up x 4.5/5.5).
Then run su27_renorm.cjs on the faces that use the moved points.
usage: su27_nozzle_round.py IN.SH OUT.SH"""
import struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections

R = {(12, 2): (12, 1), (15, 1): (15, 0), (16, -1): (16, -2), (16, -6): (16, -5), (15, -8): (15, -7), (12, -9): (12, -8),
     (8, -8): (8, -7), (7, -6): (7, -5), (7, -1): (7, -2), (9, 1): (8, 0)}
MAP = {}
for (x, z), (nx, nz) in R.items(): MAP[(x, z)] = (nx, nz); MAP[(-x, z)] = (-nx, nz)
MAP.update({(-11, 2): (-10, 1), (-13, 2): (-13, 1), (-13, -7): (-13, -6)})   # left cap extra top points / interior
BUF, FWD = 0x82, -58


def main(src, dst):
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(bytes(d)); code = next(s for s in secs if s['name'] == 'CODE')
    o = code['ro'] + BUF; assert d[o:o + 2] == b'\x82\x00'
    n, t = struct.unpack_from('<HH', d, o + 2); assert (n, t) == (462, 0), (n, t)
    moved = []
    for i in range(n):
        x, y, z = struct.unpack_from('<hhh', d, o + 6 + 6 * i)
        if y == FWD and (x, z) in MAP:
            nx, nz = MAP[(x, z)]; struct.pack_into('<hhh', d, o + 6 + 6 * i, nx, y, nz); moved.append(i)
    open(dst, 'wb').write(d)
    print(f'{dst}: {len(moved)} nozzle ring vertices moved: {moved}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
