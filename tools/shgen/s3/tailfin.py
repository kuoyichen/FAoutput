#!/usr/bin/env python3
"""v6 (Kuoyi 2026-12-28 穿透): the S-3 fin (E-2 inner fin moved to the centre, sub 0x4364 = 82 + 3 faces, called by
`12` at 0x2060 deep in the root's tree) kept the E-2 inner-fin order, so the tailplanes were drawn over it.  FA culls
by the face's header normal: the fin is two single-sided halves (0x4388 -x, 0x43ab/0x43ca +x).  Each half moves next
to its own tailplane: the left half before/after the left tailplane branch (0x120a B), the right half before/after
the branch holding the right tailplane (0x133e B), behind a 45-deg plane through the fin root edge (x +-2, up 7):
eye on the tailplane side -> fin half first.  The far tailplane is drawn before both by the existing tree (0x120a).
The two plan nodes sit in the dead fin sub (rel16 reach), the halves (own 82 copy) at the block end.
v7 (Kuoyi 2026-12-28 "尾翼穿透機身", default S3_FIN=H): the halves next to the tailplanes still straddled the 0x120a
plane (fin top on the tailplane side, root on the body side), so the fin root was drawn over the fuselage spine.  Now
the whole fin (82 + both halves; FA culls the far half by its header normal) is ordered against the WHOLE body by ONE
plane through the fin root line (fwd -28 up 8 .. fwd -65 up 6, x-axis direction): the fuselage, wings and canopy lie
below it, the fin above.  Eye above -> body then fin; below -> fin then body.  To make that true the fin root point
(0,-60,4) moves to the spine point (0,-40,6) (fin root on the spine, no longer buried; outline stays convex) and the spine bump (0,-51,8) (slots 43/45, morph
left-over of the E-2 inner fin root) goes down to up 6.  The node wraps the body under the engine root planes
(s3_engine N1 B branch, from s3_body.json).  S3_FIN=T keeps the v6 placement.
usage: tailfin.py IN.SH OUT.SH"""
import json, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f14_gear import node, SIG
import shlib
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
MODE = os.environ.get('S3_FIN', 'H')
K = 11585                                            # 16384 / sqrt(2)
NL, NR = SUB, SUB + 20                               # plan nodes in the dead sub
assert NR + 20 <= END
def ref(p):                                          # 06 node B branch: (rel field, base, target)
    assert c[p:p + 2] == b'\x06\x00'
    return p + 16, p + 18, p + 18 + struct.unpack_from('<h', c, p + 16)[0]
fL, bL, TL = ref(0x120a); fR, bR, TR = ref(0x133e)
if MODE == 'H':
    # plane 37*(up - 8) - 2*(fwd + 28) = 0 through the fin root line; node fields are (x, up, fwd)
    PN, PD = (0, 16354, -884), (0, -8, 28)
    ops = shlib.SS.walk(bytes(c))[0]; nb = 0
    for p, o in ops.items():                     # spine bump down (main + any copy loading slots 43/45 there)
        if o != '82': continue
        n, t = struct.unpack_from('<HH', c, p + 2); t >>= 3
        for k in range(n):
            q = p + 6 + 6 * k
            if t + k in (43, 45) and struct.unpack_from('<hhh', c, q) == (0, -51, 8):
                struct.pack_into('<hhh', c, q, 0, -51, 6); nb += 1
    ld = bytearray(ld); t0 = struct.unpack_from('<H', ld, 4)[0] >> 3
    for k in range(struct.unpack_from('<H', ld, 2)[0]):
        if struct.unpack_from('<hhh', ld, 6 + 6 * k) == (0, -60, 4): struct.pack_into("<hhh", ld, 6 + 6 * k, 0, -40, 6); nb += 100
    assert nb >= 101, nb
    ld = bytes(ld)
    b12 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(src)), 's3_body.json')))['body12']
    assert c[b12] == 0x12
    N2 = b12 + 4 + struct.unpack_from('<h', c, b12 + 2)[0]
    _, _, N1 = ref(N2); fN, bN, RC0 = ref(N1)
    NH, FIN = tail, tail + 20
    blk = bytearray(node(NH, PN, PD, RC0, FIN))
    blk += ld + b''.join(fb[o] for o in sorted(LEFT + RIGHT)) + b'\x1e'
    # tailplanes vs fuselage: each tailplane is a branch of the E-2 tree ordered by old E-2 planes, so the fuselage
    # side was drawn under it from low eyes.  Order each tailplane by its OWN plane (up ~6 + 0.053|x|, through the
    # root (0,-40,6)): the aft fuselage lies below it.  Right: node 0x133e (A rest, B tailplane) gets the plane in place.
    # Left: 0x120a B = [fuselage side face 0x2510][0x10 node 0x2533: A wing/side, B tailplane] -> 0x120a B now points
    # to a new node (in the dead fin sub, rel16 reach): A = copy of 0x2510 + jump to 0x2533 A, B = 0x2533 B.
    TPN = lambda sx: (sx * 1733, 32721, -102)
    TPD = (0, -6, 40)
    assert c[0x133e:0x1340] == b'\x06\x00'
    struct.pack_into('<6h', c, 0x133e + 2, *[v for nd in zip(TPN(+1), TPD) for v in nd])
    LS, L2 = 0x2510, 0x2533
    _, _, tl = ref(0x120a); assert tl == LS and c[L2:L2 + 2] == b'\x10\x00' and c[LS] == 0xFC
    A2 = L2 + 12 + struct.unpack_from('<h', c, L2 + 10)[0]; B2 = L2 + 14 + struct.unpack_from('<h', c, L2 + 12)[0]
    NT = SUB; BA = NT + 20                           # in the dead fin sub (the fin bytes were copied above)
    tb = bytearray(node(NT, TPN(-1), TPD, BA, B2)) + c[LS:L2]
    jat = NT + len(tb); tb += b'\x38' + struct.pack('<h', A2 - (jat + 3))
    assert NT + len(tb) <= END
    c[NT:NT + len(tb)] = tb
    fL0, bL0, _ = ref(0x120a); struct.pack_into('<h', c, fL0, NT - bL0)
    while len(blk) % 4: blk += b'\x00'
    assert len(blk) <= nxt - code['va'] - len(c)
    struct.pack_into('<h', c, fN, NH - bN)
    c[CALL:CALL + 4] = b'\x38\x01\x00\x1e'
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
    open(dst, 'wb').write(out)
    print(f'{dst}: fin ordered against the body by the fin-root plane (node {NH:#x}), {nb % 100} spine pts lowered, block {len(blk)} B')
    sys.exit(0)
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
