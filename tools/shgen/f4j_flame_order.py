#!/usr/bin/env python3
"""F-4J/F-4E left AB flame draw order (Kuoyi 2026-12-25: seen from the left side, a little above, a dark band
covered the upper half of the flame, on F4J and its reskins).

Cause: the L flame is drawn by the stock AB gadget F0 0x2064, which sits in child B of BSP node 0x1fd3:
  A = aft keel faces 0x1fe8/0x2000/0x2018/0x2030 (nozzle ring -> tail point (0,-90,5))
  B = keel bottom face 0x204c + the AB gadget (flame)
The stock plane is the bottom face's own plane, so with the eye above it FA draws B (flame) first and then the
keel over it.  That was fine for the stock 41-unit flame tucked under the keel, not for the 56-unit flame
beside it.

Fix: the node plane becomes the vertical plane x = -3 (between the keel, x -2..1, and the left flame, x -10..-2):
eye x <= -3 (left side) -> keel first, then bottom face + flame; otherwise flame first and the keel over it.
The tail cone is convex, so the order between its own faces does not matter.
Node: 06 00 n0 d0 n1 d1 n2 d2 relA relB, n.(eye + d) >= 0 -> A then B; axes (x, up, fwd).
Usage: python3 f4j_flame_order.py IN.SH OUT.SH
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections

NODE = 0x1fd3
STOCK = (-1032, 0, -30953, 3, -10694, 67)
NEW = (-16384, 3, 0, 0, 0, 0)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    o = code['ro'] + NODE
    assert d[o:o + 2] == b'\x06\x00', 'node not found'
    cur = struct.unpack_from('<6h', d, o + 2)
    if cur == NEW:
        print(f'{dst}: already patched')
    else:
        assert cur == STOCK, cur
        A = NODE + 16 + struct.unpack_from('<h', d, o + 14)[0]; B = NODE + 18 + struct.unpack_from('<h', d, o + 16)[0]
        assert (A, B) == (0x1fe8, 0x204c), (hex(A), hex(B))
        struct.pack_into('<6h', d, o + 2, *NEW)
        print(f'{dst}: node {NODE:#x} plane -> x = -3 (left eye: keel first, then L flame)')
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    main()
