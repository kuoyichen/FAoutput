#!/usr/bin/env python3
"""v6 (Kuoyi 2026-12-28 穿透): the S-3 fin (E-2 inner fin moved to the centre, sub 0x4364 = 82 + 3 faces, called by
`12` at 0x2060 deep in the root's tree) kept the E-2 inner-fin order, so the tailplanes were drawn over it.  FA culls
by the face's header normal: the fin is two single-sided halves (0x4388 -x, 0x43ab/0x43ca +x).  Each half moves next
to its own tailplane: the left half before/after the left tailplane branch (0x120a B), the right half before/after
the branch holding the right tailplane (0x133e B), behind a 45-deg plane through the fin root edge (x +-2, up 7):
eye on the tailplane side -> fin half first.  The far tailplane is drawn before both by the existing tree (0x120a).
The two plan nodes sit in the dead fin sub (rel16 reach), the halves (own 82 copy) at the block end.
usage: tailfin.py IN.SH OUT.SH"""
import json, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f14_gear import node, SIG
SUB, CALL = 0x4364, 0x2060
LEFT, RIGHT, END = [0x4388], [0x43ab, 0x43ca], 0x43e5
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
c = bytearray(d[code['ro']:code['ro'] + code['vs']])
assert c[SUB] == 0x82 and c[CALL:CALL + 2] == b'\x12\x00'
assert CALL + 4 + struct.unpack_from('<h', c, CALL + 2)[0] == SUB and c[END] == 0x1E
ld = bytes(c[SUB:SUB + 6 + 6 * struct.unpack_from('<H', c, SUB + 2)[0]])
faces = sorted(LEFT + RIGHT) + [END]
fb = {o: bytes(c[o:faces[faces.index(o) + 1]]) for o in LEFT + RIGHT}
tail = bytes(c).find(SIG)
K = 11585                                            # 16384 / sqrt(2)
NL, NR = SUB, SUB + 20                               # plan nodes in the dead sub
assert NR + 20 <= END
def ref(p):                                          # 06 node B branch: (rel field, base, target)
    assert c[p:p + 2] == b'\x06\x00'
    return p + 16, p + 18, p + 18 + struct.unpack_from('<h', c, p + 16)[0]
fL, bL, TL = ref(0x120a); fR, bR, TR = ref(0x133e)
BL = tail; BR = BL + len(ld) + sum(len(fb[o]) for o in LEFT) + 1
blk = bytearray(ld + b''.join(fb[o] for o in LEFT) + b'\x1e' + ld + b''.join(fb[o] for o in RIGHT) + b'\x1e')
while len(blk) % 4: blk += b'\x00'
assert len(blk) <= nxt - code['va'] - len(c)
c[NL:NL + 20] = node(NL, (-K, -K, 0), (2, -7, 0), BL, TL)     # -(x + 2) - (up - 7) >= 0: left half first
c[NR:NR + 20] = node(NR, (K, -K, 0), (-2, -7, 0), BR, TR)     # (x - 2) - (up - 7) >= 0: right half first
struct.pack_into('<h', c, fL, NL - bL); struct.pack_into('<h', c, fR, NR - bR)
c[CALL:CALL + 4] = b'\x38\x01\x00\x1e'                    # old call: jump over (1 pad byte)
out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
open(dst, 'wb').write(out)
print(f'{dst}: fin halves next to their tailplanes, block {len(blk)} B')
