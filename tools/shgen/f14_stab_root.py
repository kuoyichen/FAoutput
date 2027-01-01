#!/usr/bin/env python3
"""Move the F-14 stabilator ROOT edge outward (Kuoyi 2026-12-19: seen from the cockpit the root edge runs too far
into the fuselage). Main-LOD stab parts: C4 `c4 00 00 00 ff ff d3 ff` (pivot x0 up-1 fwd-45) + F0 tramp + C4 header
`e6 00 47 00 fb 00` + `82 00 06 00 e0 15` + 6 int16 (x, fwd, up) local vertices. The two root vertices
(|x| 21 at fwd -1 and |x| 22 at fwd +24, local) get |x| += N; tip / trailing vertices and normals stay (planar part).
usage: f14_stab_root.py IN.SH OUT.SH N [--all]
  --all: move ALL six vertices |x| += N = the whole stab slides outboard, shape unchanged (Kuoyi's choice).
"""
import struct, sys
src, dst, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); ALL = '--all' in sys.argv
d = bytearray(open(src, 'rb').read())
hdr = b'\xc4\x00\x00\x00\xff\xff\xd3\xff'
i = 0; done = 0
while True:
    i = d.find(hdr, i)
    if i < 0: break
    j = d.find(b'\x82\x00\x06\x00\xe0\x15', i, i + 64)
    assert j > 0
    for k in range(6):
        a = j + 6 + 6 * k
        x, f, u = struct.unpack_from('<3h', d, a)
        if ALL or (abs(x) in (21, 22) and f in (-1, 24)):
            struct.pack_into('<h', d, a, x + (n if x > 0 else -n)); done += 1
    i += 8
assert done == (12 if ALL else 4), done
open(dst, 'wb').write(bytes(d)); print(dst, 'root verts moved', done)
