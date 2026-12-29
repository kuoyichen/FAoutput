#!/usr/bin/env python3
"""F16_25 (Kuoyi 2026-12-28 23:28 "the main gear shows through the tanks, left and right"): the store placer put the
centreline slot (C4) behind one 06 node (plane up -10) in front of the three gear gadgets (R main, L main, nose: stock
F0 retract switches + C4 leg parts, 3D legs since f16_gear). Seen from the side a little low, the centre tank was painted
over the NEAR main wheel. New order with two 6C eye-x nodes: eye on the right: L gear, centre store, R gear; on the left:
R gear, centre store, L gear; then the nose gear and the rest as before.
  The R / L gadgets become subroutines: the `push continuation` of each (the F0 right after its C4) is pointed at a 1E.
usage: f16_gear_store_order.py IN.SH OUT.SH        (right after f16_stores: the new block must be within rel16 reach)"""
import struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
C4R, C4L = 0x475e, 0x47ab          # stock main-gear leg C4s (R, L)
h = lambda c, p: struct.unpack_from('<h', c, p)[0]
I = lambda c, p: struct.unpack_from('<I', c, p)[0]


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); va = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).rfind(SIG); assert tail > 0
    conts = []
    for k in (C4R, C4L):
        assert c[k] == 0xC4 and c[k + 16:k + 19] == b'\xf0\x00\x68', hex(k)
        conts.append(I(c, k + 19) - va)
    Lstart, nose = conts                                   # R's continuation = L gadget, L's = nose gadget
    assert Lstart == C4L - 48 and c[Lstart] == 0xF0 and I(c, Lstart + 38) == va + C4L, 'L gadget layout'
    Rstart = C4R - 48
    assert c[Rstart] == 0xF0 and I(c, Rstart + 38) == va + C4R, 'R gadget layout'
    nodes = [p for p in range(0x80, tail - 18) if c[p] == 0x06 and c[p + 1] == 0 and p + 16 + h(c, p + 14) == Rstart]
    assert len(nodes) == 1, [hex(p) for p in nodes]
    N = nodes[0]; leaf = N + 18 + h(c, N + 16)             # centre store leaf (B)
    E = tail; blk = bytearray()
    if min(Lstart, Rstart, leaf, nose, N) - (E + 16) < -32768:   # F16XL_6: stores block past rel16 reach -> 6E calls
        return far(d, pe, secs, code, c, tail, N, Lstart, Rstart, leaf, nose, dst)
    # E: 6C eye x >= 0 -> A then B.  A = L gadget, B = node2;  node2: A = centre leaf, B = R gadget
    n2 = E + 10 + 3
    blk += b'\x6c\x00\x06\x00\x00\x00' + struct.pack('<h', Lstart - (E + 8)) + struct.pack('<h', n2 - (E + 10))
    blk += b'\x38' + struct.pack('<h', (n2 + 10) - (E + 13))          # after E: skip node2 -> nose jump
    blk += b'\x6c\x00\x06\x00\x00\x00' + struct.pack('<h', leaf - (n2 + 8)) + struct.pack('<h', Rstart - (n2 + 10))
    blk += b'\x1e\x00'                                                  # node2 is a subtree: ends here
    J = E + len(blk); blk += b'\x38' + struct.pack('<h', nose - (J + 3))
    END = E + len(blk); blk += b'\x1e\x00'                              # the gadgets' new continuation
    c[N:N + 18] = b'\x38' + struct.pack('<h', E - (N + 3)) + b'\x00' * 15   # old node -> E
    # E's flow after node1 (10 B) is the 38 at E+10 that jumps over node2 to J
    struct.pack_into('<h', blk, 11, J - (E + 13))
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk)))
    # the gadgets' continuation pushes (relocated imm32, before the block) -> the 1E in the block; written after
    # insert_blocks, which moves every relocated value at or past the old tail by the block length
    _, _, s2 = pe_sections(out); cs = next(s for s in s2 if s['name'] == 'CODE')
    for k in (C4R, C4L): struct.pack_into('<I', out, cs['ro'] + k + 19, cs['va'] + END)
    open(dst, 'wb').write(out); print('centre store drawn between the main gears (+%d B) ->' % len(blk), dst, len(out))


def far(d, pe, secs, code, c, E, N, Lstart, Rstart, leaf, nose, dst):
    """same order, but every jump from the old code into the block (and back) is a `6E 00 rel32` call: the old node at N
    becomes `6E` call of the block + `38` to the nose gadget; inside the block the two 6C nodes branch to 3 trampolines
    (`6E` call of the L gadget / centre leaf / R gadget, then 1E); the gadgets continue at a 1E (END)"""
    n2 = E + 11; TL = n2 + 11; TC = TL + 7; TR = TC + 7; END = TR + 7
    blk = bytearray()
    blk += b'\x6c\x00\x06\x00\x00\x00' + struct.pack('<hh', TL - (E + 8), n2 - (E + 10)) + b'\x1e'
    blk += b'\x6c\x00\x06\x00\x00\x00' + struct.pack('<hh', TC - (n2 + 8), TR - (n2 + 10)) + b'\x1e'
    for o, t in ((TL, Lstart), (TC, leaf), (TR, Rstart)):
        blk += b'\x6e\x00' + struct.pack('<i', t - (o + 6)) + b'\x1e'
    blk += b'\x1e\x00'
    assert len(blk) == END - E + 2
    c[N:N + 18] = b'\x6e\x00' + struct.pack('<i', E - (N + 6)) + b'\x38' + struct.pack('<h', nose - (N + 9)) + b'\x00' * 9
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, E, bytes(blk)))
    _, _, s2 = pe_sections(out); cs = next(s for s in s2 if s['name'] == 'CODE')
    for k in (C4R, C4L): struct.pack_into('<I', out, cs['ro'] + k + 19, cs['va'] + END)
    open(dst, 'wb').write(out); print('centre store drawn between the main gears, far form (+%d B) ->' % len(blk), dst, len(out))


if __name__ == '__main__':
    main(*sys.argv[1:3])
