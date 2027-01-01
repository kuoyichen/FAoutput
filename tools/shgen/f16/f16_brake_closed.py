#!/usr/bin/env python3
"""F16_17 (Kuoyi 2026-12-28 22:34 "both stabs show through the engine nozzle"): F16_7 moved BOTH speed-brake gadgets
after the nozzle-face chain. For the OPEN panels that was the fix (they stand outside the nozzle), but the CLOSED panels
lie in the nozzle sides: drawn after the chain, the far-side closed panel is painted over the near nozzle faces (light
slivers across the nozzle that read as the stabs). Closed panels go back to the stock place (end of the chain's
innermost A child); the open gadget stays after the chain.
  old place 0x3800: 1E (ended the A child before both gadgets) -> 38 jump over the dead open gadget to the closed one
  (0x3828, still intact, followed by the stock 1E at 0x3850); the moved closed gadget in the new block never matches
  (imm 0 -> 0x7F).
usage: f16_brake_closed.py IN.SH OUT.SH        (F16_8 = build8.sh output, offsets before the store / gear blocks)"""
import struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections
CHAIN, OLD = 0x370c, 0x3800


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE'); r = code['ro']
    c = d[r:r + code['vs']]
    blk = CHAIN + 17 + struct.unpack_from('<h', c, CHAIN + 15)[0]
    assert c[OLD] == 0x1E and c[OLD + 40:OLD + 45] == b'\xf0\x00\x66\x83\x3d' and c[OLD + 80] == 0x1E
    g = blk + 40                                     # moved closed gadget
    assert c[blk:blk + 5] == c[g:g + 5] == b'\xf0\x00\x66\x83\x3d' and c[g + 9] == 0 and c[blk + 9] == 1
    d[r + OLD:r + OLD + 3] = b'\x38' + struct.pack('<h', 40 - 3)
    d[r + g + 9] = 0x7F
    open(dst, 'wb').write(d); print('closed speed brakes back inside the nozzle chain ->', dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])
