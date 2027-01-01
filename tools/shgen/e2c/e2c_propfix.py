#!/usr/bin/env python3
"""E-2C/E-2D: draw order of the stopped prop blades (blades showing through nose, wing, nacelle front).

Before: the props wrapper W (6C, eye fwd >= 38) drew [whole aircraft] and [both blade sets] as two objects,
so blades were painted over the nose / outer wings, and the nacelle fronts over the blades.

After:
  T (eye fwd >= 33, the body tree's own root plane): REAR then FRONT (else FRONT then REAR)
     REAR  = fold block (body root RC with its front half B removed, wing panels, caps)
     FRONT = RC's B subtree (nose, nacelle fronts, spinners, stock blur discs), reached through the old
             rotor_stop stub (it still runs the per-frame update)
  Inside FRONT the blades take the place of the stock blur disc: each prop's disc hook (6C, branch A),
  when stopped, now runs  [the stock continuation: nacelle front + spinner]  [this prop's blades]
  [spinner cone faces again]  instead of skipping the disc, so the stock tree orders the props against
  the nose exactly as it did the discs, the nacelle front stays behind the blades and the cone in front.
The blade C4 records are copied inline into the new block (a 12 call to the old C4 pair crashed FA's
renderer at that depth) and the rotor_stop x86 roll writes are repointed to the copies.  Works on E2C_6 (fold build) and on its E-2D derivatives.

Usage: e2c_propfix.py IN.SH OUT.SH
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from f18_stores import find_thunk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
W_NODE, RC, STUB, EMPTY = 0x8f5f, 0x8f6a, 0x8f35, 0x8f8a
C4L, C4R, C4END = 0x8f8b, 0x8f9b, 0x8fab
X86_HERE = 0x8b66                          # rotor_stop update: call $+5 base
X86_ROLL = {'L': 0x8c47, 'R': 0x8c54}      # mov [ebx+disp32], ax: roll field of the left / right blade C4
# per prop: disc hook 6C, its branch-A continuation, spinner cone faces (points at fwd 38)
PROPS = {'L': dict(hook=0x3692, cont=0x377e, cone=(0x37b9, 0x37d4, 0x37f0, 0x382e)),
         'R': dict(hook=0x38a7, cont=0x39f6, cone=(0x3a31, 0x3a4c, 0x3a68, 0x3a9a))}
SPLIT_FWD = 33
K = 16384


def node(p, n, dd, a, b):
    return struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2]) + \
        struct.pack('<hh', a - (p + 16), b - (p + 18))


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def stub_ok(c, at):
    return c[at:at + 5] == b'\xf0\x00\x9c\x60\xe8' and c[at + 20] == 0x68 and c[at + 31] == 0x68


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, secs, code, c = code_of(d)
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    VA = lambda o: code['va'] + o
    assert c[W_NODE] == 0x6C and W_NODE + 10 + h16(W_NODE + 8) == STUB and stub_ok(c, STUB)
    assert c[RC] == 0x06 and c[RC + 18] == 0x1E and h16(RC + 10) == 32767
    assert struct.unpack_from('<I', c, STUB + 21)[0] == VA(C4L) and struct.unpack_from('<I', c, STUB + 32)[0] == VA(EMPTY)
    assert c[C4L] == 0xC4 and c[C4R] == 0xC4 and c[C4END] == 0x1E and c[EMPTY] == 0x1E
    assert c[X86_HERE - 5:X86_HERE] == b'\xe8\0\0\0\0'
    for s, rec in (('L', C4L), ('R', C4R)):
        q = X86_ROLL[s]; assert c[q - 3:q] == b'\x66\x89\x83' and struct.unpack_from('<i', c, q)[0] == rec + 12 - X86_HERE
    old_a = W_NODE + 8 + h16(W_NODE + 6)            # fold block (REAR side)
    front = RC + 18 + h16(RC + 16)
    part = C4R + 16 + h16(C4R + 14)
    assert C4L + 16 + h16(C4L + 14) == part
    for s, P in PROPS.items():
        hk = P['hook']; assert c[hk] == 0x6C
        P['stub'] = hk + 8 + h16(hk + 6); assert stub_ok(c, P['stub'])
        skip = struct.unpack_from('<I', c, P['stub'] + 21)[0] - code['va']
        assert c[skip] == 0x48 and skip + 4 + h16(skip + 2) == P['cont'], (s, hex(skip))
        P['faces'] = b''
        for o in P['cone']:
            f = parse_face(c, o); assert f, hex(o); P['faces'] += bytes(c[o:f['end']])

    tail = bytes(c).find(SIG)
    thunk0 = find_thunk(c, tail)
    blk = bytearray(); lay = {}; relocs = []; hops = []
    def here(): return tail + len(blk)
    lay['T'] = here(); blk += node(here(), (0, 0, K), (0, 0, -SPLIT_FWD), old_a, STUB) + b'\x1e'
    for s, P in PROPS.items():
        lay['B' + s] = here()
        hop = here() + 4 + 16 + len(P['faces']) + 1
        blk += b'\x12\x00' + struct.pack('<h', hop - (here() + 4))                      # stock nacelle + spinner
        rec = C4L if s == 'L' else C4R                                                   # blades: C4 inline
        lay['C4' + s] = here()                                                           # (a 12 call here crashes FA)
        blk += bytes(c[rec:rec + 14]) + struct.pack('<h', part - (here() + 16))
        blk += P['faces'] + b'\x1e'                                                      # cone again, on top
        assert here() == hop
        blk += b'\xf0\x00\x68' + struct.pack('<I', VA(P['cont'])) + b'\x68' + bytes(4) + b'\xc3'
        relocs += [hop + 3 - tail, hop + 8 - tail]; hops.append(hop + 8 - tail)
    if len(blk) % 2: blk += b'\x1e'
    L = len(blk)
    for q in hops: struct.pack_into('<I', blk, q, VA(thunk0 + L))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] + L <= nxt, 'no VA room'

    struct.pack_into('<h', c, W_NODE + 6, lay['T'] - (W_NODE + 8))
    struct.pack_into('<h', c, W_NODE + 8, EMPTY - (W_NODE + 10))
    struct.pack_into('<h', c, RC + 16, EMPTY - (RC + 18))
    for s in 'LR': struct.pack_into('<i', c, X86_ROLL[s], (lay['C4' + s] + 12) - X86_HERE)
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk), relocs))
    # relocated imm32s in the stubs: write final addresses after the insert
    pe2, secs2, code2, c2 = code_of(out)
    V2 = lambda o: code2['va'] + o
    patches = [(STUB + 21, V2(front)), (STUB + 32, V2(front))]
    for s, P in PROPS.items(): patches.append((P['stub'] + 21, V2(lay['B' + s])))
    for off, va in patches: struct.pack_into('<I', out, code2['ro'] + off, va)
    assert len(out) < 65536
    open(dst, 'wb').write(out)
    print(f'{dst}: prop order block {L} B at 0x{tail:x}, front 0x{front:x}, rear 0x{old_a:x}, {len(out)} B')


if __name__ == '__main__':
    main()
