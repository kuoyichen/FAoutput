#!/usr/bin/env python3
"""E-2C/E-2D: draw order of the stopped prop blades (fixes blades showing through the nose, nacelles and wing).

Before: the props wrapper W (6C, eye fwd >= 38) drew [whole aircraft] and [both blade sets] as two objects,
so from the front the blades were painted over the nose / outer wings, and the far prop over the near one.

After (painter's order with planes that really separate the objects):
  T  (eye fwd >= 33, the body tree's own root plane):  REAR  then  FRONT-GROUP      (else the other way)
     REAR        = fold block (body root RC with its front half removed, wing panels, caps)
     FRONT-GROUP = rotor_stop stub: blades shown ? G : FRONT
  G  N1 (eye x >= -10): left blades then N2, else N2 then left blades
     N2 (eye x >= 11):  FRONT then right blades, else right blades then FRONT
  FRONT = the body root's B subtree (nose |x| <= 10 + spinners), left blades reach x -10.9, right 12.9.
The right blade C4 record moves into the new block (old record skipped with a 38 jump); the rotor_stop x86
roll write for it is repointed there.  Works on E2C_6 (fold build) and on its E-2D derivatives.

Usage: e2c_propfix.py IN.SH OUT.SH
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f18_stores import find_thunk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
W_NODE, RC, STUB, EMPTY = 0x8f5f, 0x8f6a, 0x8f35, 0x8f8a
C4L, C4R, C4END = 0x8f8b, 0x8f9b, 0x8fab
X86_HERE, X86_R = 0x8b66, 0x8c54          # call $+5 base; mov [ebx+disp32], ax for the right roll field
FRONT_X = (-10, 11)                        # lateral planes between the nose and each blade disc
SPLIT_FWD = 33
K = 16384


def node(p, n, dd, a, b):
    return struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2]) + \
        struct.pack('<hh', a - (p + 16), b - (p + 18))


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, secs, code, c = code_of(d)
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    VA = lambda o: code['va'] + o
    # checks
    assert c[W_NODE] == 0x6C and W_NODE + 10 + h16(W_NODE + 8) == STUB
    assert c[RC] == 0x06 and c[RC + 18] == 0x1E and struct.unpack_from('<h', c, RC + 10)[0] == 32767
    assert c[STUB:STUB + 5] == b'\xf0\x00\x9c\x60\xe8' and c[STUB + 20] == 0x68 and c[STUB + 31] == 0x68
    assert struct.unpack_from('<I', c, STUB + 21)[0] == VA(C4L) and struct.unpack_from('<I', c, STUB + 32)[0] == VA(EMPTY)
    assert c[C4L] == 0xC4 and c[C4R] == 0xC4 and c[C4END] == 0x1E and c[EMPTY] == 0x1E
    assert c[X86_HERE - 5:X86_HERE] == b'\xe8\0\0\0\0' and c[X86_R - 3:X86_R] == b'\x66\x89\x83'
    assert struct.unpack_from('<i', c, X86_R)[0] == C4R + 12 - X86_HERE
    old_a = W_NODE + 8 + h16(W_NODE + 6)            # fold block (REAR side)
    front = RC + 18 + h16(RC + 16)
    r_part = C4R + 16 + h16(C4R + 14)

    tail = bytes(c).find(SIG)
    T = tail; G = T + 19; N2 = G + 19; BR = N2 + 19; HOP = BR + 17
    far = not -32768 <= front - (N2 + 16) <= 32767      # FRONT out of rel16 reach -> F0 jump hop
    blk = bytearray()
    blk += node(T, (0, 0, K), (0, 0, -SPLIT_FWD), old_a, STUB) + b'\x1e'
    blk += node(G, (K, 0, 0), (-FRONT_X[0], 0, 0), C4L, N2) + b'\x1e'
    blk += node(N2, (K, 0, 0), (-FRONT_X[1], 0, 0), HOP if far else front, BR) + b'\x1e'
    blk += bytes(c[C4R:C4R + 14]) + struct.pack('<h', r_part - (BR + 16)) + b'\x1e'
    relocs = []
    if far:
        thunk0 = find_thunk(c, tail)
        blk += b'\xf0\x00\x68' + struct.pack('<I', VA(front)) + b'\x68' + bytes(4) + b'\xc3'
        relocs = [HOP + 3 - tail, HOP + 8 - tail]
    if len(blk) % 2: blk += b'\x1e'
    L = len(blk)
    if far: struct.pack_into('<I', blk, HOP + 8 - tail, VA(thunk0 + L))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] + L <= nxt, 'no VA room'

    # rewiring (rel16 / rel32, no relocations)
    struct.pack_into('<h', c, W_NODE + 6, T - (W_NODE + 8))
    struct.pack_into('<h', c, W_NODE + 8, EMPTY - (W_NODE + 10))
    struct.pack_into('<h', c, RC + 16, EMPTY - (RC + 18))
    c[C4R:C4R + 3] = b'\x38' + struct.pack('<h', C4END - (C4R + 3))
    struct.pack_into('<i', c, X86_R, (BR + 12) - X86_HERE)
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk), relocs))
    # stub targets are relocated imm32s: write them after the insert (final addresses)
    pe2, secs2, code2, c2 = code_of(out)
    for off, va in ((STUB + 21, code2['va'] + G), (STUB + 32, code2['va'] + front)):
        struct.pack_into('<I', out, code2['ro'] + off, va)
    assert len(out) < 65536
    open(dst, 'wb').write(out)
    print(f'{dst}: prop order block {L} B at 0x{tail:x}, front 0x{front:x}, rear 0x{old_a:x}, {len(out)} B')


if __name__ == '__main__':
    main()
